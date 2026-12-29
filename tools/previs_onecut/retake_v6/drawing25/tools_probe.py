from pathlib import Path
import bpy,sys
import numpy as np
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'retake_v4/scene04'))
from basis04 import CACHE
with bpy.data.libraries.load(str(CACHE/'hand02/animated.blend'),link=False)as (src,dst):
    dst.objects=src.objects
for o in dst.objects:
    if o and any(k in o.name for k in ("encil","uler","orma")):print("SEEN",o.name)
    if not o or not o.parent or o.type!='MESH' or not o.name.startswith('forma_mesh'):continue
    print(o.name,o.parent.name,len(o.data.vertices),o.scale,o.dimensions)
    for i,m in enumerate(o.data.materials):
        verts={j for p in o.data.polygons if p.material_index==i for j in p.vertices}
        if not verts:continue
        x=np.array([o.data.vertices[k].co for k in verts])
        print(i,m.name,len(verts),x.min(0),x.max(0),m.users, set([n.type for n in m.node_tree.nodes]))
from types import SimpleNamespace
sys.path[:0]=[str(Path(__file__).resolve().parent),str(P/'v3')]
import instruments25
for obj in dst.objects:bpy.context.scene.collection.objects.link(obj)
sc=bpy.context.scene
import hashlib
def fingerprint():
    return [hashlib.sha256(np.array([tuple(v.co) for v in o.data.vertices],dtype='f').tobytes()).hexdigest()for o in instruments25.tools(sc)]
before=fingerprint()
instruments25.install(SimpleNamespace(sc=sc))
assert before==fingerprint()
print('VERIFIED geometry',before)
