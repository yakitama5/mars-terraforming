"""発射と旗の間を、同じ流れが進み続ける水蒸気でつなぐ。"""
from pathlib import Path
from functools import lru_cache
import argparse
import ctypes as ct
import sys
import subprocess
import time
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE, OLD, OUT, SMOKE, OFFSET, FRAMES
sys.path.insert(0,str(BASE/'retake_v6/master'))
import timeline as tl
import stock

ROOT = OUT/'vapour'
START, COVER, CLEAR, END = SMOKE
cv2.setNumThreads(1)


def sources():
    return [HERE/'vapour.cpp', BASE/'retake_v6/plume27/transport.cpp', BASE/'retake_v6/depth63/contact.hpp']


@lru_cache
def engine():
    file = ROOT/('cloud_'+''.join(tl.sha(p)[:10] for p in sources())+'.dylib')
    if not file.is_file():
        file.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['clang++','-std=c++17','-O3','-Wall','-Wextra','-dynamiclib',
                        str(sources()[0]),'-o',str(file)],check=True)
    call = ct.CDLL(str(file)).silver
    a = np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
    call.argtypes = [ct.c_float,ct.c_int,ct.c_int,ct.c_int,a,a]
    call.restype = ct.c_int
    return call


@lru_cache
def camera(f):
    path = OLD/f'scene05/masterV6_01/frames/{f+OFFSET:04}.json'
    data = tl.read(path)['camera']
    assert max(map(abs,data['shift']))==0.
    return np.array(data['camera_world']), np.array(data['projection'])


def pose(f, w, h):
    # 不透明になった後も煙の内部は同じ斜めのレール。月面の接写画角とは独立。
    k = int(np.floor(f))
    a, b = camera(k),camera(k+1)
    matrix, lens = (x+(y-x)*(f-k) for x,y in zip(a,b))
    a = np.diag([1.,1.,-1.,1.])
    m = a@np.linalg.solve(camera(START)[0],matrix)@a
    return np.r_[m[:3,3],m[:3,:3].T.ravel(),lens[0,0]*w*.5,lens[1,1]*h*.5].astype('f')


def trace(f, width=1280, threads=5):
    h = width*9//16
    motion = pose(f,width,h)
    data = np.empty((h,width,4),'f')
    # 180度のシャッター。3点ガウス求積で雲の速い稜線を露光内で追う。
    if engine()(f,width,h,threads,motion,data):
        raise RuntimeError(f)
    if width>512:
        data *= 4./9.
        sample = np.empty_like(data)
        for offset in (-.19364917,.19364917):
            tick = f+offset
            if engine()(tick,width,h,threads,pose(tick,width,h),sample):
                raise RuntimeError(tick)
            data += (5./18.)*sample
    assert np.isfinite(data).all()
    clean = cv2.GaussianBlur(data,(0,0),max(.57,width/1280*1.07))
    a = clean[:,:,3]
    # 32 bit 加重和の丸め誤差を物理範囲に戻す。
    np.clip(a,0.,1.,out=a)
    assert a.min()>=0. and a.max()<=1.
    stats = dict(F=f,G=f+1933,mean=float(a.mean()),minimum=float(a.min()),
                 maximum=float(a.max()),over99=float((a>.99).mean()),
                 bottom=float(a[int(h*.7):,int(.335*width):int(.665*width)].mean()),
                 original_minimum=float(data[:,:,3].min()),pose=motion.tolist())
    return clean, stats


def compose(base, layer, f):
    alpha = layer[:,:,3:]
    if COVER<=f<=CLEAR:
        assert base is None
        # 雲の内部の色だけを出す。透過率が機械精度の端数を残しても原画の寄与は常に0。
        linear = layer[:,:,:3]/np.maximum(alpha,1.e-5)
    else:
        assert base.shape[:2]==layer.shape[:2]
        linear = layer[:,:,:3]+stock.LIGHT[base]*(1.-alpha)
    display = stock.kit.display(np.clip(linear,0.,1.),stock.kit.VIEW)*255.
    # 煙にだけ記録媒体の粒。煙の動きより微かにし、奥の既存原画には重ねない。
    rng = np.random.default_rng([f,29834])
    grain = rng.standard_normal((*alpha.shape[:2],1),dtype='f')
    return np.rint(display+grain*alpha*.77).clip(0,255).astype('u1')


def run(take, frames, small=False):
    assert take.isidentifier()
    folder = ROOT/take
    folder.mkdir(parents=True,exist_ok=True)
    recipe = {p.name:tl.sha(p) for p in [*sources(),Path(__file__)]}
    for f in frames:
        assert START<=f<=END
        t = time.monotonic()
        dst = folder/f'{f:04}.npy'
        log = dst.with_suffix('.json')
        if log.is_file():
            data = tl.read(log)
            assert data['recipe']==recipe and tl.sha(dst)==data['sha256']
            continue
        layer, stats = trace(f,512 if small else 1280)
        if not small and COVER<=f<=CLEAR:
            assert stats['minimum']>.998, stats
        np.save(dst,layer,allow_pickle=False)
        if small:
            if f<COVER:
                k=min((305,318,329),key=lambda k:abs(k-f))
                src=OUT/f'pad/Test01/prints/{k:04}.png'
            elif f>CLEAR:
                src=OUT/'lunar/scene06/Macro07/frames/0018.png'
            base = None if COVER<=f<=CLEAR else cv2.resize(tl.get(src),(512,288),interpolation=cv2.INTER_AREA)
            assert cv2.imwrite(str(dst.with_suffix('.png')),compose(base,layer,f))
        stats.update(seconds=time.monotonic()-t,recipe=recipe,sha256=tl.sha(dst))
        tl.dump(log,stats)
        print(f,*[round(stats[k],4) for k in ('minimum','mean','maximum','bottom','over99','seconds')],flush=True)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('--test',action='store_true')
    args = p.parse_args()
    subset = [311,316,321,326,331,336,341,345,352,358,363,368,373]
    run(args.take,subset if args.test else range(START+1,END),args.test)
