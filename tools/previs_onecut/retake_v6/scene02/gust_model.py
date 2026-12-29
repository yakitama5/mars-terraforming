"""I01j。風が稈を伝わる時間、接地した枝の回転、芒の残振動。寸法 mm。"""
import numpy as np
from stem_model import BRANCH,DIST,UP,SIDE,SCALE,BASE,OUT as PRIOR,unit,K,read,distance,dot,ring,path,ANCHOR
from bedding import clearance
OUT=BASE/'branch07'
OUT.mkdir(exist_ok=True)
WIDTH=np.array([.54,.32,.32,.32,2.83,2.83,2.83,.54,.54,.54])
cache=np.load(PRIOR/'grains.npz')
ROOT=cache['root']
REF=cache['xyz']
FRAMES=cache['frames']
BODY=cache['targets'][:,:288]*1000
FAN=np.arange(49)
Q=BRANCH/DIST[-1]
NODE=np.searchsorted(DIST,BRANCH)-1
PART=(BRANCH-DIST[NODE])/np.diff(DIST)[NODE]
PICK=np.array([391,397,421,437,451,470,498,522,536,*range(538,546)])
TARGET=np.unique(np.r_[np.arange(369.,536.,1.),536.,536.5,537.,537.5,FRAMES])
TAKE=TARGET.copy()
TAKE[TARGET==538.5]=538.55157470703125
PHASE=FAN*2.3999632

def ease(u):
    v=np.clip(u,0.,1.)
    return v*v*(3-2*v)

def gust(t):
    a=t-451.
    return np.stack((-.72*np.cos(.101*a)+.23*np.cos(.19*a+.15),.67*np.sin(.095*a+.47)+.26*np.cos(.137*a)),axis=-1)*np.array([.027,.016])*SCALE[:2]

def rotation(axis):
    y=unit(np.cross(SIDE,axis))
    x=np.cross(y,axis)
    return np.stack([x,y,axis],axis=-2)

def skeleton(t,layout=False):
    body=BODY[max(0,np.searchsorted(FRAMES,t))].copy()
    base=body[210:216].mean(0)
    axis=unit(body[282:288].mean(0)-base)
    s=DIST[:-1]/DIST[-1]
    bend=gust(t-1.8*s)*((1.64+1.27*s)*(1-ease((t-538.5)/2.8)))[:,None]
    u=np.maximum(0,t-542.78-.32*s)
    wave=ease((t-538.55)/.32)*(1-ease((t-538.9)/.74))
    if not layout:bend+=wave*np.array([-.119,.068])
    curve=(s-.51)*.085*np.sin(3.1*u)*np.exp(-.94*u)
    axes=unit(axis+np.column_stack((bend,curve)))
    core=np.vstack([base,base+np.cumsum(np.diff(DIST)[:,None]*axes,axis=0)])
    centers=core[NODE]+(core[NODE+1]-core[NODE])*PART[:,None]
    arm=body[210:].reshape(13,6,3)
    radius=arm-arm.mean(1,keepdims=True)
    normals=unit(np.gradient(core,axis=0))
    body[210:]=(core[:,None]+radius@rotation(axis).T@rotation(normals)).reshape(-1,3)
    return body,centers,rotation(axes[NODE])

def lag(t,j,reach,layout=False):
    # 籾の荷重で低い枝が先に撓み、上向きの枝ほど遅れて追随。
    h=np.clip(reach[:,1]/65,0,1)
    u=np.maximum(0.,t-542.66-(.34 if layout else .45)*h-.11*Q[j])
    wind=.030*np.sin(.179*(t-451)-3*Q[j]+.53*np.sin(PHASE[j]))*(1.-ease((t-538)/2))
    swing=(.042 if layout else .134)*np.sin((4.4+.7*np.sin(PHASE[j]))*u)*np.exp(-1.15*u)
    impact=(.043 if layout else .067)*np.sin((t-538.55-.27*Q[j])*3)*ease((t-538.55)/.4)*(1-ease((t-539.1)/1.25))
    if layout:return wind+impact+swing
    # 接近する7本は隣の小穂からの拘束を受ける。
    soft=np.isin(j,[7,9,12,13,14,20,21])
    return wind+impact+swing*np.where(soft,.37,1.)

