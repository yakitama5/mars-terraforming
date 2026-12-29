"""2本の散水扇の下流。飛行中の風で流し、膜が裂ける時刻から粒子と飛沫を引き継ぐ。"""
from functools import lru_cache
import numpy as np
if __package__:
    from .landing import landing
else:
    from landing import landing

G=9.81
FPS=30.
START=88
END=410
K=.69
PORTS=(4,6)
# 元の散水管。軸速度のうち4番の高さ成分だけは従来の散水扇と同じ補正を行う。
NOZZLE=np.array([[-8.76,1.73,.944,-1.41,5.41,9.36],[-5.1,7.45,.93,4.74,2.88,4.89]])
PHASE=np.random.default_rng(11987).uniform(0.,6.28,10)[list(PORTS)]
SAMPLES=4608


def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*t*(10.+t*(-15.+6.*t))


def transition(f):
    return float(smooth((f-START)/23.)*smooth((END-f)/51.))


def pressure(n):
    return smooth((n-163.)/28.)*(1.-.299*smooth((n-254.)/64.))*(1.-smooth((n-458.)/100.))


def air(born,age):
    """噴射後の横風の加速度を飛行した区間だけ二階積分。時刻は秒、立ち上がりは21コマ。"""
    duration=21./FPS
    def primitives(x):
        u=np.clip(x,0.,1.)
        z=np.maximum(x-1.,0.)
        i=u**4*(2.5+u*(-3.+u))+z
        j=u**5*(.5+u*(-.5+u/7.))+.5*z*(1.+z)
        return i,j
    t=(born-241./FPS)/duration
    i,j=primitives(t)
    a,b=primitives(t+age/duration)
    change=duration*(a-i)
    shift=duration**2*(b-j-i*age/duration)
    return shift,change


def nozzle(slot,w,born):
    """同じ放出時刻・扇内の位置には、噴射中の圧力と横方向の波を共通に適用する。"""
    front=slot==1
    phi=PHASE[slot]
    q=pressure(FPS*born)
    k=1.-.717*front
    fringe=np.sin(w*11.86+born*12.3+phi)
    tear=np.cos(w*34.41-born*22.54+phi)*np.sin(w*19.1+born*40.51)
    tendril=np.sin(w*5.1+phi+born*17.52)
    waves=fringe*.61+tear*.33+tendril*.71
    plume=NOZZLE[slot,3:]
    cross=np.stack([plume[...,1],-plume[...,0],np.zeros_like(plume[...,0])],axis=-1)
    cross/=np.linalg.norm(cross,axis=-1)[...,None]
    plume[...,2]*=np.where(front,1.,.834)
    fan=(w*(1.553+.217*fringe)+.136*tear)*(1.-.744*front)
    amp=(.16+.84*q)*(1.+k*(.057*waves-.096*w*w))
    velocity=plume*amp[...,None]+cross*fan[...,None]
    return NOZZLE[slot,:3],velocity,cross,q,waves


def travel(p,v,born,t,drag=K):
    dt=t[...,None]
    a=-np.expm1(-drag*dt)/drag
    x=p+v*a
    u=v*np.exp(-drag*dt)
    x[...,2]-=(G/drag)*(dt-a)[...,0]
    u[...,2]-=G*a[...,0]
    shift,speed=air(born,t)
    x[...,:2]+=p[...,:2]*(.024*t*t+.728*shift)[...,None]
    u[...,:2]+=p[...,:2]*(.048*t+.728*speed)[...,None]
    return x,u


def split(slot,w,born,age):
    """左右の縁から内側へ液柱がほどける。最大圧力の変化を受ける前に消えない。"""
    launch=PHASE[slot]+born*11.3
    ripple=.54*np.sin(9.7*w+launch)+.30*np.cos(19.5*w-1.13*launch)+.16*np.sin(34.2*w+1.68*launch)
    front=slot==1
    wind=smooth(((born+age)*FPS-144.-97.)/21.)
    end=np.where(front,.688,.935)-w*w*np.where(front,.145,.264)
    end+=np.where(front,.153,.221)*ripple
    return end*(1.-.37*wind)


