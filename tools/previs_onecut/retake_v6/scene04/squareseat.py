"""二枚重ねの製図用三角定規の支持平面。全頂点を対向する三角形に鉛直投影。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mathutils.bvhtree import BVHTree
from mathutils import Quaternion,Vector
from seattools04 import mass,plane,support
from islands04 import components
from sections import ROOT,np,json

def level(name):
    a=np.load(ROOT/name/'layout.npz')
    t=a['square_tri']
    p=(a['square'].astype(float)-[0.,0.,.78])*1000.
    (v1,f1),(v2,f2)=components(p,t)
    center=mass(p,t[f2])[0]
    bottom=p[v1]
    lower=BVHTree.FromPolygons(p.tolist(),t[f1].tolist(),all_triangles=True)
    transforms=[]
    for _ in range(5):
        upper=BVHTree.FromPolygons(p.tolist(),t[f2].tolist(),all_triangles=True)
        points=[]
        for cloud,tree,direction in [(bottom,upper,1.),(p[v2],lower,-1.)]:
            for x,y,z in cloud:
                cast=tree.ray_cast((x,y,-direction*22.),(0.,0.,direction))[0]
                if cast is not None:points.append((x,y,(cast.z-z)*direction))
        if _>0:
            # 両面が交差しうる接点の近傍で稜線同士を投影し、両者の交点を追加する。
            near=np.asarray(points)
            near=near[near[:,2]<.04]
            edges=[]
            for mask in (f1,f2):
                tris=t[mask]
                keep=np.zeros(len(p),bool)
                for x,y,z in near:keep|=(np.abs(p[:,0]-x)<2.5)&(np.abs(p[:,1]-y)<2.5)
                tris=tris[keep[tris].any(1)]
                e=np.unique(np.sort(np.stack((tris.ravel(),np.roll(tris,1,axis=1).ravel()),1),1),axis=0)
                edges.append(p[e])
            base,cap=edges
            a,b=base.transpose(1,0,2)
            r=b-a
            def cross(v,w):return v[...,0]*w[...,1]-v[...,1]*w[...,0]
            for c,d in cap:
                s=d-c
                det=cross(r,s)
                with np.errstate(invalid='ignore',divide='ignore'):
                    k=cross(c-a,s)/det
                    l=cross(c-a,r)/det
                ok=(k>0)&(k<1)&(l>0)&(l<1)
                if np.any(ok):
                    hit=a[ok]+k[ok,None]*r[ok]
                    hit[:,2]=c[2]+l[ok]*s[2]-hit[:,2]
                    points.extend(hit)
        points=np.asarray(points)
        fit=plane(points,center)
        phi=np.arctan(np.linalg.norm(fit[:2]))
        print('VERIFIED settle',phi,fit,len(points),points[:,2].min(),support(points,center,.01)['margin'],flush=True)
        q=Quaternion(Vector((-fit[1],fit[0],0.)).normalized(),float(phi))
        rot=np.array(q.to_matrix())
        shift=np.array([0.,0.,-np.dot(fit,[*center[:2],1.])+.002])
        p[v2]=(p[v2]-center)@rot.T+center+shift
        transforms.append(dict(origin=center.tolist(),rotation=rot.tolist(),shift=shift.tolist()))
        center+=shift
    (ROOT/name/'squareseat.json').write_text(json.dumps(transforms,indent=2))
if __name__=='__main__':level(sys.argv[-1])
