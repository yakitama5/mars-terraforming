"""撮影前のシェーダー、コーティングの補間と読込先を検査。Blender の内容は保存しない。"""
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path[:0]=[str(HERE),str(HERE.parent/'lunar'),str(BASE/'v3'),str(BASE/'retake_v4/scene06')]
import eva
import coating
import base06

sc=bpy.context.scene
stage=SimpleNamespace(shell=sc.objects[eva.SHELL],glass=sc.objects[eva.GLASS],body=sc.objects[eva.BODY])
eva.surface(stage.body.data.materials[0],base06.S,True)
eva.surface(stage.shell.data.materials[0],base06.S)
stage.glass.data.materials.clear()
stage.glass.data.materials.append(eva.visor(base06.S))
result=coating.apply(stage)
print('TEST',result['visor'],result['cover'],result['sleeves'])
for obj in (stage.body,stage.shell,stage.glass):
    tree=obj.data.materials[0].node_tree
    mix,=[n.outputs[0] for n in tree.nodes if n.label=='S7 | surface to cabin']
    for f in (0,16,17,35,56,77,88,101,110,111,115):
        sc.frame_set(f)
        assert abs(mix.default_value-coating.strength(f))<.00001
    assert all(link.is_valid for link in tree.links)
    print('PASS',obj.name,len(tree.nodes))
