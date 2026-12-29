"""吸収を有効にした撮影コードが旧版から焼いた接触表を再現するか、別の場所で一から計算。"""
from pathlib import Path
import sys
import numpy as np
import json
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'scene05'))
import deluge_bake as source
import deluge,deluge_check

def measure(name):
    assert bpy.app.background
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    origin=deluge.ARMS
    probe=origin.parent.parent/name/'contacts.npz'
    assert not probe.exists()
    source.TABLE=probe
    apply=deluge.absorb
    source.bake()
    deluge.absorb=apply
    with np.load(origin) as one,np.load(probe) as two:
        assert set(one.files)==set(two.files)==set(source.NAMES)
        for key in source.NAMES:
            assert np.array_equal(one[key],two[key]),key
    deluge.TABLE=probe
    deluge.events.cache_clear()
    deluge_check.verify()
    current=json.loads((probe.parent/'checks.json').read_text())
    original=json.loads((origin.parent/'checks.json').read_text())
    for row in [current,original]:
        assert not row['failures']
        del row['table']
    assert current==original
    (probe.parent/'equal.json').write_text(json.dumps(dict(original=source.sha(origin),
          recomputed=source.sha(probe),check=source.sha(probe.parent/'checks.json'),
          program=source.sha(Path(__file__)),all_arrays=True),indent=2)+'\n')
    print('IDENTICAL',source.sha(origin)==source.sha(probe),flush=True)

if __name__=='__main__':measure(sys.argv[-1])
