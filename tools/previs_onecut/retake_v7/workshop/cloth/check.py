"""試写と同じ条件で距離・姿勢・材質領域を CPU で検査する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent/'cradle')]
from cloth_config import STORE, ORIGINAL, read, write, sha, SHOTS
from scan import inspect_rig, np, camera, head, pose, skin_bounce, fields, fingers
import textile


def diagnose(env):
    shot = env.shot
    head.install(shot)
    pose.apply(shot)
    skin_bounce.install(shot)
    trees = textile.install(shot)
    report = {}
    for f in (45, 50, *SHOTS, 167, 176, 177):
        env.at(f)
        mesh = env.body.evaluated_get(shot.office.depsgraph)
        geometry = fingers.measure(shot)
        assert geometry == read(ORIGINAL/f'frames/{f:04}.json')['knuckle40']
        levels = [next(n.outputs[0].default_value for n in tree.nodes if n.label=='C7 exposure')
                  for tree in trees]
        assert np.ptp(levels) < .0001 and 0. <= min(levels) <= max(levels) <= 1.
        value = dict(knuckle40=True, exposure=levels[0])
        if f in (45, 176, 177):
            assert value['exposure'] == 0.
        if f in SHOTS:
            assert value['exposure'] == 1.
        if f in SHOTS:
            world = np.array(mesh.matrix_world)
            positions = fingers.read(mesh.data, 'position')
            view, focal = camera(f)
            xyz = (positions @ world[:3, :3].T+world[:3, 3]) @ view[:3, :3].T+view[:3, 3]
            baseline = np.load(STORE/f'scan{f}.npz')
            assert np.array_equal((xyz*1000.).astype('f'), baseline['xyz'])
            assert np.array_equal(inspect_rig.faces(mesh.data), baseline['triangles'])
            value.update(vertices=len(xyz), triangles=len(baseline['triangles']))
            extra = fields(mesh.data, 'C7 valley', 'S04_HairDepth', 'S04_Tzone')
            assert all(np.isfinite(v).all() for v in extra.values())
            np.savez_compressed(STORE/f'check{f}.npz', **extra)
            sleeve = baseline['Cuff weave'] > .92
            face = baseline['Portrait head'] > .92
            value['fold_mm'] = np.percentile(extra['C7 valley'][sleeve], [5,25,50,75,90,95,99]).tolist()
            value['tzone'] = np.percentile(extra['S04_Tzone'][face], [50,75,95,99,100]).tolist()
        report[f] = value
        print('VERIFIED', f, value, flush=True)
    write(STORE/'preflight.json', dict(shader=sha(HERE/'textile.py'), samples=report))


if __name__ == '__main__':
    inspect_rig.OUT = STORE
    inspect_rig.assemble(diagnose)
