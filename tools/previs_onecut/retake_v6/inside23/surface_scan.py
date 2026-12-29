import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base import *
for o in (b,w):
    print(o.name,o.scale,o.matrix_world.to_scale(),o.data.users)
    for i,mat in enumerate(o.data.materials):
        print(i,mat.name,mat.users,len(mat.node_tree.nodes))
        for bs in mat.node_tree.nodes:
            if bs.type=='BSDF_PRINCIPLED':
                print(bs.name,[(a.name,a.links[0].from_node.name)for a in bs.inputs if a.is_linked])
        print('faces',sum(p.material_index==i for p in o.data.polygons))
    print('attrs',[a.name for a in o.data.attributes])
