"""CPU で V4 の波面と実カメラを再投影し、月の反射光を現像済み原画に合わせる。"""
import argparse
import ctypes as ct
import importlib.util
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

if __package__:
    from .glints import ROOT, MAPS, number
else:
    from glints import ROOT, MAPS, number

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
V4 = BASE / 'assets/v4_retake_assets'
V6 = BASE / 'assets/v6_retake_assets'
V7 = ROOT.parent
W, H = 1280, 720
LIB = ROOT / ('rays.dylib' if sys.platform == 'darwin' else 'rays.so')


def read(path):
    return json.loads(path.read_text())


def compile_rays():
    ROOT.mkdir(parents=True, exist_ok=True)
    subprocess.run(['clang++', '-std=c++17', '-O3', '-fPIC', '-shared', '-Wall',
                    '-Wextra', '-o', str(LIB), str(HERE/'rays.cpp')], check=True)


@lru_cache(maxsize=1)
def tracer():
    fn = ct.CDLL(str(LIB)).sea
    fn.argtypes = [ct.c_void_p]*3 + [ct.c_int]*4 + [ct.c_void_p]
    fn.restype = None
    return fn


@lru_cache(maxsize=1)
def ocean():
    # Blenderや同名のv3/oceanをimportせず、純粋な数値計算だけを参照する。
    spec = importlib.util.spec_from_file_location('_pacific', BASE/'v3/swell.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    audit = read(V4/'scene03/motion01/water.json')
    assert audit['seed'] == mod.SEED
    return mod.Ocean(nx=780, ny=660), np.array(audit['rows'][0]['world'])


def paths(g):
    s, f = (3, g-1084) if g <= 1384 else (4, g-1384)
    assert number(s, f) == g
    img = V6 / f'C/01/show/plates/{g:04}.png'
    root = V4 / f'scene0{s}/final01'
    if s == 4 and f >= 17:
        root = V6/'scene04/still86B'
        if 45 <= f <= 177:
            root = V7/'workshop/Support02'
            img = V7/f'workshop/plates/{f:04}.png'
    matte = root/f'mattes/{f:04}.npz' if g >= 1401 else None
    return img, root/f'frames/{f:04}.json', matte


@lru_cache(maxsize=1)
def elevation_tangent():
    ref = read(paths(1359)[1])
    v = np.array(ref['sky']['center'])-np.array(ref['camera']['camera_world'])[:3, 3]
    return v[2]/np.linalg.norm(v[:2])


@lru_cache(maxsize=8)
def view(g):
    _, meta, _ = paths(g)
    row = read(meta)
    cam = row['camera']
    M = np.array(cam['camera_world'])
    _, sea = ocean()
    obj = np.linalg.solve(sea, M)
    focal = W * cam['lens_mm'] / cam['sensor_mm']
    # V6 moon24d は旧原板と水平線、月の方位を共有し、見かけの月高度は
    # S3 F275 の高度に接続する。水面の投影自体は変わらない。
    axis = np.array(row['sky']['center']) - M[:3, 3]
    d = M[:3, :3].T @ axis
    moon_x = W*.5 - focal*d[0]/d[2]
    if g < 1359:
        axis[2] = np.linalg.norm(axis[:2])*elevation_tangent()
    light = sea[:3, :3].T @ (axis/np.linalg.norm(axis))
    t = row['sea']['time_s']
    assert abs(t - (1. + (g-1184)/30.)) < 1.e-6
    params = np.ascontiguousarray(np.r_[obj[:3, 3], obj[:3, :3].T.ravel(),
                                       light, focal, t], dtype='f')
    horizon = H/2 + ((np.arange(W)+.5-W/2)*M[2, 0]-focal*M[2, 2])/M[2, 1]
    assert cam['shift'] == [0., 0.] and cam['shutter_position'] == 'CENTER'
    assert len(params) == 17 and np.isfinite(params).all()
    return params, horizon, moon_x, row


def camera(g):
    params, horizon, moon_x, row = view(g)
    _, _, matte = paths(g)
    if matte is not None:
        with np.load(matte) as m:
            fg = m['coverage'] > 0
    else:
        fg = np.zeros((H, W), bool)
    assert fg.shape == (H, W)
    return params, horizon, fg, moon_x, row


def smooth(lo, hi, x):
    a = np.clip((x-lo)/(hi-lo), 0., 1.)
    return a*a*(3.-2.*a)


def blur(field, x, y=None):
    return cv2.GaussianBlur(field, (0, 0), x, sigmaY=y if y else x)


def aperture(fg, horizon):
    # 机の手前側の一部はV6の深度マットの対象外。窓の上端側へ開いている
    # 領域だけを通し、前景マットの孔を海面と混同しない。
    if not fg.any():
        return np.ones((H, W), dtype='f')
    gap = cv2.distanceTransform((~fg).astype('u1'), cv2.DIST_L2, 5)
    _, label = cv2.connectedComponents((gap > 5.).astype('u1'))
    row = np.clip(horizon-11, 0, H-1).astype(int)
    opened = np.unique(label[row, np.arange(W)])
    inside = np.isin(label, opened[opened > 0])
    return smooth(7., 12., gap) * inside


def sample(g, exposure=True):
    params, horizon, fg, moon_x, row = camera(g)
    wave, _ = ocean()
    p, velocity, foam, jac = wave.solve(row['sea']['time_s'])
    assert abs(float(jac.min())-row['sea']['minimum']) < 1.e-6
    assert abs(float((foam > .2).mean())-row['sea']['whitecaps']) < 1.e-6
    assert p.dtype == foam.dtype == np.float32 and p.flags.c_contiguous and foam.flags.c_contiguous
    top = max(0, min(H-1, int(horizon.min())-2))
    window = aperture(fg, horizon)
    bottom = np.where(np.any(window > 0, axis=1))[0].max()+1
    bottom = max(top+1, int(bottom))
    def rays(cam, xyz):
        field = np.zeros((bottom-top, W, 4), 'f')
        tracer()(cam.ctypes.data, xyz.ctypes.data, foam.ctypes.data,
                 p.shape[1], p.shape[0], top, bottom, field.ctypes.data)
        return field
    field = rays(params, p)
    # V3/ocean の速度シェイプキーと同じ線形移流。中央シャッターの前・中央・
    # 後の三つの区間で光量を積分する。深度と前景の境界は中央時刻だけで裁く。
    if exposure:
        lo, hi = max(1278, g-1), min(1628, g+1)
        gradient = (view(hi)[0]-view(lo)[0])/(hi-lo)
        for sign in (-1., 1.):
            dt = sign*row['camera']['shutter_frames']/3.
            section = rays(params+gradient*dt, p+velocity*(dt/30.))
            field[:, :, :3] += section[:, :, :3]
        field[:, :, :3] *= 1./3.
    # 16サンプルのうち一つでも前景の画素は不透明。既存の被写界深度と
    # シャッター分を加え、色に頼らず木枠・人物・家具ごとマスクする。
    area = slice(top, bottom)
    guard = window[area]
    distance = field[:, :, 3]
    guard *= np.arange(top, bottom)[:, None]+.5 > horizon
    # 最遠の水面は4.8kmで有限。幾何の終端直前の2画素には原画の
    # アンチエイリアスが残る。ここも水平線の下で元の反射がある所に限る。
    rim = (distance == 0) & (cv2.dilate(distance, np.ones((5, 1), 'u1')) > 2150.)
    distance[rim] = 4800.
    guard *= distance > 0
    info = dict(area=area, field=field, guard=guard, horizon=horizon,
                cx=moon_x, camera=params, row=row, rim=rim)
    return info


def develop(g, bgr, info):
    area = info['area']
    soft, silver, foam, dist = cv2.split(info['field'])
    guard = info['guard']
    src = bgr[area].astype('f')
    haze = smooth(310., 1650., dist)
    trans = 1. - smooth(360., 2400., dist)
    dof = smooth(1400., 1472., g)
    fade = 1. - smooth(1587., 1629., g)
    pos = abs((np.arange(W, dtype='f')+.5-info['cx'])/info['camera'][-2])
    region = smooth(.455, .23, pos)
    # 髪や暖色の縁のボケがマットを越えても色を変えない。
    cool = smooth(0., 7., src[:, :, 0]-src[:, :, 2])
    cool = np.maximum(cool, smooth(156., 208., src[:, :, 1]))
    weight = (guard * fade * region * cool)[:, :, None]
    y = src[:, :, 1]
    # 旧原板の鏡面ローブから滲んだ水平線の白を抑える。元の波に固有の
    # 明暗を取り出し、白波と逆光を受けた斜面で細い反射を増やす。
    ridge = (y-blur(y, 8., 2.8))/(36.+y*.31)
    relief = np.clip(1.+.42*ridge, .36, 1.54)
    glint = silver * relief * trans
    glint = blur(glint, 1.24 + .62*dof, .505+.70*dof)
    path = blur(soft*trans, 2.15, .82+.65*dof)
    silverlight = (144.*glint + 18.*path*relief) * (1.-.28*dof)
    ambient = (2.2+6.*foam+6.*path) * trans
    whites = smooth(48., 197., y)
    atten = (1. - (.165+.28*haze)*whites + .044*ridge*trans)
    base = src*atten[:, :, None]
    plus = silverlight[:, :, None]*np.array([1.055, .908, .74], 'f')
    plus += ambient[:, :, None]*np.array([1.38, .91, .53], 'f')
    contrast = np.maximum(0., 1.-(base[:, :, 1:2]/249.)**1.52)
    result = base+contrast*plus
    # 海メッシュの端まで光が通らないよう遠方で入射方向の空気色へ接続する。
    limit = np.clip(info['horizon']-2., 0, H-1).astype(int)
    air = bgr[limit, np.arange(W)].astype('f')
    rim = info['rim']
    weight[:, :, 0][rim] *= smooth(3., 10., (y-air[:, 1])[rim])
    mist = smooth(1650., 4550., dist) * .76 * (1.-dof*.38)
    result += (air-result)*mist[:, :, None]
    # 青だけが上限に当たらないよう、明部は輝度比を保ったまま肩を作る。
    peak = np.maximum(0., result.max(axis=2)-234.)
    result *= ((234.+17.*(1.-np.exp(-peak/17.)))/(234.+peak))[:, :, None]
    delta = (np.minimum(result, 251.)-src)*weight
    # 8bit符号付きの差分マップで最も鋭い斜光もクリップさせない。
    span = np.maximum(0., np.abs(delta).max(axis=2)-105.)
    delta *= ((105.+22.*(1.-np.exp(-span/22.)))/(105.+span))[:, :, None]
    delta = np.rint(delta)
    assert np.abs(delta).max() <= 127.
    encode = np.full_like(bgr, 128)
    encode[area] = (delta + 128).astype('u1')
    return encode


def render(g):
    img = cv2.imread(str(paths(g)[0]))
    assert img.shape == (H, W, 3)
    info = sample(g)
    delta = develop(g, img, info)
    tmp = MAPS/f'.{g:04}.writing.png'
    if not cv2.imwrite(str(tmp), delta, [cv2.IMWRITE_PNG_COMPRESSION, 3]):
        raise OSError(tmp)
    tmp.replace(MAPS/f'{g:04}.png')
    return g


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('frames', nargs='*', type=int)
    args = parser.parse_args()
    compile_rays()
    MAPS.mkdir(parents=True, exist_ok=True)
    for g in args.frames or range(1278, 1629):
        render(g)
        if args.frames or g % 25 == 0:
            print('海面', g, flush=True)
