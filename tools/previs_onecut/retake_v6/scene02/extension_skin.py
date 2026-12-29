"""右腕と毛皮の境界にある自己交差の寄与を補正前後で分離する。"""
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
import extension,crease
from mathutils.bvhtree import BVHTree
from footing import get_xyz
whip.install(sc)
crease.settle(body)
biceps.attach(body,a,sc)
names=[v.name for v in body.vertex_groups]
arm=[k for k in names if k.startswith(('R_Upperarm','R_Forearm','R_Hand'))]
groups={body.vertex_groups[n].index for n in arm}
baseMask=np.array([sum(g.weight for g in v.groups if g.group in groups)>.65 for v in body.data.vertices])
x,y,z=get_xyz(body.data.vertices).T
fore={body.vertex_groups[n].index for n in ('R_Forearm','R_Hand')}
foreMask=np.array([sum(g.weight for g in v.groups if g.group in fore)>.65 for v in body.data.vertices])
armMask=underfur.scalar(body.data,'Arm only')
pelt=underfur.scalar(body.data,'Pelt only')
base=get_xyz(body.data.vertices)
faces=grip.faces(body)
faces=faces[baseMask[faces].all(axis=1)]
idx,local=np.unique(faces,return_inverse=True)
poly=local.reshape(-1,3).tolist()
graph=c.bpy.context.evaluated_depsgraph_get()
verts=np.flatnonzero(baseMask & (z>.608))
verts=verts[verts<24000]
edges=np.empty((len(body.data.edges),2),'i')
body.data.edges.foreach_get('vertices',edges.ravel())
np.savez(out/'geometry.npz',rest=base,edges=edges,tri=faces,skin=armMask,pelt=pelt)
details=[dict(id=int(j),xyz=base[j].tolist(),skin=float(armMask[j]),pelt=float(pelt[j]),
    groups={names[g.group]:g.weight for g in body.data.vertices[int(j)].groups})for j in verts]
c.write(out/'location.json',details)
print('ARM',len(idx),len(verts),'exposed',int((armMask[verts]>.9).sum()),'pelt',int((pelt[verts]>.9).sum()),flush=True)
def collisions(pts):
    tree=BVHTree.FromPolygons(pts[idx].tolist(),poly,all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    valid=~(faces[i,:,None]==faces[j,None,:]).any(axis=(1,2))
    i,j=i[valid],j[valid]
    gap=np.linalg.norm(pts[faces[i,:,None]]-pts[faces[j,None,:]],axis=3).min(axis=(1,2))
    v=np.c_[faces[i[gap>.001]],faces[j[gap>.001]]]
    return dict(arm_only=v[(armMask[v]>.9).all(1)].tolist(),pelt_only=v[(pelt[v]>.9).all(1)].tolist(),
                fore=v[foreMask[v].all(1)].tolist(),total=len(v),pairs=v.tolist())
c.write(out/'rest.json',collisions(base*1000))
early='--early' in sys.argv
frames=np.arange(685.,691.0625,.0625)
if early:
    # 衣装とUVの補正は静的なため、以前の寄りの画角でも計測する。
    frames=np.r_[np.arange(624.,655.01,.25),np.arange(655.5,685.,.5),np.arange(691.,701.,.5)]
    c.write(out/'scripts.json',{k:c.digest(HERE/k)for k in ('extension_skin.py','extension.py','whip.py','press.py','crease.py','biceps.py')})
    camera={r['frame']:r for r in c.read(BASE/'cast05/trajectory.json')['rows']}
    from mathutils import Quaternion
    def projected(ev,pts,f):
        r=camera[f]
        m=np.array(ev.matrix_world)
        xyz=(pts@np.transpose(m[:3,:3]))*.001+m[:3,3]
        v=(xyz-r['position'])@np.array(Quaternion(r['quaternion']).to_matrix())
        return v[:,:2]/-v[:,2:]*(854*r['lens']/36)*[1,-1]
for k in ('before','after'):
    if k=='after':extension.install(sc)
    rows=[]
    strip=[]
    view=[]
    for f in frames:
        t=source(float(f))
        sc.frame_set(int(t),subframe=t%1)
        ev=body.evaluated_get(graph)
        pts=get_xyz(ev.data.vertices)*1000.
        strip.append(pts[verts])
        if early and f in camera:view.append(projected(ev,pts[verts],f))
        rows.append(dict(frame=float(f),**collisions(pts)))
    if early:
        if k=='before':
            old=np.array(strip)
            screen=np.array(view)
        else:
            delta=np.linalg.norm(np.array(strip)-old,axis=2)
            pixels=np.linalg.norm(np.array(view)-screen,axis=2)
            c.write(out/'shift.json',dict(total=len(rows),projections=len(view),
                    max_local_mm=float(delta.max()),max_px=float(pixels.max()),
                    max_exposed_px=float(pixels[:,armMask[verts]>.9].max())))
    else:np.savez(out/(k+'.npz'),ids=verts,positions=np.array(strip))
    c.write(out/(k+'.json'),rows)
    print(k,sum(r['total']for r in rows),{attr:sum(len(r[attr])for r in rows)for attr in ('arm_only','pelt_only','fore')},flush=True)
