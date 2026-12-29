"""顎を挟む手。支持中は示指を頬側に伸ばし、母指の腹を下顎に当てる。"""
from math import radians

from mathutils import Euler

# 支給リグの親座標、度。L_Hand は L_CarpalFrame の姿勢を転写するので、
# 手首の実キーは L_PalmControl、回内は L_Forearm で打つ。
SUPPORT = {
    'Forearm': (-4.03328, -50.51504, -83.03721),
    'PalmControl': (-17.18377, -2.10810, -6.74562),
    'Thumb1': (-19., 11.28221, 3.08517),
    'Thumb2': (-48.40012, 0., 1.),
    'Thumb3': (-14.60361, 0., 2.),
    'Index1': (-59.21179, 0., -4.20965),
    'Index2': (-20.88835, 0., 0.),
    'Index3': (-8.34630, 0., 0.),
    'Mid1': (-60.15, 0., 1.),
    'Mid2': (-53.5, 0., 0.),
    'Mid3': (-25.75, 0., 0.),
    'Ring1': (-52.60760, 0., 5.),
    'Ring2': (-53.03692, 0., 0.),
    'Ring3': (-30.42314, 0., 0.),
    'Pinky1': (-54.85605, 0., 9.),
    'Pinky2': (-50.48267, 0., 0.),
    'Pinky3': (-31.16686, 0., 0.),
}
RELEASE = {
    'Forearm': (142., 173.),
    'PalmControl': (153., 170.),
    'Thumb': (153., 170.),
    'Index': (154., 170.),
    'Mid': (134., 155.),
    'Ring': (141., 158.),
    'Pinky': (142., 159.),
}
RELAX = {
    'Forearm': (129., 156., (1., -48., -72.)),
    'PalmControl': (132., 157., (-5., 0., 4.)),
    'Thumb1': (133., 155., (8., -2., 1.)),
    'Thumb2': (137., 158., (-30., 0., 1.)),
    'Index1': (133., 156., (-39., 0., -4.)),
    'Index2': (134., 156., (-34., 0., 0.)),
}
END = max(hi for _, hi in RELEASE.values())


def weight(t, start, end):
    u = min(1., max(0., (t-start)/(end-start)))
    return u*u*u*(10.+u*(-15.+u*6.))


def local(degrees):
    return Euler(tuple(map(radians, degrees)), 'XYZ').to_quaternion()


def rotation(name, t, original):
    digit = name.rstrip('123')
    start, end = RELEASE[digit]
    if t >= end:
        return original
    target = local(SUPPORT[name])
    if name in RELAX:
        a, b, relaxed = RELAX[name]
        target = target.slerp(local(relaxed), weight(t, a, b))
    if target.dot(original) < 0.:
        target.negate()
    result = target.slerp(original, weight(t, start, end))
    if name == 'Forearm':
        # 紙への回内だけを先行。前腕の長軸で回して肘から手根の軌道を保つ。
        spin = 29. * weight(t, 138., 162.) * (1. - weight(t, 154., END))
        result = result @ local((0., spin, 0.))
    return result


def apply(shot):
    """変形器と指節の角度制約を有効にしたまま補間前の全キーを更新。"""
    from candidate import RIG, revise
    bones = shot.sc.objects[RIG].pose.bones
    for name in SUPPORT:
        bone = bones['L_'+name]
        revise(bone, bone.name, lambda t, q: rotation(name, t, q) if t < END else None)
    shot.sc.frame_set(shot.sc.frame_current, subframe=shot.sc.frame_subframe)
    shot.office.update()
