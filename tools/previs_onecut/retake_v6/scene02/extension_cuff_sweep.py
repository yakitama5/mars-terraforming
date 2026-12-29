"""左の手首で、平滑化を控える範囲ごとに交差の発生を調べる。"""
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
import brace_visibility
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from footing import get_xyz
camera={r['frame']:r for r in c.read(BASE/'cast07/trajectory.json')['rows']}
def norm(v):return np.linalg.norm(v,axis=-1)
def cut(u,v):
    m,p=brace_visibility.cuts(u[None],v[None])
    n,q=brace_visibility.cuts(v[None],u[None])
    return np.vstack([p[m],q[n]])
def thickness(a,b):
    # 三角形間の分離軸。平面法線と全ての辺の外積のうち必要な平行移動が最小のものを使う。
    e=np.roll(a,1,axis=0)-a
    f=np.roll(b,1,axis=0)-b
    axes=np.vstack([np.cross(e[:1],e[1:2]),np.cross(f[:1],f[1:2]),np.cross(e[:,None],f[None,:]).reshape(-1,3)])
    axes=axes[norm(axes)>1e-8]
    axes/=norm(axes)[:,None]
    p,q=a@axes.T,b@axes.T
    return min((p.max(0)-q.min(0)).min(),(q.max(0)-p.min(0)).min())
def inspect(tag):
    graph=c.bpy.context.evaluated_depsgraph_get()
    names=[g.name for g in body.vertex_groups]
    labels=np.array([names[max(v.groups,key=lambda w:w.weight).group]if v.groups else '?' for v in body.data.vertices])
    ids=np.flatnonzero(np.isin(labels,['L_Forearm','L_Hand']))
    faces=grip.faces(body)
    region=faces[np.isin(faces,ids).all(1)]
    reduced=np.searchsorted(ids,region).tolist()
    rest=get_xyz(body.data.vertices)
    rows=[]
    # 左手首を中心に、腕と手のウェイトが最も高い三角形を検査。
    for k in sorted(set(range(682*32,688*32+1,4))|set(range(684*32,686*32+1))):
        f=k/32;t=source(f)
        sc.frame_set(int(t),subframe=t%1)
        obj=body.evaluated_get(graph)
        loc=get_xyz(obj.data.vertices)
        mat=np.asarray(obj.matrix_world,dtype=float)
        xyz=1000*(loc@mat[:3,:3].T+mat[:3,3])
        tri=BVHTree.FromPolygons(xyz[ids].tolist(),reduced,all_triangles=True)
        pairs=np.array(tri.overlap(tri),dtype=int).reshape(-1,2)
        i,j=pairs[pairs[:,0]<pairs[:,1]].T
        keep=~(region[i,:,None]==region[j,None,:]).any((1,2))
        i,j=i[keep],j[keep]
        gap=norm(xyz[region[i,:,None]]-xyz[region[j,None,:]]).min((1,2))
        r=dict(frame=f,pairs=[])
        whole=None
        for tri0,tri1 in zip(region[i[gap>.002]],region[j[gap>.002]]):
            u,v=xyz[tri0],xyz[tri1]
            pts=cut(u,v)
            if len(pts)!=2:continue
            def plane(a,b):
                n=np.cross(b[1]-b[0],b[2]-b[0])
                return (a-b[0])@(n/norm(n))
            d1=plane(u,v);d2=plane(v,u)
            depth=min(d1.max(),-d1.min(),d2.max(),-d2.min())
            info=dict(indices=[tri0.tolist(),tri1.tolist()],labels=[labels[tri0].tolist(),labels[tri1].tolist()],
                 length_mm=norm(pts[0]-pts[1]),depth_mm=thickness(u,v),plane_mm=depth,signed_mm=[d1.tolist(),d2.tolist()],
                 rest_mm=(rest[np.r_[tri0,tri1]]*1000).tolist(),world_mm=pts.tolist(),
                 wrist_mm=norm(pts.mean(0)-1000*np.asarray(world(a,'L_Hand'))))
            if f in camera:
                view=camera[f]
                eye=np.asarray(view['position'])*1000
                q=np.asarray(Quaternion(view['quaternion']).inverted().to_matrix())
                xy=(pts-eye)@q.T
                uv=xy[:,:2]*(-854*view['lens']/36/xy[:,2:])
                info['length_px']=norm(uv[0]-uv[1])
                info['xy_px']=(uv.mean(0)*[1,-1]+[427.,240.]).tolist()
                if whole is None:
                    # 全身の三角形を使う。手前の草・被毛・別人は除く。
                    whole=BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)
                dist=[]
                for p in np.linspace(*pts,9):
                    dv=p-eye
                    hit=whole.ray_cast(Vector(eye),Vector(dv/norm(dv)))
                    dist.append(float(norm(dv)-hit[-1])if hit[-1]!=None else -1.)
                info['occlusion_mm']=dist
            r['pairs'].append(info)
        rows.append(r)
    c.write(out/(tag+'.json'),rows)
    print(tag,len(rows),sum(len(v['pairs'])for v in rows),flush=True)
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
import extension_push,brace,crook_sleeve,crook
# 肘の表皮は本番と同じ順番で適用。
extension.settle(body)
crease.settle(body)
biceps.attach(body,a,sc)
crook_sleeve.settle(body)
crook.attach(body,sc)
body.hide_viewport=wood.hide_viewport=True
extension_push.solve(sc)
brace.install(sc)
body.hide_viewport=wood.hide_viewport=False
def settle(body):
    mesh=body.data
    p=get_xyz(mesh.vertices)*1000.
    weight=scalar(mesh,'After flexion')
    # 手首をまたぐ二つの細い三角形の、前腕側の端とそのごく近傍。
    d=np.linalg.norm(p-[29.663,230.713,575.989],axis=1)
    u=np.clip((11.-d)/6.,0.,1.)
    reduce=u*u*(3.-2.*u)
    changed=(reduce*weight)>1.e-8
    assert changed.any()
    weight*=1.-reduce
    scalar(mesh,'After flexion',weight)
    mesh.update()
    return dict(count=int(changed.sum()),indices=np.flatnonzero(changed).tolist())

from underfur import scalar
weight=scalar(body.data,'After flexion')
c.write(out/'fix.json',settle(body))
inspect('fixed')
print('FIXED',flush=True)
p=get_xyz(body.data.vertices)*1000.
for name,center in [('small',[29.663,230.713,575.989]),('upper',[29.869,235.108,574.768])]:
    near=np.linalg.norm(p-center,axis=1)<.04
    override=weight.copy()
    override[near]=0.
    scalar(body.data,'After flexion',override)
    body.data.update()
    inspect(name)
