"""露出する各口の水柱を同一の弾道計算で飛沫へ移す。"""
from functools import lru_cache
from pathlib import Path
import numpy as np
from spray21 import flow, clearance
from scene05.wind_integral import drift

OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/aerosol68'
START,END=66,490
STEP=1.89/52
CUT=4
# 口番号、吐出口、軸速度、筋あたりの標本数。奥側の粒を少なくする。
SPEC={
 0:((-11.4,-4.5,2.68),(5.21,5.58,5.45),190),
 1:((11.4,-4.5,2.68),(-5.1,5.7,5.35),200),
 2:((-9.18,-4.5,1.93),(4.7,-5.8,7.1),168),
 4:((-8.76,1.73,.944),(-1.41,5.41,9.36),350),
 5:((8.76,1.73,.944),(1.13,5.73,9.09),246),
 8:((-4.9,-7.41,.91),(-5.1,-3.2,8.55),158),
 9:((4.9,-7.41,.91),(4.9,-3.4,8.34),158)}
PORTS=tuple(SPEC)
IDS=np.concatenate([np.arange(32)+i*32 for i in PORTS])


@lru_cache(None)
def strands():
    rng=np.random.default_rng(329)
    phase=rng.uniform(0.,6.28,320)[IDS]
    scale=rng.uniform(.029,.087,320)[IDS]
    scale[::32]=.144
    wander=rng.normal(0.,1.,(320,3))[IDS]
    wander[::32]=0.
    life=rng.uniform(.284,.724,320)[IDS]
    end=np.random.default_rng(6804).uniform(.108,.145,len(IDS))
    return phase,scale,wander,life,end


def trim(p,v):
    end=strands()[-1]
    fade=flow.smooth((end[:,None]-np.arange(53)*STEP)/.071)
    def taper(x):
        out=x.copy().reshape(320,53,7,3)
        a=out[IDS,2:]
        center=a.mean(axis=2,keepdims=True)
        out[IDS,2:]=center+(a-center)*fade[:,2:,None,None]
        return out.reshape(x.shape)
    return taper(p),taper(v)


@lru_cache(None)
def supply():
    rng=np.random.default_rng(68041)
    numbers=np.repeat([s[2] for s in SPEC.values()],32)
    lanes=np.repeat(np.arange(len(IDS)),numbers)
    count=len(lanes)
    period=rng.uniform(1.04,1.14,len(IDS))[lanes]
    index=np.arange(count)-(np.cumsum(numbers)-numbers)[lanes]
    epoch=period*(rng.random(len(IDS))[lanes]+(index+rng.random(count))/numbers[lanes])
    src,axis=(np.array([s[i] for s in SPEC.values()])[lanes//32] for i in (0,1))
    size=rng.uniform(.55,1.36,count)*(440/numbers[lanes])**.45
    return (src,axis,IDS[lanes]//32,period,epoch,rng.normal(0.,.193,(count,3)),size,
            rng.uniform(1.9,3.96,count),rng.normal(0.,.047,count),*(x[lanes] for x in strands()))


def drops(f):
    src,axis,port,period,epoch,fuzz,size,ratio,extension,phase,scale,wander,life,end=supply()
    now=(f+97.)/30.
    age=np.mod(now+epoch,period)
    born=now-age
    pressure=np.clip(flow.pressure(30.*born),0.,1.)
    wiggle=np.sin(born*12.37+phase)+.348*np.sin(born*46.3+phase)
    speed=axis*((.18+.82*pressure)*(1.+.132*wiggle))[:,None]
    speed+=wander*(.81+.44*np.sin(.62*wiggle+phase))[:,None]
    # 幅が減る区間の先端で散乱を開始。露光中は散乱後の弾道に乗る。
    split=end-.071
    dt=np.maximum(age-split,0.)
    arc=-np.expm1(-.62*age)/.62
    p=src+speed*arc[:,None]+fuzz*(-np.expm1(-.62*dt)/.62)[:,None]
    v=speed*np.exp(-.62*age)[:,None]+fuzz*(np.exp(-.62*dt)*(dt>0))[:,None]
    p[:,2]-=9.81*(age-arc)/.62
    v[:,2]-=9.81*arc
    offset,wind=drift(born,now,241./30.,18./30.)
    p[:,:2]+=src[:,:2]*(.04*age**2+.58*offset)[:,None]
    v[:,:2]+=src[:,:2]*(.08*age+.58*wind)[:,None]
    release=flow.smooth((dt-.009)/.064)
    life=np.clip(life+.082*wiggle+extension,.31,.91)
    fade=flow.smooth((life-age)/.132)
    r=.019*size*(scale/.065)**.44*pressure*release*fade
    r*=1.-(.112+.12*flow.smooth((pressure-.701)/.16))*flow.smooth((30.*born-241.)/18.)
    r*=flow.smooth((p[:,2]-.11)/.22)*flow.smooth((np.linalg.norm(p[:,:2],axis=1)-7.1)/.7)
    return dict(p=p,v=v,r=r,ratio=ratio,age=age,port=port,
                hit=np.zeros(len(age),bool),origin=src,landing_point=p,time=period)


@lru_cache(None)
def mask():
    with np.load(OUT/'mask.npz') as data:
        return data['visible'],data['signatures']


def sample(f):
    d=drops(f)
    visible,signatures=mask()
    key=clearance.signature(d)
    i=int(f)-START
    assert int(f)==f and 0<=i<len(visible) and key==signatures[i],f
    live=(d['r']>0)&np.unpackbits(visible[i],count=len(d['r'])).astype(bool)
    return {k:d[k][live] for k in ('p','v','r','ratio','port')},key
