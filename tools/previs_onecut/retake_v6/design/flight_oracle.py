"""鉛直軌道を既存の時間刻みを使わず再計算。自由燃焼の解析解は Claude Code (Opus 5.6)。"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'master'))
from timeline import OUT, ascent, read, dump, sha
from math import fsum, log1p

def free_coast(t, m0, flow, thrust, g):
    """燃焼中の鉛直ロケット(空気抵抗なし、g一定)の (高さ, 速度, 加速度) を解析解で返す。

    x = flow*t/m0, A = thrust/m0 として
      a = A/(1-x) - g
      v = -(thrust/flow)*ln(1-x) - g*t
      h = (thrust*m0/flow**2)*((1-x)*ln(1-x) + x) - g*t**2/2
    地面の拘束は扱わないため、推力 < 重量なら高さは負になる。
    """
    # 任意時刻 t0 で高さ h0、速度 v0 を渡す場合: 運動は残り質量だけで決まるので、
    #   dh, dv, a = free_coast(t - t0, m0 - flow*t0, flow, thrust, g)
    #   h = h0 + v0*(t - t0) + dh,  v = v0 + dv,  a はそのまま
    # とする(m0 は t=0 の質量、t >= t0)。
    if m0 <= 0 or flow < 0 or t < 0 or flow * t >= m0:
        raise ValueError("m0 > 0, flow >= 0, t >= 0, flow*t < m0 が必要")
    x = flow * t / m0
    A = thrust / m0
    a0 = (thrust - m0 * g) / m0  # 初期加速度
    # 質量減少による補正: p = -ln(1-x)/x - 1,  q = ((1-x)*ln(1-x) + x)/x**2 - 1/2
    if x < 0.2:  # 桁落ちを避けて級数で計算(flow=0 や t=0 も可)
        p = fsum(x**k / (k + 1) for k in range(1, 26))
        q = fsum(x**k / ((k + 1) * (k + 2)) for k in range(1, 26))
    else:
        p = -log1p(-x) / x - 1
        q = ((1 - x) * log1p(-x) + x) / x**2 - 0.5
    return t**2 * (a0 / 2 + A * q), t * (a0 + A * p), a0 + A * x / (1 - x)


X, W = np.polynomial.legendre.leggauss(16)

def held(t):
    """ガイド抵抗の変わる2区間だけガウス積分する。"""
    m, b, g, thrust = ascent.WEIGHT, ascent.BURN, ascent.G, ascent.THRUST
    y, v = 0., 0.
    for start, end in [(0.,.33), (.33,.69)]:
        if t<=start:break
        scale=(min(t,end)-start)*.5
        x=start+scale*(1.+X)
        u=(x-start)/(end-start)
        w=u**3*(10+u*(6*u-15))
        a = .07*g*w if start==0. else .07*g+(thrust/(m-b*x)-1.07*g)*w
        y += scale*(W @ ((t-x)*a))
        v += scale*(W @ a)
    return y,v

def verify(take):
    rail=OUT/'scene05'/take/'qa/rail.json'
    beacon=read(rail)['surveyed_beacon'][2]
    begin=.69
    y0,v0=held(begin)
    def flight(t):
        if t<begin:return held(t)
        h,v,_=free_coast(t-begin,ascent.WEIGHT-ascent.BURN*begin,ascent.BURN,ascent.THRUST,ascent.G)
        return y0+v0*(t-begin)+h, v0+v
    left,right=0.,15.
    for _ in range(60):
        mid=(left+right)/2
        if flight(mid)[0]<beacon:left=mid
        else:right=mid
    rows=[]
    errors=[]
    for tick in range((ascent.END-ascent.RELEASE)*8+1):
        t=tick/240
        f=ascent.RELEASE+tick/8
        y,v=flight(t)
        y1,v1,_=ascent.state(f)
        errors.append([abs(y-y1),abs(v-v1)])
        if tick%240==0:rows.append(dict(t=t,f=f,height_m=y,speed_m_s=v))
    worst=np.max(errors,axis=0)
    gap=abs(right-ascent.solve(beacon)['seconds'])
    assert max(worst)<1e-6 and gap<1e-7
    result=dict(rail=sha(rail),beacon=beacon,seconds=right,frame=ascent.RELEASE+right*30,
        step_seconds_error=gap,observations=len(errors),max_height_m=worst[0],max_speed_m_s=worst[1],path=rows)
    dump(OUT/'scene05/integration'/('oracle-'+take+'.json'),result)
    print(take,len(errors),worst,right,gap)

if __name__=='__main__':verify(sys.argv[1])
