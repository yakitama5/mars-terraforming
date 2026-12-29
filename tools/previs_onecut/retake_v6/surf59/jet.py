"""7番だけ短い水柱を残し、放出時刻ごとの弾道へ移す。"""
from functools import lru_cache
from pathlib import Path
import numpy as np
from spray21 import flow, clearance
from scene05.wind_integral import drift

OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/surf59'
START,END=66,490
STEP=1.89/52
CUT=5
PACKETS=440
COUNT=32*PACKETS
ORIGIN=np.array([5.1,7.45,1.11])
AXIS=np.array([5.52,1.75,6.21])


@lru_cache(None)
def strands():
    # v3/spray.Torrent と同じ断面・位相。撮影時にも照合する。
    rng=np.random.default_rng(329)
    ids=slice(224,256)
    phase=rng.uniform(0.,6.28,320)[ids]
    scale=rng.uniform(.029,.087,320)[ids]
    scale[0]=.144
    wander=rng.normal(0.,1.,(320,3))[ids]
    wander[0]=0.
    life=rng.uniform(.284,.724,320)[ids]
    end=np.random.default_rng(5907).uniform(.128,.181,32)
    return phase,scale,wander,life,end


def trim(p,v):
    end=strands()[-1]
    fade=flow.smooth((end[:,None]-np.arange(53)*STEP)/.086)
    def taper(x):
        out=x.copy()
        a=out.reshape(10,32,53,7,3)[7]
        center=a.mean(axis=2,keepdims=True)
        a[:]=center+(a-center)*fade[...,None,None]
        a[:,:2]=x.reshape(10,32,53,7,3)[7,:,:2]
        return out
    return taper(p),taper(v)


@lru_cache(None)
def supply():
    rng=np.random.default_rng(59071)
    lanes=np.repeat(np.arange(32),PACKETS)
    period=rng.uniform(1.04,1.14,32)[lanes]
    epoch=period*(rng.random(32)[lanes]+(np.arange(COUNT)%PACKETS+rng.random(COUNT))/PACKETS)
    return (period,epoch,rng.normal(0.,.217,(COUNT,3)),rng.uniform(.51,1.38,COUNT),
            rng.uniform(1.97,4.23,COUNT),rng.normal(0.,.045,COUNT),*(x[lanes] for x in strands()))


def drops(f):
    period,epoch,fuzz,size,ratio,extension,phase,scale,wander,life,end=supply()
    now=(f+97.)/30.
    age=np.mod(now+epoch,period)
    born=now-age
    pressure=flow.pressure(30.*born)
    wiggle=np.sin(born*12.37+phase)+.348*np.sin(born*46.3+phase)
    speed=AXIS*((.18+.82*pressure)*(1.+.132*wiggle))[:,None]
    speed+=wander*(.81+.44*np.sin(.62*wiggle+phase))[:,None]
    # 破断区間の始まりまで同じ水束の初速。横向きの散りをその先だけ加える。
    split=end-.086
    dt=np.maximum(age-split,0.)
    arc=-np.expm1(-.62*age)/.62
    p=ORIGIN+speed*arc[:,None]+fuzz*(-np.expm1(-.62*dt)/.62)[:,None]
    v=speed*np.exp(-.62*age)[:,None]+fuzz*(np.exp(-.62*dt)*(dt>0))[:,None]
    p[:,2]-=9.81*(age-arc)/.62
    v[:,2]-=9.81*arc
    offset,wind=drift(born,now,241./30.,18./30.)
    p[:,:2]+=ORIGIN[:2]*(.04*age**2+.58*offset)[:,None]
    v[:,:2]+=ORIGIN[:2]*(.08*age+.58*wind)[:,None]
    release=flow.smooth(dt/.082)
    life=np.clip(life+.082*wiggle+extension,.31,.91)
    fade=flow.smooth((life-age)/.132)
    r=.019*size*(scale/.065)**.44*pressure*release*fade
    r*=1.-(.112+.12*flow.smooth((pressure-.701)/.16))*flow.smooth((30.*born-241.)/18.)
    r*=flow.smooth((p[:,2]-.094)/.22)
    return dict(p=p,v=v,r=r,ratio=ratio,age=age,port=np.full(COUNT,7),
                hit=np.zeros(COUNT,bool),origin=np.broadcast_to(ORIGIN,p.shape),
                landing_point=p,time=period)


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
    d['r']=np.where(np.unpackbits(visible[i],count=COUNT),d['r'],0.)
    return d,key
