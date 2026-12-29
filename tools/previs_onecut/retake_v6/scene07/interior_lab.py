"""窓を直進する透過光線の最初の不透明面を測定。CPUのみ。"""
from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
import bpy,numpy as np
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
P=Path(__file__).resolve().parents[2]
base=P/'assets/v2_gallery_models/_pipeline_runs/scene07/colab_bundle/scene07.blend'
dst=P/'assets/v6_retake_assets/scene07'
out=dst/sys.argv[-1]
out.mkdir(exist_ok=True)
sc=bpy.context.scene
assert bpy.app.background
sc.render.engine='BLENDER_WORKBENCH'
def forbidden(*unused):raise RuntimeError('測量中は撮影禁止')
bpy.app.handlers.render_init.append(forbidden)
with bpy.data.libraries.load(str(base),link=False)as(src,tgt):
    names=[v for v in src.objects if v.startswith(('AUR_glass_','AURORA_ROOT','tripo_node_01a28ce','cockpit_hull','cabin_','AUR_console','Instrument pad','Display rail','Arm support','Cabin floor'))]
    tgt.objects=names
def link(o):
    if o.name in sc.objects:return
    sc.collection.objects.link(o)
    if o.parent:link(o.parent)
for o in tgt.objects:link(o)
sc.frame_set(49)
root=sc.objects['AURORA_ROOT']
items={o.name:o for o in tgt.objects}
root.animation_data_clear()
root.location=(0.,0.,0.)
root.rotation_mode='QUATERNION'
root.rotation_quaternion=Quaternion()
bpy.context.view_layer.update()
sys.path[:0]=[str(Path(__file__).parent),str(P/'retake_v6/scene06'),str(P/'retake_v4/scene06'),str(P/'v3')]
import cabin
cabin.hinge(items,sc.collection,root)
bpy.context.view_layer.update()
rigs={}
for name in ['cockpit_hull','cabin_console','cabin_seat']:
    print(name,[(x.name,x.type)for x in items[name].children_recursive],flush=True)
for name,ob in items.items():
    if ob.type!='MESH':continue
    d=ob.data
    v=np.empty((len(d.vertices),3),'f')
    d.vertices.foreach_get('co',v.ravel())
    m=np.array(root.matrix_world.inverted()@ob.matrix_world)
    p=v@m[:3,:3].T+m[:3,3]
    if np.max(p[:,1])<13.:continue
    d.calc_loop_triangles()
    tri=np.empty((len(d.loop_triangles),3),'i')
    d.loop_triangles.foreach_get('vertices',tri.ravel())
    rigs[name]=(BVHTree.FromPolygons(p.tolist(),tri.tolist(),all_triangles=True),p,tri)
    if '--mesh' in sys.argv and name.startswith('tripo_node_'):
        np.savez(out/(name+'.npz'),points=p,tri=tri,local=v,m=m)
def view(f):
    r=json.loads((dst/'exchange10/frames'/f'{f:04}.json').read_text())['state']['view']
    camera=r['camera']
    mat=np.linalg.inv(r['actual']['AURORA_ROOT']['matrix'])@np.array(camera['camera_world'])
    eye=Vector(mat[:3,3])
    focus=camera['lens_mm']*1280/camera['sensor_mm']
    def trace(x,y):
        ray=Vector(mat[:3,:3]@np.array([x+.5-640,360-y-.5,-focus])).normalized()
        q=[]
        for name,(tree,p,tri)in rigs.items():
            hit,n,k,d=tree.ray_cast(eye,ray)
            if hit is not None:q.append((d,name,k,list(hit),list(n)))
        return sorted(q)
    return trace
trace=view(179)
from collections import Counter
hull='tripo_node_01a28cea'
pane='AUR_glass_fwd_flank_1'
def split(x,y):
    q=trace(x,y)
    return (q[0] if q else None,next((k for k in q if not k[1].startswith('AUR_glass_')),None))
def local_light(pt,axis,distance=10):
    vec=Vector(axis).normalized()
    hits=[]
    for name,(tree,_,_)in rigs.items():
        if name.startswith('AUR_glass'):continue
        hit,n,k,d=tree.ray_cast(Vector(pt)+.00002*vec,vec,distance)
        if hit is not None:hits.append((float(d),name))
    return min(hits)if hits else None
s179=json.loads((dst/'exchange10/frames/0179.json').read_text())['state']['view']['actual']
sun=(np.linalg.inv(s179['AURORA_ROOT']['matrix'])@np.array(s179['Lunar noon']['matrix']))[:3,2]
sun=sun/np.linalg.norm(sun)
lamps=[(.411,14.827,1.077),(.77,14.95,.314),(.45,15.013,1.076),(.28,15.292,.17),(-.467,14.321,.774),(.887,14.54,.49)]
points=[]
for y in range(425,460):
    for x in range(1002,1092):
        g,q=split(x,y)
        points.append((g,q))
