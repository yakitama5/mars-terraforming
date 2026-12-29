"""Blender背景CPUで、粒の一生に一度だけ発生する支持腕への衝突を焼く。"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from types import SimpleNamespace
import hashlib,json
from math import cos,sin,expm1
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path[:0]=[str(p) for p in (HERE,BASE/'v3',BASE,BASE/'assets/v6_retake_assets/reference/kit')]
import deluge,drizzle,spray,skirts
from deluge import ROOT,ARMS as TABLE
REF=ROOT/'previewJet15R'/'release.npz'
PAD=.002   # 露光中の直線補間と弾道、ヒンジ角の補間誤差を含む余裕(m)
STEPS=12
NAMES=('primary','secondary','rebound','incident')


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def rig():
    sc=bpy.context.scene
    root=sc.objects['Cube']
    w=spray.Firemain(sc,root)
    b=skirts.Rebound(SimpleNamespace(sc=sc,cape=SimpleNamespace(root=root),deluge=w))
    src=spray.OUTLETS[b.port,:3]
    t=b.bounds
    arc=(1.-np.exp(-.62*t))/.62
    v=(b.p-src)/arc[:,None]
    v[:,2]+=9.81*(t-arc)/(.62*arc)
    assert np.max(abs(spray.travel(src,v,t)[0]-b.p))<1.e-8
    b.source,b.surge=src,v
    return w,b


def raw(w,b,kind,f):
    """時刻fでの実弾道と、一生を通じて各コマの6頂点を含む半径の上限。"""
    if kind=='primary':
        p,v,r,t=drizzle.drops(spray,w,f,contacts=False)
        born=f-30*t
        power=drizzle.pressure(born+97)
        radius=w.size*power*spray.value_noise((born-66)/11)
        return p,v,r,t,born,w.period-t,radius,.62
    if kind=='secondary':
        p,v,r,t=drizzle.splinters(spray,w,f,contacts=False)
        born=f-30*t
        return p,v,r,t,born,1.-t,w.scatter[3]*drizzle.pressure(born+90),1.61
    assert kind=='rebound'
    t=np.mod(f/30.+b.epoch*b.period,b.period)
    v,wet=skirts.scud.pattern(b.p,b.v,t,f)
    v,spread=skirts.scud.ballistic(b,t,f,v)
    p,v=spray.travel(b.p,v,t,1.23)
    flux=skirts.smooth(f,253,288)*(1.-skirts.smooth(f,400,479))
    rate=np.clip((f-391-30*(t+b.bounds))/45.,0.,1.)
    intensity=(1.-rate**2*(3.-2.*rate))*.88+.12
    density=flux*intensity*spray.value_noise((p[:,2]-.016)*24.)*spray.value_noise((b.period-t)*21.)
    base=b.radius*b.landed*spread
    return p,v,base*density*wet,t,f-30*t,b.period-t,base,1.23


def inbound(b,f):
    # 同じ床粒の前周期にも遡る。入射時間は跳ね返りの周期を超える場合がある。
    t0=np.mod(f/30.+b.epoch*b.period+b.bounds,b.period)
    for cycle in range(1+int(np.max(b.bounds/b.period))):
        t=t0+cycle*b.period
        left=b.bounds-t
        p,v=spray.travel(b.source,b.surge,t)
        yield p,v,None,t,f+30*left,left,b.radius*b.landed,.62


def radius(kind,t):
    if kind=='primary':return 1.7+5.*np.exp(-3.2*t)
    if kind=='rebound':return 1.36+2.74*np.exp(-7.8*t)
    if kind=='secondary':return 1.81
    return 1.


class Arm:
    def __init__(self,data,j):
        self.j=j
        k=f'jaw{j}_'
        bind=data[k+'bind'].astype(float)
        self.xyz=bind[:3,3]
        self.inv=np.linalg.inv(bind[:3,:3])
        self.scale=np.linalg.svd(bind[:3,:3],compute_uv=False).min()
        self.frames=data['frames']
        self.angle=data[k+'rotation']
        self.stroke=data[k+'stroke']
        assert np.allclose(data[k+'direction'],[0,0,1],atol=1.e-5)
        self.names=data[k+'names'].tolist()
        self.trees=[]
        clouds=[]
        for index,name in enumerate(self.names):
            v=data[k+str(index)].astype(float)
            ids=data[k+str(index)+'_faces']
            self.trees.append(BVHTree.FromPolygons(v.tolist(),ids.tolist(),all_triangles=True))
            clouds.append(v)
            if index==1:clouds.append(v+[0,0,self.stroke.min()])
        v=np.vstack(clouds)
        self.lo,self.hi=v.min(0),v.max(0)
        self.reach=float(np.linalg.norm(v[:,:2],axis=1).max())

    def pose(self,f):
        return float(np.interp(f,self.frames,self.angle)),float(np.interp(f,self.frames,self.stroke))

    def near(self,x,y,z,angle,stroke):
        c,s=cos(angle),sin(angle)
        u,v=c*x+s*y,c*y-s*x
        best=1.e9
        for j,tree in enumerate(self.trees):
            pt=(u,v,z-stroke if j==1 else z)
            _,_,face,d=tree.find_nearest(pt,best)
            if d is not None and d<best:
                best=d
                result=(j,face)
        return best*self.scale,result


def ramp(u):
    # 五次の立ち上がりの一階・二階積分。遷移中の各コマは丸ごと区間内にある。
    return u**4*(2.5+u*(-3.+u)), u**5*(.5+u*(-.5+u/7.))


def contact(arm,point,velocity,accel,decay,limit,time,reach,duration,wind_time):
    # 1コマ内を距離の下限で枝刈り。必ず時間の早い側から再帰し、最初の接触を含む区間を残す。
    # 物体の最速点の移動距離と粒の最大移動距離を足す。速度の符号は弾道と共通。
    x,y,z=point
    vx,vy,vz=velocity
    ax,ay,az=accel
    u0=(time-144.)/18.
    if 144<=time<162:base_v,base_p=ramp(u0)
    def visit(a,b,depth):
        mid=(a+b)*.5
        dt=mid/30.
        arc=-expm1(-decay*dt)/decay
        fall=(dt-arc)/decay
        # vには既に積算した風速が入っている。風に抗力を二重に掛けない。
        drift=wind_time*(dt-arc)
        if time>=162:drift+=.5*dt*dt
        elif time>=144:
            drift+=.36*(ramp(u0+mid/18.)[1]-base_p-base_v*mid/18.)
        u=x+vx*arc+ax*drift
        v=y+vy*arc+ay*drift
        w=z+vz*arc+az*fall
        angle,drop=arm.pose(time+mid)
        d,pair=arm.near(u,v,w,angle,drop)
        delta=d-reach
        if delta>limit*(b-a)*.5:return None
        if depth==STEPS:return (time+a,*pair,delta)
        return visit(a,mid,depth+1) or visit(mid,b,depth+1)
    return visit(0.,duration,0)


def process(arms,w,b,kind,f,state,events):
    p,v,r,t,born,left,size,decay=state
    # 支持腕へ届かない高さと放出のない周期だけを先に除く。
    # わずかな露光期間も含めた局所伸長の上界。幅は描画用のフェードで小さくなる前。
    valid=(size>0)&(left>0)&(abs(p[:,2]-3.87)<.65+abs(v[:,2])/30.)
    if kind in ('rebound','incident'):
        valid&=(born<479)&(born+30*b.period>253)
    ix=np.flatnonzero(valid)
    if not len(ix):return
    pos,vel=p[ix],v[ix]
    lengths=np.linalg.norm(vel,axis=1)/30.+.032
    extent=size[ix]*radius(kind,np.maximum(0.,t[ix]-.25/30.))+PAD
    time=np.minimum(1.,np.maximum(.25,left[ix]*30.))
    speed=np.zeros(len(ix))
    wind=np.zeros_like(pos)
    if kind=='primary':
        # 水平加速度は風の積分で別に加算したため、抗力の成分と分ける。
        base=w.port[ix,:3]+w.noise[ix]*.072
        _,speed=drizzle.drift((born[ix]+97)/30.,(f+97)/30.,241./30.,18./30.)
        wind[:,:2]=1.302*base[:,:2]
    wind[:,2]=-9.81
    for arm in arms:
        angle,stroke=arm.pose(f)
        end,slide=arm.pose(f+1)
        moving=abs(end-angle)*arm.reach+abs(slide)
        local=(pos-arm.xyz)@arm.inv.T
        c,s=cos(angle),sin(angle)
        axes=local@np.array([[c,-s,0],[s,c,0],[0,0,1]])
        margin=((lengths+extent)/arm.scale+moving)[:,None]
        keep=np.flatnonzero(((axes>=arm.lo-margin)&(axes<=arm.hi+margin)).all(axis=1))
        if not len(keep):continue
        # 退避中の1コマ内の最大角速度を実補間からとる。
        if moving:
            times=np.arange(f,f+1.01,1./32.)
            slopes=lambda values: abs(np.diff(np.interp(times,arm.frames,values))).max()*32
            moving=slopes(arm.angle)*arm.reach+slopes(arm.stroke)
        velocities=vel[keep]@arm.inv.T
        accelerations=wind[keep]@arm.inv.T
        for k,u,a in zip(keep,velocities,accelerations):
            i=int(ix[k])
            birth=float(born[i])
            key=(i,round(birth,6))
            if key in events and events[key][2]<f:continue
            # 速度の余裕には重力と風。粗い外接箱の判定後、実三角形までの距離を使う。
            limit=lengths[k]+1.061*moving
            hit=contact(arm,local[k],u,a,decay,limit,f,extent[k],time[k],speed[k])
            if hit is not None:
                when,part,face,err=hit
                if key not in events or events[key][2]>when:
                    events[key]=[i,birth,when,arm.j,part,face,extent[k],err,NAMES.index(kind)]


def bake():
    assert not bpy.app.is_job_running('RENDER')
    w,b=rig()
    # 呼出し側で吸収を接続した後も、表を作る元の弾道を取得する。
    deluge.absorb=lambda kind,f,age,width:width
    with np.load(REF) as data:arms=[Arm(data,j) for j in range(4)]
    # 放出口そのものの重なりは別問題。最下端より低いことを全IDで確認する。
    lowest=min(a.xyz[2]+a.lo[2]/a.inv[2,2] for a in arms)
    starts=[w.port[:,2]+w.noise[:,2]*.072+6.7*w.size,
            w.scatter[0][:,2]+1.81*w.scatter[3], b.p[:,2]+4.10*1.17*b.radius,
            b.source[:,2]+b.radius]
    sources_z={k:float(z.max()) for k,z in zip(NAMES,starts)}
    assert max(sources_z.values())<lowest
    out={}
    for kind in NAMES:
        events={}
        interval=range(65,528) if kind in ('primary','secondary') else range(int(253-30*np.max(b.bounds+b.period)),479)
        for f in interval:
            states=inbound(b,f) if kind=='incident' else [raw(w,b,kind,f)]
            for state in states:process(arms,w,b,kind,f,state,events)
            if f%60==0:print('SOLVE',kind,f,len(events),flush=True)
        out[kind]=events
        print('HITS',kind,len(events),flush=True)
    direct=len(out['rebound'])
    out['rebound'].update(out['incident'])
    arrays={k:np.array(sorted(v.values()),float).reshape(-1,9) for k,v in out.items()}
    TABLE.parent.mkdir(exist_ok=True)
    np.savez_compressed(TABLE,**arrays)
    sources=[Path(m.__file__) for m in (drizzle,spray,skirts,deluge)]+[HERE/k for k in ('scud.py','wind_integral.py','deluge_bake.py')]
    audit=dict(source_top_m=sources_z,arm_bottom_m=float(lowest),direct_rebound=direct,geometry=sha(REF),table=sha(TABLE),inputs={p.name:sha(p) for p in sources},
               columns=['id','birth_F','first_F','jaw','part','face','bound_m','residual_m','stage'],
               stages=NAMES,parts=[a.names for a in arms],count={k:len(v) for k,v in arrays.items()})
    TABLE.with_suffix('.json').write_text(json.dumps(audit,indent=1))
    print('BAKED',audit['count'],flush=True)


if __name__=='__main__':bake()
