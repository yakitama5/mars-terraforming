"""F655前後の手首を評価し、同じ投影行列で輪郭を比較する。"""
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
import daylight,pelage,underfur,follow,transfer
prior='--prior' in sys.argv
if prior:sys.path.insert(0,str(BASE/'grip05'))
import press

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
press.polish(sc)
socket=Matrix(staff['socket_R'])
g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
m=np.array(inv.inverted())
q=get_xyz(body.data.vertices)
p=(q@m[:3,:3].T+m[:3,3]+[.18,0,0])*1000
x,y,z=p.T
ids=np.flatnonzero((abs(x)<110)&(abs(y)<110)&(z>-60)&(z<177))
group=body.vertex_groups['R_Hand'].index
from timing import source
from throw import world
rot=np.array(inv.inverted()@body.matrix_world.inverted()@arm.matrix_world)
def at(v):
    return (rot[:3,:3]@np.array(v)+rot[:3,3]+[.18,0,0])*1000
w,e=[at(arm.data.bones['R_'+j].head_local) for j in ('Hand','Forearm')]
print('REST',w,e,flush=True)
v=(e-w)/np.linalg.norm(e-w)
axis=(p-w)@v
rad=np.linalg.norm(p-w-axis[:,None]*v,axis=1)
ids=np.flatnonzero((axis>-135)&(axis<260)&(rad<110))
faces=grip.faces(body)
tri=faces[np.isin(faces,ids).all(axis=1)]
mix=np.array([sum(g.weight for g in body.data.vertices[int(i)].groups if g.group==group) for i in ids])
data=dict(w=w,e=e,p=p[ids],mix=mix,tri=np.searchsorted(ids,tri))
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
if not prior:
    import biceps
    biceps.attach(body,arm,sc)
graph=c.bpy.context.evaluated_depsgraph_get()
from mathutils.bvhtree import BVHTree
result=[]
for n in (639,653,654,655,656,657,685,687,688):
    t=source(n)
    sc.frame_set(int(t),subframe=t%1)
    obj=body.evaluated_get(graph)
    m=np.array(obj.matrix_world)
    data[f'p{n}']=get_xyz(obj.data.vertices)[ids]@m[:3,:3].T+m[:3,3]
    # 前腕と手全体。UVシームの分断による疑似交差を除くため、同一点を共有する三角形を除く。
    pts=data[f'p{n}']*1000
    face=data['tri']
    tree=BVHTree.FromPolygons(pts.tolist(),face.tolist(),all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    valid=~(face[i,:,None]==face[j,None,:]).any(axis=(1,2))
    i,j=i[valid],j[valid]
    gap=np.linalg.norm(pts[face[i,:,None]]-pts[face[j,None,:]],axis=3).min(axis=(1,2))
    i=i[gap>.001]
    print(n,len(i),np.round(p[ids][face[i[:4]]].mean(1)),flush=True)
    result.append(dict(frame=n,count=len(i),points=p[ids][face[i]].mean(1).tolist()))
    data[f'b{n}']=np.array([world(arm,'R_'+j)for j in ('Hand','Forearm')])
    for part in ('Hand','Forearm'):
        bone=arm.pose.bones['R_'+part]
        data[f'{part}{n}']=np.array(arm.matrix_world@bone.matrix@bone.bone.matrix_local.inverted()@arm.matrix_world.inverted()@body.matrix_world@inv)
np.savez(out/('wrist-before.npz' if '--prior' in sys.argv else 'wrist-after.npz'),**data)

c.write(out/('arm-before.json' if prior else 'arm-after.json'),result)
