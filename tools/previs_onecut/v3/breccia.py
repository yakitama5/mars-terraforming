"""月の角礫。分割した球をばらばらの割れ面で落とし、薄片と粗い塊を混ぜる。"""
from itertools import combinations
import numpy as np


def unit(p):
    return p/np.maximum(1.e-9,np.linalg.norm(p,axis=-1,keepdims=True))


def base(level):
    v=(1.+np.sqrt(5.))*.5
    points=unit(np.array([np.roll((0.,s,t),i) for i in range(3)
                          for s in (-1.,1.) for t in (-v,v)]))
    cells=[]
    for a,b,c in combinations(range(12),3):
        p,q,r=points[[a,b,c]]
        if min(p@q,q@r,r@p)>0.:
            cells.append((a,b,c) if np.cross(q-p,r-p)@p>0. else (a,c,b))
    faces=np.array(cells)
    for _ in range(level):
        links,index=np.unique(np.sort(faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)),axis=0,
                              return_inverse=True)
        u,v,w=index.reshape(-1,3).T+len(points)
        points=np.vstack((points,unit(points[links].mean(axis=1))))
        a,b,c=faces.T
        faces=np.vstack([np.column_stack(z) for z in [(a,u,w),(u,b,v),(w,v,c),(u,v,w)]])
    return points,faces


def split(rng,width,level):
    size=len(width)
    p,t=base(level)
    # 同じ角が上を向かないよう、粒ごとに独立な直交基底を作る。
    q=unit(rng.normal(size=(size,3)))
    s=unit(np.cross(q,rng.normal(size=q.shape)))
    basis=np.stack((q,s,np.cross(q,s)),axis=2)
    jitter=rng.normal(0.,.134*.49**level,(size,len(p),3))
    limit=.223*.486**level
    jitter*=limit/np.maximum(limit,np.linalg.norm(jitter,axis=-1,keepdims=True))
    pos=unit(p+jitter)@basis
    length=rng.uniform(.899,1.139,(size,len(p)))
    # 破断面は外側だけ削り、断面を内側へ折り返さない。
    for _ in range(7):
        normal=unit(rng.normal(size=(size,3)))
        d=rng.uniform(.291,.974,(size,1))
        c=np.einsum('ijk,ik->ij',pos,normal)
        length=np.minimum(length,d/np.maximum(.01,c))
    pos*=length[:,:,None]
    slab=rng.beta(1.37,1.25,(size,1))
    pos[:,:,1]*=rng.uniform(.435,1.08,(size,1))
    pos[:,:,2]*=.232+.642*slab
    pos[:,:,2]+=pos[:,:,0]*rng.uniform(-.21,.21,(size,1))
    pos*=width[:,None,None]
    faces=(t[None,:,:]+np.arange(size)[:,None,None]*len(p)).reshape(-1,3)
    return pos,faces


def settle(rng,shape,field,x,y):
    """各頂点と同じ三角地形との高低差を測り、石の一部を必ず砂に埋める。"""
    shape[:,:,0]+=x[:,None]
    shape[:,:,1]+=y[:,None]
    h=field.sample(shape[:,:,0],shape[:,:,1])
    d=shape[:,:,2]-h
    low,high=d.min(1),d.max(1)
    buried=.223+.669*rng.beta(1.84,1.97,len(x))
    shape[:,:,2]-=(low+(high-low)*buried)[:,None]
    dz=shape[:,:,2]-h
    if np.any(dz.min(1)>=0.) or np.any(dz.max(1)<=0.):
        raise ValueError('礫の埋設失敗')
    return shape
