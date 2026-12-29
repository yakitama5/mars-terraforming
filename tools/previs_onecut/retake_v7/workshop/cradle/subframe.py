"""全284時点で別経路による手・袖・筆記具の接触を検査する。"""
from pathlib import Path
import json
import runpy
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
setup = runpy.run_path(str(HERE/'run.py'))
STORE, PROOF, SHOTS, sha = (setup[k] for k in ('STORE', 'PROOF', 'SHOTS', 'sha'))
from inspect_rig import assemble, dump, fingers
from knuckle40 import audit
from portrait41 import head
import pose
import skin_bounce


def read(path):
    return json.loads(path.read_text())


def verify(env):
    proof = read(STORE/'proof.json')
    assert proof['hem'] == sha(HERE/'hem.py') and proof['pose'] == sha(HERE/'pose.py')
    head.install(env.shot)
    pose.apply(env.shot)
    skin_bounce.install(env.shot)
    records = {r['frame']: r['geometry'] for r in read(PROOF/'arm.json') if 'geometry' in r}
    contacts = {r['frame']: r for r in read(PROOF/'contacts.json')}
    before = set(records)
    extra = []
    for f in sorted(contacts):
        if f not in before or f in SHOTS:
            env.at(f)
            record = fingers.measure(env.shot)
            assert abs(record['frame']-f) < 1.e-5
            if f in before:
                assert record['sha256'] == records[f]['sha256'], f
            else:
                extra.append(record)
                records[f] = record
            print('SUBFRAME', f, record['linen']['gap_mm'], record['desk_mm'][-1], flush=True)
        record = records[f]
        audit.verify(record)
        distance = min(r[0] for r in contacts[f]['gaps'].values())
        assert abs(distance-record['contacts']['chin']['after']) < .02, f
    assert len(records) == proof['samples'] == 284 and len(extra) == 151
    all_rows = list(records.values())
    summary = dict(original=len(before), additional=len(extra), samples=len(records),
                   sleeve_min_mm=min(r['linen']['gap_mm'] for r in all_rows),
                   sleeve_desk_min_mm=min(r['linen']['desk_mm'] for r in all_rows
                                          if r['linen']['desk_mm'] is not None),
                   fingers_desk_min_mm=min(r['desk_mm'][-1] for r in all_rows),
                   max_flips=max(r['flips'] for r in all_rows),
                   max_sleeve_intersections=max(r['linen']['intersections'] for r in all_rows),
                   max_sleeve_self_hits=max(r['linen']['self_hits'] for r in all_rows),
                   max_crossings={k: max(r['contacts'][k]['hits_after'] for r in all_rows)
                                  for k in ('chin', 'rule', 'pen', 'band')})
    dump(PROOF/'subframe.json', dict(summary=summary, additional=extra))
    print('VERIFIED', summary, flush=True)


if __name__ == '__main__':
    assemble(verify)
