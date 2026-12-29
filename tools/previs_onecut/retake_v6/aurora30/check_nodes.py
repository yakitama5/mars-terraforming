"""Blender の空のシーンに原本のベル3基だけを読み込む。レンダーなし。"""
from pathlib import Path
from types import SimpleNamespace
import sys
import bpy

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parents[1]/'v3'), str(here.parents[1]), str(here)]
import vacuum
import thrusters

import orbital_ship
import json
assets = here.parents[1]/'assets'
names = json.loads((assets/'v4_retake_assets/scene07/input.json').read_text())['names']
bells = ['AURORA_ROOT', *[k for k in names if k.startswith('bell_') or k == 'tripo_node_01a28cfa']]
assert len(bells) == 10
cargo, group = orbital_ship.obtain(bpy.context.scene,
    assets/'v2_gallery_models/_pipeline_runs/scene07/colab_bundle/scene07.blend', bells)
root = cargo['AURORA_ROOT']
mesh = cargo['tripo_node_01a28cfa'].data
thrusters.beam = vacuum.beam
engine = thrusters.Engines(group, root, cargo)
result = vacuum.decorate(lambda *_: {})(SimpleNamespace(engines=engine, items=cargo), 'test')
def values(f):
    state = engine.update(f+40, True)
    return state, [(o.data.energy, list(o.data.color)) for o in engine.lights], [
        (v.default_value, z.default_value) for _,v,z in engine.jets]
a = values(331)
b = values(271)
assert a != b and a == values(331)
for m in [*mesh.materials, engine.volume.active_material]:
    assert all(l.is_valid for l in m.node_tree.links)
    print(m.name, len(m.node_tree.nodes), len(m.node_tree.links))
print('VERIFIED', result, a)
