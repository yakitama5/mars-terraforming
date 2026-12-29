"""手の握り座標とリグの接続、指腹の距離を記録する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,contact_check,casting
from footing import get_xyz
import numpy as np
from mathutils import Matrix
import daylight,pelage,underfur,follow,transfer,nip,press

sc=c.bpy.context.scene
arm,staff,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)

underfur.install(sc,orig)
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
c.write(out/'scripts.json',{f:c.digest(HERE/f) for f in
    ('wrist_line.py','biceps.py','carpus.py','press.py','nip.py','press_lab.py','casting.py','underfur.py',
     'olecranon.py','follow.py','transfer.py','opposition.py','contact_check.py','pad_check.py')})
c.write(out/'style.json',press.polish(sc))
socket=Matrix(staff['socket_R'])
g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
m=np.array(inv.inverted())
q=get_xyz(body.data.vertices)
p=(q@m[:3,:3].T+m[:3,3]+[.18,0,0])*1000
x,y,z=p.T
ids=np.flatnonzero((abs(x)<110)&(abs(y)<110)&(z>-60)&(z<177))
group=body.vertex_groups['R_Hand'].index
mix=np.zeros(len(x))
mix[ids]=[sum(g.weight for g in body.data.vertices[int(i)].groups if g.group==group) for i in ids]
faces=grip.faces(body)
tri=faces[np.isin(faces,ids).all(axis=1)]
np.savez(out/'points.npz',points=p[ids],mix=mix[ids],arm=underfur.scalar(body.data,'Forearm exposure')[ids],
         faces=np.searchsorted(ids,tri),nail=underfur.scalar(body.data,'nails')[ids])
c.write(out/'ik.json',casting.solve(sc,True,True,True))
c.write(out/'follow.json',follow.install(sc))
c.write(out/'transfer.json',transfer.install(sc))
import biceps
c.write(out/'elbow.json',biceps.attach(body,arm,sc))
rows=contact_check.measure(sc,contact_check.times())
c.write(out/'grip.json',rows)
print('Wrist',[(q['frame'],q['hits']) for q in rows if q['hits']][:12],flush=True)
c.write(out/'pads.json',nip.inspect(sc))