def matrices(t,parts,j,s,layout=False):
    body,c,base=s
    p=parts[:,0,1]-parts[:,0,0]
    a=lag(t,j,p,layout)
    y=np.cross(UP,p)
    y=unit(y)
    x=np.cross(y,UP)
    local=np.stack((x,y,np.tile(UP,(len(p),1))),1)
    cs=np.cos(a)[:,None]
    sn=np.sin(a)[:,None]
    mat=local.transpose(0,2,1)@np.stack([x*cs-UP*sn,y,UP*cs+x*sn],1)@base[j]
    return c[j],mat

def transform(t,parts,j,s,layout=False):
    c,m=matrices(t,parts,j,s,layout)
    q=(parts-parts[:,:1,:1]).reshape(len(j),20,3)@m
    q=q.reshape(-1,10,2,3)+c[:,None,None]
    # 芒は元の長さを保って支点を回る。
    v=q[:,7:,1]-q[:,7:,0]
    u=np.maximum(0.,t-542.72-.24*Q[j,None])
    a=.021*np.sin(.22*t+PHASE[j,None]+np.arange(3))*(1-ease((t-538.)/3))
    a+=.057*np.sin(u*(5.1+np.arange(3)))*np.exp(-1.32*u)
    d=m[:,None,0]*a[...,None]
    q[:,7:,1]=q[:,7:,0]+unit(unit(v)+d)*np.linalg.norm(v,axis=2,keepdims=True)
    if t>=542.75:
        v=q[:,7:,1]-q[:,7:,0]
        floor=clearance(q[:,7:,1].reshape(-1,3)*.001+ROOT).reshape(-1,3)*1000
        z=v[:,:,2]+np.maximum(0,.42-floor)
        q[:,7:,1]=q[:,7:,0]+unit(v*[1,1,0])*np.sqrt(np.maximum(0,dot(v,v)-z*z))[...,None]+z[...,None]*UP
    return q

def candidate(t,rng):
    a=rng.uniform(-.25,np.pi+.25)
    radial=np.array([np.cos(a),np.sin(a),0.])
    lateral=np.cross(UP,radial)
    root=t*UP
    extent=1.-.28*(t/DIST[-1])**4
    branch=radial*rng.uniform(21.,69.)*extent+UP*rng.uniform(9.,38.)
    nodes=root+ANCHOR[:,None]*branch
    flare=np.array([-1.,0.,1.])*rng.choice([-1.,1.])
    hub=nodes+radial*np.array([7.,12.,6.])[:,None]+flare[:,None]*lateral*8+UP*rng.uniform(1.,6.,(3,1))
    axes=unit(UP+radial*rng.uniform(.12,.52)+lateral*flare[:,None]*.17)
    tips=hub+rng.uniform(14.,23.,(3,1))*axes
    tails=tips+unit(axes+rng.normal(0,.055,(3,3)))*rng.uniform(19.,58.,(3,1))
    return np.stack((np.vstack([root,nodes,hub,tips]),np.vstack([root+branch,hub,tips,tails])),axis=1)

