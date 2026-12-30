"""空間ごとに別れた受光と空気遠近。建てた稜線と木はシャッター中央の実測値。"""
import ctypes as ct
from functools import lru_cache

import cv2 as cv
import numpy as np

import plates as p

W, H, U, V = p.W, p.H, p.XX, p.YY
blur, ease = p.blur, p.ease


def vec(*a):
    return np.array(a, 'f')


@lru_cache(maxsize=1)
def engine():
    lib = p.library('field.cpp', p.HERE/'day.cpp', p.BASE/'retake_v7/skies/troposphere.cpp')
    fp = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
    pix = np.ctypeslib.ndpointer(np.uint8, flags='C_CONTIGUOUS')
    return p.function(lib, 'terrain', ct.c_int, ct.c_int, fp, ct.c_float, ct.c_float, fp, fp, pix, fp)


def project(world, g):
    eye, rot, focal = p.camera(g)
    xyz = (world-eye) @ rot
    d = -xyz[..., 2]
    return 640.+focal*xyz[..., 0]/d, 360.-focal*xyz[..., 1]/d, d


def speed(g, distance):
    eye, rot, focal = p.camera(g)
    point = eye - rot[:, 2]*distance
    before, after = project(point, g-1), project(point, g+1)
    return .5*abs(np.array(after[:2])-np.array(before[:2]))


class Take:
    def __init__(self, g, bgr):
        path = p.OUT/'projection'/f'{g:04}.npz'
        proof = p.read(path.with_suffix('.json'))
        assert p.sha(path) == proof['pass_sha'] and proof['camera'] == p.sha(p.record(g))
        with np.load(path, allow_pickle=False) as ar:
            self.d = ar['depth'].astype('f')
            self.tag = ar['tag']
            self.key = ar['light'].astype('f')/255.
        self.g = g
        self.bgr = bgr.astype('f')
        self.stage = proof['stage']
        self.lift = proof['lift']
        self.lamps = proof['lamps']
        self.eye, self.rot, self.focal = p.camera(g)
        self.cam = p.read(p.record(g))['camera']
        self.focus = self.cam['focus_m']
        self.field = None
        self.lum = cv.cvtColor(self.bgr, cv.COLOR_BGR2GRAY)
        self.micro = self.lum-blur(self.lum, 1.45)
        self.grove = self.lum-blur(self.lum, 7.2)
        self.low = float(ease(1089, 1121, g))
        self.night = float(ease(1123, 1163, g))
        self.chase = float(ease(921, 950, g))
        self.macro = float(ease(719, 752, g)*(1.-ease(884, 906, g)))
        self.armed = float(ease(927, 945, g)*(1.-ease(1051, 1075, g)))

    def coc(self, d):
        # 記録された合焦距離に対する錯乱円の径。単位はHDの画素。
        f = self.cam['lens_mm']*.001
        lens = self.focal*f/(self.cam['fstop']*max(.0001, self.focus-f))
        return lens*np.abs(1.-self.focus/d)

    def sigma(self, d, minimum=1.):
        x, y = speed(self.g, d)*.5/np.sqrt(12.)
        circle = min(6., self.coc(d)*.25)
        return tuple(float(min(13., np.hypot(v, circle)+minimum)) for v in (x, y))

    def layers(self):
        if self.field is None:
            self.field = np.zeros((H, W, 4), 'f')
            rays = p.rays(self.eye, self.rot, self.focal, W)
            engine()(W, H, rays, self.lift, (self.g-610.)/30., vec(.95371, .30069, 2.356),
                     self.d, self.tag, self.field)
        return cv.split(self.field)


