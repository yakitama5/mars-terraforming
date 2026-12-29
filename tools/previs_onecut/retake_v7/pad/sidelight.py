"""手前の水蒸気を照らす方向光、密度による遮蔽と、被覆後の拡散光を積分する。"""
from pathlib import Path
from functools import lru_cache
import argparse
import ctypes as ct
import subprocess
import numpy as np
import gust
from gust import silver,edit,tl,ROOT,COVER

HERE=Path(__file__).resolve().parent
PROGRAM=HERE/'slope.cpp'
RANGE=range(edit.START+1,edit.CLEAR)


def recipe():
    return {**gust.sources(),PROGRAM.name:tl.sha(PROGRAM),'sidelight.py':tl.sha(__file__)}


@lru_cache
def direction():
    lib=ROOT/('beam_'+''.join(tl.sha(p)[:10] for p in [PROGRAM,*silver.sources()])+'.dylib')
    if not lib.exists():
        subprocess.run(['clang++','-std=c++17','-O3','-Wall','-Wextra','-dynamiclib',
                        str(PROGRAM),'-o',str(lib)],check=True)
    beam=ct.CDLL(str(lib)).beam
    a=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
    beam.argtypes=[ct.c_float,ct.c_int,ct.c_int,ct.c_int,a,a]
    beam.restype=ct.c_int
    return beam


def verify(take,f):
    path=ROOT/take/f'{f:04}.npy'
    row=tl.read(path.with_suffix('.json'))
    assert row['F']==f and row['G']==f+1933 and row['recipe']==recipe()
    assert tl.sha(path)==row['sha256']
    assert np.allclose(silver.pose(f,1280,720),row['pose'],atol=1.e-6)
    layer=np.load(path,allow_pickle=False)
    assert layer.shape==(720,1280,4) and np.isfinite(layer).all()
    alpha=layer[:,:,3]
    assert float(alpha.mean())==row['mean'] and float(alpha.min())==row['minimum']
    if COVER<=f<=edit.INSIDE:
        assert row['minimum']>.998
    return layer,row


def develop(take,item,data):
    f=item['G']-1933
    assert f in RANGE
    base,receipt=edit.base_plate(item)
    layer,row=verify(take,f)
    blank=COVER<=f<=edit.INSIDE
    assert blank==(base is None)
    if not blank:
        assert receipt['source']==tl.sha(edit.BASE/receipt['input'])
        data.update(negative=receipt['input'],negative_sha=receipt['source'],branch='vapour')
    if f<COVER:
        print_row=tl.read((gust.SOURCE/edit.file_code(f)).with_suffix('.json'))
        assert print_row['atmosphere']['embers']['count']==0 and print_row['scatter']==0.
    assert row['G']==item['G'] and item['scene'] in (5,6)
    data.update(take=take,steam=row['sha256'],opacity=row['mean'],smoke_only=blank)
    return silver.compose(base,layer,f) if row['mean']>0. else base


def record(take,workers,probe):
    home=ROOT/take
    home.mkdir(parents=True,exist_ok=True)
    rows=[]
    # 別プロセスの撮影中のみ光の積分器を交換する。軌道と3点の露光時間を引き継ぐ。
    saved=silver.engine
    try:
        silver.engine=direction
        for f in RANGE if not probe else [321,322,323,324,325,326,329,343,346,349,351,354,357,361,366]:
            dst=home/f'{f:04}.npy'
            if not dst.with_suffix('.json').exists():
                layer,info=gust.simulate(f,1280,workers)
                np.save(dst,layer,allow_pickle=False)
                info.update(sha256=tl.sha(dst),recipe=recipe())
                tl.dump(dst.with_suffix('.json'),info)
            _,row=verify(take,f)
            rows.append(row)
            print(row['G'],round(row['mean'],5),round(row['bottom'],5),flush=True)
    finally:
        silver.engine=saved
    if probe:
        return
    alpha=[r['mean'] for r in rows if r['F']<COVER]
    assert len(alpha)==39 and np.min(np.diff(alpha))>-.0003
    assert np.max(np.diff([r['mean'] for r in rows if r['F']>=edit.INSIDE]))<.001
    tl.dump(home/'summary.json',dict(take=take,alpha=alpha,frames=rows,
            first=next(r['G'] for r in rows if r['mean']>.005),
            covered=next(r['G'] for r in rows if r['minimum']>.995),
            max_change=float(np.diff(alpha).max()),first_half=next(r['G'] for r in rows if r['mean']>.5)))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--probe',action='store_true')
    arg=p.parse_args()
    assert arg.take.isidentifier() and arg.take.startswith('Key') and arg.workers>0
    record(**vars(arg))
