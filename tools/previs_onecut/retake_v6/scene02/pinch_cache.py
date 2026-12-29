"""I03h　握りを解く間の肌と柄、非隣接の自己交差、同じ肌の遷移を追う。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,contact_check,casting,follow,transfer
import daylight,pelage,underfur,press
from timing import source
from pad_check import millimeters
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
from throw import world
import biceps,coil,nip
files=['press.py','carpus.py','nip.py','wrist_line.py','pinch_cache.py','biceps.py','casting.py','coil.py','transfer.py','follow.py']
if '--whip' in sys.argv:files.append('whip.py')
if '--crease' in sys.argv:files.append('crease.py')
c.write(out/'scripts.json',{k:c.digest(HERE/k)for k in files})
sc=c.bpy.context.scene
arm,s,b,w=list(grip.actors(sc))[1]
for obj in sc.objects:
    if obj.type in ('MESH','VOLUME','CURVE') and obj not in (b,w):obj.hide_viewport=True
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
c.write(out/'style.json',press.polish(sc))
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
import whip,extension,crease,crook_sleeve,crook
ad=b.data.shape_keys
raw=np.array([(get_xyz(k.data)[ids]-q[ids])@m[:3,:3].T*1000 for k in ad.key_blocks[1:]],'f')
np.savez(out/'rest.npz',points=p[ids],faces=np.searchsorted(ids,tri),nail=underfur.scalar(b.data,'nails')[ids],
         edge=underfur.scalar(b.data,'Nail margin')[ids],raw=raw,
         shaft=millimeters(grip.xyz(w,s),s['holds']['R']),tri=grip.faces(w))
b.hide_viewport=w.hide_viewport=True
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
coil.install(sc)
whip.install(sc)
extension.install(sc)
crease.settle(b)
biceps.attach(b,arm,sc)
crook_sleeve.settle(b)
crook.attach(b,sc)
ts=np.arange(686.75,690.26,1/64.)
motion=[]
for n in ts:
    t=source(float(n))
    sc.frame_set(int(t),subframe=t%1)
    delta=g.inverted()@s.matrix_world.inverted()@arm.matrix_world@arm.pose.bones['R_Hand'].matrix@socket.inverted()@g
    offset=Matrix.Translation((.18,0.,0.))
    motion.append(np.array(offset@delta@offset.inverted()))
np.savez(out/'motion.npz',frames=ts,transforms=np.array(motion))
print(len(ids),raw.shape,ts.size,np.array(motion)[80])
