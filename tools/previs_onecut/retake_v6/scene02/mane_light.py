"""耳の中心と実遮蔽。画素生成を行わず、耳の投影外縁と直射の到達点だけを集計。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_verify import *

def tree(pts,t):
    ids,link=np.unique(t,return_inverse=True)
    return BVHTree.FromPolygons(pts[ids].tolist(),link.reshape(-1,3).tolist(),all_triangles=True)

def edge(q,ts,ys):
    cut=(q[:,0]>630)&(q[:,1]>ys[0]-16)&(q[:,1]<ys[-1]+16)&(q[:,2]>0)
    tri=ts[cut[ts].any(1)]
    a,b=tri.ravel(),np.roll(tri,-1,axis=1).ravel()
    x,y=q[a,:2].T
    dx,dy=(q[b,:2]-q[a,:2]).T
    result=[]
    for row in ys:
        keep=(y<row)&(row<=y+dy)
        result.append(np.max(x[keep]+dx[keep]*(row-y[keep])/dy[keep],initial=0))
    return np.array(result)

def measure(f):
    settime(f)
    project_light(f,'earFinal')
    data=np.load(OUT/f'earFinal-{f}.npz')
    ear=sc.objects[mane.EAR]
    sun=data['sun']
    roots=data['roots']
    hair=data['path'].reshape(-1,3)
    v=hair.reshape(-1,5,2,3)
    shade=data['shade']
    lamp=sc.objects[mane.LIGHT].data
    assert list(sc.objects[mane.LIGHT].light_linking.receiver_collection.objects)==[ear]
    camera=c.read(BASE/f'grip07/frames/{f:04}.json')['camera']['position_m']
    # 既存毛と皮膚の縁を含む。直射の受光を測るため、耳より上にも判定範囲を伸ばす。
    l=np.min(hair,axis=0)
    u=np.max(hair,axis=0)
    ys=np.arange(*{612:(109,153),639:(97,142),655:(171,218)}[f])+.5
    old=np.zeros(len(ys))
    blockers=[]
    for obj in (sc.objects[FUR].parent,sc.objects[FUR],sc.objects['Wool undercoat'],sc.objects[underfur.COVER]):
        p=evaluated(obj)
        # カメラから耳へ進む光線と、耳から太陽へ進む光線をそれぞれ囲む直方体。
        keep=((p>l-.08).all(1))|((p>np.minimum(l,camera)-.08)&(p<np.maximum(u,camera)+.08)).all(1)
        tri=faces(obj.evaluated_get(graph))
        tri=tri[keep[tri].any(1)]
        if not len(tri):continue
        ids,link=np.unique(tri.ravel(),return_inverse=True)
        T=link.reshape(-1,3)
        blockers.append(tree(p[ids],T))
        old=np.maximum(old,edge(project(p[ids],f),T,ys))
    tri=faces(ear.evaluated_get(graph))
    blockers.append(tree(hair,tri))
    new=np.maximum(old,edge(project(hair,f),tri,ys))
    # 根元は表面法線に沿い皮内へ固定。頂点ごとの符号付き距離を検査する。
    b=sc.objects[FUR].parent.evaluated_get(graph)
    normal=np.empty((len(b.data.vertices),3),'f')
    b.data.vertices.foreach_get('normal',normal.ravel())
    idx=np.empty(len(ear.data.vertices),'i')
    ear.data.attributes['Root vertex'].data.foreach_get('value',idx)
    norm=normal[idx[::10]]@np.array(b.matrix_world)[:3,:3].T
    norm/=np.maximum(1.e-12,np.linalg.norm(norm,axis=1,keepdims=True))
    signed=((v[:,0].mean(1)-roots)*norm).sum(1)*1000
    row=dict(f=f,signed_mm=np.percentile(signed,[0,50,100]).tolist(),edge_y=ys.tolist(),old=old.tolist(),new=new.tolist(),
             longer_rows=int((new-old>.5).sum()),larger_px=np.percentile(new-old,[0,10,50,90,100]).tolist())
    def blocked(p,d):
        return any(bvh.ray_cast(p,d)[0] is not None for bvh in blockers)
    for part,i in (('base',0),('tips',3)):
        # メッシュの実三角形の重心を起点に検査。端の斜光を両面拡散と透過へ配分。
        tris=tri.reshape(-1,4,2,3)[:,i,0,:]
        pts=hair[tris]
        centers=pts.mean(1)
        a,b,d=pts.transpose(1,0,2)
        n=np.cross(b-a,d-a)
        n/=np.maximum(1.e-13,np.linalg.norm(n,axis=1,keepdims=True))
        toward=camera-centers
        toward/=np.linalg.norm(toward,axis=1,keepdims=True)
        shown=np.array([not blocked(p+.00006*dir,dir) for p,dir in zip(centers,toward)])
        lit=np.array([not blocked(p+.00006*sun,sun) for p in centers])
        S=(shade[:,i]*2+shade[:,i+1])/3
        def smoother(x):
            t=np.clip(x,0,1)
            return t*t*t*(t*(t*6-15)+10)
        tone=smoother((S-.05)/.9)
        rho=(1-tone)[:,None]*[.037,.013,.005]+tone[:,None]*[.354,.163,.056]
        k=.09+.3*smoother((S-.18)/.67)
        cos=(n@sun)*np.sign((n*toward).sum(1))
        Y=((rho*list(lamp.color))@[.2126,.7152,.0722])*lamp.energy/np.pi
        # 直射の推計。Cyclesの多重散乱、天空光、既存ライトや被写界深度は含まない。
        direct=Y*lit*abs(cos)*np.where(cos>0,1-k,k)
        row[part]=dict(visible=int(shown.sum()),hits=int((lit&shown).sum()),AvY=direct[shown].mean(),
                       P90=np.percentile(direct[shown],90),projected=project(centers[shown],f)[:,:2].mean(0).tolist())
    print(f,row['signed_mm'],row['larger_px'],row['base'],row['tips'],flush=True)
    return row

if __name__=='__main__':
    prepare()
    rows=[]
    for f in [612,639,655]:
        rows.append(measure(f))
        c.write(OUT/'light.json',rows)
