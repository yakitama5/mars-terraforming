"""逆手を取った後の腕。柄を原点、mm を単位とする静止時の座標系。"""
import numpy as np


def offset(t, dest):
    # t は reverse_hold の手根に沿う弧長。断面内の位置から補正量を決める。
    # 前腕のねじれが始まる70mmから、肘側の回旋が解ける286mmまで。
    # 末節と母指球には触れず、開いた掌と前腕に異なる動きを許す。
    def bell(center, width):
        u = ((t-center)/width).clip(-1., 1.)
        return (1.-u*u)**3

    # 断面幅約85mm。手根から肘へ傾く中心線に沿って対側の膨らみを残す。
    side = ((dest[:, 0] + .23*(t-135) + 49)/85).clip(0., 1.)
    side = side*side*(3.-2.*side)
    x = -16*bell(193, 93) - 6*bell(103, 33) + bell(132, 47)
    y = 8*bell(126, 56)
    z = -2*bell(127, 57)
    x += side*(15*bell(193, 92) + 5*bell(103, 33))
    y -= side*(8*bell(132, 62) + 2*bell(197, 74))
    return np.stack([x, y, z], axis=1)


def orient(original):
    def lifted(points):
        dest, rotation, t = original(points)
        return dest + offset(t, dest), rotation, t
    return lifted
