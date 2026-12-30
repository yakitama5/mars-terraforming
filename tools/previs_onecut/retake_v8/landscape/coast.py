"""月の寄り、雲越しの引き、書斎までの水面。V7 原画に一度だけ追加露光する。"""
from ctypes import c_int, c_float
from functools import lru_cache
import sys

import cv2 as cv
import numpy as np

if __package__:
    from . import plates as p
else:
    import plates as p

W, H, U, V = p.W, p.H, p.XX, p.YY
blur, ease = p.blur, p.ease
START = 1136
END = 1435
HANDOFF = p.OUT / 'shore'


@lru_cache(maxsize=1)
def air():
    lib = p.library('wake.cpp', p.BASE/'retake_v7/skies/troposphere.cpp')
    fp = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
    return p.function(lib, 'scud', c_int, c_int, fp, c_float, fp)


@lru_cache(maxsize=1)
def water():
    if str(p.BASE) not in sys.path:
        sys.path.insert(0, str(p.BASE))
    from retake_v7.ocean import bake
    # このプロセスでは、V7で撮影条件を照合済みの海面射影のみを利用。
    # 旧版のキャッシュへはコンパイルも書き込みもしない。
    bake.LIB = p.library('retake_v7/ocean/rays.cpp')
    return bake


def lens(g):
    eye, rot, focal = p.camera(g)
    if g <= 1400:
        # 見上げ時の空だけはV6の演出用レンズと実レンズの合成。
        old = p.read(p.V7/f'skies/Shed01/{g:04}.json')
        assert old['G'] == g
        x, y, radius = old['disk']
        focal = old['lens']
        start, right, down = np.array(old['camera']).reshape(3, 3)
        # ピクセル中心を通るレイを基準解像度 960×540 から再構成。
        rot = np.stack((right*focal*.75, -down*focal*.75,
                        -(start+right*479.5+down*269.5)), axis=1)
        assert np.allclose(rot.T @ rot, np.eye(3), atol=1.e-6)
    else:
        sky = p.read(p.record(g))['sky']
        offset = rot.T @ (sky['center'] - eye)
        x, y = W/2-focal*offset[0]/offset[2], H/2+focal*offset[1]/offset[2]
        radius = focal*sky['radius']/np.sqrt(offset.dot(offset)-sky['radius']**2)
    return eye, rot, focal, (x, y, radius)


