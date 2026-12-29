"""原板に適用して、床、株、マンモスとの交差を調べる。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from bedding import *
from footing import FUR,get_xyz,world
from mathutils.bvhtree import BVHTree
from grip import faces
import tremor,lens,afterstep

sc=c.bpy.context.scene
body=sc.objects[FUR].parent
tremor.calibrate(c.read(BASE/'oat05/rail.json')['chosen'])
afterstep.prepare(c)
out=BASE/'branch06'
field=c.fields.Fields(sc)
seed=lens.seed(sc)
tremor.oats(sc,seed)
setup=afterstep.install(sc,seed,c,out,"panicle")
import stem_rig
setup['grains']=stem_rig.install(sc,seed,c,out)
link=sc.objects[stem_rig.LINK]
qa,_=c.footing.prepare(sc,field)
c.write(out/'foot.json',qa)
grass=sc.objects['Short sward • seedbed']
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (seed,grass,body,link):o.hide_viewport=True
graph=c.bpy.context.evaluated_depsgraph_get()
tri=faces(body.evaluated_get(graph))
def capture(o):
    model=o.evaluated_get(graph)
    p=world(get_xyz(model.data.vertices),model)
    return p,BVHTree.FromPolygons(p.tolist(),faces(model).tolist(),all_triangles=True)
root=np.array(seed.location)
xyz=np.array(lens.GEOMETRY[0])*SCALE
from strain import mesh
_,metrics=mesh()
rows=[]
last=None
previous=None
evidence=[]
links=[]
times=np.unique(np.r_[np.arange(536.,538.,.125),np.load(out/'grains.npz')['frames'],
                      np.arange(538.551513671875,538.55194,1/16384),np.arange(538.5546875,538.75,1/128),
                      np.arange(538.75,541.25,1/16)])
for t in times:
    t=float(t)
    sc.frame_set(int(t),subframe=t%1)
    o=body.evaluated_get(graph)
    skin=world(get_xyz(o.data.vertices),o)
    near=tri[(np.linalg.norm(skin-root,axis=1)<1.5)[tri].any(axis=1)]
    ids,new=np.unique(near,return_inverse=True)
    tree=BVHTree.FromPolygons(skin[ids].tolist(),new.reshape(-1,3).tolist(),all_triangles=True)
    p,ear=capture(seed)
    v,patch=capture(grass)
    twig,wire=capture(link)
    evidence.append(p)
    links.append(twig)
    onset_hits=None
    if t==538.5:pre=p
    if t==538.5516357421875:contact=p
    if 538.55169677734375<=t<538.625:pre=contact
    if t==538.625:pre=evidence[np.where(times==538.5)[0][0]]
    if 538.551<=t<=538.625:
        onset_hits=len(tree.overlap(BVHTree.FromPolygons(pre.tolist(),faces(seed).tolist(),all_triangles=True)))
    if 538.551<=t<=538.625:print(t,onset_hits,len(ear.overlap(tree)),flush=True)
    failed=[]
    last=p
    info=report(p-root,xyz,root)
    info.update(onset_hits=onset_hits,invalid=failed,wire_hits=len(wire.overlap(tree))+len(wire.overlap(patch)),wire_ground_mm=float(1000*clearance(twig).min()),section_mm=float(1000*np.linalg.norm(p[7754]-p[7758])),frame=t,body_hits=len(ear.overlap(tree)),grass_hits=len(ear.overlap(patch)),hoof_hits=len(tree.overlap(patch)))
    if not t%1:print(t,info['grass_hits'],info['hoof_hits'],info['body_hits'],len(failed),info['wire_ground_mm'],flush=True)
    rows.append(info)
np.savez(out/'actual.npz',positions=evidence,links=links,frames=[r['frame']for r in rows])
c.write(out/'measured.json',dict(setup=setup,rows=rows))
assert all(not r['body_hits']and not r['grass_hits']and not r['hoof_hits']for r in rows)
