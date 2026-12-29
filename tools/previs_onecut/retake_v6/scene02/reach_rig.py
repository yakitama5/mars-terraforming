"""固定画角の外縁に現れる面を追跡。露光中の前後、旧処理と新処理を同じリグで比べる。"""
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
    visible=project(pts[idx])
    # 同じ高さで対象面を除いたときの右端との差。肌の三角形のみで比較。
    a0=np.asarray(faces)
    region=patch[tri].any(1)
    M=arm_mask[tri].all(1)
    first=visible[a0[M]].reshape(-1,3,2)
    hot=region[M].repeat(3)
    a=first.reshape(-1,2)
    b=np.roll(first,1,axis=1).reshape(-1,2)
    edge=[]
    xy=visible[patch[idx]]
    for v in np.arange(np.floor(xy[:,1].min())-2,np.ceil(xy[:,1].max())+2,.5):
        ids=((a[:,1]<v)!=(b[:,1]<v))
        A,B=a[ids],b[ids]
        h=hot[ids]
        X=A[:,0]+(v-A[:,1])*(B[:,0]-A[:,0])/(B[:,1]-A[:,1])
        if len(X) and (~h).any():edge.append([v,X.max(),X[~h].max()])
    d=max([v-w for _,v,w in edge]+[0])
    rows.append(dict(frame=n,angle=angle,pivot=pivot.tolist(),patch_min=xy.min(0).tolist(),patch_max=xy.max(0).tolist(),
      self_pairs=len(i),skin_pairs=int(skin.sum()),patch_pairs=int(active.sum()),step=float(d),edge=edge,
      samples=p[tri[i[:4]]].mean(1).tolist()))
    if n%5==0:print(n,angle,len(i),active.sum(),d,flush=True)
c.write(out/'integrated.json',rows)
