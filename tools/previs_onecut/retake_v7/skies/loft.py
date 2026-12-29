"""夜の雲の厚みと月光の散乱量。旧版と同じ月の出・海・窓のカメラを使用する。"""
from functools import lru_cache
from pathlib import Path
import argparse
import ctypes as ct
import hashlib
import subprocess
import time

import cv2
import numpy as np
import air
from air import W,H,ROOT,anchor,tl,OLD

HERE=Path(__file__).resolve().parent
CODE=HERE/'filaments.cpp'
FIRST,LAST=1113,1400
TEST=[1149,1172,1192,1208,1272,1300,1351,1379,1134]
DW=960
DH=540
cv2.setNumThreads(1)


def choose(spec):
    if spec=='trial':
        return TEST
    if spec=='all':
        return range(FIRST,LAST+1)
    seq=[]
    for part in spec.split(','):
        a,b=map(int,(part.split('..')+[part])[:2])
        assert FIRST<=a<=b<=LAST
        seq.extend(range(a,b+1))
    return seq


def recipe():
    return {s.name:tl.sha(s) for s in (Path(__file__),CODE,air.CODE,Path(anchor.__file__))}


@lru_cache
def engine():
    signature=hashlib.sha256((tl.sha(CODE)+tl.sha(air.CODE)).encode()).hexdigest()[:16]
    path=ROOT/f'filaments_{signature}.dylib'
    if not path.exists():
        subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-O3',
                        '-dynamiclib',str(CODE),'-o',str(path)],check=True)
    run=ct.CDLL(str(path)).moonlit
    field=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
    run.argtypes=[ct.c_int,ct.c_int,field,ct.c_float,ct.c_float,ct.c_int,field]
    run.restype=None
    return run


def sky(g):
    # 使用中の月と同じ投影。地平線が現れる頃にV6の演出カメラから実カメラに一致する。
    s=3 if g<=1384 else 4
    f=g-(1084 if s==3 else 1384)
    cam,focal,_,_,cx,cy,r=anchor.source(s,f)
    rot=cam[:3,:3]
    if s==3:
        new,lens,_,nx,ny,rad,_=anchor.camera(f)
        q=1.-anchor.ease(260,278,f)
        u,_,v=np.linalg.svd(new*q+rot*(1.-q))
        rot=u@v
        focal=lens*q+focal*(1.-q)
        blend=anchor.ease(77,103,f)*q
        cx,cy,r=[orig+(after-orig)*blend for orig,after in zip((cx,cy,r),(nx,ny,rad))]
    assert np.linalg.det(rot)>.99999 and focal>0
    return rot,float(focal),[float(n) for n in (cx,cy,r)]


def lookup(g):
    rot,focal,disk=sky(g)
    lens=focal*DW/W
    rays=rot@np.array([[(-DW*.5+.5)/lens,1./lens,0.],[(DH*.5-.5)/lens,0.,-1./lens],[-1.,0.,0.]])
    return rays.T.ravel().astype('f'),disk,focal


def sample(take,g,workers):
    home=ROOT/take
    path=home/f'{g:04}.npz'
    card=path.with_suffix('.json')
    if card.exists():
        receipt=tl.read(card)
        assert receipt['recipe']==recipe() and receipt['sha256']==tl.sha(path)
        return receipt
    rays,disk,focal=lookup(g)
    layer=np.zeros((DH,DW,3),'f')
    dusk=1.-anchor.ease(1118,1162,g)
    start=time.monotonic()
    engine()(DW,DH,rays,(g-1208.)/30.,dusk,workers,layer)
    assert np.isfinite(layer).all() and np.min(layer)>=0. and np.max(layer)<1.0001
    assert np.max(layer[:,:,1]-layer[:,:,0])<.00001
    np.savez_compressed(path,layer=layer.astype('f2'))
    row=dict(G=g,recipe=recipe(),sha256=tl.sha(path),camera=rays.tolist(),
             disk=disk,lens=focal,mean=layer.mean(axis=(0,1)).tolist(),peak=layer.max(axis=(0,1)).tolist(),
             seconds=time.monotonic()-start)
    tl.dump(card,row)
    return row


def run(take,spec,workers):
    assert take.isidentifier() and 1<=workers<=8
    (ROOT/take).mkdir(parents=True,exist_ok=True)
    for i,g in enumerate(choose(spec)):
        row=sample(take,g,workers)
        if spec!='all' or i%12==0:
            print(g,round(row['seconds'],2),np.round(row['mean'],3),flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('spec')
    cli.add_argument('--workers',type=int,default=3)
    run(**vars(cli.parse_args()))