def sheet(f,old):
    """在来10口のうち二口だけを更新。圧力噴流の上流は残し、下流の膜を幅方向に破断。"""
    p=old.reshape(10,121,27,3).copy()
    coverage=np.ones(p.shape[:-1])
    weight=transition(f)
    if not weight:return old,coverage.ravel()
    slot,t,w=np.meshgrid(np.arange(2),np.linspace(0.,1.764,121),np.linspace(-1.,1.,27),indexing='ij')
    born=(f+97.)/FPS-t
    b,v,cross,q,wave=nozzle(slot,w,born)
    x,_=travel(b,v,born,t)
    width=(.015+.091*t)*wave*(1.-.58*slot)*smooth(t/.19)
    x+=cross*width[...,None]
    end=split(slot,w,born,t)
    wet=smooth((end+.162-t)/.291)*smooth((x[...,2]-.195)/.53)
    wet*=smooth((q-.15)/.54)*smooth((np.linalg.norm(x[...,:2],axis=-1)-7.537)*1.72)
    # 上流の輪郭と既存の管から出る細流は保持。形を変える部分は同じ弾道に乗せる。
    region=list(PORTS)
    match=smooth((t-.163)/.301)*weight
    x[...,2]=np.maximum(.023,x[...,2])
    # 時間の境では、従来の膜が放水前や末端で完全に閉じた断面を開かない。
    span=np.linalg.norm(np.ptp(p[region],axis=2),axis=2)
    match*=smooth(span[...,None]/.124)
    p[region]+=match[...,None]*(x-p[region])
    coverage[region]=1.-weight*(1.-wet)
    return p.reshape(-1,3),coverage.ravel()


@lru_cache(None)
def streams():
    rng=np.random.default_rng(5195039)
    m=2*SAMPLES
    slot=np.repeat(np.arange(2),SAMPLES)
    angle=rng.uniform(-np.pi,np.pi,m)
    return dict(slot=slot,lane=rng.uniform(-1.,1.,m),phase=rng.random(m),
         period=rng.uniform(2.39,2.97,m),noise=rng.normal(size=(m,3)),offset=rng.uniform(-1.,1.,(m,3)),
         size=rng.random(m),angle=angle,spread=rng.random(m),bounce=rng.random(m),tear=rng.random(m))


def drops(f):
    """薄膜と同じ上流から水滴を送り、床に着いた滴を同じ着水点から減衰して跳ね返す。"""
    r=streams()
    j,w=r['slot'],r['lane']
    n=(f+97.)/FPS
    age=np.mod(n+r['phase']*r['period'],r['period'])
    born=n-age
    src,initial,cross,q,waves=nozzle(j,w,born)
    # 口径と流速のばらつきは固定した粒の生涯で一定。粒番号を時刻ごとに引き直さない。
    src+=.029*r['offset']
    initial+=r['noise']*(.067+.176*r['tear'])[:,None]
    tdown,impact=landing(src[:,2],initial[:,2],K)
    hit=age>=tdown
    landing_point,arrival=travel(src,initial,born,tdown)
    p,v=travel(src,initial,born,age)
    p[hit],v[hit]=landing_point[hit],arrival[hit]
    # 着水時の水平方向の慣性を残し、速度と滴の大きさを同時に下げて微小な跳ねを描く。
    dt=np.maximum(age-tdown,0.)
    tangent=np.column_stack([np.cos(r['angle']),np.sin(r['angle'])])
    rebound=.099+.384*r['bounce']**1.52
    carry=.31+.296*r['spread']
    splash=v.copy()
    splash[:,2]=-impact*rebound
    splash[:,:2]=v[:,:2]*carry[:,None]+tangent*((.10+.412*r['spread'])*(-impact))[:,None]
    available=.787*np.linalg.norm(v,axis=1)
    ratio=np.minimum(1.,available/np.maximum(.0001,np.linalg.norm(splash,axis=1)))
    splash*=ratio[:,None]
    a=-np.expm1(-1.44*dt)/1.44
    p+=splash*a[:,None]
    p[:,2]-=G*(dt-a)/1.44
    bounce_velocity=splash*np.exp(-1.44*dt[:,None])
    bounce_velocity[:,2]-=G*a
    v[hit]=bounce_velocity[hit]
    start=split(j,w,born,age)-.214-.164*r['tear']
    size=(.0036+.0151*r['size']**2.3)*q
    radius=size*smooth((age-start)/.205)*smooth((q-.093)/.71)
    radius*=np.where(hit,.644*np.exp(-2.61*dt),1.)
    radius*=transition(f)*smooth((p[:,2]-.031)/.071)
    # 支持部材との交差は別の掃引検査。ここでは排炎孔と床を越える前に消す。
    radius*=smooth((np.linalg.norm(p[:,:2],axis=1)-7.29)*2.43)
    stretch=np.where(hit,1.15+.39*r['spread'],1.31+.81*r['tear'])
    extent=radius*stretch+np.abs(v[:,2])*(.25/FPS)
    radius[p[:,2]<=extent+.001]=0.
    radius[age>=r['period']-.03]=0.
    return dict(p=p,v=v,r=radius,ratio=stretch,age=age,port=np.where(j==0,4,6),hit=hit,
                origin=src,landing_point=landing_point,time=tdown,impact=impact,rebound=splash,pressure=q)
