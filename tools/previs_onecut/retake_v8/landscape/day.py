"""火星から太陽へ。星空と草原の間に、陽の当たる高層と低い影を描く。"""
from ctypes import c_int, c_float
from functools import lru_cache

import cv2 as cv
import numpy as np

import plates as p

W, H, U, V = p.W, p.H, p.XX, p.YY
blur, ease = p.blur, p.ease
SUN = np.array([.87790108, .27680111, .39073116])
SUN /= np.linalg.norm(SUN)


@lru_cache(maxsize=1)
def air():
    lib = p.library('day.cpp', p.BASE/'retake_v7/skies/troposphere.cpp')
    fp = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
    return p.function(lib, 'sunshine', c_int, c_int, fp, c_float, fp)


def render(g, width=768):
    centre = p.rays(*p.camera(g), width)
    field = np.zeros((width*9//16, width, 5), 'f')
    # 引きと見下ろしの加速中は、開口時間の前半・後半も含めて三次元で積分。
    # 既存撮影の像や深度は動かさない。カメラ間は主光のレイ方向を線形補間。
    count = 1 if g < 667 else 3 if g < 688 else 5
    if count > 1:
        slope = (p.rays(*p.camera(g+1), width)-p.rays(*p.camera(g-1), width))*.5
    for i in range(count):
        dt = ((i+.5)/count-.5)*.5
        rays = centre if count == 1 else centre+dt*slope
        layer = np.zeros_like(field)
        air()(width, len(field), rays, (g-610.+dt)/30., layer)
        field += layer
    return field/count


def layers(raw):
    def channels(data):
        return cv.split(np.clip(cv.resize(data, (W, H), interpolation=cv.INTER_CUBIC), 0., 1.))
    return (*channels(raw[..., :3]), *channels(raw[..., 3:]))


def scatter(g, base, old, thickness, bright, dark, glow, dz, masks):
    # 日射を受ける薄い縁と下面の灰青を別に扱う。日射の強い側は空自体がすでに暖かい。
    mass = np.clip(bright+dark, 0., 1.)
    lit = bright/np.maximum(mass, .0001)
    limb = ease(.22, .82, lit)*ease(.97, .45, mass)
    ambient = np.array([154., 141., 126.], 'f')+glow[..., None]*np.array([7., 11., 15.], 'f')
    sun = np.array([200., 219., 226.], 'f')+glow[..., None]*np.array([24., 24., 25.], 'f')
    rim = (limb*(1.-.74*glow))[..., None]*np.array([-11., 2., 17.], 'f')
    layer = ambient+(sun-ambient)*lit[..., None]+rim
    layer *= .78+.22*ease(516, 603, g)
    # 暗い夜明けの空と雲は強度に近い二乗値で混ぜる。地平の細い裾ほど遠い雲を残す。
    opacity = 1.-np.power(1.-.95*mass, 1.78+.47*limb)
    opacity *= 1.-ease(.189, .142, dz)*(.83+.17*(1.-ease(.025, .47, mass)))
    tint = np.sqrt(np.maximum(0., base*base+(layer*layer-base*base)*opacity[..., None]))-base
    distance = ease(0., .011, thickness)
    if masks is not None:
        sky = (masks==0).astype('f')
        distance *= sky*ease(.82, .996, blur(sky, 4.))
    return old+(tint-old)*distance[..., None]


def fine_ice(veil, thickness, dz, glow, masks):
    # 低い裾の向こうを横切る細い筋は、厚い積雲の周囲だけ控える。
    nearby = cv.resize(thickness, (160, 90), interpolation=cv.INTER_AREA)
    envelope = cv.resize(blur(nearby, 4.2), (W, H), interpolation=cv.INTER_LINEAR)
    dim = ease(.24, .157, dz)*ease(.53, .02, glow)*ease(.001, .075, envelope)
    sky = 1. if masks is None else (masks==0).astype('f')
    return veil*(1.-.84*sky*dim)[..., None]


def star_light(g, bgr, base, delta, mass, masks):
    # 星の残る時間だけ、旧画のごく小さい点光源を抽出。雲を透過した輝点を密度に応じて減衰。
    extinction = ease(511, 540, g)*(1.-ease(580, 611, g))
    if extinction > 0.:
        highlights = cv.subtract(bgr, cv.medianBlur(bgr, 5))
        active = ease(6., 24., cv.cvtColor(highlights, cv.COLOR_BGR2GRAY).astype('f'))
        residual = np.maximum(0., (base+delta)-cv.medianBlur(base+delta, 5))
        occult = (.94*extinction)*ease(.026, .38, mass)*active
        if masks is not None:
            occult *= masks==0
        delta -= residual*occult[..., None]


def grade(g, bgr, masks, raw=None, top=True, balanced=True):
    assert 480 <= g <= 752
    eye, rot, focal = p.camera(g)
    local = rot.T @ SUN
    assert local[2] < 0.
    x, y = W/2-focal*local[0]/local[2], H/2+focal*local[1]/local[2]
    u, v = (U-W/2)/focal, (H/2-V)/focal
    radial = np.sqrt(u*u+v*v+1.)
    sun = (u*local[0]+v*local[1]-local[2])/radial
    dz = (u*rot[2, 0]+v*rot[2, 1]-rot[2, 2])/radial
    glow = np.exp(-11.*np.maximum(0., 1.-sun)).astype('f')
    centre = np.exp(-173.*np.maximum(0., 1.-sun)).astype('f')
    rise = ease(480, 557, g)
    dawn = rise*(1.-ease(704, 752, g))
    high = ease(498, 592, g)
    # 星が見える間は低い雲から。太陽核と、まだ白い火星を薄雲で隠さない。
    gate = (dawn*ease(.023, .096, dz)*(high+(1.-high)*ease(.38, .15, dz))).astype('f')
    if masks is not None:
        gate *= blur((masks==0).astype('f'), 2.8)
    raw = render(g) if raw is None else raw
    direct, shade, wisps, bright, dark = layers(raw)
    base = bgr.astype('f')
    # 低い層は下面の青い環境光と、太陽を受ける雲の縁を分離。
    sunlit = np.array([198., 226., 238.], 'f') + glow[..., None]*np.array([33., 45., 60.], 'f')
    belly = np.array([144., 119., 95.], 'f') + glow[..., None]*np.array([10., 18., 22.], 'f')
    delta = (sunlit-base)*direct[..., None] + (belly-base)*shade[..., None]
    delta *= .84
    # balanced=False で改訂前の原画も同じレイから現像し、画素ごとに照合できる。
    if balanced:
        delta = scatter(g, base, delta, direct+shade, bright, dark, glow, dz, masks)
    if top:
        # 頭上の強い風で流される細い氷晶の層。積雲と重なる所ほど減衰。
        cover = high*wisps*(1.-direct-shade)*(1.-centre)
        veil = ((sunlit-base)*.45+glow[..., None]*np.array([-.7, 4., 14.], 'f'))*cover[..., None]
        delta += fine_ice(veil, direct+shade, dz, glow, masks) if balanced else veil
    silver = direct-blur(direct, 4.3)
    if balanced:
        light = bright if masks is None else np.where(masks==0, bright, direct)
        relief = light-blur(light, 4.3)
        silver = relief if masks is None else np.where(masks==0, relief, silver)
    delta += (silver*(1.+glow))[..., None]*np.array([27., 32., 39.], 'f')
    # 夕焼けではない昼の空。強い光源寄りのみ少し暖かくし、上空は澄ませる。
    delta += (glow*(1.-centre))[..., None]*np.array([-.6, 3., 9.5], 'f')
    delta += (ease(.2, .47, dz)*(1.-glow))[..., None]*np.array([1., -2.5, -3.75], 'f')
    delta *= (gate*(1.-centre*.95))[..., None]
    if balanced:
        star_light(g, bgr, base, delta, bright+dark, masks)
    return delta, dict(sun_xy=[float(x), float(y)], cloud=float(np.mean(gate*(direct+shade))),
                       thin=float(np.mean(gate*wisps)))
