"""機体上面の白灯と外板を実測。撮影およびシーンの保存は行わない。"""
import bpy
import json
import sys
import math
import numpy as np
from mathutils import Vector
from pathlib import Path

P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
assert bpy.app.background
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
def guard(*args):
    raise RuntimeError('測量中は撮影禁止')
bpy.app.handlers.render_init.append(guard)
args=sys.argv[sys.argv.index('--')+1:]
src=P/'assets/v2_gallery_models/_pipeline_runs/scene07/colab_bundle/scene07.blend'
dst=P/'assets/v6_retake_assets/scene07'/args[0]
dst.mkdir(exist_ok=True,parents=True)
with bpy.data.libraries.load(str(src),link=False)as(base,scene):
    scene.objects=[key for key in base.objects if key.startswith(('AURORA_ROOT','strobe_','cockpit_hull','tripo_node_01a28cea'))]
def link(ob):
    if not ob or ob.name in sc.objects:return
    sc.collection.objects.link(ob)
    link(ob.parent)
for ob in scene.objects:link(ob)
sc.frame_set(49)
root=sc.objects['AURORA_ROOT']
lamp=sc.objects['strobe_top']
body=next(ob for ob in sc.objects['cockpit_hull'].children_recursive if ob.type=='MESH')
local=root.matrix_world.inverted()@lamp.matrix_world
a=body.matrix_world.inverted()@lamp.matrix_world
hits=[]
for i,r in enumerate([0.,.082,.12,.132,.14,.154,.168,.184]):
    for w in np.arange(96)*2*math.pi/96:
        origin=Vector((r*math.cos(w),r*math.sin(w),.38))
        ok,pt,n,j=body.ray_cast(a@origin,a.to_3x3()@Vector((0.,0.,-1.)))
        if ok:
            point=a.inverted()@pt
            hits.append([i,r,w,*point,j])
report=dict(parent=lamp.parent.name,verts=len(lamp.data.vertices),hull=body.name,
            source=lamp.active_material.name,local=[list(r)for r in local],hits=hits)
print('LAMP',report['parent'],report['source'],report['hull'],report['local'])
for k in range(8):
    z=[p[5] for p in hits if p[0]==k]
    print('RING',k,len(z),np.round(np.percentile(z,[0,50,100]),6)if z else None)
if 'fit' in args:
    import beacon07
    report['fit']=beacon07.fit(lamp,body)
    print('FIT',report['fit'])
(dst/'seat.json').write_text(json.dumps(report,indent=1)+'\n')
