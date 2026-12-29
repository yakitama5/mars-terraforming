"""既存の284時点検査を独立したディレクトリに保存する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np
import motion_probe
from inspect_rig import assemble, OUT, dump, fingers
import pose

motion_probe.OUT = OUT/'Cradle01'
motion_probe.OUT.mkdir(exist_ok=True)
motion_probe.support = pose


def probe(env):
    from frame04 import LOCATION, ROTATION
    from desk_check import TABLE, SHEET
    from portrait41 import head
    from knuckle40 import audit
    full = '--full' in sys.argv
    folder = motion_probe.OUT/sys.argv[sys.argv.index('--')+1]
    hem = (HERE/'hem.py').read_bytes()
    rows = []
    elbows = []
    sample = motion_probe.sample
    if full:
        head.install(env.shot)
    left = np.isin(env.tag, ('L_Upperarm', 'L_Forearm'))
    room = np.array(ROTATION.to_matrix())
    up = room[:, 2]

    def measure(*args):
        result = sample(*args)
        x, _, gaps, trees = result
        f = env.sc.frame_current+env.sc.frame_subframe
        rig = env.rig.evaluated_get(env.shot.office.depsgraph)
        arm = rig.pose.bones['L_Forearm']
        elbow = 1000.*np.array(rig.matrix_world@arm.head)
        wrist = 1000.*np.array(rig.matrix_world@arm.tail)
        arm_local = (x[left]/1000.-np.array(LOCATION))@room
        def height(rect):
            x0, x1, y0, y1, z = rect
            a, b, c = arm_local.T
            tests = (a >= x0) & (a <= x1) & (b >= y0) & (b <= y1)
            return 1000.*float(c[tests].min()-z) if tests.any() else None
        row = dict(frame=float(f), elbow_mm=elbow.tolist(), wrist_mm=wrist.tolist(),
                   forearm_length_mm=float(np.linalg.norm(elbow-wrist)),
                   table_mm=height(TABLE), paper_mm=height(SHEET))
        elbows.append(row.copy())
        if f in (44., 48., 87., 120., 143., 147., 157., 165.):
            print('ELBOW', f, row['table_mm'], row['paper_mm'], flush=True)
        if f != int(f):
            return result
        row['frame'] = int(f)
        for name in ('Thumb', 'Index'):
            location = gaps[name][1]
            point, n, _, distance = trees['Head'].find_nearest(x[location])
            row[name] = dict(point_mm=list(point), normal=list(n), gap_mm=distance,
                             downward=-float(np.array(n)@up),
                             bone=str(env.tag[location]))
        if full and 45 <= f <= 177:
            info = fingers.measure(env.shot)
            audit.verify(info)
            row['geometry'] = info
        rows.append(row)
        return result

    motion_probe.sample = measure
    motion_probe.audit(env)
    dump(folder/'arm.json', rows)
    dump(folder/'elbow.json', elbows)
    (folder/'hem.py').write_bytes(hem)


if __name__ == '__main__':
    assemble(probe)
