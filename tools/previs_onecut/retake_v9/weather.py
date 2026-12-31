"""実カメラから空へのレイを再構成し、V7 で使った積雲・巻雲を別時刻から撮る。"""
import ctypes as ct
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
import subprocess
import sys
import math

import numpy as np
import cv2 as cv
from clock9 import OUT,HERE,sha,check
from develop import fade,blur,mat,mix

CODE = HERE/"cloudbanks.cpp"
ORIGIN = HERE.parent/'retake_v7/skies/troposphere.cpp'


_BUILD_LOCK = Lock()


def compile_air():
    library()


@lru_cache(maxsize=1)
def library():
    ext = ".dylib" if sys.platform=="darwin" else ".so"
    lib = OUT/"cache"/("strata_"+sha(CODE)[:16]+sha(ORIGIN)[:8]+ext)
    lib.parent.mkdir(exist_ok=True,parents=True)
    # 初回は複数の現像スレッドが同時にここへ来る。別プロセスの作業名も分離。
    with _BUILD_LOCK:
        if not lib.exists():
            with TemporaryDirectory(dir=lib.parent) as building:
                tmp = Path(building) / lib.name
                subprocess.run(["c++", "-std=c++17", "-O3", "-fPIC", "-pthread",
                                "-dynamiclib" if sys.platform == "darwin" else "-shared",
                                str(CODE), "-o", str(tmp)], check=True)
                tmp.replace(lib)
    c=ct.CDLL(str(lib))
    fp=np.ctypeslib.ndpointer(np.float32,flags="C_CONTIGUOUS")
    c.strata.argtypes=[ct.c_int,ct.c_int,fp,ct.c_float,ct.c_int,fp]
    c.strata.restype=None
    c.banks.argtypes=c.strata.argtypes
    c.banks.restype=None
    return c


def directions(camera,w):
    h=w*9//16
    rot=np.array(camera["rotation"]).reshape(3,3)
    ox,oy=camera["center"]
    f=camera["focal"]*w/1280.
    r=rot@np.array([[(.5-ox*w)/f,1./f,0.],[(oy*h-.5)/f,0.,-1./f],[-1.,0.,0.]])
    return np.r_[camera["eye"],r.T.ravel()].astype("f")


def sea_sky(camera,w,time,soft=False,clouds=None):
    # 月はこの画角より上。右の雲の縁と、反射の下の空を間接光として残す。
    # 解像度を上げる時は雲の積分格子も同じ比率で細かくする。
    base=384 if soft else 736
    n=min(w,base if w<=1280 else 16*math.ceil(base*w/(16*1280)))
    h=w*9//16
    view=directions(camera,n)
    air=np.zeros((n*9//16,n,4),'f')
    # 海風に正対したカメラ。積雲の上の筋は横風に乗って別の速度で流れる。
    atop=view.reshape(4,3)@np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]],'f')
    atop[0]+=[1332.,2114.,0.]
    library().strata(n,len(air),atop,time,4,air)
    low=np.zeros((len(air),n,2),'f')
    across=math.sqrt(1.-.485**2)
    local=view.reshape(4,3)@np.array([[across,.485,0.],[-.485,across,0.],[0.,0.,1.]],'f')
    if clouds is not None:
        # 海上より東にある観測室からは、低い雲の切れ目が月と重なる。
        local[0] += [2619.,-1725.,0.]
    library().banks(n,len(air),local,time,4,low)
    fraction,lit=cv.split(cv.resize(low,(w,h),interpolation=cv.INTER_CUBIC))
    coast=None
    if not soft and clouds is None:
        # 水平線の十数km先にある低い雲。異なる奥行きの雲を同じ視線で積分する。
        far = local.copy()
        far[0] += (-912., 781., -88.)
        far[1:,2] = far[1:,2]*1.97 + far[1:,0]*.054 + far[1:,1]*.032
        layer=np.zeros_like(low)
        library().banks(n,len(air),far,time,4,layer)
        coast=cv.split(cv.resize(layer,(w,h),interpolation=cv.INTER_CUBIC))
    check(np.isfinite(air).all(),"雲の投影")
    cover,sun,cirrus,altitude=cv.split(cv.resize(air,(w,h),interpolation=cv.INTER_CUBIC))
    if clouds is not None:
        clouds.update(cover=cover,upper=sun,high=cirrus,low=fraction,scattered=lit)
    horiz=directions(camera,w)
    py,px=np.ogrid[0:h,0:w]
    dx,dy,dz=[(horiz[i+3]+px*horiz[i+6]+py*horiz[i+9]).astype("f") for i in range(3)]
    up=dz/np.sqrt(dx*dx+dy*dy+dz*dz)
    beam=np.exp(-np.square((dx-.42)/.46)-np.square((up-.39)/.52))
    depth=np.exp(-np.maximum(0.,up)*5.3)
    sky = mat([30.,15.,7.])+depth[...,None]*mat([41.,33.,21.])
    sky += (beam*(.64+.64*cirrus)+.64*cirrus)[...,None]*mat([16.,13.,8.])
    cloud = mat([28.,19.,10.])+(sun*(.83+.41*beam))[...,None]*mat([144.,126.,109.])
    sky = mix(sky,cloud,(np.clip(cover*.53,0.,1.)*fade(.01,.227,up))[...,None])
    sky = mix(sky,mat([26.,17.,10.]),np.clip(fraction,0.,1.)[...,None])
    sky += lit[...,None]*mat([72.,58.,47.])
    sky = mix(sky,mat([60.,41.,24.]),fade(.05,.0,up)[...,None]*.65)
    if not soft and clouds is None:
        # 低い層雲が海と平行な壁に見えないよう、雲底を潮霧の奥へ沈める。
        # 鏡面に映る光と同じ方位の上空から、薄い雲を通して月の散乱光が届く。
        across = dx*math.sqrt(1.-.485**2)-dy*.485
        trough = np.exp(-np.square(across/.322)-np.square((up-.214)/.34))
        radiance = np.exp(-np.square(across/.116)-np.square((up-.154)/.115))
        visible = np.clip(.97-.61*fraction-.256*cover+.44*lit, .034, 1.21)
        reflection = (.57*trough+.57*radiance)*visible
        reflected = trough*np.clip(lit*4.8 + sun*.71+.069*cirrus,0.,1.)
        sky += (reflection+.59*reflected)[...,None]*mat([71.,62.,53.])
        distant, silver = coast
        guard = np.clip(1.-fraction*1.07,0.,1.)
        tau = fade(.011, .094, up)*fade(.229, .116, up)*guard
        light = (.32+.61*trough)*silver
        sky = mix(sky,mat([31.,22.,14.]),(.61*tau*distant)[...,None])
        sky += ((.52*trough*guard+.87*light)*tau)[...,None]*mat([83.,72.,61.])
        near = np.clip((.138-up)*7.84, 0., 1.)
        veil = near*near*(3.-2.*near)*np.clip(.785-.102*fraction,0.,1.)
        air = (mat([62.,42.,24.])+trough[...,None]*mat([34.,29.,23.])
               + np.clip(up[...,None],0.,.16)*mat([46.,26.,24.]))
        sky = mix(sky,air,veil[...,None])
    return blur(sky, (7.1 if soft else .71)*w/1280.)


if __name__=="__main__":
    compile_air()
