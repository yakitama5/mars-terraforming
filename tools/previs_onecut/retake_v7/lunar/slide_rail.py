"""月面の冒頭。カメラのローカルX軸に沿い、元のカメラ位置へ静かに戻る。"""
import numpy as np

FIRST,LAST = 1,87
VISIBLE = 6
START = .75
END = 87.5
TRAVEL = .0035


def fraction(t):
    # 5次補間。始点と終点で速度と加速度がともに0になる。
    q = np.clip((END-t)/(END-START),0.,1.)
    return q**3*(10.+q*(-15.+6.*q))


def path(times,original):
    import camera06
    out = original.copy()
    mask = times<END
    direction = camera06.rotation(*original[0,3:5])[:,0]
    out[mask,:3] += TRAVEL*fraction(times[mask,None])*direction
    assert np.array_equal(out[~mask],original[~mask])
    assert np.array_equal(out[:,3:],original[:,3:])
    return out
