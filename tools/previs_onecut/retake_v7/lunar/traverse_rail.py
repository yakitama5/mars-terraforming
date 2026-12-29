"""着陸船へ視線を渡し、通信中から地球を外さずに飛行士の周りを移動する。"""
import math
import numpy as np

FIRST = 180
LAST = 343
LEFT = 179.25
RIGHT = 343.75
PIVOT = np.array([-.456,.001,1.16])

# 時刻、半径、方位角、高さ、胴に対する注視点の画面座標、焦点距離、合焦位置補正、絞り
GUIDE = [
    (168, 3.65, -6.8,1.420,628,345,27.1,-.130,9.5),
    (179, 3.64, -7.1,1.421,635,348,27.3,-.144,9.05),
    (193, 3.28, -7.5,1.452,649,386,27.9,-.175,8.54),
    (210, 2.75, -8.2,1.501,659,415,28.0,-.212,7.83),
    (225, 2.93,-11.4,1.525,695,406,27.7,-.195,7.08),
    (249, 3.63,-19.4,1.575,784,390,26.6,-.146,6.56),
    (273, 4.09,-24.8,1.658,845,374,25.8,-.112,6.27),
    (290, 4.23,-24.0,1.681,846,375,26.4,-.118,6.17),
    (306, 4.46,-18.8,1.713,827,389,28.1,-.128,6.22),
    (319, 4.72,-12.9,1.728,790,400,30.9,-.150,6.46),
    (330, 4.68, -6.8,1.662,735,418,34.1,-.190,6.61),
    (344, 4.10, -1.6,1.569,658,457,39.6,-.233,6.80),
    (360, 3.22,  -.4,1.590,646,526,42.0,-.261,7.00)
]


def bridge(times,before,after,start,end):
    """両端の位置・一次導関数・二次導関数から5次Hermite曲線を作る。"""
    i,j = np.searchsorted(times,[start,end])
    dt = end-start
    def data(series,k):
        area = slice(k-3,k+4)
        local = times[area]-times[k]
        fit = np.polynomial.polynomial.polyfit(local,series[area],6)
        return series[k],fit[1]*dt,fit[2]*dt*dt
    a,b,c = data(before,i)
    d,e,g = data(after,j)
    diff = d-(a+b+c)
    vel = e-b-2*c
    accel = g-c
    r = 10*diff-4*vel+accel
    s = -15*diff+7*vel-2*accel
    h = 6*diff-3*vel+accel
    u = (times[i+1:j,None]-start)/dt
    return np.vstack((before[:i+1],a+u*(b+u*(c+u*(r+u*(s+u*h)))),after[j:]))


def path(times, original):
    import camera06
    from stunt06 import Curve
    guide = Curve(GUIDE)
    # 複数のキーが重なる点は、周囲の軌道を合わせて速度と加速度を均す。
    points = np.array([guide(t) for t in times])
    radius = np.arange(-192,193)
    weights = np.exp(-.5*(radius/48.)**2)
    weights /= weights.sum()
    padded = np.pad(points, ((192,192),(0,0)), mode='edge')
    arc = np.stack([np.convolve(a, weights, 'valid') for a in padded.T], axis=1)
    out = original.copy()
    for i in np.flatnonzero((times>LEFT)&(times<RIGHT)):
        t = times[i]
        r,az,z,x,y,lens,offset,aperture = arc[i]
        rad = math.radians(az)
        pos = np.array([PIVOT[0]+r*math.sin(rad),PIVOT[1]-r*math.cos(rad),z])
        direction = camera06.root_angle(pos-PIVOT,lens,x,y)
        chosen = np.r_[pos,direction,lens,r+offset,aperture]
        out[i] = chosen
    # 共有コマの露光端に加え、内側にさらに2点を残して差分の前後を照合する。
    out = bridge(times,original,out,LEFT+.25,202.)
    out = bridge(times,out,original,316.,RIGHT-.25)
    assert np.array_equal(out[times<=LEFT],original[times<=LEFT])
    assert np.array_equal(out[times>=RIGHT],original[times>=RIGHT])
    return out


def use(rail):
    before = rail.trajectory
    def replacement(times):
        return path(times,before(times))
    rail.trajectory = replacement
