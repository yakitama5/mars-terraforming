"""Cradle01。下顎の前縁に左示指の中節を当て、母指は内側へ丸める。"""
from chin_support import END, local, weight, rotation as previous

# 度、各制御骨の親座標。L_Handへの回転転写、指の制約は撮影時も残す。
SUPPORT = {
    'Forearm': (-5.82302, -22.64854, -78.32783),
    'PalmControl': (-20.69994, -6.84710, -12.96264),
    'Thumb1': (11.62994, 20.99545, -5.32095),
    'Thumb2': (-52.45413, 0., 1.),
    'Thumb3': (-51.32202, 0., 2.),
    'Index1': (-65.76300, 0., -8.03809),
    'Index2': (-52.65091, 0., 0.),
    'Index3': (-22.47438, 0., 0.),
    'Mid1': (-65.38082, 0., 1.),
    'Mid2': (-55.74178, 0., 0.),
    'Mid3': (-28.73904, 0., 0.),
    'Ring1': (-58.58568, 0., 5.),
    'Ring2': (-57.52048, 0., 0.),
    'Ring3': (-34.90670, 0., 0.),
    'Pinky1': (-59.33961, 0., 9.),
    'Pinky2': (-55.71349, 0., 0.),
    'Pinky3': (-36.39768, 0., 0.),
}

RELAX = {
    'Forearm': (129., 157., (1., -26., -72.)),
    'PalmControl': (132., 160., (-5., 0., 4.)),
    'Thumb1': (131., 160., (8., -2., 1.)),
    'Thumb2': (137., 160., (-31., 0., 1.)),
    'Thumb3': (134., 160., (-25., 0., 2.)),
    'Index1': (131., 160., (-46., 0., -4.)),
    'Index2': (133., 160., (-34., 0., 0.)),
    'Index3': (134., 160., (-12., 0., 0.)),
}
RETURN = {
    'Forearm': (146., 163.),
    'PalmControl': (151., 163.),
    'Thumb': (147., 165.),
    'Index': (147., 165.),
    'Mid': (134., 155.),
    'Ring': (138., 157.),
    'Pinky': (139., 158.),
}
MATCH = max(hi for _, hi in RETURN.values())


def rotation(name, t, original):
    before = previous(name, t, original)
    start, stop = RETURN[name.rstrip('123')]
    if t >= stop:
        return before
    x, y, z = SUPPORT[name]
    if name == 'Forearm':
        # 呼吸に伴う頬の移動だけを微調整し、顎を受ける示指の背を保つ。
        z -= .0696*weight(t, 24., 73.)*(1.-weight(t, 73., 119.))
    if name == 'Thumb1':
        # 示指の巻き込みをほどく前に母指を少し外へ逃がす。
        away = weight(t, 130., 139.)*(1.-weight(t, 141., 155.))
        y -= 5.5*away
        z -= 5.*away
    held = local((x, y, z))
    if name in RELAX:
        a, b, target = RELAX[name]
        held = held.slerp(local(target), weight(t, a, b))
    if held.dot(before) < 0.:
        held.negate()
    return held.slerp(before, weight(t, start, stop))


def apply(shot):
    from candidate import RIG, revise
    import hem
    hem.install(shot)
    bones = shot.sc.objects[RIG].pose.bones
    for name in SUPPORT:
        bone = bones['L_'+name]
        revise(bone, bone.name, lambda t, q: rotation(name, t, q) if t < END else None)
    shot.sc.frame_set(shot.sc.frame_current, subframe=shot.sc.frame_subframe)
    shot.office.update()
