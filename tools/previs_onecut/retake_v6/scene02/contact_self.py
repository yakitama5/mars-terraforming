"""手を開く間の自己交差。隣り合う面、手首より先の前腕は除く。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,carpus,press,nip
from mathutils.bvhtree import BVHTree
from timing import source
from pad_check import millimeters
import numpy as np
sc=c.bpy.context.scene
a,s,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
module=carpus if '--old' in sys.argv else press
module.polish(sc)
graph=c.bpy.context.evaluated_depsgraph_get()
result=[]
for f in [639,*np.arange(685.75,688.26,.125)]:
    t=float(source(f))
    sc.frame_set(int(t),subframe=t%1)
    obj=body.evaluated_get(graph)
    p=millimeters(grip.xyz(obj,s),s['holds']['R'])
    if not result:
        faces=grip.faces(obj)
        x,y,z=p.T
        active=(abs(x)<78)&(abs(y)<72)&(z>=-49)&(z<80)
        tri=faces[active[faces].all(axis=1)]
        ids,new=np.unique(tri,return_inverse=True)
        triangles=new.reshape(-1,3).tolist()
    tree=BVHTree.FromPolygons(p[ids].tolist(),triangles,all_triangles=True)
    overlap=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
    i,j=overlap[overlap[:,0]<overlap[:,1]].T
    remote=~(tri[i,:,None]==tri[j,None,:]).any(axis=(1,2))
    hits=tri[i[remote]]
    pts=p[hits].mean(axis=1)
    if not result or len(hits)!=result[-1]['count']:print(f,len(hits),np.round(pts[:3],1),flush=True)
    result.append(dict(frame=f,count=len(hits),points=pts.tolist(),indices=hits.tolist()))
c.write(out/'self.json',result)
