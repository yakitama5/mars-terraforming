"""追走と日没のカメラで雲と稜線の透過を積分。元の画素から山の輪郭を推定しない。"""
import argparse
import ctypes as ct
import functools
from pathlib import Path
import subprocess
import sys
import time

import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE,OUT,OLD
sys.path[:0]=[str(BASE/'retake_v6/master'),str(BASE/'retake_v6/moon24d')]
import timeline as tl
import anchor

ROOT=OUT/'skies'
W,H=1280,720
LOW=864
HIGH=LOW*9//16
CODE=HERE/'troposphere.cpp'
TAKE='Postcard03'
START,END=952,1075
EVENING,NIGHT=1100,1195
RANGE=(*range(START+1,END),*range(EVENING+1,NIGHT))
cv2.setNumThreads(1)


@functools.lru_cache
def engine():
    output=ROOT/f'cloud_{tl.sha(CODE)[:12]}.dylib'
    if not output.exists():
        subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-O3',
                        '-dynamiclib',str(CODE),'-o',str(output)],check=True)
    app=ct.CDLL(str(output))
    fld=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
    idx=np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
    app.strata.argtypes=[ct.c_int,ct.c_int,fld,ct.c_float,ct.c_int,fld]
    app.strata.restype=None
    app.skyline.argtypes=[ct.c_int,ct.c_int,fld,idx,fld,ct.c_int,ct.c_int,fld]
    app.skyline.restype=None
    return app


@functools.lru_cache
def dem():
    path=ROOT/'S3.npz'
    with np.load(path,allow_pickle=False) as data:
        v,e=data['position'],data['edges']
    row=tl.read(path.with_suffix('.json'))
    assert row['sha256']==tl.read(ROOT/'S2.json')['sha256']
    import hashlib
    assert hashlib.sha256(v.tobytes()+e.tobytes()).hexdigest()==row['sha256']
    assert v.shape==(row['points'],3) and e.shape==(row['edges'],2)
    return v,e


@functools.lru_cache
def view(g):
    if g<1085:
        src=OLD/f'scene02/sward37D/frames/{g-360:04}.json'
        meta=tl.read(src)
        assert meta['frame']==g-360
    else:
        f=g-1084
        src=BASE/f'assets/v4_retake_assets/scene03/final01/frames/{f:04}.json'
        meta=tl.read(src)
        assert meta['frame']==f
    camera=meta['camera']
    matrix=np.array(camera['camera_world'])
    lens=camera['projection'][0][0]*W*.5
    assert abs(lens-W*camera['lens_mm']/camera['sensor_mm'])<.001
    return matrix[:3,3],matrix[:3,:3],lens,src


@functools.lru_cache
def silhouette(g):
    xyz,edges=dem()
    eye,rot,lens,_=view(g)
    camera=np.r_[eye,rot[:,0],rot[:,1],-rot[:,2],lens].astype('f')
    border=np.zeros(W,'f')
    engine().skyline(len(xyz),len(edges),xyz,edges,camera,W,H,border)
    assert np.all(np.isfinite(border)) and np.max(np.abs(border))<5000,g
    return border


def directions(g,width):
    eye,rot,lens,_=view(g)
    focal=lens*width/W
    rays=rot@np.array([[(.5-width*.5)/focal,1./focal,0.],
                       [(width*9/32-.5)/focal,0.,-1./focal],[-1.,0.,0.]])
    return np.r_[eye,rays.T.ravel()].astype('f')


def samples(g,workers):
    state=directions(g,LOW)
    water=np.zeros((HIGH,LOW,4),'f')
    engine().strata(LOW,HIGH,state,(g-1050.)/30.,workers,water)
    assert np.all((water>=0)&(water<=1.0001))
    edge=np.stack([silhouette(k) for k in (g-1,g,g+1)])
    return water,edge


def files(take,g):
    return ROOT/take/f'{g:04}.npz'


def get(take,g):
    path=files(take,g)
    row=tl.read(path.with_suffix('.json'))
    assert row['G']==g and row['sha256']==tl.sha(path)
    assert row['executable']==tl.sha(CODE) and row['stage']==tl.sha(__file__)
    assert row['source']==tl.sha(view(g)[3])
    assert row['terrain']==tl.read(ROOT/'S3.json')['sha256']
    with np.load(path,allow_pickle=False) as ar:
        return ar['clouds'].astype('f'),ar['terrain']


def precompute(take,frames,workers):
    assert take.isidentifier()
    (ROOT/take).mkdir(exist_ok=True)
    selected=RANGE if not frames else list(map(int,frames.split(',')))
    for i,g in enumerate(selected):
        assert g in RANGE
        path=files(take,g)
        tic=time.monotonic()
        if path.with_suffix('.json').exists():
            get(take,g)
            continue
        water,edge=samples(g,workers)
        np.savez(path,clouds=water.astype('f2'),terrain=edge)
        tl.dump(path.with_suffix('.json'),dict(G=g,sha256=tl.sha(path),executable=tl.sha(CODE),
                stage=tl.sha(__file__),source=tl.sha(view(g)[3]),terrain=tl.read(ROOT/'S3.json')['sha256'],
                seconds=time.monotonic()-tic))
        if i%12==0 or frames:
            print('AIR',g,round(time.monotonic()-tic,2),
                  np.round(np.percentile(edge[1],[0,50,100]),1),flush=True)


if __name__=='__main__':
    flags=argparse.ArgumentParser()
    flags.add_argument('--take',default=TAKE)
    flags.add_argument('--frames')
    flags.add_argument('--workers',type=int,default=4)
    precompute(**vars(flags.parse_args()))
