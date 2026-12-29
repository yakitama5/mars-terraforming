"""接地を保ち、砂の一度目の放物線が見えてから引く比較用カメラ。"""
import math
import numpy as np

FIRST = 97
LAST = 178
HOLD = 101.25
MATCH = 178.75


def path(times, original):
    import camera06
    from lunar_rail import OPEN, LENS, AIM, pull, step
    out = original.copy()
    first = np.linalg.norm(OPEN)
    ref = original[times==155.][0]
    az0 = math.atan2(-OPEN[0],-OPEN[1])
    alt0 = math.asin(OPEN[2]/first)
    for i in np.flatnonzero((times>96.25)&(times<MATCH)):
        t = times[i]
        if t<=HOLD:
            out[i] = original[times==96.25][0]
            continue
        # 画面に近い砂を見せ、全景の動きが始まる前に引きの速度を落とす。
        # 引きの終了を待たずに、旧軌道の並進と注視点に合わせていく。
        link = step(t,150.,MATCH)
        target = ref*(1.-link)+original[i]*link
        far = np.linalg.norm(target[:3])
        az1 = math.atan2(-target[0],-target[1])
        alt1 = math.asin(target[2]/far)
        pin = camera06.project(target[:3],target[3:5],target[5],np.zeros(3))
        u = pull(t,HOLD,112.,145.,169.)
        # 撮像面上の大きさを対数で均等に変え、移動を先行。終盤の前景の
        # 流れを抑えるため、遠くに引いてからレンズ側で画角を広げる。
        dist = first*(far/first)**(u+.261*u*(1.-u))
        width = (first/LENS)*(far*LENS/(target[5]*first))**u
        lens = dist/width
        az = az0+(az1-az0)*step(t,106.,158.)
        alt = alt0+(alt1-alt0)*step(t,109.,159.)
        pos = dist*np.array([-math.sin(az)*math.cos(alt),
                             -math.cos(az)*math.cos(alt),math.sin(alt)])
        x = AIM[0]+(pin[0]-AIM[0])*step(t,108.,161.)
        y = AIM[1]+(pin[1]-AIM[1])*step(t,106.,161.)
        axis = camera06.root_angle(pos,lens,x,y)
        focus = dist*(1.+(target[6]/far-1.)*step(t,108.,159.))
        aperture = 32.5+(target[7]-32.5)*step(t,109.,158.)
        out[i] = np.r_[pos,axis,lens,focus,aperture]
    assert np.array_equal(original[times<=96.25],out[times<=96.25])
    assert np.array_equal(original[times>=MATCH],out[times>=MATCH])
    return out


def use(rail):
    before = rail.trajectory
    def replacement(times):
        return path(times,before(times))
    rail.trajectory = replacement
