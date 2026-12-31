"""転換中のカメラと手元の空間配置。G は本編30 fpsの先頭を 1 とする。"""
import math

from mathutils import Vector, Euler
from clock9 import ease, smooth, blend

from bench.lantern import hermite
from bench.candle import LIGHT


def handglass(g):
    dx = hermite(g, [(1710.5,-.051,.0), (1720,-.049,.00043), (1728,-.039,.00276), (1744,.0,.00102),
                     (1753,.012,.00238), (1763,.052,.00339), (1782,.075,.00114), (1825,.116,0.)])
    z = hermite(g, [(1710.5,.004,.0), (1745,.00063,-.00026), (1766,-.0059,.0),
                    (1790,.015,.00143), (1825,.062,.0)])
    turn = smooth(1760., 1825., g)
    # 縁の屈折による遮蔽を短くするため、中央を通るときだけ手首を手前に引く。
    # 炎より手前にガラスがある間、縁は芯から30 mm以上離す。
    gap = .034 + .042*math.exp(-(dx/.019)**2) + .016*(1.-smooth(1717.,1728.,g))
    p = LIGHT + Vector((dx, -gap + turn*.193, z))
    r = Euler((-.034 + .035*math.sin(g*.123)+.068*turn,
               .027+.048*math.sin(.064*g), blend(-.573,-.21*math.cos((g-1730.)*.076),smooth(1724.,1742.,g)) + .19*turn))
    return p, r


def pullback(g):
    # 引き始めは船尾側と同じ炎の大きさに合わせる。ガラスが動き出した後は手首まで入れる。
    d = hermite(g, [(1710.5,.041,.0), (1721,.113,.0089), (1742,.286,.008),
                    (1770,.553,.0102), (1816,1.119,.0098), (1854,1.334,.0)])
    dx = hermite(g, [(1710.5,0.,0.),(1743,0.,0.),(1772,.041,.002),
                     (1825,.21,.0016),(1854,.227,.0)])
    dz = .0002 + .148*ease(1749.,1842.,g)
    eye = LIGHT + Vector((dx,-d,dz))
    pan = hermite(g,[(1710.5,.0,0.),(1740,.0,0.),(1770,.038,.0014),
                     (1818,.113,.0012),(1854,.133,.0)])
    low = -.007*smooth(1740.,1765.,g) - .064*smooth(1765.,1810.,g) - .023*ease(1810.,1854.,g)
    target = LIGHT + Vector((pan,.112*ease(1771.,1854.,g),low))
    mm = math.exp(hermite(g, [(1710.5,math.log(151.),0.),(1723,math.log(92.),-.035),
                       (1745,math.log(72.),-.0078),(1770,math.log(62.),-.005),
                       (1814,math.log(49.),-.003),(1854,math.log(45.),.0)]))
    stop = 21.+22.*smooth(1720.,1743.,g) - 36.1*smooth(1749.,1792.,g)
    focus = (eye-LIGHT).length + .018*smooth(1728.,1743.,g) - .052*smooth(1747.,1767.,g)
    focus += .377*ease(1773.,1829.,g)
    return eye, target, mm, stop, focus


def track_window(g):
    """07→08。手前の柱を横切る間、+X 25.6mm/Gの速度で天文台の窓へ向ける。"""
    t = g-2010.5
    eye = Vector((.997 + t*.0256, -.895-.00052*t*t, 1.116+.009*t))
    ray = Vector((.024+.034*t, 1., -.104+.0148*t))
    target = eye + ray*1.126
    mm = 43. - .275*t
    stop = 8.6-.115*t + 14.2*math.exp(-(.157*t)**2)
    focus = .692+.737*smooth(2000.,2025.,g)
    focus = blend(focus,.173, .89*math.exp(-(.191*t)**2))
    return eye, target, mm, stop, focus


def desk_shot(g):
    """目がレンズを追う高さから、磨く手元、手前の組立途中の外筒へ。"""
    if g <= 1854:
        return pullback(g)
    if g >= 2000:
        return track_window(g)

    def path(index, middle):
        a = pullback(1854)[index]
        b = track_window(2000)[index]
        d0 = a-pullback(1853)[index]
        d1 = track_window(2001)[index]-b
        return Vector(hermite(g, [(1854,a[k],d0[k]),
                         *[(time,xyz[k],v[k]) for time,xyz,v in middle],
                         (2000,b[k],d1[k])]) for k in range(3))

    eye = path(0, [(1896,(-.086,-1.337,1.226),(-.00102,.0047,-.002)),
                   (1944,(.029,-.939,1.034),(.0051,.0056,-.0032)),
                   (1978,(.329,-.861,.962),(.0133,-.0011,.0009))])
    target = path(1,[(1896,(-.069,.067,1.009),(.00067,.001,-.0018)),
                     (1944,(.036,-.004,.868),(.0032,-.0041,-.00086)),
                     (1978,(.296,-.252,.823),(.0066,-.0012,-.0018))])
    # 接写の焦点は向きと独立に手の表面から鏡筒へ引く。
    mm = hermite(g,[(1854,45.,0.),(1898,44.,.047),(1942,53.3,.098),(1964,53.,-.126),
                    (2000,track_window(2000)[2],-.275)])
    stop = hermite(g,[(1854,6.9,.0),(1911,8.5,.024),(1967,12.4,.0),
                      (2000,track_window(2000)[3],-.115)])
    focus = hermite(g,[(1854,pullback(1854)[4],.0),(1900,1.479,-.0059),
                       (1942,.986,-.0079),(1975,.527,-.003),(1987,.517,.0041),
                       (2000,track_window(2000)[4],track_window(2001)[4]-track_window(2000)[4])])
    return eye,target,mm,stop,focus