def low_cloud(g, width=704):
    eye, rot, focal, disk = lens(g)
    field = np.zeros((width*9//16, width, 2), 'f')
    air()(width, len(field), p.rays(eye, rot, focal, width), (g-1208.)/30., field)
    return field


def window(g):
    if g < 1401:
        return np.ones((H, W), 'f')
    path = p.record(g).parent.parent / f'mattes/{g-1384:04}.npz'
    assert p.read(p.record(g))['foreground']['sha256'] == p.sha(path)
    with np.load(path, allow_pickle=False) as data:
        fg = data['coverage'] > 0
    _, horizon, _, _ = water().view(g)
    return water().aperture(fg, horizon)


def moon(g, bgr, raw, aperture):
    _, rot, focal, (x, y, radius) = lens(g)
    altitude = (.5*H-V)*float(rot[2, 1])/focal + (U-.5*W)*float(rot[2, 0])/focal - float(rot[2, 2])
    # 山の稜線より下へ光を回さない。海のすぐ上は空気の厚みを保つ。
    sky = ease(.029, .095, altitude).astype('f')*aperture
    if g <= 1194:
        with np.load(p.V7/f'skies/Postcard03/{g:04}.npz', allow_pickle=False) as media:
            edge = media['terrain'].min(axis=0)
        sky *= ease(4., 24., edge-V)
    dist = (np.hypot(V-y, U-x)/radius).astype('f')
    fade = ease(START, 1188, g) * (1.-ease(1385, END, g))
    lum = bgr[..., 1].astype('f')
    wet = cv.resize(raw, (W, H), interpolation=cv.INTER_CUBIC)
    fog, direct = cv.split(np.clip(wet, 0., 1.))
    # 薄層での前方散乱と透過を分け、月の前を雲が横切った部分だけ
    # 月にも減光を掛ける。遠い月は細い散乱で縁の色と階調を空につなぐ。
    near = np.maximum(0., dist-1.)
    fall = np.exp(-.93*near)
    scat = np.exp(-5.3*near)
    bright = ease(50., 209., lum)
    to_moon = ease(1.04, .92, dist)
    ring = (1.-ease(74., 184., lum)) * np.exp(-np.square((dist-1.)*radius/2.8))
    blue = np.array([1.25, 1., .72], 'f')
    silver = np.array([1.12, 1., .89], 'f')
    change = (.8*fall+3.5*scat+10.*ring)*(1.-to_moon*.82)*(1.-bright*.9)
    out = change[..., None]*blue
    # 光が届く小さな渦を周囲の暗い空から分ける。遠い星は透過で細くする。
    rim = direct-blur(direct, 4.6)
    reflection = (14.+30.*fall)*fog + (45.+66.*fall)*direct + 13.*rim
    out += (reflection*(1.-.60*to_moon))[..., None]*blue
    out -= bgr * (.45*fog)[..., None]
    # 月の高地は白飛びさせない。海の暗部と月の海をわずかに分ける。
    texture = lum-blur(lum, 2.25)
    earth = (lum-168.)*.047 + .074*texture
    out += (to_moon*(1.-.66*fog)*earth)[..., None]*silver
    out += (to_moon*bright)[..., None]*np.array([-.9, .65, 2.23], 'f')
    # 既存の厚い雲では照明を受ける稜線を残し、陰になる下面と分ける。
    # 風雲のない空、点光源、露出した月の岩肌には増感を掛けない。
    bank = ease(35., 89., lum) * ease(1.015, 1.11, dist)
    bank *= (1.-ease(8., 32., lum-blur(lum, 1.3)))
    edge_light = (lum-blur(lum, 5.3))*.29 + (lum-blur(lum, 22.))*.18
    out += (edge_light*bank)[..., None]*silver
    return out * (fade*sky)[..., None], dict(
        disk=[float(a) for a in (x, y, radius)], cover=float(fog.mean()),
        cross=float(fog[dist<.93].mean()) if (dist<.93).any() else None)


def skim(g, bgr, aperture):
    """同じ波の面を再投影。距離と泡の量に応じ反射・透過の色を分ける。"""
    info = water().sample(g)
    area = info['area']
    path, glint, foam, depth = cv.split(info['field'])
    gate = info['guard']*aperture[area]
    # 目の前の波腹と、中距離の波頂の輝度の差を作る。
    near = ease(216., 65., depth)
    far = ease(375., 2450., depth)
    tone = bgr[area].astype('f')
    level = tone[..., 1]
    relief = level-blur(level, 8.3, 3.2)
    white = ease(116., 212., level)
    face = ease(18., 73., level)
    crest = blur(foam, 1.4, .82)*(.66+.66*face)
    spark = blur(glint, .75, .46)
    fleck = np.clip(1.+relief*.013, 0., 1.8)
    # 沖へは色を空気色に戻す。近い波の上り斜面でだけ青緑が立ち、
    # 月の列でしか拾わない銀色の反射とは照りを変える。
    soft = path*(1.-white)
    side = (crest*17.4 + 1.55*face + 4.2*face*fleck) * near * (1.-white)
    delta = (side[..., None]*np.array([.87, 1.11, .46], 'f')
             + ((26.*spark*fleck+4.3*soft)*(1.-white))[..., None]*np.array([.8, .93, 1.], 'f'))
    delta += (near*(.12*relief-3.*(1.-face)))[..., None]
    delta += far[..., None]*np.array([2.7, 1.8, 1.03], 'f')
    entr = ease(1278, 1312, g)*(1.-ease(1385, END, g))
    weight = gate*ease(1., 10., V[area]-info['horizon'])*entr
    return area, delta * weight[..., None], dict(
        near=int(np.sum((near>.5) & (gate>0))), spark=float(spark.max()),
        height=float(np.std(level[gate>0])) if (gate>0).any() else None)


def grade(g, bgr, raw=None):
    assert START <= g <= END
    aperture = window(g)
    delta, report = moon(g, bgr, low_cloud(g) if raw is None else raw, aperture)
    if g >= 1278:
        area, waves, meta = skim(g, bgr, aperture)
        assert not np.any((np.max(np.abs(waves), axis=2) > .5)
                          & (np.max(np.abs(delta[area]), axis=2) > .5))
        delta[area] += waves
        report.update(meta)
    final = p.expose(bgr, delta)
    assert np.array_equal(final[aperture==0], bgr[aperture==0])
    return final, report


def after(g, bgr):
    """第4章からの入口。上映GとV7原画の画素が一致したときだけ接続。"""
    if not 1385 <= g <= END:
        return bgr
    receipt = p.read(HANDOFF/f'{g:04}.json')
    v7, original_sha = p.original(g)
    if receipt['from_sha'] != original_sha or not np.array_equal(v7, bgr):
        raise ValueError(f'G{g} はV7の上映原画から一度だけ露光する')
    src = HANDOFF / f'{g:04}.png'
    if p.sha(src) != receipt['source']:
        raise ValueError(f'G{g} の海面差分が変化')
    return cv.imread(str(src))