print('HITS',Counter((g[1],q[1])for g,q in points))
xyz=np.array([q[3]for g,q in points])
norm=np.array([q[4]for g,q in points])
depth=np.array([q[0]-g[0]for g,q in points])
c=xyz.mean(0)
d=np.linalg.norm(xyz-c,axis=1).argmin()
c=xyz[d];normal=norm[d]
print('MED',c,normal,'sun',sun,'cos',normal@sun)
for j,vec in enumerate([sun,*[np.array(a)/root.scale.x-c for a in lamps]]):
    print('LIGHT',j,(normal@vec)/np.linalg.norm(vec),local_light(c,vec,np.linalg.norm(vec) if j else 5))
print('DEPTH',np.quantile(depth*root.scale.x,[0,.5,1]))
np.savez(out/'sample.npz',xyz=xyz,norm=norm,depth=depth,tri=np.array([q[2]for g,q in points]),sun=sun)
if '--grid' in sys.argv:
    hit=[]
    for y in range(283,496,3):
        for x in range(849,1161,3):
            g,q=split(x,y)
            if not g or g[1]!=pane or not q or q[1]!=hull:continue
            hit.append((x,y,q[2],*q[3],*q[4]))
    np.save(out/'grid.npy',np.array(hit))
if '--finish' in sys.argv:
    from types import SimpleNamespace
    import shuttle,laminate07 as canopy,look,interior
    ship=SimpleNamespace(items=items,root=root,group=sc.collection)
    ob=items[hull]
    rails=canopy.contours(ship,ob,'exchange10')
    mat=ob.active_material
    look.weather(mat)
    canopy.paint(mat,lambda:shuttle.protect(mat,False,622),rails['press']['chart'],'exchange10')
    def snapshot():
        result={}
        for o in sc.objects:
            if o.type!='MESH':continue
            materials=[(m.name,len(m.node_tree.links)if m.node_tree else 0)for m in o.data.materials if m and m!=mat]
            result[o.name]=(o.matrix_world.copy(),canopy.local(o,root),materials)
        return result
    before=snapshot()
    record=interior.finish(ship)
    print('FINISH',record,len(mat.node_tree.nodes),len(mat.node_tree.links))
    assert all(link.is_valid for link in mat.node_tree.links)
    (out/'finish.json').write_text(json.dumps(record))
    import hashlib
    after=snapshot()
    assert before.keys()==after.keys()
    assert all(a==after[k][0] and np.array_equal(b,after[k][1]) and c==after[k][2] for k,(a,b,c)in before.items())
    print('MATERIAL SHARED',[(name,o.type)for name,o in items.items()if o.type=='MESH' and o.active_material==mat])
    print('BSDF',[(n.name,n.type)for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'])
    assert not bpy.app.is_job_running('RENDER')
    (out/'scripts.json').write_text(json.dumps({n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in ['interior.py','interior_lab.py']}))
    def smooth(v):
        q=np.clip(v,0.,1.)
        return q**3*(10.+q*(6.*q-15.))
    def values(p):
        u,v,h=interior.chart(p).T
        mask=smooth((u+.032)/.034)*smooth((.282-u)/.059)
        mask*=smooth((v+.178)/.045)*smooth((.272-v)/.048)*smooth((.023-abs(h))/.014)
        d=u-.041-.055*smooth((abs(v-.041)-.115)/.111)
        skin=smooth((d+.006)/.018)
        seam=smooth((.006-abs(d-.003))/.005)
        rgb=(1-skin[:,None])*[.93,.976,1.]+skin[:,None]*[.288,.419,.528]
        gain=1.-mask[:,None]+mask[:,None]*rgb*(1-.51*seam[:,None])
        return mask,skin,seam,gain
    pts=canopy.local(ob,root)
    tri=rigs[hull][2]
    rigs[hull]=(BVHTree.FromPolygons(pts.tolist(),tri.tolist(),all_triangles=True),pts,tri)
    uvh=interior.chart(pts)[tri]
    overlap=(uvh.min(1)<[.282,.272,.023]).all(1)&(uvh.max(1)>[-.032,-.178,-.023]).all(1)
    tri_ids=np.flatnonzero(overlap)
    def components(ids):
        groups=[]
        for face in tri[ids]:
            bag=set(face)
            others=[]
            for s in groups:
                if s&bag:bag.update(s)
                else:others.append(s)
            groups=[*others,bag]
        return groups
    group=components(tri_ids)
    print('SUPPORT',len(tri_ids),len(group),[len(a)for a in group])
    print('bounds',pts[tri[overlap]].min((0,1)),pts[tri[overlap]].max((0,1)))
    scenes=[]
    mask,skin,seam,gain=values(xyz)
    angles=norm@sun
    blocked=[local_light(p,sun)for p in xyz]
    stats={'n':len(points),'glass':pane,'hull':hull,'depth_m':np.percentile(depth*root.scale.x,[0,50,100]).tolist(),
        'faces':len(np.unique([q[2]for g,q in points])),'solar_cos':np.percentile(angles,[0,50,100]).tolist(),
        'solar_clear':sum(b is None for b in blocked),'solar_source':sun.tolist(),
        'skin':int((skin>.5).sum()),'seam':int((seam>.5).sum()),'gain':np.percentile(gain,[5,50,95],axis=0).tolist()}
    # 艶・ガラス反射・露光を除いた、直接光の拡散成分に限定した相対比較。
    from pathlib import Path
    source=np.load(dst/'chartPort02/coating.npz')
    which=np.array([q[2] for g,q in points])
    ids=np.searchsorted(source['faces'],which)
    assert (source['faces'][ids]==which).all()
    tex=source['model_basecolor'][ids]
    direct=tex*angles[:,None]
    stats['raw_basecolor']=np.percentile(tex,[5,50,95],axis=0).tolist()
    for name,data in [('before',direct),('after',direct*gain)]:
        luma=data@np.array([.2126,.7152,.0722])
        bounds=np.percentile(luma,[5,50,95])
        stats[name]=dict(diffuse_proxy=bounds.tolist(),range=float(bounds[2]-bounds[0]))
    stats['surface_single_component']=len(group)==1
    stats['tri_aabbs']=int(overlap.sum())
    stats['protected_objects']=len(before)
    stats['nodes']=len(mat.node_tree.nodes)
    stats['links']=len(mat.node_tree.links)
    stats['through']=dict(Counter(name for pt in xyz for name in [next((name for name,(tree,_,_)in rigs.items() if name.startswith('AUR_glass') and tree.ray_cast(Vector(pt),Vector(sun))[0]is not None),'none')]))
    stats['lamp_centers']=[]
    for j,loc in enumerate(lamps):
        vec=np.array(loc)/root.scale.x-xyz
        eta=np.linalg.norm(vec,axis=1)
        dot=(norm*vec).sum(1)/eta
        valid=sum(v>0 and local_light(p,delta,h) is None for p,delta,h,v in zip(xyz,vec,eta,dot))
        stats['lamp_centers'].append(dict(index=j,front_and_clear=int(valid)))
    print('PATH',stats,flush=True)
    (out/'path.json').write_text(json.dumps(stats,indent=2))
    if '--views' in sys.argv:
        for file in sorted((dst/'exchange10/frames').glob('*.json')):
            f=int(file.stem)
            if f<115:continue
            r=json.loads(file.read_text())['state']['view']
            camera=r['camera']
            mat=np.linalg.inv(camera['camera_world'])@np.array(r['actual']['AURORA_ROOT']['matrix'])
            clip=pts[tri[overlap].ravel()]@mat[:3,:3].T+mat[:3,3]
            if (clip[:,2]>=0).any():continue
            xy=[640,360]+camera['lens_mm']*1280/camera['sensor_mm']*clip[:,:2]*[-1.,1.]/clip[:,2:3]
            a,b=np.maximum(np.floor(xy.min(0)).astype(int),0)
            z,t=np.minimum(np.ceil(xy.max(0)).astype(int),[1280,720])
            if a>=z or b>=t:continue
            trace=view(f)
            detail=[]
            step=1
            for y in range(b,t,step):
                for x in range(a,z,step):
                    first,q=split(x,y)
                    if q is None or q[1]!=hull or not overlap[q[2]]:continue
                    detail.append((x,y,first[1],q[2],q[3]))
            if not detail:continue
            msk,pad,groove,gain=values(np.array([q[-1]for q in detail]))
            keep=msk>.00001
            if not keep.any():continue
            seen=[q for q,k in zip(detail,keep)if k]
            if f==304:
                # 側方からは右舷の別のガラス越しにも同じ斜面が見える。
                extra=[dict(x=x,y=y,tri=k,local=p,path=[item[1]for item in trace(x,y)]) for x,y,g,k,p in seen]
                (out/'side.json').write_text(json.dumps(extra,indent=2))
            coord=np.array([q[:2]for q in seen])
            hits=Counter(q[2] for q in seen)
            rec=dict(frame=f,stride=step,apertures=hits,bounds=[coord.min(0).tolist(),coord.max(0).tolist()],rim=int(((groove>.5)&keep).sum()))
            scenes.append(rec)
            print('SEEN',f,dict(hits),rec['bounds'],flush=True)
        assert all(set(r['apertures'])==({'AUR_glass_aft_flank_1'} if r['frame']==304 else {pane}) for r in scenes)
        (out/'visible.json').write_text(json.dumps(scenes,indent=2))
