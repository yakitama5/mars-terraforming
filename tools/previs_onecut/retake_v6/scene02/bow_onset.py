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
seed=lens.seed(sc)
for ob in sc.objects:
    if ob.type in ('MESH','VOLUME','CURVE') and ob!=body:ob.hide_viewport=True
graph=c.bpy.context.evaluated_depsgraph_get()
tri=faces(body.evaluated_get(graph))
sc.frame_set(538,subframe=.55169677734375)
o=body.evaluated_get(graph)
skin=world(get_xyz(o.data.vertices),o)
tree=BVHTree.FromPolygons(skin.tolist(),tri.tolist(),all_triangles=True)
for source in ['branch07','branch08']:
    d=np.load(BASE/source/'actual.npz')
    p=d['positions'][d['frames']==538.5516357421875][0]
    f=faces(seed)
    b=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True)
    hit=[f[i].tolist()for i,j in b.overlap(tree)]
    print(source,hit)
    assert len(hit)==4
