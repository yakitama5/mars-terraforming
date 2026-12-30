"""地上の先端からレンズを包むまで、発射台の実寸・実カメラで積分し、被覆率を音へ渡す。"""
import argparse
import ctypes as ct
from functools import lru_cache
from pathlib import Path
import subprocess
import sys
import time

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import clock8 as show
from clock8 import BASE, V7, V6, OUT, HEAD, OFFSET, COVER, INSIDE, CLEAR
sys.path.insert(0, str(BASE/'retake_v7/pad'))
from expose import tl, stock, volume
from depth26.solids import depth
from plume27.shutter import exposure

ROOT = OUT/'steam'
FLIGHT = V7/'pad/Flight02'
RISE = OUT/'pad/Rise01'
FIRST = HEAD[4]+382-OFFSET
PROGRAM = HERE/'wash.cpp'
cv2.setNumThreads(1)


def recipe():
    return {str(path.relative_to(BASE)):tl.sha(path) for path in [
        PROGRAM, HERE/'steam.py', HERE.parent/'clock8.py',
        BASE/'retake_v6/plume27/transport.cpp', BASE/'retake_v6/depth63/contact.hpp',
        BASE/'retake_v6/depth26/solids.py', FLIGHT/'manifolds.npy']}


@lru_cache
def engine():
    name = ROOT/('wash-'+tl.sha(PROGRAM)[:16]+'.dylib')
    if not name.exists():
        name.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['clang++','-std=c++17','-O3','-Wall','-Wextra','-dynamiclib',
                        PROGRAM,'-o',name],check=True)
    render = ct.CDLL(str(name)).ground
    ptr = np.ctypeslib.ndpointer
    render.argtypes = [ct.c_float,ct.c_int,ct.c_int,ct.c_int,ptr(np.float64,1,flags='C'),
                       ptr(np.float32,2,flags='C'),ptr(np.float32,3,flags='C')]
    render.restype = ct.c_int
    return render


@lru_cache
def hardware():
    return np.load(FLIGHT/'manifolds.npy',mmap_mode='r')


def capture(p):
    # 移動を妨げる構造物と光学系はp335以降V6の投影を維持。煙の中も同じレールを辿る。
    return tl.read(V6/f'scene05/masterV6_01/frames/{p:04}.json')


def trace(g, w, workers):
    p = g - HEAD[4] + OFFSET
    h = w*9//16
    raw = capture(p)
    cam = volume.coordinates(raw,w,h)
    total = np.zeros((h,w,7),'f')
    cloud = np.zeros_like(total)
    if w<1280:
        ticks = [(0.,1.)]
    else:
        ticks = [(0.,4./9.), (-.19364917,5./18.), (.19364917,5./18.)]
    subframe = exposure(raw,p-144)
    for offset, weight in ticks:
        state = subframe(offset) if offset else raw
        motion = volume.coordinates(state,w,h)
        # 月面と発射場は煙の内側で分ける。煙のみの区間に入ってもカメラは動き続ける。
        d = depth(state,w,h,hardware()) if g<COVER else np.full((h,w),np.inf,'f')
        cloud.fill(0.)
        if engine()(p+offset,w,h,workers,motion,d,cloud):
            raise RuntimeError(p)
        total += cloud*weight
    assert np.isfinite(total).all()
    # 奥の実景は元のレンズで現像済み。近くの蒸気だけを距離による錯乱円に通す。
    z = total[:,:,4]/np.maximum(1.e-5,total[:,:,3])
    layer = np.ascontiguousarray(total[:,:,:4])
    sharp = cv2.GaussianBlur(layer,(0,0),max(.53,w/1280*.89))
    soft = cv2.GaussianBlur(layer,(0,0),max(.8,w/1280*2.44))
    amount = np.clip((8.-z)/6.,0.,1.)*np.clip(layer[:,:,3]*5.,0.,1.)
    field = sharp+(soft-sharp)*amount[:,:,None]
    shadow = cv2.GaussianBlur(total[:,:,5:7],(0,0),max(.7,w/1280*2.5))
    layer = np.concatenate((field,shadow),axis=2)
    alpha = np.clip(layer[:,:,3],0.,1.)
    layer[:,:,3] = alpha
    floor = alpha[int(h*.84):,int(w*.385):int(w*.615)]
    lanes = []
    for x1,x2 in ((.09,.25),(.42,.58),(.75,.91)):
        line = np.mean(alpha[:,int(x1*w):int(x2*w)],1)
        ix = np.flatnonzero(line>.35)
        lanes.append([int(ix[0]*720/h),int(ix[-1]*720/h)] if len(ix)>0 else None)
    return layer, dict(G=g,p=p,mean=float(alpha.mean()),minimum=float(alpha.min()),
        floor=float(floor.mean()),lanes=lanes,opaque=float((alpha>.99).mean()),
        cam=cam.tolist(),elevation=float(np.degrees(np.arcsin(cam[11]))),
        subframes=len(ticks),width=w)


