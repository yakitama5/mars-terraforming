"""V4 の撮影時だけ移された Acacia 1.01、斜光、カメラを再配置する。"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE/'retake_v4/scene03'))
import rail03 as rail

cfg = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
assert cfg['code']['tail.py'] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
assert cfg['name'] in ('exit', 'dusk')
sc = bpy.context.scene
rail.make(sc)
rail.rims(sc)
if cfg['name'] == 'dusk':
    sc.frame_end = rail.OFFSET+rail.N+17
    rail.clock(sc, 0)
    rail.camera_path(sc.camera)
    rail.c1.restore(sc.camera, rail.RECEIVE['handles'], rail.OFFSET)
for row in (cfg['rows'][0], cfg['rows'][-1]):
    sc.frame_set(row['stage'])
    camera = np.array(row['camera']['camera_world'])
    assert np.max(np.abs(np.array(sc.camera.matrix_world)-camera)) < .0002
    print('RAY', row['G'], list(sc.objects['Acacia 1.01'].matrix_world.translation), flush=True)