def strata(take, air=True):
    """岩肌、樹、草面の三者。毛・武器と空は別の露光に残す。"""
    t = take
    g = t.g
    d, tag = t.d, t.tag
    sun, shadow, haze, ledge = t.layers()
    grass = ((tag==1) | (tag==5)).astype('f')
    tree = (tag==3).astype('f')
    rock = (tag==2).astype('f')
    far = ease(320., 1380., d)
    near = ease(24., 3., d)
    physical = ease(3., 150., d)
    day = 1.-t.low
    # 黄金の照りが抜ける地帯と、その手前の青い陰を地面に沿って分ける。
    direct = blur(sun, 3.1)
    front = near*(1.-t.macro)
    level = t.lum
    bright = ease(52., 123., level)
    mid = ease(2., 48., level)
    # 草の穂先、葉、地面の順。空の照り返しを得るのは暗い葉と湿った土。
    wheat = ease(15., 66., t.bgr[..., 2]-t.bgr[..., 0])
    through = (direct-.46)*1.94
    lit = (bright*(1.+.44*through)+.44*through)*wheat
    stem = (.44*bright+.56*mid)*through
    whorl = t.grove*(.05+.055*front)
    earth = ((lit*9.5+stem*6.5+whorl)[..., None]*vec(.51, .98, 1.37) +
             ((1.-bright)*mid)[..., None]*vec(4.5, -.9, -3.8))
    earth -= (front*mid)[..., None]*vec(4., 10., 15.)
    earth += (physical*bright)[..., None]*vec(4., 2., .3)
    # 穂へピントが移るあいだ、背後の草と右手の二番穂から視線を外す。
    if t.macro:
        cut = ease(1.03, 2.1, d)
        earth -= (t.macro*mid)[..., None]*(vec(1., 6., 10.) + cut[..., None]*vec(2., 8., 11.))
    if t.armed:
        earth -= t.armed*(mid*(.45+.55*near))[..., None]*vec(.2, 5.4, 8.6)
    # 岩の明るい切り立ち面と、木の根へつながる緩い斜面を分ける。
    clear = ease(103., 159., level)
    cliff = ease(3., 44., t.bgr[..., 2]-t.bgr[..., 0])
    break_light = (clear*cliff*(1.-shadow*.78))*(1.-far*.7)
    striation = (.45+t.key*.65)*(ledge-.5)*10.
    raking = (striation+.14*t.grove)*(.35+.65*clear)
    mineral = ((break_light*(1.-t.macro*.65))[..., None]*vec(1., 11., 23.)
               + ((1.-clear)*(.4+.6*shadow))[..., None]*vec(1., -6., -11.)
               + (raking*(1.-t.macro))[..., None]*vec(.77, 1., 1.14))
    mineral -= (t.macro*clear)[..., None]*vec(7., 14., 18.)
    # 濃い天蓋は下へ、細い枝先は日向へ。遠い木の黒い塊を抑える。
    tip = ease(.16, .88, t.key)
    crown = ((tip*mid)[..., None]*vec(1.5, 8., 10.) +
             ((1.-tip)*mid)[..., None]*vec(.8, -4., -4.6))
    if air:
        # 同じ空を映す青が遠い山の足を薄く覆い、近い岩の赤土との対比を作る。
        mass = haze*(.75+.25*sun)
        mineral += (far*(.28-.08*t.macro)+.92*mass)[..., None]*(vec(190., 153., 118.)-t.bgr)
        mineral -= (shadow*(1.-far))[..., None]*vec(2., 4., 7.)
        mineral += (far*(1.-t.chase))[..., None]*vec(4., 1., -2.)
        crown += (mass*1.2+physical*.06)[..., None]*(vec(144., 125., 108.)-t.bgr)
        earth += (mass*.77)[..., None]*(vec(176., 155., 142.)-t.bgr)
    # 絞りと露光中に通過する長さに応じて直射・反射の広さを変える。
    # 既存の画素はここで再サンプルしない。
    far_sigma = t.sigma(610., .79)
    mid_sigma = t.sigma(56., .94)
    ground_sigma = t.sigma(10., 1.52)
    if day:
        a = blur(mineral*rock[..., None], *far_sigma)
        b = blur(crown*tree[..., None], *mid_sigma)
        c = blur(earth*grass[..., None], *ground_sigma)
        out = day*(a+b+c)
    else:
        out = np.zeros_like(t.bgr)
    if t.low:
        out += t.low*twilight(t, sun, haze, grass, tree, rock)
    strength = ease(578, 607, g)*(1.-ease(1161, 1188, g))
    # 毛の隙間は体表の深度よりも外側へ広がる。急接近中は奥への
    # 追加照明を落とし、毛越しに青い岩や枝の形が抜けるのを防ぐ。
    if 884 <= g <= 1110:
        out *= float(1.-.98*ease(885, 898, g)*(1.-ease(923, 945, g)))
        gap = blur(((d>18.) & (tag>0)).astype('f'), 5.2)
        shade = ease(92., 43., level)*(1.-t.low)
        out *= (1.-gap*shade)[..., None]
    return out*float(strength), dict(path=float(haze.mean()), direct=float((sun*grass).mean()),
                                   occult=float((shadow*rock).mean()))


def twilight(t, sun, haze, grass, tree, rock):
    """地平で受ける残照。近い木の濃い影越しに湿った谷を出す。"""
    k = t.night
    d = t.d
    level = t.lum
    far = ease(22., 129., d)
    # 逆光で輝く、駆けている三人の少し奥に溜まる細かい砂。
    light = vec(-.83, .55, .09)
    ray = t.rot.T@light
    u, v = (U-640.)/t.focal, (360.-V)/t.focal
    cosine = (u*ray[0]+v*ray[1]-ray[2])/np.sqrt(1.+u*u+v*v)
    afterglow = np.exp(-5.*np.maximum(1.-cosine, 0.)).astype('f')
    rim = ease(24., 71., level)
    middle = ease(19., 55., d)*ease(154., 68., d)
    body = ease(10., 48., level)
    amber = vec(.51, .9, 1.58)*(1.-k)+vec(1.34, 1., .69)*k
    night = vec(1.37, .98, .75)
    # 近景で光が残るのは草先だけ。足元は黒く沈めすぎない。
    field = (grass*(middle*(.68+afterglow)*.8+.08*body)*(1.4+sun*9.7+6.7*rim))
    out = (field*(1.-k*.43))[..., None]*amber
    out += (grass*t.grove*.103)[..., None]*amber
    out += ((haze*14.+far*3.8)*(grass+rock))[..., None]*night
    out += (rock*afterglow*(2.1+4.*rim)*(1.-k))[..., None]*amber
    out -= (tree*body*(1.-t.key))[..., None]*vec(1.5, 1.9, 2.5)
    out += (tree*t.key*body*4.)[..., None]*amber
    return blur(out, 2.4)
