"""帰路の原本に本番と同じ材質だけを適用して、往路の値と照合する。描画なし。"""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from takes import REF, V6

sys.path.insert(0, str(V6 / 'cladding32'))
import silver
import coatings
import look


def survey():
    assert Path(bpy.data.filepath).stem == 'scene07'
    sc = bpy.context.scene
    sc.frame_set(49)
    shuttle = silver.shuttle
    materials = {coatings.part(sc.objects[name]).active_material
                 for name in (*coatings.WINGS, *coatings.HABITATS, coatings.SILVER)}
    assert len(materials) == 4
    previous = silver.read(REF / 'scene07/aurora30D2/aurora.json')['parts']
    for m in materials:
        look.weather(m)
        for node in m.node_tree.nodes:
            if node.type == 'BUMP' and abs(node.inputs['Distance'].default_value - .00019) < 1.e-6:
                node.inputs['Distance'].default_value *= shuttle.S
        if m.name in previous:
            assert previous[m.name]['unit'] in (*coatings.HABITATS, coatings.SILVER)
            shuttle.protect(m, m.name == coatings.SILVER, 622 + list(previous).index(m.name))
    result = coatings.install(sc.objects, shuttle, 7)
    dest = coatings.survey()
    baseline = silver.read(dest / 'outbound/coatings.json')
    for name, row in result['bounds'].items():
        old = baseline['bounds'][name]
        for key in ('mesh', 'material', 'order', 'nodes', 'links'):
            assert old[key] == row[key], (name, key, old[key], row[key])
    for name, params in result['layers'].items():
        for key, value in params.items():
            old = baseline['layers'][name][key]
            if key == 'bump_m':
                assert np.allclose(value, old, atol=1.e-7)
            else:
                assert value == old, (name, key)
    silver.seal(dest / 'coatings07.json', result)
    print('VERIFIED S7', len(result['bounds']), 'layers', sorted(result['layers']))


if __name__ == '__main__':
    survey()
