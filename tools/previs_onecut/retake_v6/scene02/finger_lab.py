"""I03g　握りを解く間の肌と柄、非隣接の自己交差、同じ肌の遷移を追う。"""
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
files=['press.py','carpus.py','nip.py','wrist_line.py','finger_lab.py','biceps.py','casting.py','coil.py','transfer.py','follow.py']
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
np.savez(out/'points.npz',points=p[ids],faces=np.searchsorted(ids,tri),nail=underfur.scalar(b.data,'nails')[ids],
         edge=underfur.scalar(b.data,'Nail margin')[ids])
if "--shape" in sys.argv:sys.exit(0)
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
coil.install(sc)
if '--whip' in sys.argv:
    import whip
    c.write(out/"scripts.json",{k:c.digest(HERE/k)for k in files})
    whip.install(sc)
if '--crease' in sys.argv:
    import crease
    crease.settle(b)
biceps.attach(b,arm,sc)
graph=c.bpy.context.evaluated_depsgraph_get()
c.write(out/'grip.json',contact_check.measure(sc,contact_check.times()))
c.write(out/'pads.json',nip.inspect(sc))
sc.frame_set(651)
shaft=contact_check.tree(grip.xyz(w,s),grip.faces(w))
result=[]
for n in [639,*np.arange(686.875,690.03125+1/64,1/64)]:
    f=source(float(n))
    sc.frame_set(int(f),subframe=f%1)
    ev=b.evaluated_get(graph)
    vertices=grip.xyz(ev,s)
    points=millimeters(vertices,s['holds']['R'])
    if not result:
        x,y,z=points.T
        active=(abs(x)<78)&(abs(y)<72)&(z>=-49)&(z<80)
        faces=grip.faces(ev)
        tri=faces[active[faces].all(axis=1)]
        ids,remap=np.unique(tri,return_inverse=True)
        triangles=remap.reshape(-1,3).tolist()
        u,v,t=points[tri].mean(1).T
        index=(abs(u-48)<12)&(v>-12)&(t<-.8)
        thumb=(abs(u-47)<10)&(t>3)&(v>6)&(np.hypot(v,t)<16)
        palm=(t>=3)&~thumb
        tips={}
        for name,ref in [('index',[48,29,-11]),('middle',[17,31,-8]),('ring',[-17,31,-7]),('little',[-45,32,-5]),('thumb',[61,43,15])]:
            tips[name]=int(np.linalg.norm(points-ref,axis=1).argmin())
        pads={'index':index,'thumb':thumb,'palm':palm}
    tree=BVHTree.FromPolygons(points[ids].tolist(),triangles,all_triangles=True)
    overlap=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
    i,j=overlap[overlap[:,0]<overlap[:,1]].T
    count=int(np.sum(~(tri[i,:,None]==tri[j,None,:]).any(axis=(1,2))))
    stats=contact_check.contact(vertices,faces,shaft,s['holds']['R'])
    record=dict(frame=float(n),self_hits=count,shaft_hits=stats['hits'],nearest_vertex_mm=stats['gap_mm'])
    centers=vertices[tri].mean(1)
    near=np.linalg.norm(centers[:,1:],axis=1)<.015
    dist=np.array([shaft.find_nearest(Vector(v))[3] for v in centers[near]])*1000
    for name,mask in pads.items():
        values=dist[mask[near]]
        record[name]=float(values.min()) if len(values) else None
    record['tips']={name:dict(id=j,point_mm=points[j].tolist()) for name,j in tips.items()}
    hand=world(arm,'R_Hand')
    pivot=s.matrix_world@Vector((s['holds']['R'],0,0))
    record['hand']=list(hand)
    record['grip']=list(pivot)
    record['tips']['wrist']=dict(point_mm=millimeters(np.array([s.matrix_world.inverted()@hand]),s['holds']['R'])[0].tolist())
    if len(result)>1:
        for name,tip in record['tips'].items():
            tip['step_mm']=float(np.linalg.norm(np.array(tip['point_mm'])-result[-1]['tips'][name]['point_mm']))
        record['max_step_mm']=float(np.linalg.norm(points[ids]-previous,axis=1).max())
    previous=points[ids]
    result.append(record)
    if count or stats['hits']:print(record,flush=True)
# 柄座標の各頂点は1/64コマ差分、世界座標の手首と握り中心は同じ時刻の位置差から計測する。
dt=1/(30*64)
for i in range(2,len(result)-1):
    a,m,z=result[i-1:i+2]
    def stats(p):
        v=np.diff(np.asarray(p),axis=0)/dt
        change=np.linalg.norm(v[1]-v[0])
        return dict(in_mps=v[0].tolist(),out_mps=v[1].tolist(),jump_mps=float(change),acceleration_mps2=float(change/dt))
    for name,tip in m['tips'].items():
        tip.update(stats([np.array(r['tips'][name]['point_mm'])*.001 for r in (a,m,z)]))
    for key in ('hand','grip'):
        m[key+'_motion']=stats([r[key]for r in (a,m,z)])
    m['relative']=stats([np.subtract(r['hand'],r['grip']) for r in (a,m,z)])
c.write(out/'release.json',result)
print(len(result),sum(v['self_hits'] for v in result),sum(v['shaft_hits'] for v in result),flush=True)