def composite(ground, layer, g):
    a = layer[:,:,3:4]
    if COVER<=g<=INSIDE:
        assert ground is None
        light = layer[:,:,:3]/np.maximum(a,1.e-6)
    else:
        assert ground.shape[:2]==a.shape[:2]
        base = stock.LIGHT[ground]*(1.-layer[:,:,4:5])
        base += layer[:,:,5:6]*np.array([.75,.93,1.19],'f')
        light = layer[:,:,:3]+base*(1.-a)
    screen = stock.kit.display(np.clip(light,0.,1.),stock.kit.VIEW)*255.
    grain = np.random.default_rng([g,85483]).standard_normal(a.shape,'f')
    return np.rint(screen+a*grain*.75).clip(0,255).astype('u1')


def proof(layer, g, directory):
    p = g-HEAD[4]+OFFSET
    if g<COVER:
        file = (FLIGHT if p<444 else RISE)/f'prints/{p-99:04}.png'
        if not file.exists():
            # 先行試写の背景限定。原画が届く前は同じ高度・画角のV6。
            file = V6/f'C/01/show/plates/{1933+p-144:04}.png'
    elif g>INSIDE:
        file = V7/f'changed/Slide01/plates/{g+show.SHIFT:04}.png'
    else:
        file = None
    h,w = layer.shape[:2]
    ground = cv2.resize(tl.get(file),(w,h),interpolation=cv2.INTER_AREA) if file else None
    frame = composite(ground,layer,g)
    assert cv2.imwrite(str(directory/f'{p:04}.png'),frame)
    return file


def run(name,workers,trial=None):
    assert name.isidentifier() and workers>0
    root = ROOT/name
    root.mkdir(parents=True,exist_ok=True)
    w = 512 if trial else 1280
    frames = range(FIRST,CLEAR) if not trial else [int(p)+HEAD[4]-OFFSET for p in trial.split(',')]
    signature = recipe()
    rows = []
    for g in frames:
        start = time.monotonic()
        out = root/f'{g:04}.npy'
        mark = out.with_suffix('.json')
        if mark.exists():
            row = tl.read(mark)
            assert row['recipe']==signature and row['width']==w and row['sha256']==tl.sha(out)
        else:
            layer, row = trace(g,w,workers)
            if trial:
                row['background'] = proof(layer,g,root)
            elif COVER<=g<=INSIDE:
                assert row['minimum']>.998, row
            np.save(out,layer,allow_pickle=False)
            row.update(sha256=tl.sha(out),recipe=signature,seconds=time.monotonic()-start)
            tl.dump(mark,row)
        rows.append(row)
        print(row['p'],g,*[round(row[k],5) for k in ('mean','minimum','floor')],row['lanes'],
              round(row['seconds'],2),flush=True)
    if not trial:
        assert [r['G'] for r in rows]==list(range(FIRST,CLEAR))
        assert rows[0]['mean']==0. and rows[-1]['mean']<.02
        tl.dump(root/'summary.json',dict(take=name,frames=rows,recipe=signature))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('--workers',type=int,default=6)
    parser.add_argument('--trial',help='先行検査する物理コマのカンマ区切り')
    run(**vars(parser.parse_args()))
