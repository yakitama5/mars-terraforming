"""小穂の籾を別々の剛体とみなし、各籾を支える枝が接触荷重で曲がる解を求める。"""
import numpy as np
import bedding,lodgings
from bedding import BASE,EARTH,read,SCALE
OUT=BASE/'branch05'
IDX=288+183*np.repeat(np.arange(49),3)+18+55*np.tile(np.arange(3),49)
K=IDX[:,None]+np.arange(55)
I,J=np.triu_indices(147,k=1)


def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-9)


def constraints(shape,centers):
    a=shape[:,:45]
    d=centers[J]-centers[I]
    keep=np.sum(d*d,axis=1)<51**2
    i,j=I[keep],J[keep]
    delta=d[keep]
    u=unit(a[:,36:].mean(1)-a[:,:9].mean(1))
    x,y=u[i],u[j]
    def normal(w):return delta-np.sum(delta*w,axis=1)[:,None]*w
    axis=unit(np.stack([delta,normal(x),normal(y),np.cross(x,y),normal(unit(x+y))],axis=1))
    dot=np.sum(axis*delta[:,None,:],axis=-1)
    axis*=np.where(dot<0,-1.,1.)[:,:,None]
    width=(axis@a[i].swapaxes(1,2)).max(-1)-(axis@a[j].swapaxes(1,2)).min(-1)
    sep=np.abs(dot)-width
    sep[np.linalg.norm(axis,axis=2)<.9]=-1e6
    best=np.argmax(sep,axis=1)
    pick=(np.arange(len(i)),best)
    near=sep[pick]<12
    return i[near],j[near],axis[pick][near],width[pick][near]


def resolve(p,root,offset=None,margin=.42,previous=None):
    points=p[K]*1000
    center=points[:,18:27].mean(1)
    shape=points-center[:,None]
    delta=np.zeros_like(center) if offset is None else offset.copy()
    floor=.335-bedding.clearance((points.reshape(-1,3)*.001+root)).reshape(147,-1).min(1)*1000
    if previous is not None:
        v=previous[K]*1000
        origin=v[:,18:27].mean(1)
        a,b,n,_=constraints(v-origin[:,None],origin)
        prior_width=(n[:,None,:]@shape[a,:45].swapaxes(1,2)).max(-1).ravel()-(n[:,None,:]@shape[b,:45].swapaxes(1,2)).min(-1).ravel()
    for outer in range(6):
        i,j,axis,width=constraints(shape,center+delta)
        if previous is not None:
            i,j,axis,width=[np.concatenate((x,y))for x,y in zip((i,j,axis,width),(a,b,n,prior_width))]
        limit=width+margin-np.sum(axis*(center[j]-center[i]),axis=1)
        for k in range(120):
            delta[:,2]=np.maximum(delta[:,2],floor)
            miss=limit-np.sum(axis*(delta[j]-delta[i]),axis=1)
            active=miss>.001
            if not active.any():break
            left,right=i[active],j[active]
            step=axis[active]*miss[active,None]*.455
            change=np.zeros_like(delta)
            np.add.at(change,left,-step)
            np.add.at(change,right,step)
            delta+=change/np.maximum(1,np.bincount(np.r_[left,right],minlength=147)[:,None]**.65)
        if outer and not active.any():break
    result=p.copy()
    result[K]+=delta[:,None]/1000
    return result,delta,miss.max()


def cache():
    data=read(BASE/'branch02/root-3694-121.json')
    xyz=np.load(EARTH/'stem.npz')['xyz']*SCALE
    root=np.asarray(data['root'])
    az=data['azimuth']
    rest=bedding.support(xyz,root,az)
    rows={q['frame']:q for q in data['rows']}
    initial,bias,err=resolve(xyz,root,margin=.62)
    prior=bias.copy()
    targets=[]
    raw=[]
    times=[]
    original=xyz[288:].reshape(49,183,3)
    for f in np.unique(np.r_[np.arange(538.,547.01,.125),np.arange(541.25,543.01,.03125)]):
        r=rows[min(np.floor(f*8)/8,543)]
        if f*8%1:
            r=dict(curve=(1-f*8%1)*np.array(r['curve'])+(f*8%1)*np.array(rows[np.ceil(f*8)/8]['curve']))
        p=lodgings.relax(xyz,root,az,r['curve'],f,rest)
        current=p[288:].reshape(49,183,3)
        rot=lodgings.fit(original-original[:,:6].mean(1,keepdims=True),current-current[:,:6].mean(1,keepdims=True))
        goal=(bias.reshape(49,3,3)@rot).reshape(-1,3)
        pos,delta,err=resolve(p,root,.83*prior+.17*goal,previous=targets[-1] if 541.25<f<=543.25 else None)
        prior=delta
        if not f%1 or err>.08:print(f,round(err,3),round(np.linalg.norm(delta,axis=1).max(),2),round(bedding.clearance(pos[288:]+root).min()*1000,2),flush=True)
        targets.append(pos)
        times.append(f)
        raw.append(p)
    targets=np.array(targets)
    raw=np.array(raw)
    # 接触の衝撃を前後の小枝のたわみに分配し、先端の一時点だけが跳ぶのを防ぐ。
    for _ in range(3):
        disp=(targets-raw)[:,IDX]*1000
        for k,f in enumerate(times):
            if not 542.35<f<543.:continue
            goal=(disp[k-1]+disp[k+1])*.4+disp[k]*.2
            targets[k],_,err=resolve(raw[k],root,goal,margin=.36)
    OUT.mkdir(exist_ok=True)
    np.savez(OUT/'grains.npz',initial=initial,frames=times,targets=targets,raw=raw,xyz=xyz,root=root)


if __name__=='__main__':cache()
