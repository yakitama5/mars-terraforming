"""静的船体を三角形まで評価し、露光を含めた近接部を独立に検査する。"""
import bpy
import json
import sys
import math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v3'))
import flight
from render import digest, metal

folder = here.parents[1]/'assets/v4_retake_assets/scene01'/sys.argv[sys.argv.index('--')+1]
settings = json.loads((folder/'settings.json').read_text())
assert digest(Path(bpy.data.filepath)) == settings['source']
assert digest(Path(flight.__file__)) == settings['scripts']['v3/flight.py']
sc = bpy.context.scene
metal(sc)
root = flight.build(sc)
sc.frame_set(121)
cam = sc.camera
graph = bpy.context.evaluated_depsgraph_get()
model = []
for part in root.children_recursive:
    if part.type!='MESH':
        continue
    ob = part.evaluated_get(graph)
    if not len(ob.data.polygons):
        continue
    matrix = ob.matrix_world.copy()
    matrix.translation -= root.matrix_world.translation
    mesh = ob.data
    tree = BVHTree.FromPolygons([matrix@v.co for v in mesh.vertices],
                                [tuple(face.vertices) for face in mesh.polygons])
    model.append((part.name,tree,len(mesh.vertices)))

# 6.5秒までは v4 の並進は原本と同一。視線の変更はカメラ中心の最近点に影響しない。
near = []
for tick in range(40*4,96*4+1):
    sc.frame_set(tick//4, subframe=(tick%4)/4)
    eye = cam.matrix_world.translation-root.matrix_world.translation
    distance, name, index = min((hit[3],name,hit[2])
                                for name,bvh,_ in model
                                if (hit:=bvh.find_nearest(eye))[0] is not None)
    near.append(dict(frame=tick/4, distance_m=distance, mesh=name, face=index))

lights = {}
for name in ['Sun_Ship','Rim_ship','Cold_fill','Mars_bounce','Sun_Mars']:
    light = sc.objects[name]
    link = light.light_linking.receiver_collection
    lights[name] = dict(power=light.data.energy, collection=link.name if link else None,
                        mars=bool(link and sc.objects['Mars'] in list(link.all_objects)),
                        count=len(link.all_objects) if link else None)
out = dict(vertices=sum(row[-1] for row in model), pieces=len(model), script=digest(Path(__file__)),
           near=near, nearest=min(near,key=lambda r:r['distance_m']), lights=lights,
           clip=[cam.data.clip_start,cam.data.clip_end], dof=cam.data.dof.use_dof)
(folder/'qa/geometry.json').write_text(json.dumps(out,indent=1))
print('GEOMETRY', {k:v for k,v in out.items() if k!='near'})
