"""薄明の月。旧撮影の球、光軸と地形を使い、露光中にも模様を追う。"""
from functools import lru_cache

import cv2 as cv
import numpy as np

import plates as p

START, END = 1124, 1167
LUNAR = p.BASE/'assets/planets/moon.jpg'
FOCUS = np.array([92.,24.,-13.6])   # V4 rail03.H


@lru_cache(maxsize=1)
def albedo():
    # v3/moonlight.moon の Generated 座標と明度範囲を再現する。
    photo = cv.imread(str(LUNAR))
    light = ((photo.astype('f')/255.+.055)/1.055)**2.4
    y = cv.transform(light,np.array([[.0722,.7152,.2126]],'f'))
    return np.clip((y-.141)/(.829-.141),0.,1.)


@lru_cache(maxsize=64)
def state(g):
    sky = p.read(p.record(g))['sky']
    eye, rot, focal = p.camera(g)
    return eye,rot,focal,np.array(sky['center']),sky['radius'],sky['night']


def coordinate(g,dt,u,v):
    # カメラから球までの最近接点を用いて、画面周辺の斜めの輪郭も同じ球に写す。
    before,after = state(g),state(g+1 if dt>=0. else g-1)
    eye,rot,focal,center,radius,_ = [a+(b-a)*abs(dt) for a,b in zip(before,after,strict=True)]
    ex = (u+.5-p.W/2)/focal
    ey = (p.H/2-v-.5)/focal
    rays = np.stack([ex,ey,-np.ones_like(ey)],axis=2)@rot.T
    rays /= np.linalg.norm(rays,axis=2)[...,None]
    arm = center-eye
    length = np.linalg.norm(arm)
    depth = rays@(arm/length)
    theta = np.arcsin(radius/length)
    border = (theta-np.arccos(np.clip(depth,-1.,1.)))*focal
    t = depth*length-np.sqrt(np.maximum(0.,radius**2-length**2*(1.-depth**2)))
    normal = (rays*t[...,None]-arm)/radius
    # V4 night03 の月は書斎の基点に面し、上は天頂の射影に揃う。
    z = FOCUS-center
    z /= np.linalg.norm(z)
    x = np.cross([0.,0.,1.],z)
    x /= np.linalg.norm(x)
    y = np.cross(z,x)
    h,w = albedo().shape
    px = (.146+.769*((normal@x)*.5+.5))*w-.5
    py = (1.-.111-.769*((normal@y)*.5+.5))*h-.5
    return border.astype('f'),px.astype('f'),py.astype('f')


def bounds(g):
    eye,rot,focal,center,radius,_ = state(g)
    xyz = rot.T@(center-eye)
    ox = p.W/2-focal*xyz[0]/xyz[2]
    oy = p.H/2+focal*xyz[1]/xyz[2]
    r = focal*np.tan(np.arcsin(radius/np.linalg.norm(xyz)))
    edge = r*1.62+15.
    rect = np.s_[max(0,int(oy-edge)):max(0,int(oy+edge)+1),
                 max(0,int(ox-edge)):min(p.W,int(ox+edge)+1)]
    return rect,r


def silver():
    # G1146〜1158の月の内側で測った、元の地形の明度から現像後のBGRへの応答。
    curve = np.array([[0,82,70,61],[.06,84,72,62],[.12,93,80,70],[.15,102,89,79],
                      [.18,120,106,96],[.21,134,121,110],[.24,145,132,123],
                      [.27,157,145,137],[.30,167,157,148],[.35,181,172,165],
                      [.40,191,183,177],[.50,205,197,191],[.60,215,209,203],
                      [.70,219,215,210],[.90,225,220,218],[1.,232,230,229]])
    return curve[:,0],curve[:,1:]


def ambient(base,border,coverage,blend):
    # 月の頂が画面上端に触れると、狭い範囲には空が一切写らない。
    # 透ける部分では必ず球の外から空を拾い、参照の少ない場所だけ左右へ範囲を広げる。
    outside = p.ease(-2.8,-5.2,border)
    supported = base*outside[...,None]
    small = p.blur(outside,3.3)
    air = p.blur(supported,3.3)/np.maximum(.0001,small)[...,None]
    needed = (blend*(1.-coverage))>.0005
    sparse = needed&(small<.002)
    if sparse.any():
        wide = p.blur(outside,10.)
        assert np.all(wide[sparse]>.002)
        side = p.blur(supported,10.)[sparse]/wide[sparse,None]
        weight = p.ease(.0004,.002,small[sparse,None])
        air[sparse] = weight*air[sparse]+(1.-weight)*side
    return air,int(sparse.sum())


def exposure(g,bgr,warm=.43,spectrum=.68):
    rect,radius = bounds(g)
    base = bgr[rect].astype('f')
    v,u = np.mgrid[rect]
    pos,col = silver()
    mean = np.array([177.,168.,161.],'f')
    pale = np.array([176.,204.,222.],'f')
    # 旧版の照明の切り替えに集中していた模様を、空の減光に沿って出始めまで広げる。
    night = float(.76*p.ease(1123,1156,g)+.24*state(g)[5])
    hue = pale*(1.-night)+mean*night
    contrast = warm*(1.-night)+night
    eye,rot,focal,center,_,_ = state(g)
    xyz = rot.T@(center-eye)
    bottom = ((v+.5-p.H/2-focal*xyz[1]/xyz[2])/radius).astype('f')
    sky = np.zeros_like(base)
    mask = np.zeros(base.shape[:2],'f')
    sample = p.blur(albedo(),float(.52*.769*albedo().shape[1]*.5/radius))
    count = 7
    for i in range(count):
        dt = ((i+.5)/count-.5)*.5
        rim,x,y = coordinate(g,dt,u,v)
        if i==count//2:
            border = rim
        cover = p.ease(-.78,.78,rim)
        relief = cv.remap(sample,x,y,cv.INTER_CUBIC)
        color = np.stack([np.interp(relief,pos,channel) for channel in col.T],axis=2).astype('f')
        level = hue+(color-mean)*contrast
        # 低い地平に近い高地に赤を残し、影になった海には空からの青が回る。
        direct = (color[:,:,1]-168.)/92.
        response = (direct+.47*bottom)[...,None]*np.array([-13.,-1.5,7.6],'f')
        level += float(spectrum*(1.-night))*response
        sky += cover[...,None]*level/count
        mask += cover/count
    # 旧球の縁のすぐ外にある空の色を推定。速い時刻では露光中の通過率を反映。
    strength = float(1.-p.ease(1146,END,g))
    blend = (p.ease(-5.3,-2.4,border)*strength).astype('f')
    air,wide = ambient(base,border,mask,blend)
    target = sky+(1.-mask[...,None])*air
    # 月の外縁で薄い空気を照らす。夜が進むとV7の雲の透過とV8の低層雲に戻す。
    intensity = (1.-night)*8.+3.4
    haze = p.blur(mask,6.)*(1.-mask)*intensity
    target += haze[...,None]*np.array([1.06,1.,.97],'f')
    out = np.zeros((p.H,p.W,3),'f')
    out[rect] = (target-base)*blend[...,None]
    return out,dict(silver=night,modulation=contrast,moon_area=float(mask.sum()),rise=strength,
                    side_samples=wide)
