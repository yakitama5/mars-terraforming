"""先端の接地まで固定。実寸を使い、被写体の見かけの拡大率から引きの速度を決める。"""
import math
from pathlib import Path
import sys
import numpy as np

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'retake_v6/scene06'))
    import deposit
    deposit.choose(10)
    import reframe, atrium, orbit
    reframe.install()
    orbit.TRACK = atrium.design(orbit.TRACK)

import camera06
import orbit
from base06 import S, read, seal, HOME
from stunt06 import step, pose, shaft as original_stroke, Curve

HOLD = 94.25
END = 344.
OPEN = np.array([-.141, -.215, .176])
LENS = 115.
AIM = [448., 412.]


# 肩と両手から同じ軌道を駆動し、最初の接地点・進入速度を変えずに
# 先端が画面を横切る時間を確保する。水平方向は既存の所作を使う。
DESCENT = Curve([(63, .189), (76, .084), (81, .082), (85, .061),
                 (89, .0404), (92, .023), (94, 0.)], {94: (-.0217,)})


def shaft(t):
    key = original_stroke(t)
    if 63 < t < 94:
        key[2] = DESCENT(t)[0]
    return key


def ramp(t, a, b):
    """積分した5次イーズ。両端の速度と加速度を一致させる。"""
    if t <= a:
        return 0.
    if t >= b:
        return t - (a+b)*.5
    u = (t-a)/(b-a)
    return (b-a)*u**4*(2.5+u*(u-3.))


def pull(t, start, cruise, slow, end):
    width = (end+slow-start-cruise)*.5
    return (ramp(t, start, cruise) - ramp(t, slow, end))/width


def close(t):
    # 地表法線に沿った高さと焦点。ピントを手前の凝集粒から接地点に渡す。
    op = OPEN
    start = np.linalg.norm(op)
    far = 3.76
    size = pull(t, 96.25, 104., 123., 138.)
    lens = LENS*(25.6/LENS)**size
    dist = start*(far/start)**size
    u = step(t, 103., 132.)
    azimuth = math.atan2(-op[0], -op[1]) - .208*step(t, 105., 137.)
    altitude = math.asin(op[2]/start) - .23*step(t, 102., 131.)
    pos = dist*np.array([-math.sin(azimuth)*math.cos(altitude),
                         -math.cos(azimuth)*math.cos(altitude), math.sin(altitude)])
    x = AIM[0] + (748-AIM[0])*step(t, 100., 134.)
    y = AIM[1] + (649-AIM[1])*step(t, 99., 131.)
    axis = camera06.root_angle(pos, lens, x, y)
    focus = dist*(1.-.092*u) - .027*(1.-step(t, 7., 74.))
    aperture = 28. + 4.5*step(t, 7., 74.) - 22.*step(t, 102., 131.)
    return np.r_[pos, axis, lens, focus, aperture]


def trajectory(times):
    # 数コマ単位の揺り戻しをなくし、反転点を跨いでも横移動が続くようにする。
    prior = np.asarray([orbit.track(t) for t in times])
    radius = np.arange(-160, 161)
    weights = np.exp(-.5*(radius/51.)**2)
    weights /= weights.sum()
    padded = np.pad(prior, ((160,160),(0,0)), mode='edge')
    arc = np.stack([np.convolve(row, weights, 'valid') for row in padded.T], axis=1)
    rows = []
    for t, base, smooth in zip(times, prior, arc):
        if t >= END:
            rows.append(base)
            continue
        # 接続点から16フレームは前後のハンドルを共有。
        u = step(t, 309., END)
        back = base*u + smooth*(1.-u)
        # 通信時に画面右で環が欠けないよう一時的に注視点を右へ寄せる。
        back[3] += .031*step(t,178.,216.)*(1.-step(t,218.,254.))
        if t < 151.:
            w = step(t, 124., 151.)
            back = w*back + (1.-w)*close(t)
        rows.append(back)
    return np.asarray(rows)


