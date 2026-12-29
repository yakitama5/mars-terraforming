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
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,fur):o.hide_viewport=True
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
biceps.attach(body,arm,sc)
mod=body.modifiers[-1]
graph=c.bpy.context.evaluated_depsgraph_get()
u=get_xyz(body.data.vertices)
mask=underfur.scalar(body.data,'After flexion')
attrs=np.stack([underfur.scalar(body.data,n)for n in ('Arm only','Pelt only','After flexion')],axis=1)
mats={q.index:q.name for q in body.vertex_groups}
tracks={r['frame']:r for r in c.read(BASE/'sun09/trajectory.json')['rows']}
def lens(n):
    r=tracks[n]
    return np.array(r['position']),np.array(Quaternion(r['quaternion']).to_matrix()),854*r['lens']/36
def construct(obj,n,area):
    eye,axis,focal=lens(n)
    ev=obj.evaluated_get(graph)
    p=world(get_xyz(ev.data.vertices),ev)
    view=(p-eye)@axis
    xy=np.array([427.,240.])+view[:,:2]/(-view[:,2:])*focal*np.array([1,-1])
    x,y=xy.T
    ids=(x>area[0]-12)&(x<area[2]+12)&(y>area[1]-12)&(y<area[3]+12)
    tri=grip.faces(ev)
    tri=tri[ids[tri].any(axis=1)]
    if not len(tri):return None
    local,idx=np.unique(tri,return_inverse=True)
    tree=BVHTree.FromPolygons(p[local].tolist(),idx.reshape(-1,3).tolist(),all_triangles=True)
    return tree,tri,p,xy
def raycast(n):
    area=(245,214,288,277)
    eye,axis,focal=lens(n)
    shapes=[construct(o,n,area)for o in (body,fur)]
    data=[]
    for y in range(area[1],area[3]):
        for x in range(area[0],area[2]):
            ray=Vector(axis@[(x+.5-427)/focal,(240-y-.5)/focal,-1])
            hits=[]
            for j,shape in enumerate(shapes):
                if shape is None:continue
                tree,tri,pts,xy=shape
                p,normal,index,d=tree.ray_cast(Vector(eye),ray)
                if index is None:continue
                faces=tri[index]
                v=int(faces[np.argmin(np.linalg.norm(pts[faces]-p,axis=1))])
                hits.append(dict(x=x,y=y,obj=j,d=d,v=v,face=faces.tolist(),attr=attrs[v].tolist() if not j else [],
                    local=u[v].tolist()if not j else [],groups={mats[g.group]:round(g.weight,4)for g in body.data.vertices[v].groups}if not j else {}))
            if hits:data.append(min(hits,key=lambda h:h['d']))
    return data
for enabled in [False,True]:
    mod.show_viewport=enabled
    sc.frame_set(int(c.source(639)),subframe=c.source(639)%1)
    graph.update()
    hits=raycast(639)
    c.write(out/('sun09.json' if enabled else 'sun08.json'),hits)
    print(enabled,len(hits),flush=True)
import reach
from throw import world as bone
frames=sorted(set(np.arange(624.,655.01,.25))|{638.75,638.875,639.125,639.25})
def sample(n):
    t=c.source(n)
    sc.frame_set(int(t),subframe=t%1)
    graph.update()
    obj=body.evaluated_get(graph)
    pts=world(get_xyz(obj.data.vertices),obj)
    return pts
old={n:sample(n) for n in frames}
meta=reach.attach(body,arm,sc)
meta['reach_sha256']=c.digest(HERE/'reach.py')
meta['biceps_sha256']=c.digest(HERE/'biceps.py')
print(meta,flush=True)
rest=get_xyz(body.data.vertices)
changed=underfur.scalar(body.data,'Outer upper arm')>0
print('attr',attrs[changed].min(0),attrs[changed].max(0),flush=True)
_,index,counts=np.unique(u,axis=0,return_inverse=True,return_counts=True)
index=index.ravel()
sort=np.argsort(index)
same=index[sort][:-1]==index[sort][1:]
meta['seam_mm']=float(np.linalg.norm(np.diff((rest-u)[sort],axis=0)[same],axis=1).max()*1000)
meta['max_pelt']=float(attrs[changed,1].max())
meta['min_arm']=float(attrs[changed,0].min())
stats=[]
faces=grip.faces(body)
near=(abs(u[:,0])<.084)&(u[:,1]<-.1)&(u[:,1]>-.231)&(abs(u[:,2]-.65)<.11)
tri=faces[near[faces].all(1)]
ids,maps=np.unique(tri,return_inverse=True)
maps=maps.reshape(-1,3).tolist()
def intersections(p):
    coords=p*1000
    tree=BVHTree.FromPolygons(coords[ids].tolist(),maps,all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),int).reshape(-1,2)
    i,j=pairs[pairs[:,0]<pairs[:,1]].T
    keep=changed[tri[i]].any(1)|changed[tri[j]].any(1)
    i,j=i[keep],j[keep]
    d=np.linalg.norm(coords[tri[i,:,None]]-coords[tri[j,None,:]],axis=3).min(axis=(1,2))
    
    affected=set()
    for a,b in zip(i[d>.001],j[d>.001]):
        affected.add((int(a),int(b)))
    return affected
for n in frames:
    new=sample(n)
    delta=np.linalg.norm(old[n]-new,axis=1)*1000
    eye,axis,focal=lens(n)
    def proj(p):
        v=(p-eye)@axis
        return np.array([427,240])+v[:,:2]/-v[:,2:]*[focal,-focal]
    d=np.linalg.norm(proj(old[n][near])-proj(new[near]),axis=1)
    initial,final=intersections(old[n]),intersections(new)
    if final-initial and delta.max()>.001:
        f=np.unique(tri[np.asarray(list(final-initial)).ravel()])
        active=f[delta[f]>.001]
        print('new',n,active[:10],np.round(u[active[:5]]*1000),flush=True)
    shift=new-old[n]
    diff=np.diff(shift[sort],axis=0)[same]
    seam=np.linalg.norm(diff,axis=1).max()
    row=dict(frame=n,seam_mm=float(seam*1000),nonlocal_mm=float(delta[~changed].max()),mm=float(delta.max()),px=float(d.max()),outside_mm=float(delta[~near].max()),
             pelt_mm=float(delta[attrs[:,1]>.01].max()),skin_min=float(attrs[delta>.001,0].min(initial=1.)),
             old_hits=len(initial),new_hits=len(final),added=len(final-initial))
    if abs(n-639)<=.25:
        hits=raycast(n)
        if n==639:c.write(out/'repair.json',hits)
        row['edges']=[max((v['x']for v in hits if v['y']==y and v['d']<1.6),default=None) for y in range(241,260)]
        print(n,row['edges'],flush=True)
    stats.append(row)
c.write(out/'summary.json',dict(meta=meta,rows=stats))
