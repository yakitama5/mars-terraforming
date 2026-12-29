"""前作の室内・衣装・眼・顎に触れる指腹を引き継ぎ、手の演技を差し替える。"""
from pathlib import Path
import runpy
import sys
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]/'retake_v6'
sys.path[:0] = [str(HERE), str(STAGE)]
from still67 import reading
import chin_support as support
import skin_bounce

lighting = reading.isolate


def install(shot):
    import frame04
    from turnback09 import ROOT
    from candidate import RIG, curves

    lighting(shot)
    rig = shot.sc.objects[RIG]
    action = rig.animation_data.action
    paths = {rig.pose.bones['L_'+name].path_from_id('rotation_quaternion')
             for name in support.SUPPORT}
    controls = [fc for fc in curves(action) if fc.data_path in paths]
    assert len(controls) == 4*len(paths)

    def snapshot():
        values = []
        for fc in controls:
            a = np.empty((len(fc.keyframe_points), 2), 'f')
            fc.keyframe_points.foreach_get('co', a.ravel())
            values.append(a)
        return values

    def restore(arrays):
        for fc, keys in zip(controls, arrays, strict=True):
            fc.keyframe_points.foreach_set('co', keys.ravel())
            fc.update()
        action.update_tag()
        shot.sc.frame_set(shot.sc.frame_current, subframe=shot.sc.frame_subframe)
        shot.office.update()

    # V6のマスター検査時だけV6キーを復元する。露光は必ずV7の姿勢で行う。
    before = snapshot()
    original = frame04.mesh_probe
    support.apply(shot)
    skin_bounce.install(shot)
    after = snapshot()
    for a, b in zip(before, after, strict=True):
        assert np.array_equal(a[:,0], b[:,0])
        assert np.array_equal(a[a[:,0]>=support.END], b[b[:,0]>=support.END])

    def verify(sh, f):
        if f>=support.END or not (ROOT/f'motion12/{round(f*32):07}.npz').is_file():
            return original(sh, f)
        try:
            restore(before)
            result = original(sh, f)
        finally:
            restore(after)
        assert all(np.array_equal(a,b) for a,b in zip(after,snapshot(),strict=True))
        return result

    frame04.mesh_probe = verify
    print('VERIFIED', len(controls), 'channels for V7 left arm', flush=True)


reading.isolate = install
runpy.run_path(str(STAGE/'still86/leader25.py'), run_name='__main__')