def build():
    rng=np.random.default_rng(765)
    times=[395.5,419.5,451,470,498,522,538,539.125,540,541,542.5,543.,543.25,543.625,544.,544.375,545.,546.]
    states=[skeleton(t,True)for t in times]
    out=[]
    history=[[]for t in times]
    x,y=np.triu_indices(10,1)
    match=~(((x==0)&(y<=3))|((x>0)&(y==x+3)))
    x,y=x[match],y[match]
    for n in range(48,-1,-1):
        b=BRANCH[n]
        for trial in range(300):
            bank=np.array([candidate(b,rng)for _ in range(160)])
            keep=(bank[:,:7,:,1].min(2)-WIDTH[:7]>-10).all(1)&(bank[:,7:,:,1].min((1,2))>-17)
            bank=bank[keep]
            d=distance(bank[:,x,0],bank[:,x,1],bank[:,y,0],bank[:,y,1])
            bank=bank[(d>WIDTH[x]+WIDTH[y]+.38).all(1)]
            for h,(t,state) in enumerate(zip(times,states)):
                if not len(bank):break
                q=transform(t,bank,np.full(len(bank),n),state,True)
                valid=np.ones(len(q),bool)
                if t>=543.:
                    low=clearance(q[:,:7].reshape(-1,3)*.001+ROOT).reshape(-1,7,2).min(2)*1000
                    valid&=(low>WIDTH[:7]+.4).all(1)
                if n<48:
                    last=np.array(history[h][-22:]).reshape(-1,2,3)
                    a=q.reshape(-1,2,3)
                    l=last.min(1);r=last.max(1)
                    i,j=np.where(np.all((a.min(1)[:,None]-8<r)&(a.max(1)[:,None]+8>l),2))
                    d=distance(a[i,0],a[i,1],last[j,0],last[j,1])
                    valid[i[d<WIDTH[i%10]+WIDTH[j%10]+.5]//10]=False
                bank=bank[valid]
            if len(bank):
                choose=bank[0]
                if n in (15,28,38):
                    choose=bank[bank[:,7:,1,1].min(1).argmin()]
                for h,(t,state) in enumerate(zip(times,states)):
                    history[h].append(transform(t,choose[None],np.array([n]),state,True)[0])
                out.append(choose)
                print(n,trial,len(bank),flush=True)
                break
        else:raise ValueError(n)
    return np.array(out[::-1])




def samples():
    fan=np.load(OUT/'fan.npy')
    fan[:,:,:,:2]*=np.array([1.21,1.12])
    local=fan-fan[:,:1,:1]
    rachis=ring(path(local[:,0],[0,.68,1]),[.51,.4,.29],6).reshape(49,18,3)
    glumes=ring(path(local[:,4:7],[0,.24,.52,.78,1]),[.35,2.16,2.80,2.12,.35],9).reshape(49,3,45,3)
    tails=ring(local[:,7:],[.49,.13],5).reshape(49,3,10,3)
    sprig=np.concatenate((rachis,np.concatenate((glumes,tails),2).reshape(49,-1,3)),1)
    wire=ring(path(local[:,1:4],np.linspace(0,1,5)),np.linspace(.30,.21,5),5).reshape(49,75,3)
    for t in TARGET:
        s=skeleton(t)
        c,m=matrices(t,fan,FAN,s)
        p=np.vstack([s[0],(sprig@m+c[:,None]).reshape(-1,3),(wire@m+c[:,None]).reshape(-1,3)])
        tip=transform(t,fan,FAN,s)[:,7:,1].reshape(-1,3)
        p[K[:,50:]]+=(tip-p[K[:,50:]].mean(1))[:,None]
        yield p*.001

def export():
    xyz=np.array(list(samples()))
    np.savez(OUT/'grains.npz',targets=xyz,initial=xyz[0],frames=TAKE,root=ROOT,xyz=REF)
    for t,p in zip(TARGET,xyz):
        if t>=542.75 and not t%.25:print(t,clearance(p[288:]+ROOT).min()*1000)

if __name__=='__main__':
    import sys
    fan=build()
    if '--verify' in sys.argv:
        assert np.array_equal(fan,np.load(OUT/'fan.npy'))
        assert np.array_equal(np.array(list(samples())),np.load(OUT/'grains.npz')['targets'])
    else:
        np.save(OUT/'fan.npy',fan)
        export()
