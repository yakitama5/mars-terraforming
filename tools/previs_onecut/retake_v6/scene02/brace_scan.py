"""脚と左上肢の局所的な交差を簡易比較。全身の体積・接触は brace_lab を使う。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,contact_check,casting,follow,press,transfer,nip,biceps,coil
from timing import source
from throw import world
import numpy as np
from mathutils import Vector
import daylight,pelage,underfur

sc=c.bpy.context.scene
a,s,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
import block,brace
from runners import R,D,U
from huntqa import ground
from mathutils.bvhtree import BVHTree
from footing import get_xyz
block.plant(sc,a)
follow.recover(sc,a)
c.write(out/'brace.json',brace.install(sc))
names=[g.name for g in body.vertex_groups]
def mask(tags):
    ids={body.vertex_groups[n].index for n in names if n.startswith(tags)}
    return np.array([sum(w.weight for w in v.groups if w.group in ids)>.5 for v in body.data.vertices])
legs=mask(('L_Thigh','R_Thigh','L_Calf','R_Calf','Hip','Pelvis','Waist','Spine01'))
boots=[mask((side+'_Foot',side+'_Toe'))for side in ('L','R')]
arm=underfur.scalar(body.data,'Arm only')>.9
coat=underfur.scalar(body.data,'Pelt only')>.9
faces=grip.faces(body)
faces=faces[legs[faces].any(1)|mask(("L_Forearm","L_Hand","L_Upperarm","R_Upperarm"))[faces].any(1)]
labels=np.array([names[max(v.groups,key=lambda g:g.weight).group]if v.groups else '?' for v in body.data.vertices])
print('GROUPS',np.unique(labels,return_counts=True),flush=True)
layer=np.asarray([R,D,U])
def hits(pts):
    # 重複頂点の縫い目と辺共有を除く。各対は一回だけ数える。
    tree=BVHTree.FromPolygons(pts.tolist(),faces.tolist(),all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    valid=~(faces[i,:,None]==faces[j,None,:]).any(axis=(1,2))
    i,j=i[valid],j[valid]
    gap=np.linalg.norm(pts[faces[i,:,None]]-pts[faces[j,None,:]],axis=3).min(axis=(1,2))
    pairs=np.c_[faces[i[gap>.001]],faces[j[gap>.001]]]
    lower=pairs[legs[pairs].any(1)]
    from collections import Counter
    return dict(total=len(pairs),lower=len(lower),arm=int(arm[pairs].all(1).sum()),pelt=int(coat[pairs].all(1).sum()),
                regions=dict(Counter(' '.join(sorted(set(row)))for row in labels[lower])),pairs=lower.tolist())
def surface():
    graph=c.bpy.context.evaluated_depsgraph_get()
    rows=[]
    for k in range(684*8,695*8+1,4):
        f=k/8;t=source(f)
        sc.frame_set(int(t),subframe=t%1)
        obj=body.evaluated_get(graph)
        loc=get_xyz(obj.data.vertices)
        mat=np.asarray(obj.matrix_world)
        xyz=loc@mat[:3,:3].T+mat[:3,3]
        gaps=[]
        for m in boots:
            sole=xyz[m]
            subset=sole[sole[:,2]<sole[:,2].min()+.012]
            gaps.append(min(ground(p)for p in subset)*1000.)
        bones={n:list(world(a,n))for n in ('L_Thigh','R_Thigh','L_Calf','R_Calf','L_Foot','R_Foot','Spine02','L_Upperarm','L_Hand')}
        r=dict(frame=f,gap_mm=gaps,**bones)
        if not k%4:
            r['overlap']=hits(loc*1000.)
            print('MESH',f,r['overlap']['lower'],gaps,flush=True)
        rows.append(r)
    return rows

c.write(out/'after_surface.json',surface())
