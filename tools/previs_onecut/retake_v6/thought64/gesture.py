"""左手の示指は支点のまま、母指を対立させ、残り三指は順にほどく。"""
from math import radians
from candidate import revise, RIG

# 支給リグのXYZオイラー角に加える度数。基節からの屈曲3軸分、開き、捻り、解放開始と終了。
POSE = {
    'Thumb': ((-12, -9, 27), 10, 4, 134, 154),
    'Mid':   ((-14, -15, -4), 3, 0, 132, 151),
    'Ring':  ((-12, -14, -2), 4, 0, 134, 154),
    'Pinky': ((-7, -5, 1), 5, 0, 136, 157),
}


def install(shot):
    bones = shot.sc.objects[RIG].pose.bones
    for finger, (curl, spread, twist, start, end) in POSE.items():
        for i, angle in enumerate(curl):
            bone = bones['L_' + finger + str(i + 1)]

            def offset(t, q):
                if t >= end:
                    return
                u = max(0., (t - start) / (end - start))
                w = radians(1. - u**3 * (10. + u * (-15. + 6. * u)))
                e = q.to_euler('XYZ')
                e.x += angle * w
                if not i:
                    e.y += twist * w
                    e.z += spread * w
                return e.to_quaternion()

            revise(bone, bone.name, offset)
    shot.office.update()
