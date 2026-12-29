"""撮影前に地表の差し替え位置とマテリアルを確認。レンダリングは行わない。"""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import bpy,loam,fields
scene=bpy.context.scene
if not scene.get('sward_prepared'):
    fields.far_sward(scene)
    scene['sward_prepared']=True
report=loam.install(scene,2)
assert not any(n.type=='BSDF_SHEEN'and not n.outputs[0].is_linked for n in bpy.data.materials[loam.NAME].node_tree.nodes)
print('READY',json.dumps(report))
