"""竿の最低点と土の実三角形、掌から竿への支持を絶対長で測る。"""
from topography06 import *
def clip(poly,i,j):
    edge=j-i
    test=[edge[0]*(p[1]-i[1])-edge[1]*(p[0]-i[0])for p in poly]
    out=[]
    for k,p in enumerate(poly):
        q=poly[k-1];a,b=test[k-1],test[k]
        if (a<0)!=(b<0):out.append(q+(p-q)*(a/(a-b)))
        if b>=0:out.append(p)
    return out
def collision(flag,faces):
    ground=Floor()
    a,h=ground.a,ground.z
    sl=rows(a,-.076,.076)
    peak=float(h[sl,sl].max())
    assert np.max(h)<100
    candidates=flag[faces[(flag[faces,2].min(1)<peak+.001)]].astype(float)
    assert abs(candidates[:,:,:2]).max()<.075
    hits=[];n=0
    for k,face in enumerate(candidates):
        xy=face[:,:2]
        i,j=np.searchsorted(a,xy.min(0))-1
        u,v=np.searchsorted(a,xy.max(0),side='right')
        for y in range(j,v):
            for x in range(i,u):
                A=np.array([a[x],a[y],h[y,x]],float)
                C=np.array([a[x+1],a[y+1],h[y+1,x+1]],float)
                for B in [np.array([a[x+1],a[y],h[y,x+1]],float),np.array([a[x],a[y+1],h[y+1,x]],float)]:
                    tri=[A,B,C]if B[0]>A[0]else [A,C,B]
                    poly=list(face)
                    for m in range(3):poly=clip(poly,tri[m-1],tri[m])
                    n+=1
                    if not poly:continue
                    normal=np.cross(tri[1]-A,tri[2]-A)
                    for p in poly:
                        dz=(A-p)@normal/normal[2]
                        hits.append([dz,*p,k,x,y])
    best=max(hits,key=lambda p:p[0])
    z=read(DIR/'geometry.json')['z']
    margin=z-best[0]
    lo,hi=93.875,94.125
    for _ in range(19):
        m=(lo+hi)/2
        if margin+shaft(m)[2]>0:lo=m
        else:hi=m
    assert hi-lo<.0001 and 93.75<lo<hi<94.25
    return dict(faces=len(candidates),tested=n,supports=len(hits),z=z,support=best,error_mm=1000*margin,peak=peak,last_air=lo,first_contact=hi,
        width=hi-lo,first_frame=94,end=94.25,open_gap_mm=1000*(margin+shaft(93.75)[2]),close_gap_mm=1000*(margin+shaft(94.25)[2]))
def nearest(a,tri):
    # 各点から各三角形の頂点・辺・内点までの最小距離。候補領域は呼出し側で切り出す。
    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),np.arange(tri.size//3).reshape(-1,3).tolist(),all_triangles=True)
    result=[tree.find_nearest(p)for p in a.tolist()]
    i=min(range(len(result)),key=lambda i:result[i][3])
    p,n,j,d=result[i]
    return dict(vertex=i,at=a[i].tolist(),target=list(p),triangle=j,normal=list(n),gap_mm=d*1000)
def approach_triangles(hand,edges,zone):
    # 竿への分離軸はz軸。全辺の射影上で最近点を求め、内包は別に面で検出。
    a,b=hand[edges].transpose(1,0,2)
    d=b-a
    t=np.clip(-np.sum(a[:,:2]*d[:,:2],axis=1)/np.maximum(1.e-20,np.sum(d[:,:2]**2,axis=1)),0.,1.)
    v=a+d*t[:,None]
    r=(v[:,0]*v[:,0]+v[:,1]*v[:,1])
    return {k:v[ids[np.argmin(r[ids])]]for k,ids in zone.items()}
def exact_bvh(points,faces):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(points.tolist(),faces if isinstance(faces,list)else faces.tolist(),all_triangles=True)
def remap(indices,tri,n):
    mapping=np.full(n,-1,'i')
    mapping[indices]=np.arange(len(indices))
    local=mapping[tri]
    return local[(local>=0).all(1)]
def submesh(mask,tri):
    return np.flatnonzero(mask),remap(np.flatnonzero(mask),tri,len(mask)).tolist()
def sample_points(d,code):
    a=d.get(code)
    return np.min(a)if a is not None else None
