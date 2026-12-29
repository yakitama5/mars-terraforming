"""6番。放出時刻の近い水塊を束ね、線で結ばず着水まで運ぶ。"""
from functools import lru_cache
from pathlib import Path
import numpy as np
from spray21 import flow, clearance

OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/torrent39'
LANES,PACKETS=56,152
COUNT=LANES*PACKETS
START,END=88,490


@lru_cache(None)
def supply():
    rng=np.random.default_rng(3906)
    lane=np.repeat(np.arange(LANES),PACKETS)
    def group(a,b):
        return rng.uniform(a,b,LANES)[lane]
    def particle():
        return rng.random(COUNT)
    phase=group(-np.pi,np.pi)
    # 各束を等間隔にしない。時間のわずかにずれた同じ水が、同じ流路をたどる。
    period=group(2.14,2.47)
    start=period*((np.arange(COUNT)%PACKETS+particle()*.77)/PACKETS+group(0.,1.))
    outer=group(0.,1.)**1.4
    return dict(phase=phase,start=start,period=period,
        offset=group(-1.,1.),outer=outer,fan=group(-1.,1.),
        fuzz=rng.normal(size=(COUNT,3))*(.018+.15*outer[:,None]**2),
        thickness=group(.72,1.16),scatter=particle(),size=particle(),
        angle=particle()*2*np.pi,lift=particle(),drift=particle())


def drops(f):
    r=supply()
    age=np.mod((f+97.)/30.+r['start'],r['period'])
    born=(f+97.)/30.-age
    phase,outer=r['phase'],r['outer']
    # 中心流と外側の細い房で開きと速度を変える。放出後は角度を再抽選しない。
    q=flow.pressure(born*30.)
    src=np.tile(flow.NOZZLE[1,:3],(COUNT,1))
    axis=flow.NOZZLE[1,3:]
    side=np.array([axis[1],-axis[0],0.])/np.linalg.norm(axis[:2])
    src+=side*(.054*r['fan'])[:,None]
    src[:,2]+=.04*r['offset']
    swell=.018*np.sin(born*12.3)+.024*np.sin(born*9.17+phase)
    spread=r['fan']*(.28+.92*outer)+.142*np.sin(phase+born*13.6)
    v0=axis*((.16+.84*q)*(1.+swell-.063*outer))[:,None]+side*spread[:,None]+r['fuzz']
    v0[:,2]+=(.17+.84*outer)*r['offset']+.13*np.cos(born*14.1+phase)
    down,impact=flow.landing(src[:,2],v0[:,2],flow.K)
    land,arrival=flow.travel(src,v0,born,down)
    hit=age>=down
    dt=np.maximum(age-down,0.)
    p,v=flow.travel(src,v0,born,np.minimum(age,down))
    angle=r['angle']
    kick=np.column_stack((np.cos(angle),np.sin(angle)))
    splash=arrival.copy()
    splash[:,:2]*=(.24+.32*r['drift'])[:,None]
    splash[:,:2]+=kick*((.13+.49*r['scatter'])*-impact)[:,None]
    splash[:,2]=(.155+.42*r['lift']**1.8)*-impact
    speed=np.linalg.norm(splash,axis=1)
    splash*=np.minimum(1.,.78*np.linalg.norm(arrival,axis=1)/speed)[:,None]
    drag=1.92
    a=-np.expm1(-drag*dt)/drag
    p+=splash*a[:,None]
    p[:,2]-=flow.G*(dt-a)/drag
    v[hit]=splash[hit]*np.exp(-drag*dt[hit,None])
    v[:,2]-=flow.G*a
    # 連続芯から小さな飛沫へ。衝突後は低い泡群と高く細い跳ねを分ける。
    S=flow.smooth
    breakup=S((age-.18+.18*outer)/.57)
    pulse=.90+.17*np.sin(phase+born*25.)+.10*np.sin(phase*2.-born*42.)
    core=(.018+.027*(1.-outer))*pulse*r['thickness']
    bead=.005+.021*r['size']**1.8
    foam=(.020+.033*r['size']**1.47)*(1.-.46*r['lift']**2)*np.exp(-2.12*dt)
    radius=np.where(hit,foam,core*(1.-breakup)+bead*breakup)
    ratio=np.where(hit,1.05+.57*r['lift'],1.76+.73*(1.-breakup)+.62*r['size'])
    radius*=np.sqrt(q)*S((q-.1)/.58)*S((f-START)/12.)*S((END-f)/39.)*S(age/.045)
    radius*=S((r['period']-age)/.07)*S((np.linalg.norm(p[:,:2],axis=1)-7.32)/.32)
    extent=radius*ratio+abs(v[:,2])/120.
    radius*=S((p[:,2]-extent-.003)/.04)
    return dict(p=p,v=v,r=radius,ratio=ratio,age=age,port=np.full(COUNT,6),hit=hit,
                origin=src,landing_point=land,time=down,impact=impact,rebound=splash,pressure=q)


@lru_cache(None)
def table():
    with np.load(OUT/'mask.npz') as data:
        return dict(data)


def sample(f):
    d=drops(f)
    t=table()
    key=clearance.signature(d)
    assert t['signatures'][f-START]==key, f
    d['r']*=np.unpackbits(t['visible'][f-START],count=COUNT)
    return d,key
