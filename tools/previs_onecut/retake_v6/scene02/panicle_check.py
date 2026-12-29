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
out=BASE/'branch04'
seed=lens.seed(sc)
tremor.oats(sc,seed)
setup=afterstep.install(sc,seed,c,out,"panicle")
grass=sc.objects['Short sward • seedbed']
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (seed,grass,body):o.hide_viewport=True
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
for k in range(539*8,547*8+1):
    t=k/8
    sc.frame_set(int(t),subframe=t%1)
    o=body.evaluated_get(graph)
    skin=world(get_xyz(o.data.vertices),o)
    near=tri[(np.linalg.norm(skin-root,axis=1)<1.5)[tri].any(axis=1)]
    ids,new=np.unique(near,return_inverse=True)
    tree=BVHTree.FromPolygons(skin[ids].tolist(),new.reshape(-1,3).tolist(),all_triangles=True)
    p,ear=capture(seed)
    v,patch=capture(grass)
    info=report(p-root,xyz,root)
    info.update(metrics(p),section_mm=float(1000*np.linalg.norm(p[7754]-p[7758])),frame=t,body_hits=len(ear.overlap(tree)),grass_hits=len(ear.overlap(patch)),hoof_hits=len(tree.overlap(patch)))
    if not k%8:print(t,info['grass_hits'],info['hoof_hits'],info['body_hits'],flush=True)
    rows.append(info)
c.write(out/'measured.json',dict(setup=setup,rows=rows))
assert all(not r['body_hits']and not r['grass_hits']and not r['hoof_hits']for r in rows)
