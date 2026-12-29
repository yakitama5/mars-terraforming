"""肩と肘の非隣接三角形を、カメラへの投影と変形後のローカル座標で照合する。"""
import pathlib,sys
sys.dont_write_bytecode=True
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np
from footing import world,get_xyz
import grip,daylight,pelage,underfur,biceps
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
sc=c.bpy.context.scene
arm,staff,body,wood=list(grip.actors(sc))[1]
fur=sc.objects['Hunter B • loose hairs and fur']
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,fur,wood):o.hide_viewport=True
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
import press,casting,follow,transfer,math
from throw import world as joint
press.polish(sc)
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
import crease
target=int(np.linalg.norm(get_xyz(body.data.vertices)*1000-[24.170,-146.026,724.121],axis=1).argmin())
if '--fix' in sys.argv:
    change=crease.settle(body)
    assert change['vertex']==target
    c.write(out/'change.json',change)
biceps.attach(body,arm,sc)
graph=c.bpy.context.evaluated_depsgraph_get()
p=get_xyz(body.data.vertices)
x,y,z=p.T
near=(abs(x)<.084)&(y<-.1)&(y>-.231)&(abs(z-.65)<.11)
# 旧画角で突出して見えた皮膚と同一の領域。投影した三角形の最外縁も調べる。
patch=(x>.020)&(x<.051)&(abs(y+.164)<.021)&(abs(z-.666)<.024)
arm_mask=underfur.scalar(body.data,'Arm only')>.9
tri=grip.faces(body)
tri=tri[near[tri].all(1)]
idx,remap=np.unique(tri,return_inverse=True)
faces=remap.reshape(-1,3).tolist()
tracks={r['frame']:r for r in c.read(BASE/'grip06/trajectory.json')['rows']}
rows=[]
for n in np.arange(624.,655.01,.25):
    t=c.source(float(n))
    sc.frame_set(int(t),subframe=t%1)
    ev=body.evaluated_get(graph)
    pts=world(get_xyz(ev.data.vertices),ev)*1000
    upper,fore=[arm.pose.bones['R_'+k]for k in ('Upperarm','Forearm')]
    angle=math.degrees(upper.vector.angle(fore.vector))
    r=tracks[n]
    def project(u):
        v=(u-np.array(r['position'])*1000)@np.array(Quaternion(r['quaternion']).to_matrix())
        return np.array([427.,240.])+v[...,:2]/-v[...,2:]*(854*r['lens']/36)*[1,-1]
    pivot=project(np.array(joint(arm,'R_Forearm'))*1000)
    ft=BVHTree.FromPolygons(pts[idx].tolist(),faces,all_triangles=True)
    pairs=np.asarray(ft.overlap(ft),dtype=int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    test=~(tri[i,:,None]==tri[j,None,:]).any(axis=(1,2))
    i,j=i[test],j[test]
    gap=np.linalg.norm(pts[tri[i,:,None]]-pts[tri[j,None,:]],axis=3).min(axis=(1,2))
    i,j=i[gap>.001],j[gap>.001]
    active=patch[tri[i]].any(1)|patch[tri[j]].any(1)
    skin=arm_mask[tri[i]].all(1)&arm_mask[tri[j]].all(1)
    deformed=get_xyz(ev.data.vertices)
    local=(deformed.astype(float)@np.array(ev.matrix_world)[:3,:3].T)*1000.
    def pairs_of(q):
        tree=BVHTree.FromPolygons(q[idx].tolist(),faces,all_triangles=True)
        pairs=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
        a,b=pairs[pairs[:,0]<pairs[:,1]].T
        ok=arm_mask[tri[a]].all(1)&arm_mask[tri[b]].all(1)
        a,b=a[ok],b[ok]
        gap=np.linalg.norm(q[tri[a,:,None]]-q[tri[b,None,:]],axis=3).min(axis=(1,2))
        return set(zip(a[gap>.001],b[gap>.001]))
    original=set(zip(i[skin],j[skin]))
    centered=pairs_of(local)
    row=dict(frame=n,world=len(original),local=len(centered),pairs=[])
    for a,b in sorted(original|centered):
        v=np.r_[tri[a],tri[b]]
        if n==624:print('PAIR',v,p[v]*1000,local[v],flush=True)
        tags=[{body.vertex_groups[g.group].name:g.weight for g in body.data.vertices[int(j)].groups} for j in v]
        row['pairs'].append(dict(v=v.tolist(),rest=(1000*p[v]).tolist(),pts=local[v].tolist(),xy=project(pts[v]).tolist(),groups=tags,
          weight=underfur.scalar(body.data,'After flexion')[v].tolist(),pelt=underfur.scalar(body.data,'Pelt only')[v].tolist()))
    row['seam_region']=project(pts[target-1:target+5]).tolist()
    row['total_hits']=len(i)
    rows.append(row)
    if n==624:
        np.savez(out/'region.npz',p=p[idx],indices=idx,faces=remap.reshape(-1,3),q=local[idx])
        c.write(out/'first.json',row)
c.write(out/'series.json',rows)
