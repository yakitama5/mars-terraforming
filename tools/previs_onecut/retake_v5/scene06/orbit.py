"""回り込みの中心は飛行士の足の間の骨盤軸。レンズではなく半径と方位で画を作る。"""
from math import atan2, sin, cos, radians
import numpy as np
import ground
import camera06
from stunt06 import Curve, step, pose, feet

ORIGINAL = camera06.path()
PIVOT = np.array([-.456, .001])
# t、方位の追加角、半径比、高さ差、注視点の上下、横へのリード、レンズ差。
TRACK = Curve([
    (101, 0, 1., 0., 0., 0., 0),
    (110, 3., 1., 0., 0., 0., 0),
    (122, 13., 1.02, -.071, .009, -.014, -.25),
    (143, 23., 1.015, -.17, .018, -.032, -.3),
    (166, 34., .966, -.108, .080, -.027, .2),
    (185, 26., .89, .051, .145, -.008, 1.3),
    (205, 7.65, .748, .095, .173, .014, 1.9),
    (218, 3.05, .75, .066, .128, .037, 1.7),
    (236, 2.55, .91, -.034, .025, .04, -.4),
    (266, -1.9, 1.04, .145, .01, -.062, -1.6),
    (292,-7.35, 1.09, -.155, -.011, -.115, -1.15),
    (312,-5.3, 1.055, -.15, -.008, -.084, -.44),
    (344, 0, 1., 0., 0., 0., 0)
])


def track(t):
    old = ORIGINAL(t)
    if t<=101 or t>=344:
        return old
    angle, ratio, dz, lift, truck, dl = TRACK(t)
    angle = radians(angle)
    R = np.array([[cos(angle), -sin(angle)],[sin(angle), cos(angle)]])
    xyz = old[:3].copy()
    # 先に元の光軸上の人物面を求め、中心の前後にカメラと注視点を別々に回転する。
    ray = np.array([sin(old[3]),cos(old[3])])
    axis = (PIVOT-xyz[:2]) @ ray
    aim = xyz[:2]+ray*axis
    height = xyz[2]+axis*np.tan(old[4])
    xyz[:2] = PIVOT + R @ (ratio*(xyz[:2]-PIVOT))
    xyz[2] += dz
    aim = PIVOT + R @ (aim-PIVOT+truck*np.array([ray[1],-ray[0]]))
    heading = atan2(*(aim-xyz[:2]))
    pitch = atan2(height+lift-xyz[2],np.linalg.norm(aim-xyz[:2]))
    return np.r_[xyz,heading,pitch,old[5]+dl,old[6]+(ratio-1)*axis,old[7]]


def measure():
    frames=np.arange(-130,3010)/8
    values=np.array([track(t) for t in frames])
    p=values[:,:3]
    az=np.degrees(np.unwrap(np.arctan2(p[:,0]-PIVOT[0],PIVOT[1]-p[:,1])))
    vel=np.gradient(p,1/240,axis=0)
    speed=np.linalg.norm(vel,axis=1)
    metrics=[]
    for t in [103,109,115,121,125,136,143,153,163,171,182,192,199,208,214,219,230,242,255,266,279,289,304,319,332,344,360]:
        row=track(t)
        P,D,M=pose(t)
        targets={'head':P['Head']+[0.,0.,.131], 'left':P['LeftHand'],'right':P['RightHand'],
                 'post':[0.,0.,0.], 'pole':[0.,0.,1.65], 'earth':[24.,300.,48.5],
                 'lander':[-6.61,18.86,3.5]}
        screen=camera06.project(row[:3],row[3:5],row[5],np.array(list(targets.values())))
        metrics.append(dict(t=t,projected=dict(zip(targets,screen.tolist())),camera=row.tolist()))
    region=(frames>=121)&(frames<=344)
    turn=(frames>=169)&(frames<=292)
    assert np.array_equal(values[frames>=344],np.array([ORIGINAL(t) for t in frames if t>=344]))
    assert (values[frames<=94.25]==values[0]).all()
    return dict(pivot=PIVOT.tolist(),orbit_extent_deg=np.ptp(az[region]),sweep_deg=az[turn][0]-az[turn][-1],
        minimum_speed_m_s=speed[region].min(),positions=metrics,series=np.c_[frames,p,az,speed].tolist())


if __name__=='__main__':
    d=measure()
    for r in d['positions']:
        print(r['t'],np.rint(list(r['projected'].values())).astype(int).ravel())
    print(d['orbit_extent_deg'],d['sweep_deg'],d['minimum_speed_m_s'])
