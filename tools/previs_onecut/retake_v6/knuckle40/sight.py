"""書斎の左袖と肌の交線を、人物だけを遮蔽物として原画カメラから検査。"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def tree(p,t):
    idx,inverse=np.unique(t.ravel(),return_inverse=True)
    return BVHTree.FromPolygons(p[idx].tolist(),inverse.reshape(-1,3).tolist(),all_triangles=True)

def intersections(a,b):
    # 一方の三角形の辺が他方の面を切る点を両方から求める。
    x,y,z=b.transpose(1,0,2)
    u=y-x
    v=z-x
    n=np.cross(u,v)
    side=np.sum(n[:,None,:]*(a-x[:,None,:]),2)
    start,end=np.where(side*np.roll(side,-1,axis=1)<=0.)
    i,j=start,end
    base=a[i,j]
    edge=a[i,(j+1)%3]-base
    frac=side[i,j]/(side[i,j]-side[i,(j+1)%3]+1.e-32)
    cut=base+edge*frac[:,None]
    tang=cut-x[i]
    den=(n[i]**2).sum(1)+1.e-32
    beta=(np.cross(tang,v[i])*n[i]).sum(1)/den
    gamma=(np.cross(u[i],tang)*n[i]).sum(1)/den
    ok=(beta>=-1.e-6)&(gamma>=-1.e-6)&(beta+gamma<=1.000001)
    return i[ok],cut[ok]

def sight(p,tri,seam,arm,eye,extra=None):
    sleeve=tri[seam[tri].sum(1)>=2]
    skin=tri[arm[tri].sum(1)>=2]
    pairs=sorted(tree(p,sleeve).overlap(tree(p,skin)))
    a,b=np.array(pairs).T
    x,y=p[sleeve[a]],p[skin[b]]
    centers=np.zeros((len(pairs),3))
    counts=np.zeros(len(pairs))
    for i,q in [intersections(x,y),intersections(y,x)]:
        np.add.at(centers,i,q)
        np.add.at(counts,i,1.)
    centers/=np.maximum(counts,1.)[:,None]
    # 交線中点と目の間に人物自身があれば、背景や机を考慮せずとも隠れる。
    if extra is not None:
        q,t=extra
        tri=np.vstack([tri,t+len(p)])
        p=np.vstack([p,q])
    actor=tree(p,tri)
    visible=[]
    gaps=[]
    for k,target in enumerate(centers):
        if not counts[k]:continue
        axis=Vector(target-eye)
        hit=actor.ray_cast(Vector(eye),axis.normalized())[3]
        if hit is None:continue
        gap=axis.length-hit
        gaps.append(gap)
        if gap<=.025:visible.append(pairs[k])
    return dict(pairs=len(pairs),unresolved=int((counts<2).sum()),visible=len(visible),
                shortest_mm=float(min(gaps)),visible_pairs=visible)
