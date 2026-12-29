"""撮影と同じ自動スレッド設定で第4章の対象全コマを独立組立・検査。"""
from pathlib import Path
import hashlib
import json
import runpy
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
setup = runpy.run_path(str(HERE/'run.py'))
STORE, PROOF, sha = (setup[k] for k in ('STORE', 'PROOF', 'sha'))
from inspect_rig import assemble, dump, fingers, np
from knuckle40 import audit
from portrait41 import head
import pose
import skin_bounce


def read(path):
    return json.loads(path.read_text())


def verify(env):
    assert '-t' not in sys.argv and '--threads' not in sys.argv
    proof = read(STORE/'proof.json')
    assert proof['hem'] == sha(HERE/'hem.py') and proof['pose'] == sha(HERE/'pose.py')
    head.install(env.shot)
    pose.apply(env.shot)
    skin_bounce.install(env.shot)
    rows, permutations = [], []
    with np.load(PROOF/'order.npz') as stored:
        order = {side: stored[side] for side in ('band', 'linen')}
    for row in read(PROOF/'arm.json'):
        if 'geometry' not in row:
            continue
        f = row['frame']
        env.at(f)
        current = fingers.measure(env.shot)
        audit.verify(current)
        old = row['geometry']
        assert all(current['sha256'][k] == old['sha256'][k] for k in ('body', 'pen', 'rule'))
        match = {}
        for side, name in [('band', fingers.BAND), ('linen', fingers.LEFT)]:
            ob = env.sc.objects[name].evaluated_get(env.shot.office.depsgraph)
            raw = fingers.read(ob.data, 'position')
            matrix = np.array(ob.matrix_world).tobytes()
            match[side] = hashlib.sha256(raw[order[side]].tobytes()+matrix).hexdigest()
            assert match[side] == old['sha256'][side], (f, side)
        permutations.append(dict(frame=f, restored=match))
        for k in ('chin', 'rule', 'pen'):
            assert current['contacts'][k] == old['contacts'][k]
        assert abs(current['linen']['gap_mm']-old['linen']['gap_mm']) < .001
        assert abs(current['contacts']['band']['after']-old['contacts']['band']['after']) < .001
        record = STORE/f'frames/{f:04}.json'
        if record.is_file():
            assert current['sha256'] == read(record)['knuckle40']['sha256'], f
        rows.append(current)
        if f % 15 == 0:
            print('VERIFIED', f, 'Automatic', flush=True)
    assert [r['frame'] for r in rows] == list(range(45, 178))
    dump(PROOF/'automatic.json', rows)
    dump(PROOF/'permutation.json', dict(order=sha(PROOF/'order.npz'), frames=permutations))


if __name__ == '__main__':
    assemble(verify)
