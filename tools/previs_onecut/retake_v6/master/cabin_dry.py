"""接合面の実形状とガラス周囲のノードを測量。レンダーも原板への書き込みも行わない。"""
from pathlib import Path
from types import SimpleNamespace
import sys
import bpy
import json

P=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(P/'retake_v6/scene07'),str(P/'retake_v6/scene06'),str(P/'v3')]
sys.dont_write_bytecode=True
import deposit
import shuttle
import interior,outer07,beacon07
from laminate07 import STUDS

assert bpy.app.background
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
def stop(*args):
    raise RuntimeError('検査では描画禁止')
bpy.app.handlers.render_init.append(stop)
name=sys.argv[sys.argv.index('--')+1]
src=P/'assets/v2_gallery_models/_pipeline_runs/scene07/colab_bundle/scene07.blend'
out=P/'assets/v6_retake_assets/master_tests/port'
out.mkdir(parents=True,exist_ok=True)
with bpy.data.libraries.load(str(src),link=False)as(base,scene):
    scene.objects=[key for key in base.objects if key.startswith(('AURORA_ROOT','strobe_','AUR_glass_','cockpit_hull','tripo_node_01a28cea'))]
def link(ob):
    if not ob or ob.name in sc.objects:return
    sc.collection.objects.link(ob)
    link(ob.parent)
for ob in scene.objects:link(ob)
sc.frame_set(49)
items={ob.name:ob for ob in scene.objects}
ship=SimpleNamespace(root=sc.objects['AURORA_ROOT'],items=items)
ob=next(o for o in items['cockpit_hull'].children_recursive if o.type=='MESH')
mat=ob.active_material
light=beacon07.fit(items['strobe_top'],ob)
r=shuttle.canopy.contours(ship,ob,name)
shuttle.canopy.paint(mat,lambda:shuttle.protect(mat,False,622),r['press']['chart'],name)
inner=outer07.liner(ship,ob,STUDS)
lining=interior.finish(ship)
sc.view_layers[0].update()
tree=mat.node_tree
assert not any(link.is_valid==False for link in tree.links)
result=dict(nodes=len(tree.nodes),links=len(tree.links),pressed=r,lining=lining,trim=inner,light=light)
(out/f'{name}.json').write_text(json.dumps(result,indent=1,default=lambda p:p.item())+'\n')
print('CABIN',len(tree.nodes),len(tree.links),len(r['press']['components']),r['press']['min_area'],light['seal'])
