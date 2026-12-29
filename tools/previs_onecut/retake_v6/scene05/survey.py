from pathlib import Path
import sys,os
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'retake_v4/scene05'),str(Path(__file__).resolve().parent)]
import shoot05,bpy,numpy as np
from base05 import *
from mathutils import Vector
folder=Path(sys.argv[sys.argv.index('--')+1])
assert os.environ['MARS_SERIAL_LOCK']==str(ROOT/'assets/v6_retake_assets/cycles.lock')
shot=shoot05.rig(bpy.context.scene,folder,'launch')
r=shoot05.update(shot,'frames',144)
dg=shot.dawn.depsgraph
origin=shot.cape.root.evaluated_get(dg).matrix_world.inverted()
bounds=[]
for obj in shot.dawn.objects:
    if obj.type not in ('MESH','CURVE') or obj.hide_render:continue
    o=obj.evaluated_get(dg)
    m=origin@o.matrix_world
    coords=np.array([list(m@Vector(p)) for p in o.bound_box])
    bounds.append(dict(name=obj.name,parent=obj.parent.name if obj.parent else None,
        lo=coords.min(0).tolist(),hi=coords.max(0).tolist(),
        materials=[s.material.name for s in obj.material_slots if s.material]))
dump(folder/'bounds.json',bounds)
print('VERIFIED',len(bounds),flush=True)
