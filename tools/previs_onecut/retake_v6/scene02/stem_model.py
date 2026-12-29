"""I01i 主穂を稈、枝、籾、芒の寸法と干渉を保つ節構造として組む。単位はmm。"""
import numpy as np
from grains import BASE,EARTH,read,SCALE,unit,K,IDX
OUT=BASE/'branch06'
UP=np.array([0.,0.,1.])
SIDE=np.array([.51503807,.85716730,0])
REF=np.load(EARTH/'stem.npz')['xyz']*SCALE*1000
CENTER=REF[:288].reshape(48,6,3).mean(1)
LENGTH=np.linalg.norm(np.diff(CENTER,axis=0),axis=1)
DIST=np.r_[0.,np.cumsum(LENGTH[35:])]
BRANCH=np.linspace(6.,DIST[-1]-4,49)
ANCHOR=np.array([.46,.66,.68+.32*.53])
RADIUS=np.array([.53,.31,.31,.31,2.42,2.42,2.42,.38,.38,.38])


def dot(a,b):return np.sum(a*b,axis=-1)


def distance(a,b,c,d):
    u,v,r=b-a,d-c,a-c
    x,y,z=dot(u,u),dot(u,v),dot(v,v)
    e,f=dot(u,r),dot(v,r)
    s=np.clip((f*y-e*z)/np.maximum(1.e-12,x*z-y*y),0.,1.)
    t=np.clip((s*y+f)/z,0.,1.)
    s=np.clip((y*t-e)/x,0.,1.)
    t=np.clip((s*y+f)/z,0.,1.)
    return np.linalg.norm(r+s[...,None]*u-t[...,None]*v,axis=-1)


def test(items):
    p=items.reshape(-1,2,3)
    ids=np.arange(len(p))
    k=ids%10
    r=RADIUS[k]
    i,j=np.triu_indices(len(p),1)
    own=i//10==j//10
    join=own&(((k[i]==0)&(k[j]<4))|((k[i]>=1)&(k[j]-k[i]==3)))
    ii,jj=i[~join],j[~join]
    return distance(p[ii,0],p[ii,1],p[jj,0],p[jj,1])-r[ii]-r[jj],ii,jj


def candidate(t,rng):
    # 最初に分かれた枝から3粒を互い違いに張り出し、芒の向きは穂先が近いほど縦に寄せる。
    a=rng.uniform(-.61,np.pi+.61)
    radial=np.array([np.cos(a),np.sin(a),0.])
    lateral=np.cross(UP,radial)
    root=t*UP
    extent=1.-.27*(t/DIST[-1])**4
    branch=radial*rng.uniform(18.,41.)*extent+UP*rng.uniform(13.,34.)
    nodes=root+ANCHOR[:,None]*branch
    side=rng.choice([-1.,1.])
    flare=np.array([-1,0,1.])*side
    hub=nodes+radial[:,None].T*np.array([6.,11.,5.])[:,None]+flare[:,None]*lateral*6.8+UP*rng.uniform(1.,4.,(3,1))
    axes=unit(UP+radial*rng.uniform(.12,.48)+lateral*flare[:,None]*.18)
    tips=hub+rng.uniform(12.,18.,(3,1))*axes
    tails=tips+unit(axes+rng.normal(0,.07,(3,3)))*rng.uniform(13.,34.,(3,1))
    return np.stack((np.vstack([root,nodes,hub,tips]),np.vstack([root+branch,hub,tips,tails])),axis=1)


def build(seed=231):
    rng=np.random.default_rng(seed)
    items=[]
    for n,t in enumerate(BRANCH):
        last=np.asarray(items[-20:]).reshape(-1,2,3)
        for k in range(3500):
            p=candidate(t,rng)
            if (p[:,:,1].min(1)-RADIUS<-12).any():continue
            if test(p)[0].min()<.4:continue
            if len(last):
                a,b=np.where(np.all((p.min(1)[:,None]-7<last.max(1))&(p.max(1)[:,None]+7>last.min(1)),axis=-1))
                if np.any(distance(p[a,0],p[a,1],last[b,0],last[b,1])<RADIUS[a]+RADIUS[b%10]+.52):continue
            items.append(p)
            print(n,k,flush=True)
            break
        else:raise ValueError(n)
    OUT.mkdir(exist_ok=True)
    parts=np.array(items)
    np.save(OUT/'fan.npy',parts)
    print('clear',test(parts)[0].min())


if __name__=='__main__':build()


def ring(path,r,n):
    p=np.asarray(path)
    z=unit(p[...,-1,:]-p[...,0,:])
    direction=np.where((np.abs(z[...,2])>.88)[...,None],np.array([0.,1.,0.]),UP)
    x=unit(np.cross(z,direction))
    y=np.cross(z,x)
    a=np.arange(n)*np.pi*2/n
    return p[...,None,:]+np.array(r)[...,None,None]*(x[...,None,:]*np.cos(a)[:,None]+y[...,None,:]*np.sin(a)[:,None])[...,None,:,:]


