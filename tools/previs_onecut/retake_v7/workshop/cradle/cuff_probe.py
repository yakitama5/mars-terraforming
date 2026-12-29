"""描画はせず、袖口の頂点と変換行列を撮影票・室内検査と切り分ける。"""
from pathlib import Path
import hashlib
import json
import runpy
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
setup = runpy.run_path(str(HERE/'run.py'))
STORE, PROOF, SHOTS = (setup[k] for k in ('STORE', 'PROOF', 'SHOTS'))
from inspect_rig import assemble, dump, fingers, np
from portrait41 import head
import pose
import skin_bounce


def read(path):
    return json.loads(path.read_text())


def inspect(env):
    from desk_check import faces
    label = sys.argv[sys.argv.index('--')+1]
    assert label.isidentifier()
    native = {r['frame']: r['geometry'] for r in read(PROOF/'arm.json') if 'geometry' in r}
    head.install(env.shot)
    pose.apply(env.shot)
    skin_bounce.install(env.shot)
    values = {}
    rows = []
    for engine in ('BLENDER_WORKBENCH', 'CYCLES'):
        env.sc.render.engine = engine
        env.sc.cycles.device = 'CPU'
        for f in SHOTS:
            env.at(f)
            observed = read(STORE/f'frames/{f:04}.json')['knuckle40']
            for key, obj in [('body', fingers.BODY), ('band', fingers.BAND), ('linen', fingers.LEFT)]:
                item = env.sc.objects[obj].evaluated_get(env.shot.office.depsgraph)
                xyz = fingers.read(item.data, 'position')
                matrix = np.asarray(item.matrix_world)
                prefix = f'{engine}_{f}_{key}_'
                values[prefix+'matrix'] = matrix
                values[prefix+'xyz'] = xyz
                if key in ('band', 'linen'):
                    values[prefix+'triangles'] = faces(item.data)
                digest = hashlib.sha256(xyz.tobytes()+matrix.tobytes()).hexdigest()
                rows.append(dict(engine=engine, frame=f, name=key, vertices=len(xyz),
                                 sha256=digest, native=native[f]['sha256'][key]==digest,
                                 capture=observed['sha256'][key]==digest))
    target = STORE/'research'/label
    target.parent.mkdir(exist_ok=True)
    dump(target.with_suffix('.json'), rows)
    np.savez_compressed(target.with_suffix('.npz'), **values)
    print('VERIFIED', label, [(r['name'], r['native'], r['capture'])
                              for r in rows if r['frame'] == SHOTS[0]], flush=True)


if __name__ == '__main__':
    assemble(inspect)