def replace(cam):
    import camera_c1
    from rig06 import quats
    curves = camera_c1.controls(cam)
    times = np.arange(-130,3011)/8
    rows = trajectory(times)
    q = quats([camera06.rotation(*r[3:5]) for r in rows])
    ref = np.array([curves[f'rotation_quaternion[{i}]'].evaluate(END) for i in range(4)])
    if ref @ q[times == END][0] < 0:
        q *= -1.
    values = {'location': rows[:,:3]*S, 'rotation_quaternion': q,
              'lens': rows[:,5:6], 'dof.focus_distance': rows[:,6:7]*S,
              'dof.aperture_fstop': rows[:,7:8]/S}
    assert np.all((q[1:]*q[:-1]).sum(1) > .999)
    for key, matrix in values.items():
        for i, channel in enumerate(matrix.T):
            fc = curves[f'{key}[{i}]']
            pts = fc.keyframe_points
            xy = np.empty((len(pts), 2), dtype='f')
            pts.foreach_get('co', xy.ravel())
            assert np.array_equal(xy[:,0], times)
            # カット末は FREE のベジエハンドルを含めて変更しない。
            for j in np.flatnonzero(times < END):
                pts[int(j)].co.y = float(channel[j])
            fc.update()
    for obj in (cam, cam.data):
        obj.animation_data.action.update_tag()
    return times, rows


def install(sc, folder, cam, flag):
    import bpy
    import camera_trace
    import camera_c1
    import movement06
    import touch06
    import eva
    times, rows = replace(cam)
    last = read(folder / 'track.json')
    controls = camera_c1.controls(cam)
    for name, fc in controls.items():
        assert all(fc.evaluate(t+360) == v for t, v in last['channels'][name])
    handles = read(folder / 'handles.json')
    rates = camera_c1.measured(controls, 360., .125, 30, handles['terminal'])
    assert rates['rates'] == handles['post']['rates'] and not any(rates['delta'].values())
    sc.frame_set(94)
    shape = flag.evaluated_get(bpy.context.evaluated_depsgraph_get())
    hit = touch06.collision(eva.raw(shape.data), movement06.topology(shape.data))
    assert hit['first_frame'] == 94 and hit['first_contact'] < HOLD
    seal(folder / 'contact.json', hit)
    begin = camera_trace.sample(sc, 1, 0, 2280)
    for t in (1., 15., 42., 77., 93.75, 94., HOLD):
        row = camera_trace.sample(sc, t, 0, 2280)
        for key in ('camera_world','lens_mm','projection'):
            assert row[key] == begin[key], (key, t)
    seal(folder / 'rail.json', dict(initial=begin, end_delta=rates['delta'],
         width_m=36*np.linalg.norm(OPEN)/LENS, samples=np.c_[times,rows].tolist()))
    print('VERIFIED contact', hit['first_contact'], 'width', 36*np.linalg.norm(OPEN)/LENS,
          'lens', begin['lens_mm'], 'final C1', rates['delta'], flush=True)


if __name__ == '__main__':
    times = np.arange(-130,3011)/8
    rows = trajectory(times)
    for t in [1,53,83,91,92,93,94,96,98,100,102,104,106,108,110,112,114,116,118,
              120,122,124,126,128,130,132,134,138,143,156,170,178,190,202,212,
              221,240,260,274,290,310,324,340,344,360]:
        a = rows[times==t][0]
        p = pose(t)[0]
        pin = shaft(t)
        xyz = [pin,[0.,0.,0.],pin+[0.,0.,2.4],p['Head']+[0.,0.,.13],
               [24.,300.,48.5],[-6.61,18.86,3.5]]
        pixels = camera06.project(a[:3], a[3:5], a[5], np.array(xyz))
        print(t, np.round(a[[0,1,2,5,6]],3), np.rint(pixels).astype(int).ravel())
