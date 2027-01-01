"""短い風波。出会い周波数が同じ波を束ね、船上の時間で二つの形状キーに収める。"""
from functools import cache
import math

import numpy as np
import tide


# 船上の角周波数、波長の下限と上限、合成した勾配の振幅、波数。
# 1波長に固定した正弦波を交差させると、光点が等間隔に並んでしまう。
BANDS=(
    (-9.814,1.19,2.61,.203,19),
    (1.025,.712,1.369,.171,17),
    (-36.553,.512,.815,.139,17),
    (-28.965,.374,.699,.133,19),
    (8.046,.301,.537,.104,17),
    (32.185,.253,.417,.092,19))


@cache
def spectrum(index):
    w,low,high,goal,count=BANDS[index]
    rng=np.random.default_rng(4219+index)
    weights=rng.uniform(.57,1.2,count)
    strengths=goal*weights/np.linalg.norm(weights)
    result=[]
    for j,steepness in enumerate(strengths):
        # 各波長で、海上の分散関係と船速を満たす伝播方位を逆算する。
        # 波数k、船速V、進行方向のX成分uなら ω船 = kuV - ω海 となる。
        length=low*(high/low)**((j+rng.random())/count)
        k=math.tau/length
        speed=math.sqrt(9.81*k+.000073*k**3)
        u=(w+speed)/(k*tide.SPEED)
        v=math.copysign(math.sqrt(1.-u*u),rng.random()-.58)
        phase=rng.uniform(0.,math.tau)
        result.append((k*u,k*v,float(steepness/k),phase))
    return tuple(result)


def envelope(x,y):
    # 舷側とカメラ側の風波。頂点間隔が伸びる外洋では短い成分をなだらかに落とす。
    def step(t):
        t=np.clip(t,.0,1.)
        return t*t*(3.-2.*t)
    return step((x+39.)*.16)*step((27.-x)*.21)*step((y+14.)*.14)*step((44.-y)*.115)


def level(x,y,t):
    """飛沫の射出時刻と位置における水位。形状キーを合成した値と同じ式を使う。"""
    height=.0
    edge=envelope(x,y)
    for index,(w,*_) in enumerate(BANDS):
        phase=w*t
        z=sum(a*np.sin(k*x+h*y+p+phase) for k,h,a,p in spectrum(index))
        height+=z if index<3 else z*edge
    return height


def components(x,y,index):
    """同じ時計で動くすべての波の水平変位と鉛直変位を、余弦成分と正弦成分へ分解。"""
    first=np.zeros((*x.shape,3),dtype=x.dtype)
    second=np.zeros_like(first)
    for k,h,a,p in spectrum(index):
        angle=k*x+h*y+p
        lift=a*np.sin(angle)
        drop=a*np.cos(angle)
        first[:,:,2]+=lift
        second[:,:,2]+=drop
        for i,ratio in enumerate((k,h)):
            d=.37*ratio/math.hypot(k,h)
            first[:,:,i]-=d*drop
            second[:,:,i]+=d*lift
    if index>=3:
        edge=envelope(x,y)
        first*=edge[:,:,None]
        second*=edge[:,:,None]
    return first,second