def path(part,t):
    return part[...,0:1,:]+np.asarray(t)[:,None]*(part[...,1:2,:]-part[...,0:1,:])


def fan_mesh(parts):
    branch=ring(path(parts[:,0],[0,.68,1]),[.49,.36,.275],6).reshape(49,18,3)
    hull=ring(path(parts[:,4:7],[0,.24,.52,.78,1]),[.29,1.96,2.4,1.59,.24],9).reshape(49,3,45,3)
    awn=ring(parts[:,7:],[.34,.073],5).reshape(49,3,10,3)
    src=np.concatenate([branch,np.concatenate([hull,awn],2).reshape(49,-1,3)],axis=1)
    twigs=ring(path(parts[:,1:4],np.linspace(0,1,5)),np.linspace(.295,.19,5),5)
    return np.concatenate([src.reshape(-1,3),twigs.reshape(-1,3)])


def stem(p,root):
    # 各節を元の長さまで戻す。着地後は高さを合わせて投影方向を解き直す。
    v=np.diff(p[:36],axis=0)
    d=unit(v)
    factor=np.clip((160.-p[35,2])/110.,0.,1.)
    dz=d[:,2]*LENGTH[:35]*(1-factor)+v[:,2]*factor
    dz=np.clip(dz,-LENGTH[:35],LENGTH[:35])
    dif=np.column_stack((unit(v[:,:2])*np.sqrt(np.maximum(0,LENGTH[:35]**2-dz**2))[:,None],dz))
    return np.vstack([np.zeros(3),np.cumsum(dif,axis=0)])


def geometry(p,local,root,t,phi=0):
    p=p.copy()
    weight=np.clip((65-p[35,2])/36,0.,1.)
    p[15:,2]+=.38*weight
    lower=stem(p,root)
    axis=unit(p[-1]-p[35])
    angle=np.clip((t-542.5)*2,0.,1.)
    angle=angle**2*(3-2*angle)
    axis=unit(axis-angle*(.0072-.013*np.clip((t-544.5)/1.5,0.,1.))*UP)
    x=unit(SIDE-axis.dot(SIDE)*axis)
    y=np.cross(x,axis)
    x=-x
    mat=np.stack((x*np.cos(phi)+y*np.sin(phi),y*np.cos(phi)-x*np.sin(phi),axis))
    core=np.vstack([lower,lower[35]+DIST[1:,None]*axis])
    direction=unit(np.gradient(core,axis=0))
    left=unit(np.cross(direction,SIDE))
    perp=np.cross(direction,left)
    theta=np.arange(6)*np.pi/3
    radii=np.linalg.norm(REF[:288].reshape(48,6,3)-CENTER[:,None],axis=2).min(1)
    arm=core[:,None]+radii[:,None,None]*(left[:,None]*np.cos(theta)[:,None]+perp[:,None]*np.sin(theta)[:,None])
    points=np.vstack([arm.reshape(-1,3),local@mat+lower[35]])*.001
    # 芒の付け根を支点とする回転。先端の五角形を保ち、地面に触れると反る。
    from bedding import clearance
    base=points[K[:,45:50]].mean(1)
    ends=points[K[:,50:55]]
    v=ends.mean(1)-base
    length=np.linalg.norm(v,axis=1)
    u=np.maximum(0,t-542.65)
    force=.00039*np.sin(6*u)*np.exp(-u*1.8)*np.sin(np.arange(147)*8.1)
    low=clearance(ends.reshape(-1,3)+root).reshape(-1,5).min(1)
    z=v[:,2]+np.maximum(force,.00029-low)
    z=np.clip(z,-length,length)
    points[K[:,50:55]]+=((np.sqrt(length**2-z**2)-np.linalg.norm(v[:,:2],axis=1))[:,None]*unit(v* [1,1,0])+(z-v[:,2])[:,None]*UP)[:,None]
    return points


def cache():
    from grains import OUT as OLD
    from bedding import clearance
    cache=np.load(OLD/'grains.npz')
    parts=np.load(OUT/'fan.npy')
    local=fan_mesh(parts)
    root=cache['root']
    frames=cache['frames']
    targets=[]
    for f,p in zip(frames,cache['raw']):
        points=geometry(p[:288].reshape(48,6,3).mean(1)*1000,local,root,f)
        targets.append(points)
        if f>=542.75 and not f%.25:print(f,round(clearance(points[288:]+root).min()*1000,3))
    np.savez(OUT/'grains.npz',targets=targets,frames=frames,initial=targets[0],root=root,xyz=cache['xyz'])
