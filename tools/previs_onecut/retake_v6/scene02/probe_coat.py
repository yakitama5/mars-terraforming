"""撮影はせず、旧版の腕の各画素から原板の評価面へ光線を戻す。"""
import sys,json
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from footing import world,get_xyz,FUR
import coat,grip

root=HERE.parents[1]/'assets/v6_retake_assets/scene02'
out=root/'hair01'
out.mkdir(exist_ok=True)
sc=c.bpy.context.scene
f=c.source(639)
saved=c.read(root/'sun02/frames/0639.json')
camera=np.array(saved['camera']['camera_world'])
eye=Vector(camera[:3,3])
focal=854*saved['camera']['lens_mm']/36
a,staff,body,_=list(grip.actors(sc))[1]
hair=sc.objects['Hunter B • loose hairs and fur']
for obj in sc.objects:
    if obj.type in ('MESH','CURVE','VOLUME') and obj not in (body,hair):obj.hide_viewport=True
sc.frame_set(int(f),subframe=f%1)
graph=c.bpy.context.evaluated_depsgraph_get()
coat.fibers(hair)
coat.arms(body)
sc.frame_set(int(f),subframe=f%1)
graph.update()
rows={}
def mesh(obj):
    ev=obj.evaluated_get(graph)
    p=world(get_xyz(ev.data.vertices),ev)
    t=grip.faces(ev)
    return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True),t,ev
bh,th,h=mesh(hair)
bb,tb,b=mesh(body)
col=np.empty(len(b.data.vertices),'f')
b.data.attributes['Forearm exposure'].data.foreach_get('value',col)
for y in range(122,290):
    for x in range(189,300):
        ray=Vector(camera[:3,:3]@np.array([(x+.5-427)/focal,(240-y-.5)/focal,-1]))
        hh=bh.ray_cast(eye,ray)
        hit=bb.ray_cast(eye,ray)
        if hit[0] is None:continue
        ids=tb[hit[2]]
        coat_cover=hh[0] is not None and hh[3]<hit[3]
        rows[f'{x},{y}']=dict(hair=coat_cover,face=int(hit[2]),weight=float(np.mean(col[ids])),normal=list(hit[1]),coords=list(hit[0]),
          groups=[(body.vertex_groups[g.group].name,round(g.weight,3))for g in b.data.vertices[int(ids[0])].groups])
c.write(out/'elbow.json',rows)
for x,y in [(240,166),(240,220)]:
    band=[rows[f'{i},{j}']for i in range(x,x+23)for j in range(y,y+30)if f'{i},{j}'in rows]
    print('PROBE',y,len(band),sum(r['hair']for r in band),np.percentile([r['weight']for r in band],[5,50,95]),band[0]['groups'])
for o in (sc.objects[FUR],sc.objects['Wool undercoat'],sc.objects['Ankle wool']):
    data=get_xyz(o.data.shape_keys.key_blocks[0].data)
    print('HAIR',o.name,np.percentile(data,[1,10,50,90,99],axis=0))
    np.save(out/(o.name+'.npy'),data)
