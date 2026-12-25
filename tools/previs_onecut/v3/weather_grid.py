"""Blender同梱Pythonで雲の密度と光源側の光学厚を焼く。レンダーはCyclesで行う。"""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import openvdb

ROOT=Path(__file__).resolve().parents[1]/'assets/motion_cache_v3'
NAMES=('anvil','horsetail','swell')


def token():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:14]


def folder():
    return ROOT/('cirrus_'+token())


def ease(v):
    t=np.clip(v,0,1)
    return t*t*(3-2*t)


class Turbulence:
    def __init__(self,seed):
        self.data=np.random.default_rng(seed).uniform(-1,1,(64,64,64)).astype('f')

    def __call__(self,x,y,z):
        i,j,k=[np.floor(v).astype(np.int32) for v in (x,y,z)]
        u,v,w=[ease(a-b.astype('f')) for a,b in zip((x,y,z),(i,j,k))]
        def blend(a,b,t):
            return a+t*(b-a)
        def row(b,c):
            a=self.data
            return blend(a[i&63,b&63,c&63],a[(i+1)&63,b&63,c&63],u)
        def plane(c):
            return blend(row(j,c),row(j+1,c),v)
        return blend(plane(k),plane(k+1),w)


def cirrus(kind,x,y,z):
    # 渦の中心線へ3次元の密度を寄せ、細い巻雲を横風に沿って引き伸ばす。
    noise=Turbulence(735+kind*631)
    u=x/53.
    v=y/31.
    w=z/14.
    phase=kind*13.6
    a=noise(u*.61+phase,v*.52,w*.34)
    b=noise(u*.83,v*.72+phase,w*.72+17.4)
    x0=u+.55*a+.093*np.sin(u*3.4+w*1.7)
    y0=v+.79*b-.6*np.cos(x0*1.4)
    z0=w+1.21*a+.38*b+.42*np.sin(2.2*u+2.3*v+phase)
    front=noise(x0*.77+3,y0*.55-12,z0*.55)
    swirl=noise(x0*1.71,y0*1.11,z0*1.2+13)
    r=noise(x0*2.4+4,y0*2.7,z0*3.4)
    body=-.75*(y0+.32*r)**2-.38*(z0+.61*swirl-.49*r)**2
    wind=u+.19*r+.15*swirl
    fray=noise(3.1*wind,4.8*y0,5.4*z0)
    detail=noise(7.1*wind+fray*.63,9.4*y0,12.3*z0+swirl)
    edge=noise(13.9*wind+fray,15.2*y0,22.7*z0+detail)
    # 高度ごとに違う横風と、奥行き方向に相関のある細い繊維。
    # カメラが雲を横切っても単一面に投影した濃淡を参照しない。
    crosswind=noise(u*1.25+phase,v*.87,w*2.13)
    adv=u+.27*crosswind+.09*swirl-.023*edge
    filament=noise(adv*4.32+.36*w,.75*v+phase,6.61*z0+.6*fray)
    erode=noise(adv*9.8+swirl,1.07*v,13.13*z0+filament*2.7)
    broad=body+front*.9+swirl*.58+r*.53+.37*fray+.43*detail+.42*edge
    fibers=np.abs(np.sin(z0*4.81+1.06*fray+.51*detail+5.8*a+1.2*swirl))
    coverage=np.maximum(0.,broad+(.26,.13,.37)[kind]-.66*fibers+.84*filament+.39*erode)
    coverage=coverage**2.33*ease((501.-np.abs(x))/118.)*ease((36.-np.abs(y))/9.)*ease((45.-np.abs(z))/9.)
    return coverage.astype('f')


def bake(index):
    name=NAMES[index]
    path=folder()/(name+'.vdb')
    stamp=path.with_suffix('.json')
    if path.exists() and stamp.exists():
        prior=json.loads(stamp.read_text())
        if prior['sha256']==hashlib.sha256(path.read_bytes()).hexdigest():
            return prior
        raise ValueError('キャッシュ内容が異なる '+name)
    path.parent.mkdir(exist_ok=True,parents=True)
    shape=(1024,76,96)
    values=np.empty(shape,dtype='f')
    x,y,z=[np.arange(n,dtype='f')-(n-1)*.5 for n in shape]
    for start in range(0,len(x),80):
        s=slice(start,start+80)
        values[s]=cirrus(index,x[s,None,None],y[None,:,None],z[None,None,:])
    # +Yを月側とし、厚い雲の内部で減衰する指向性散乱のベースを保持する。
    maxima=values.sum(axis=1)
    peak=float(np.quantile(maxima,.994))
    if peak<=.1:
        raise ValueError(name)
    values*=1.28/peak
    values[values<.00015]=0
    tau=values[:,::-1,:].cumsum(axis=1)[:,::-1,:]
    scattered=values*(.083+1.95*np.exp(-3.96*tau))
    grids=[]
    for field,raw in (('density',values),('silver',scattered)):
        grid=openvdb.FloatGrid()
        grid.name=field
        grid.gridClass=openvdb.GridClass.FOG_VOLUME
        grid.copyFromArray(np.ascontiguousarray(raw,'f'),ijk=tuple(-n//2 for n in shape))
        grid.prune()
        grids.append(grid)
    if grids[0].activeVoxelCount()<1.e5:
        raise RuntimeError('雲の有効ボクセルが不足')
    tmp=path.with_suffix('.pending.vdb')
    openvdb.write(str(tmp),grids=grids)
    tmp.replace(path)
    report=dict(path=path.name,shape=shape,active=grids[0].activeVoxelCount(),
                peak=float(np.max(values)),depth=float(values.sum(axis=1).max()),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    stamp.write_text(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    for i in range(len(NAMES)):
        print(bake(i),flush=True)
