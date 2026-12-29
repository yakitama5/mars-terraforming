"""書斎の室内だけでボーン・評価面を調べる。撮影と同じ骨制約は有効のまま。"""
from pathlib import Path
import json
import sys
import tempfile
from types import SimpleNamespace
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SRC = BASE / 'retake_v6'
OUT = BASE / 'assets/v7_retake_assets/workshop'
OUT.mkdir(parents=True, exist_ok=True)
REF = BASE / 'assets/v6_retake_assets/scene04/still86B'
sys.path[:0] = [str(HERE), str(SRC), str(SRC/'bench29'), str(SRC/'scene04'),
                str(SRC/'drawing25'), str(SRC/'thought64')]
import assemblycheck as check
import motion12Film, motion12Ready, nail_bed, dimension, leader, vellum, instruments25, finish29
from basis04 import dump
from timing04 import source
from designer_source import BODY, RIG
from knuckle40 import fingers
from palm56 import hand
from pressure65 import load
from fingers76 import grip
from thenar75 import tissue
from relief80 import ridge
from rest81 import fold
from still67 import compare_pose
from inspect_pose import prepare, sample, gaps_check
from desk_check import faces
from mathutils import Matrix


def assemble(callback):
    class Done(Exception):
        pass

    motion12Ready.await_input()
    old = check.night

    def night(shot, folder):
        vellum.mount(shot)
        old(shot, folder)

    def perform(shot):
        motion12Film.performance(shot)
        sc = shot.sc
        nail_bed.dress(sc)
        dimension.install(sc)
        leader.install(shot)
        instruments25.install(shot)
        finish29.install(shot)
        fingers.install(shot)
        body = sc.objects[BODY]
        rig = sc.objects[RIG]

        def at(f):
            shot.study.update(shot.office, max(36, source(f)))
            sc.frame_set(int(f), subframe=f-int(f))
            shot.office.update()

        at(120)
        hand.install(shot)
        at(120)
        fold.position()
        compare_pose.install(shot)
        load.install(shot)
        grip.install(shot)
        tissue.install(shot)
        ridge.install(shot, web=True)
        at(120)
        me = body.evaluated_get(shot.office.depsgraph).data
        tag, groups, parts = prepare(body, me, fingers)
        tri = faces(me)
        callback(SimpleNamespace(sc=sc, shot=shot, body=body, rig=rig, at=at,
                                 tag=tag, groups=groups, parts=parts, tri=tri))
        raise Done()

    check.night = night
    check.performance = perform
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        folder = Path(temp)
        dump(folder/'motion08.json', dict())
        try:
            check.inspect(folder)
        except Done:
            print('VERIFIED 室内リグの検査を完了', flush=True)


def camera(f):
    row = json.loads((REF/'frames'/f'{f:04}.json').read_text())['camera']
    view = np.linalg.inv(np.array(row['camera_world']))
    focal = 640*row['projection'][0][0]
    return view, focal


def baseline(env):
    data = {}
    for f in (65, 85, 110, 120, 128, 131, 133, 135, 138, 141, 146, 152, 158, 165, 175):
        env.at(f)
        view, focal = camera(f)
        x, hits, gaps, trees = sample(env.body, env.shot, fingers, env.groups, env.parts, Matrix.Identity(4))
        pose = dict(gaps=gaps, hits=gaps_check(x, env.parts, trees), bones={})
        rig = env.rig.evaluated_get(env.shot.office.depsgraph)
        for b in rig.pose.bones:
            if not (b.name.startswith('L_') or b.name in ('Head','Neck')):continue
            xyz = b.bone.convert_local_to_pose(b.matrix, b.bone.matrix_local,
                  parent_matrix=b.parent.matrix, parent_matrix_local=b.parent.bone.matrix_local,
                  invert=True).to_quaternion().to_euler('XYZ')
            matrix = np.array(rig.matrix_world@b.matrix)
            camera_matrix = view @ matrix
            pos = camera_matrix[:3,3]*1000.
            pixel = pos[:2]/-pos[2]*[focal,-focal]+[640,360]
            raw = b.rotation_quaternion.to_euler('XYZ')
            pose['bones'][b.name] = dict(matrix=matrix.tolist(), screen=pos.tolist(), uv=pixel.tolist(),
                    basis=np.degrees(list(xyz)).tolist(), raw=np.degrees(list(raw)).tolist(),
                    parent=b.parent.name, local=np.array(b.bone.matrix_local).tolist())
        data[f] = pose
        if f in (120, 135, 146):
            np.savez_compressed(OUT/f'baseline{f}.npz', xyz=x, tri=env.tri, tag=env.tag,
                                view=view, focal=focal)
        print('POSE', f, gaps, flush=True)
    dump(OUT/'baseline.json', data)


def native(env):
    """露光とは独立した室内の組み立てで人体頂点・道具・袖の署名を取る。"""
    from portrait41 import head
    from knuckle40 import audit
    import chin_support
    import skin_bounce

    chin_support.apply(env.shot)
    head.install(env.shot)
    skin_bounce.install(env.shot)
    folder = OUT/'native_check'
    folder.mkdir(exist_ok=True)
    for f in range(45, 178):
        env.at(f)
        obj = env.body.evaluated_get(env.shot.office.depsgraph)
        amount = fingers.read(obj.data, 'Support V7')
        assert 0. <= amount.min() == amount.max() <= 1.
        result = fingers.measure(env.shot)
        audit.verify(result)
        path = folder/f'{f:04}.json'
        if path.exists():
            previous = json.loads(path.read_text())
            for key in ('body', 'pen', 'rule'):
                assert previous['sha256'][key] == result['sha256'][key], (f, key)
        else:
            dump(path, result)
        print('VERIFIED actor', f, result['contacts']['chin']['after'], flush=True)


if __name__=='__main__':
    assemble(native if '--native' in sys.argv else baseline)
