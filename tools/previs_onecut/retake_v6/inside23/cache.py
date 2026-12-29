"""I03h　握りを解く間の肌と柄、非隣接の自己交差、同じ肌の遷移を追う。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
R=HERE.parent/"scene02"
sys.path.insert(0,str(R))
from plate import c
from settle import BASE
import grip,contact_check,casting,follow,transfer
import daylight,pelage,underfur,press
from timing import source
from pad_check import millimeters
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

out=BASE/"inside23qa"
out.mkdir(exist_ok=True)
from throw import world
import biceps,coil,nip
sc=c.bpy.context.scene
arm,s,b,w=list(grip.actors(sc))[1]
for obj in sc.objects:
    if obj.type in ('MESH','VOLUME','CURVE') and obj not in (b,w):obj.hide_viewport=True
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
if '--elbow' in sys.argv:
    import mane
    mane.install(sc)
c.write(out/'style.json',press.polish(sc))
if '--reference' in sys.argv:
    sys.path.insert(0,str(BASE/'cast08'))
import pinch,pinch_shape
if '--reference' in sys.argv:
    sys.path.pop(0)
    import pinch_shape
    c.write(out/'reference.json',{k.__name__:c.digest(Path(k.__file__)) for k in [pinch,pinch_shape]})
c.write(out/'pressure.json',pinch.install(sc))
from mathutils import Matrix
from footing import get_xyz
socket=Matrix(s['socket_R'])
g=Matrix.Translation((s['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
inv=b.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
m=np.array(inv.inverted())
q=get_xyz(b.data.vertices)
p=(q@m[:3,:3].T+m[:3,3]+[.18,0,0])*1000
x,y,z=p.T
ids=np.flatnonzero((abs(x)<110)&(abs(y)<110)&(z>-60)&(z<177))
faces=grip.faces(b)
tri=faces[np.isin(faces,ids).all(axis=1)]
np.savez(out/'points.npz',points=p[ids],faces=np.searchsorted(ids,tri),nail=underfur.scalar(b.data,'nails')[ids],
         edge=underfur.scalar(b.data,'Nail margin')[ids])
retained_ids=ids[(p[ids,1]>6)&(p[ids,1]<56)&(p[ids,2]>-39)&(p[ids,2]<30)&(abs(p[ids,0])<75)]
poses=[]
wide=ids[(p[ids,1]>-29)&(p[ids,1]<38)&(p[ids,2]>-45)&(p[ids,2]<6)&(abs(p[ids,0])<70)]
shell=[]
whole=[]
whole_time=[]
all_ids=ids[(p[ids,1]>-80)&(p[ids,1]<80)&(p[ids,2]>-55)&(p[ids,2]<94)&(abs(p[ids,0])<83)]
if "--shape"  in sys.argv:sys.exit(0)
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
coil.install(sc)
import whip,extension,crease,crook_sleeve,crook
if '--push' in sys.argv:import extension_push as extension
whip.install(sc)
extension.install(sc)
if '--elbow' in sys.argv:
    import brace
    c.write(out/'brace.json',brace.install(sc))
crease.settle(b)
biceps.attach(b,arm,sc)
crook_sleeve.settle(b)
crook.attach(b,sc)
import extension_cuff_fix
extension_cuff_fix.settle(b)
graph=c.bpy.context.evaluated_depsgraph_get()
from runners import actors
socket,chain,(upper,fore,hand)=actors(sc)[2][2]['R']
wood=grip.xyz(w,s)
np.savez(out/'wood.npz',pts=millimeters(wood,s['holds']['R']),faces=grip.faces(w))
print('wood',w.name,len(wood),s['holds']['R'],flush=True)
for frame in (600,620,639,655,675,685,687,688,688.125,688.5,689,690):
    t=source(frame)
    sc.frame_set(int(t),subframe=t%1)
    root=(s.matrix_world@g)
    root.translation=s.matrix_world@Vector((s['holds']['R'],0,0))
    mat=root.inverted()
    print(frame,*[np.round(np.array(mat@world(arm,'R_'+z))*1e3,2) for z in ('Upperarm','Forearm','Hand')],flush=True)
    ev=b.evaluated_get(graph)
    np.savez(out/f'{frame}.npz',root=np.array(root),pts=millimeters(grip.xyz(ev,s),s['holds']['R']),faces=grip.faces(ev),
        joints=np.array([mat@world(arm,'R_'+z) for z in ('Upperarm','Forearm','Hand')])*1e3,
        axes=np.array([mat.to_quaternion()@v.rotation_quaternion for v in (upper,fore,hand)]))
print('mods',[(o.name,o.type) for o in b.modifiers],flush=True)
c.bpy.ops.wm.save_as_mainfile(filepath=str(out/'test.blend'),copy=True)
