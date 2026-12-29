"""I03g・I04f　投擲前後のコマと柄に対する右手の接線を1/64コマで実測。"""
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
import whip
from runners import actors
coil.install(sc)
socket,_,guides=actors(sc)[2][2]['R']
for name in ("R_Upperarm","R_Forearm","R_Hand"):
    bone=a.pose.bones[name]
    print("CONSTRAINTS",name,[(co.type,co.name,co.target.name if getattr(co,"target",None) else None)for co in bone.constraints],flush=True)
def sample():
    rows=[]
    for k in range(-192,209):
        f=688+k/64
        t=source(f)
        sc.frame_set(int(t),subframe=t%1)
        row=dict(frame=f,grip=list(s.matrix_world@Vector((s['holds']['R'],0,0))),
                 shaft=list(s.matrix_world.to_quaternion()),socket=list((s.matrix_world@socket).translation),
                 guide=list(guides[2].location),guides=[list(o.rotation_quaternion)for o in guides])
        for key,name in zip(('shoulder','elbow','wrist','head','chest'),('R_Upperarm','R_Forearm','R_Hand','Head','Spine02')):
            row[key]=list(world(a,name))
            row[key+'_q']=list((a.matrix_world@a.pose.bones[name].matrix).to_quaternion())
        rows.append(row)
    return rows
for o in (body,wood):o.hide_viewport=True
for key in ('before','after'):
    if key=='after':c.write(out/'install.json',whip.install(sc))
    rows=sample()
    c.write(out/(key+'.json'),rows)
    for name in ('elbow','wrist','grip','guide','relative','slip','shoulder','elbow_q','wrist_q','shaft'):
        def data(n):return np.array([v[n] for v in rows])
        series=data('wrist')-data('grip' if name=='relative' else 'socket') if name in ('relative','slip') else data(name)
        if series.shape[1]==4:
            for x,y in zip(series,series[1:]):
                if x@y<0:y*=-1
            series*=2
        v=np.diff(series,axis=0)*1920
        speed=np.linalg.norm(v,axis=1)
        delta=np.linalg.norm(np.diff(v,axis=0),axis=1)
        print(key,name,'peak',round(max(speed),3),rows[speed.argmax()+1]['frame'],'jump',round(max(delta),3),rows[delta.argmax()+1]['frame'],'release',np.round(delta[[191,199]],3),'around',np.round(speed[175:225:4],3),flush=True)
        if name=='slip':print('mm',np.linalg.norm(series[:193],axis=1).max()*1000)
    if key=='before' and not hasattr(whip,'install'):break
for o in (body,wood):o.hide_viewport=False
c.write(out/'elbow.json',biceps.attach(body,a,sc))
files=['whip','whip_lab','biceps','coil','transfer','follow','casting','press']
c.write(out/'scripts.json',{f+'.py':c.digest(HERE/(f+'.py')) for f in files})
frames=[688+k/64 for k in range(-96,193,4)]
seq=contact_check.measure(sc,frames)
c.write(out/'grip.json',seq)
print('grip',sum(r['hits']for r in seq),max(r['slip_mm']for r in seq if r['frame']<=688))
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
for f in frames:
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
