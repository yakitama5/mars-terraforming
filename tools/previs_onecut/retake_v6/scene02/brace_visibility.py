"""本番カメラの原点から体表の交線へ遮蔽を調べる。画角外も含む。"""
import numpy as np
from mathutils import Vector
from collections import Counter


def dot(x,y):
    return np.einsum('...i,...i->...',x,y)


def cuts(a,b):
    # 三角形aの各辺とbの交点。平行な辺と同一平面上の重複は除く。
    start=a
    edge=np.roll(a,-1,axis=1)-a
    u=b[:,1:2]-b[:,0:1]
    v=b[:,2:3]-b[:,0:1]
    h=np.cross(edge,v)
    det=dot(u,h)
    s=start-b[:,0:1]
    q=np.cross(s,u)
    nz=abs(det)>1.e-10
    d=np.where(nz,det,1.)
    t=dot(q,v)/d
    x=dot(s,h)/d
    y=dot(edge,q)/d
    ok=nz&(t>=0.)&(t<=1.)&(x>=0.)&(y>=0.)&(x+y<=1.)
    return ok,start+t[:,:,None]*edge


def check(tree,pts,pairs,labels,eye):
    a=pts[pairs[:,:3]].astype(float)
    b=pts[pairs[:,3:]].astype(float)
    m,n=cuts(a,b),cuts(b,a)
    ok=np.c_[m[0],n[0]]
    corners=np.concatenate([m[1],n[1]],axis=1)
    active=ok.sum(1)>=2
    p=(corners[active]*ok[active,:,None]).sum(1)/ok[active].sum(1)[:,None]
    span=np.linalg.norm(corners[active]-p[:,None],axis=2)
    span=2.*np.max(span*ok[active],axis=1)
    indices=np.where(active)[0]
    seen=[]
    for idx,target,d in zip(indices,p,span):
        direction=Vector(target)-eye
        hit=tree.ray_cast(eye,direction.normalized(),max(0.,direction.length-.05))
        if hit[0] is None:
            name=' '.join(sorted(set(labels[pairs[idx]])))
            seen.append((name,float(d),int(idx)))
    return dict(tested=len(p),hidden=len(p)-len(seen),visible=len(seen),
                groups=dict(Counter(v[0]for v in seen)),segments=seen)
