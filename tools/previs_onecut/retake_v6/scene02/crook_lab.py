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
extension.install(sc)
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
def collisions(pts):
    tree=BVHTree.FromPolygons(pts[idx].tolist(),poly,all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    valid=~(faces[i,:,None]==faces[j,None,:]).any(axis=(1,2))
    i,j=i[valid],j[valid]
    gap=np.linalg.norm(pts[faces[i,:,None]]-pts[faces[j,None,:]],axis=3).min(axis=(1,2))
    if '--cone' in sys.argv:
        row_extra['fixed']=int(((gap>.001)&(j<face_count)).sum())
        row_extra['head']=len(tree.overlap(BVHTree.FromPolygons(pts[head_idx].tolist(),head_poly,all_triangles=True)))
    v=np.c_[faces[i[gap>.001]],faces[j[gap>.001]]]
    return dict(arm_only=v[(armMask[v]>.9).all(1)].tolist(),pelt_only=v[(pelt[v]>.9).all(1)].tolist(),
                fore=v[foreMask[v].all(1)].tolist(),total=len(v),pairs=v.tolist())
def intersect(a,b):
    hits=[]
    for j in range(3):
        origin=a[j]
        ray=a[j-1]-origin
        basis=np.column_stack((b[1]-b[0],b[2]-b[0],-ray))
        if abs(np.linalg.det(basis))<1e-10:continue
        u,v,t=np.linalg.solve(basis,origin-b[0])
        if min(u,v,t)>=-1e-7 and u+v<=1+1e-7 and t<=1+1e-7:
            hits.append((j,t))
    return hits

from mathutils import Quaternion
from crook_cone import covered
camera={r['frame']:r for r in c.read(BASE/'cast05/trajectory.json')['rows']}
full=grip.faces(body)
fur=sc.objects['Hunter B • loose hairs and fur']
fur.hide_viewport=False
active=(z>.57)&(y<-.071)&(y>-.27)&(abs(x)<.14)
subset=np.flatnonzero(active)
np.savez(out/'mesh.npz',indices=subset,rest=base,faces=faces,skin=armMask,pelt=pelt,all_faces=full)
frames=np.r_[np.arange(691.,701.,.5),np.arange(624.,655.01,.25),np.arange(655.5,685.,.5),np.arange(685.,691.,.125)]
if '--fine' in sys.argv:frames=np.arange(691.,701.,.125)
if '--all' in sys.argv:frames=np.r_[frames,np.arange(701.,705.26,.25),np.arange(705.5,725.1,.5)]
if '--full' in sys.argv:frames=np.r_[np.arange(691.,705.26,.125),np.arange(705.5,725.1,.25),np.arange(624.,655.01,.25),np.arange(655.5,685.,.5),np.arange(685.,691.,.125)]
if '--tail' in sys.argv:frames=np.r_[np.arange(701.,705.26,.25),np.arange(705.5,725.1,.5)]
if "--long" in sys.argv:frames=np.r_[np.arange(691.,705.26,.125),np.arange(705.375,725.01,.25)]
print("MODS",[(m.name,m.type,getattr(m,"use_deform_preserve_volume",None)) for m in body.modifiers],flush=True)
if '--sleeve' in sys.argv:
    import crook_sleeve
    c.write(out/'sleeve.json',crook_sleeve.settle(body))
if '--fix' in sys.argv:
    import crook
    c.write(out/'fix.json',crook.attach(body,sc))
c.write(out/'scripts.json',{k:c.digest(HERE/k)for k in ['crook_cone.py','extension.py','press.py','whip.py','crease.py','biceps.py','crook_lab.py']+(['crook.py','crook_form.py']if '--fix'in sys.argv else [])+(['crook_sleeve.py']if '--sleeve'in sys.argv else [])})
def screen(r,m,v):
    xyz=(v@np.transpose(m[:3,:3]))*.001+m[:3,3]
    rel=(xyz-r['position'])@np.array(Quaternion(r['quaternion']).to_matrix())
    return rel[...,:2]/-rel[...,2:]*(854*r['lens']/36)*[1,-1]+[427.,240.]
def inspect(pts,ev,r,row):
    m=np.array(ev.matrix_world)
    inv=np.linalg.inv(m)
    eye=(inv[:3,:3]@r['position']+inv[:3,3])*1000.
    # 対象人物の全身と別オブジェクトの毛皮から遮蔽を測る。
    tree=BVHTree.FromPolygons(pts.tolist(),full.tolist(),all_triangles=True)
    coat=fur.evaluated_get(graph)
    transform=inv@np.array(coat.matrix_world)
    fluff=get_xyz(coat.data.vertices)@transform[:3,:3].T+transform[:3,3]
    fluff*=1000
    over_faces=grip.faces(coat)
    over=BVHTree.FromPolygons(fluff.tolist(),over_faces.tolist(),all_triangles=True)
    results=[]
    for pair in row['pairs']:
        a,b=pts[pair].reshape(2,3,3).astype(float)
        ends=[u[j]*(1-t)+u[j-1]*t for u,v in ((a,b),(b,a))for j,t in intersect(u,v)]
        if len(ends)<2:continue
        uv=screen(r,m,np.array(ends))
        def gap(point):
            d=point-eye
            ray=Vector(d).normalized()
            start=Vector(point)-ray*2400.
            hits=[tr.ray_cast(start,ray)[3] for tr in (tree,over)]
            return [None if h is None else 2400.-h for h in hits]
        dist=[gap(ends[0]*(1-q)+ends[-1]*q) for q in np.linspace(.001,.999,7)]
        results.append(dict(v=pair,kind='skin' if pair in row['arm_only'] else 'pelt' if pair in row['pelt_only'] else 'other',
            occlusion=covered(eye,ends,[(tree,pts,full),(over,fluff,over_faces)]) if '--cone' in sys.argv else None,
            screen=uv.tolist(),mm=float(np.linalg.norm(ends[0]-ends[-1])),depth=dist))
    return results
if '--bones' in sys.argv:
    frames=np.r_[frames,np.arange(701.,705.26,.25),np.arange(705.5,725.1,.5)]
    weights=np.zeros((len(subset),len(names)),'f')
    for n,j in enumerate(subset):
        for g in body.data.vertices[int(j)].groups:weights[n,g.group]=g.weight
    active=(weights>0).any(0)
    labels=[n for n,mask in zip(names,active)if mask]
    np.savez(out/'bones.npz',names=np.array(labels),weights=weights[:,active])
    matrices=[]
    if '--fast' in sys.argv:
        for modifier in body.modifiers:modifier.show_viewport=False
        wood.hide_viewport=True
        fur.hide_viewport=True
if '--cone' in sys.argv:
    # 固定した旧面集合に加え、補正後の重みで主判定に加わる面も調べる。
    mask=np.array([sum(g.weight for g in v.groups if g.group in groups)>.65 for v in body.data.vertices])
    added=full[mask[full].all(1)&~baseMask[full].all(1)]
    removed=faces[~mask[faces].all(1)]
    c.write(out/'mask.json',dict(added=len(added),removed=len(removed),original=len(faces)))
    face_count=len(faces)
    faces=np.r_[faces,added]
    idx,local=np.unique(faces,return_inverse=True)
    poly=local.reshape(-1,3).tolist()
    head={body.vertex_groups[n].index for n in names if 'Head' in n or 'Neck' in n}
    neck=np.array([sum(g.weight for g in v.groups if g.group in head)>.65 for v in body.data.vertices])
    head_idx,head_tri=np.unique(full[neck[full].all(1)],return_inverse=True)
    head_poly=head_tri.reshape(-1,3).tolist()
entries=[]
for i,f in enumerate(frames):
    t=source(float(f))
    sc.frame_set(int(t),subframe=t%1)
    if '--bones' in sys.argv:
        rel=body.matrix_world.inverted()@a.matrix_world
        bones=a.pose.bones
        matrices.append([np.array(rel@bones[n].matrix@bones[n].bone.matrix_local.inverted()@rel.inverted())if n in bones else np.eye(4) for n in labels])
        if i%20==0 or i==len(frames)-1:np.savez(out/'motion.npz',frames=frames[:i+1],basis=np.array(matrices))
        if '--fast' in sys.argv:continue
    ev=body.evaluated_get(graph)
    pts=get_xyz(ev.data.vertices)*1000.
    r=camera[f]
    row_extra={}
    row=dict(frame=float(f),**collisions(pts),**row_extra)
    if row['total'] and '--skip' not in sys.argv:row['sight']=inspect(pts,ev,r,row)
    np.savez(out/('%05d.npz'%int(8*f)),pts=pts[subset],matrix=np.array(ev.matrix_world))
    entries.append(row)
    if (i+1)%10==0:
        c.write(out/'series.json',entries)
        print(f,row['total'],len(row['arm_only']),flush=True)
c.write(out/'series.json',entries)
