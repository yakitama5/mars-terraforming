"""Cradle01 の試写5枚。V6 と共有する排他内で実行する。"""
from pathlib import Path
import hashlib
import json
import os
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
ASSETS = BASE/'assets'
STORE = ASSETS/'v7_retake_assets/workshop/Cradle01'
PROOF = STORE/'proof3'
SHOTS = (67, 87, 135, 148, 158)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt():
    names = ('capture.py', 'chin_support.py', 'skin_bounce.py', 'cradle/capture.py',
             'cradle/pose.py', 'cradle/hem.py', 'cradle/probe.py', 'cradle/run.py')
    return {key: sha(HERE.parent/key) for key in names}


def capture(frames):
    frames = tuple(frames)
    assert frames and len(frames) == len(set(frames))
    assert min(frames) >= 45 and max(frames) <= 177
    if os.environ.get('MARS_SERIAL_LOCK') != str(ASSETS/'v6_retake_assets/cycles.lock'):
        raise RuntimeError('V6 との共有排他が必要です。')
    proof = json.loads((PROOF/'result.json').read_text())
    assert proof == json.loads((STORE/'proof.json').read_text())
    assert all(sha(STORE/k) == v for k, v in proof['checks'].items())
    assert proof['samples'] == 284 and proof['pose'] == sha(HERE/'pose.py')
    assert proof['hem'] == sha(HERE/'hem.py')
    assert min(proof['arm'][k] for k in ('arm_desk_min_mm', 'arm_paper_min_mm', 'sleeve_min_mm')) > 0.
    assert proof['max_collisions'] == 0
    assert proof['cloth']['flips'] == 0
    state = STORE/'rig.json'
    hashes = receipt()
    if state.exists():
        assert json.loads(state.read_text()) == hashes
    else:
        state.write_text(json.dumps(hashes, indent=2)+'\n')
    sys.path.insert(0, str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('capture', source, STORE, ['7', 'frames:'+','.join(map(str, frames))])


if __name__ == '__main__':
    capture(SHOTS)
