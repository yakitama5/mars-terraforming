"""第一点火から月面への共通時計。Fはシーン内1始まり、t=0は機体の初動。"""
from math import floor
from functools import lru_cache
from pathlib import Path
import json

FPS = 30
ENGINE = 144
FULL = 288
ZERO = 336
RELEASE = 345
END = 747
DELTA = END-263
OFFSET = 1933
THRUST = 7653854 * 4.4482216152605
WEIGHT = 2938000.
BURN = 12900.
G = 9.81
HZ = 2400

def smooth(x,a,b):
    u=min(1.,max(0.,(x-a)/(b-a)))
    return u*u*u*(10.+u*(-15.+6.*u))

def chamber(f):
    # 中央、対角の2基ずつ。噴射の明滅は力には加算しない。
    return sum(smooth(f,ENGINE+d,FULL-12+d) for d in (0,6,6,12,12))/5.

def acceleration(t):
    mass=WEIGHT-BURN*t
    free=THRUST/mass-G
    # 解放用の抵抗を含む短い立ち上がり。t=0.33sで荷重1.07g。
    if t<=0:return 0.
    if t<.33:return .07*G*smooth(t,0,.33)
    return .07*G+(free-.07*G)*smooth(t,.33,.69)

@lru_cache(None)
def states(rate):
    h=1./rate
    y=v=0.
    path=[(y,v)]
    for i in range(rate*16):
        a=acceleration((i+.5)*h)
        y+=v*h+.5*a*h*h
        v+=a*h
        path.append((y,v))
    return path

def state(f,rate=HZ):
    t=max(0.,(f-RELEASE)/FPS)
    step=t*rate
    base=floor(step)
    dt=(step-base)/rate
    y,v=states(rate)[base]
    a=acceleration(t)
    return y+v*dt+.5*dt*dt*a, v+dt*a, a

def height(f):
    return state(f)[0]

def solve(height_m):
    lo,hi=RELEASE,RELEASE+15*FPS
    for _ in range(55):
        mid=(lo+hi)*.5
        if height(mid)<height_m:lo=mid
        else:hi=mid
    return dict(height_m=height_m,clock_F=hi,seconds=(hi-RELEASE)/FPS)

def trajectory(top):
    rows=[]
    for step in range(8*(ENGINE-1),8*(END+16)+1):
        f=step/8
        t=(f-RELEASE)/FPS
        y,v,a=state(f)
        rows.append([f,OFFSET+f,t,chamber(f),WEIGHT-BURN*max(t,0),y,v,a])
    error=max(abs(height(f)-state(f,HZ*2)[0]) for f in range(RELEASE,END+1))
    assert 1.15<THRUST/(WEIGHT*G)<1.2
    assert error<1e-5 and height(RELEASE)==0
    assert abs(acceleration(.33)/G-.07)<1e-10
    assert all(r[5]<s[5] for r,s in zip(rows,rows[1:]) if s[0]>RELEASE)
    return dict(first=ENGINE,confirmed=FULL,range_zero=ZERO,release=RELEASE,tail=END,
       thrust_N=THRUST,gravity=G,model_mass_at_release_kg=WEIGHT,flow_kg_s=BURN,
       twr=THRUST/(WEIGHT*G),free_a=THRUST/WEIGHT-G,step_hz=HZ,half_step_max_error_m=error,
       limits='1D guided ascent; thrust constant after release, no pitch, drag, or lateral drift',
       crossings=[solve(z) for z in (1.,10.,30.,60.,100.,110.54,top)],
       columns=['frame','global','seconds_since_motion','chamber_fraction','kg_from_release','m','m/s','m/s2'],rows=rows)

if __name__=='__main__':
    result=trajectory(120.)
    print({k:v for k,v in result.items() if k!='rows'})
    for t in (0,.33,.69,1,2,3,5,7,9,11,12,13.4):print(t,state(RELEASE+FPS*t))
