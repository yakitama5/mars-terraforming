"""前脚の支持と解放の位相を、同一シーンの補正前後で実測する。"""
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
import mane,pinch,brace_visibility
mane.install(sc)
press.polish(sc)
pinch.install(sc)
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
import whip
from runners import actors
coil.install(sc)
import extension,crease
from mathutils.bvhtree import BVHTree
from footing import get_xyz
whip.install(sc)
import extension_push as extension,brace,crook_sleeve,crook
from stride import marker
from runners import D,R,U
from huntqa import ground
def sample(before=False):
    body.hide_viewport=wood.hide_viewport=True
    rows=[]
    times=sorted(set(k/4 for k in range(681*4,704*4+1))|set(k/64 for k in range(685*64,691*64+1)))
    socket=actors(sc)[2][2]['R'][0]
    for f in times:
        t=source(f)
        sc.frame_set(int(t),subframe=t%1)
        row=dict(frame=f,staff=list(s.matrix_world.translation),shaft=list(s.matrix_world.to_quaternion()),grip=list(s.matrix_world@Vector((s['holds']['R'],0,0))))
        for n in ('R_Upperarm','R_Forearm','R_Hand','Head','L_Thigh','L_Calf','L_Foot'):
            row[n]=list(world(a,n))
        row['slip_mm']=1000*((s.matrix_world@socket).translation-world(a,'R_Hand')).length
        for side in ('L','R'):
            p=marker(a,side)
            row[side]=list(p)
            row[side+'gap_mm']=ground(p)*1000
        rows.append(row)
    body.hide_viewport=wood.hide_viewport=False
    return rows
# 飛翔と受渡しは補正前と全キーの共通時刻で比較。
def trajectory():
    out=[]
    ad=s.animation_data
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    fc=list(bag.fcurves)
    for k in range(720*32,757*32+1):
        out.append([k/32]+[f.evaluate(k/32)for f in fc])
    return out
def join():
    body.hide_viewport=wood.hide_viewport=True
    rows=[]
    for i in range(704*16,707*16+1):
        f=i/16
        sc.frame_set(int(f+32),subframe=f%1)
        rows.append(dict(frame=f,root=list(a.parent.matrix_world.translation),bones={n:list(world(a,n))for n in a.pose.bones.keys()},
                         rotations={n:list(a.pose.bones[n].matrix.to_quaternion())for n in a.pose.bones.keys()}))
    body.hide_viewport=wood.hide_viewport=False
    return rows
c.write(out/'old_join.json',join())
c.write(out/'base_floor.json',contact_check.measure(sc,[668.5,668.75,669.,676.,677.]))
c.write(out/'old.json',trajectory())
c.write(out/'extension.json',extension.install(sc))
c.write(out/'brace.json',brace.install(sc))
c.write(out/'new.json',trajectory())
c.write(out/'new_join.json',join())
files='extension_push extension brace press pinch pinch_shape whip coil transfer follow crook crook_sleeve biceps crease'.split()
c.write(out/'versions.json',{n:c.digest(HERE/(n+'.py'))for n in files})
print('FLIGHT',flush=True)
crease.settle(body)
biceps.attach(body,a,sc)
crook_sleeve.settle(body)
crook.attach(body,sc)
c.write(out/'release.json',contact_check.measure(sc,[688+k/64 for k in range(-8,90)]))
print('CONTACT',flush=True)
c.write(out/'after.json',sample())
print('POSE',flush=True)
c.write(out/'grip.json',contact_check.measure(sc,sorted(set(k/4 for k in range(657*4,708*4+1))|set(k/16 for k in range(685*16,691*16+1)))))
print('GRIP',flush=True)
names=[g.name for g in body.vertex_groups]
def mask(tags):
    ids={body.vertex_groups[n].index for n in names if n.startswith(tags)}
    return np.array([sum(w.weight for w in v.groups if w.group in ids)>.5 for v in body.data.vertices])
legs=mask(('L_Thigh','R_Thigh','L_Calf','R_Calf','Hip','Pelvis','Waist','Spine01'))
boots=[mask((side+'_Foot',side+'_Toe'))for side in ('L','R')]
arm=underfur.scalar(body.data,'Arm only')>.9
coat=underfur.scalar(body.data,'Pelt only')>.9
faces=grip.faces(body)
labels=np.array([names[max(v.groups,key=lambda g:g.weight).group]if v.groups else '?' for v in body.data.vertices])
print('GROUPS',np.unique(labels,return_counts=True),flush=True)
layer=np.asarray([R,D,U])
rest=get_xyz(body.data.vertices)*1000
view={r['frame']:r['position']for r in c.read(BASE/'cast06/trajectory.json')['rows']}
def hits(pts,eye):
    # 重複頂点の縫い目と辺共有を除く。各対は一回だけ数える。
    tree=BVHTree.FromPolygons(pts.tolist(),faces.tolist(),all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    valid=~(faces[i,:,None]==faces[j,None,:]).any(axis=(1,2))
    i,j=i[valid],j[valid]
    gap=np.linalg.norm(pts[faces[i,:,None]]-pts[faces[j,None,:]],axis=3).min(axis=(1,2))
    pairs=np.c_[faces[i[gap>.001]],faces[j[gap>.001]]]
    lower=pairs[legs[pairs].any(1)]
    part=labels[pairs]
    near=((part=='Head').any(1)&np.isin(part,('R_Hand','R_Upperarm','R_Forearm')).any(1))
    from collections import Counter
    exposed=pairs[arm[pairs].all(1)]
    rays=brace_visibility.check(tree,pts,lower,labels,eye)
    visible=lower[[s[2]for s in rays['segments']]]
    rays['rest_xyz']=rest[visible].mean(1).tolist()
    rays['exposed_arm']=int(arm[visible].all(1).sum())
    rays['coat']=int(coat[visible].all(1).sum())
    return dict(head_arm=int(near.sum()),exposed_pairs=exposed.tolist(),exposed_names=[sorted(set(row)) for row in labels[exposed]],
                rays=rays,total=len(pairs),lower=len(lower),arm=int(arm[pairs].all(1).sum()),pelt=int(coat[pairs].all(1).sum()),
                regions=dict(Counter(' '.join(sorted(set(row)))for row in labels[lower])),pairs=lower.tolist())
def surface():
    graph=c.bpy.context.evaluated_depsgraph_get()
    rows=[]
    for k in range(684*8,696*8+1):
        f=k/8;t=source(f)
        sc.frame_set(int(t),subframe=t%1)
        obj=body.evaluated_get(graph)
        loc=get_xyz(obj.data.vertices)
        mat=np.asarray(obj.matrix_world)
        xyz=loc@mat[:3,:3].T+mat[:3,3]
        anchor=xyz.mean(0)
        tri=xyz[faces]-anchor
        volume=np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2]))
        center=anchor+np.einsum('i,ij->j',volume,tri.sum(1))/(4*volume.sum())
        gaps=[]
        for m in boots:
            sole=xyz[m]
            subset=sole[sole[:,2]<sole[:,2].min()+.012]
            gaps.append(min(ground(p)for p in subset)*1000.)
        r=dict(frame=f,volume_l=volume.sum()*1000/6,center=center.tolist(),gap_mm=gaps)
        if 685<=f<=691:
            r['overlap']=hits(loc*1000.,(obj.matrix_world.inverted()@Vector(view[f]))*1000.)
            print('MESH',f,r['overlap']['lower'],r['volume_l'],gaps,flush=True)
        rows.append(r)
    return rows

c.write(out/'after_surface.json',surface())
