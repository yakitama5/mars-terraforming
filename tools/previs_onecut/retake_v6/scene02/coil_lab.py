"""同一の手と肘で、I04e と I04f の差を 1/8 コマごとに評価。"""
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
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
press.polish(sc)
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
marks=[k/8 for k in range(664*8,691*8+1)]
frames=sorted(set(marks+contact_check.times()))
sc.frame_set(651)
front=float(grip.xyz(wood,s)[:,0].max())
print('shaft',wood.name,front,s['holds']['R'],flush=True)
def skeleton():
    active=[o for o in sc.objects if o.type in ('MESH','CURVE','VOLUME') and not o.hide_viewport]
    for o in active:o.hide_viewport=True
    rows=[]
    try:
        for f in marks:
            t=source(f)
            sc.frame_set(int(t),subframe=t%1)
            row=dict(frame=f,grip=list(s.matrix_world@Vector((s['holds']['R'],0,0))),axis=list(s.matrix_world.to_quaternion()@Vector((1,0,0))),tip=list(s.matrix_world@Vector((front,0,0))))
            for name in ('R_Upperarm','R_Forearm','R_Hand','Waist','Spine02','L_Calf','R_Calf','L_Foot','R_Foot','L_Thigh','R_Thigh'):
                row[name]=list(world(a,name))
                row[name+'_q']=list((a.matrix_world@a.pose.bones[name].matrix).to_quaternion())
            rows.append(row)
    finally:
        for o in active:o.hide_viewport=False
    return rows
c.write(out/'before.json',skeleton())
c.write(out/'coil.json',coil.install(sc))
c.write(out/'after.json',skeleton())
c.write(out/'elbow.json',biceps.attach(body,a,sc))
c.write(out/'scripts.json',{f:c.digest(HERE/f) for f in ('coil.py','coil_lab.py','transfer.py','press.py','wrist_line.py','carpus.py','biceps.py','casting.py','follow.py')})
rows=contact_check.measure(sc,frames)
c.write(out/'grip.json',rows)
c.write(out/'pads.json',nip.inspect(sc))
print(len(rows),sum(v['hits'] for v in rows),max(v['slip_mm']for v in rows if v['frame']<=688))

# 大きく引いた肘から先の腕に、手首の折り返し・頭との貫通がないか検査。
from mathutils.bvhtree import BVHTree
from footing import get_xyz
def region(names):
    groups={body.vertex_groups[n].index for n in names}
    assert groups
    return np.array([sum(g.weight for g in v.groups if g.group in groups)>.65 for v in body.data.vertices])
masks=[region(names) for names in (['R_Forearm','R_Hand'],[g.name for g in body.vertex_groups if 'Head' in g.name or 'Neck' in g.name])]
graph=c.bpy.context.evaluated_depsgraph_get()
faces=grip.faces(body)
regions=[]
for mask in masks:
    tris=faces[mask[faces].all(axis=1)]
    idx,local=np.unique(tris,return_inverse=True)
    regions.append((idx,local.reshape(-1,3).tolist(),tris))
extra=[]
for f in np.arange(671.,680.125,.125):
    t=source(float(f))
    sc.frame_set(int(t),subframe=t%1)
    pts=get_xyz(body.evaluated_get(graph).data.vertices)*1000
    fore,head=[BVHTree.FromPolygons(pts[idx].tolist(),mapping,all_triangles=True)for idx,mapping,_ in regions]
    pairs=np.asarray(fore.overlap(fore),dtype=int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    tri=regions[0][2]
    valid=~(tri[i,:,None]==tri[j,None,:]).any(axis=(1,2))
    i,j=i[valid],j[valid]
    gap=np.linalg.norm(pts[tri[i,:,None]]-pts[tri[j,None,:]],axis=3).min(axis=(1,2))
    extra.append(dict(frame=float(f),self_hits=int((gap>.001).sum()),head_hits=len(fore.overlap(head))))
c.write(out/'separation.json',extra)
