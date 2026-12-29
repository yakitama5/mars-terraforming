"""露光ごとに全画角を投影し、その合併領域で人物の影と靴型を検査する。"""
from pathlib import Path
import runpy
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'retake_v6/life31')]
import seam31
import slide_rail
build=seam31.setup


def mount(sc,folder,cam,flag):
    import bpy
    import numpy as np
    import camera_trace
    import camera_c1
    import movement06
    import touch06
    import eva
    import lunar_coverage
    import lunar_rail
    from base06 import S, read, seal
    # 月のシーンで組み立てた既存の操演とレンズ設定に平行移動だけを加える。
    source = lunar_rail.trajectory
    lunar_rail.trajectory = lambda t:slide_rail.path(t,source(t))
    times,rows = lunar_rail.replace(cam)
    last = read(folder/'track.json')
    controls = camera_c1.controls(cam)
    for name,curve in controls.items():
        assert all(curve.evaluate(dt+360)==v for dt,v in last['channels'][name])
    handles = read(folder/'handles.json')
    rates = camera_c1.measured(controls,360.,.125,30,handles['terminal'])
    assert rates['rates']==handles['post']['rates'] and not any(rates['delta'].values())
    sc.frame_set(94)
    shape = flag.evaluated_get(bpy.context.evaluated_depsgraph_get())
    hit = touch06.collision(eva.raw(shape.data),movement06.topology(shape.data))
    assert hit['first_frame']==94 and hit['first_contact']<94.25
    seal(folder/'contact.json',hit)
    begin = camera_trace.sample(sc,1,0,2280)
    final = camera_trace.sample(sc,94.25,0,2280)
    axis = np.asarray(final['camera_world'])[:3,0]
    anchor = np.asarray(final['position_m'])/S
    checks,views = [],[]
    for t in (np.arange(1,95)[:,None]+np.array([-.25,0.,.25])).ravel():
        snap = camera_trace.sample(sc,float(t),0,2280)
        for key in ('lens_mm','projection','rotation_quaternion_wxyz','exposure_ev'):
            assert snap[key]==final[key],(t,key)
        if t>=slide_rail.END:
            assert snap['camera_world']==final['camera_world']
        pos = np.array(snap['position_m'])/S
        control = rows[np.searchsorted(times,t)]
        assert np.max(np.abs(pos-control[:3]))<1.e-6
        assert abs(snap['focus_m']/S-control[6])<1.e-6
        checks.append([float(t),*pos.tolist(),snap['focus_m']/S,snap['fstop']*S])
        views.append(lunar_coverage.frustum(snap))
    # 4mmの余白を含めた従来の検査に全282時点の四隅を渡す。画角内のどこかに
    # 影が一瞬でも横切らないことを、全時点の最大範囲で保守的に調べる。
    envelope = np.vstack(views)
    lunar_coverage.frustum = lambda initial:envelope
    seal(folder/'sweep.json',dict(axis=axis.tolist(),origin=anchor.tolist(),end=final,
         samples=checks,aperture_vertices=len(envelope)))
    seal(folder/'rail.json',dict(initial=begin,end_delta=rates['delta'],
         width_m=36*np.linalg.norm(lunar_rail.OPEN)/lunar_rail.LENS,
         samples=np.c_[times,rows].tolist()))
    print('VERIFIED slide',len(checks),len(envelope),'contact',hit['first_contact'],flush=True)


def configure(original,entry):
    scope=build(original,entry)
    import lunar_rail
    lunar_rail.install=mount
    unit=scope[entry]
    signature=unit.signature
    def include(*paths):
        return signature(*paths,HERE/'slide_stage.py',HERE/'slide_run.py',HERE/'slide_rail.py')
    unit.signature=include
    return scope


seam31.setup=configure
runpy.run_path(str(HERE/'stage.py'))
