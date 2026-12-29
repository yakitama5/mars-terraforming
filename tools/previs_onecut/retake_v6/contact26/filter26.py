"""物理時刻を受け取り、新規配管の初回接触から次の放出まで半径を消す。"""
from pathlib import Path
from functools import lru_cache
import numpy as np

OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/contact26'
@lru_cache(None)
def table():
    with np.load(OUT/'mask.npz') as data:
        return dict(data)

def keep(kind,f,ids,age):
    if np.isscalar(f) and not 195<=f<=698:return np.ones(len(ids),bool)
    keys,when=table()[kind]
    key=ids*1024.+(f-30.*age)
    i=np.searchsorted(keys,key-1.e-5)
    return (abs(keys[i]-key)>=1.e-5)|(when[i]>f+.25)

@lru_cache(None)
def tips():
    rows={}
    for f,j,k,x in np.load(OUT/'tips.npy'):
        rows.setdefault(int(f),[]).append((int(j),int(k),x))
    return rows

def trim(f,p,v):
    # 吐出口から初回接触の手前までを残す。後続の環はすべて同じ断面に重ねて
    # 露光の両端でも面積をゼロにする。影と表面を同じ形状に保つ。
    cuts=tips().get(f)
    if not cuts:return p,v
    def stop(a):
        b=a.copy().reshape(320,53,7,3)
        for j,k,x in cuts:
            b[j,k+1:]=b[j,k]+(b[j,k+1]-b[j,k])*x
        return b.reshape(a.shape)
    return stop(p),stop(v)

def install(shot=None):
    if shot is not None:
        import spray
        base=spray.animate
        if not getattr(base,'manifold',False):
            def animate(o,n,p,v):
                if o is animate.sheet:p,v=trim(n,p,v)
                return base(o,n,p,v)
            animate.manifold=True
            spray.animate=animate
        spray.animate.sheet=shot.deluge.sheet.obj
    import deluge
    original=deluge.absorb
    if getattr(original,'manifold',False):return
    def absorb(kind,f,age,width):
        r=original(kind,f,age,width)
        return np.where(keep(kind,f,np.arange(len(age)),age),r,0.)
    absorb.manifold=True
    deluge.absorb=absorb

def radii(f,d,r):
    if not 195<=f<=410:return r
    bits=table()['tails'][int(f)-195]
    return np.where(np.unpackbits(bits,count=len(r)),r,0.)
