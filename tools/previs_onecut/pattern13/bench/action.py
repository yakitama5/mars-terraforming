"""目の前で回す、皿まで下ろす、布で小さな楕円を描く。距離の単位はm。"""
from math import sin, cos, pi, hypot

from mathutils import Vector, Euler, Quaternion
from clock9 import smooth, ease
from bench.candle import DESK_Z, LIGHT
from bench.glass import half_sag, CURVE
from bench.hand import WRIST
from bench.lantern import hermite
from bench.instruments import REST
from bench.tracking import handglass, desk_shot

LEFT_WRIST = Vector(WRIST)*.001
RIGHT_WRIST = Vector((-.116,.093,.081))


def path(g, keys):
    return Vector(hermite(g, [(t,xyz[k],v[k]) for t,xyz,v in keys]) for k in range(3))


def inspection(g):
    # 視線の軸に載せたまま、僅かに傾けて面のうねりを確かめる。
    base,r = handglass(g)
    show = ease(1779.,1821.,g)
    face = ease(1778.,1796.,g)
    if not face:
        return base,r
    t = g-1822.
    turn = sin(.122*t+.311)
    centre = Vector((-.107+.0071*turn, .172+.008*cos(.107*t-.261),
                     1.184+.0054*sin(.138*t-.5)))
    p = base.lerp(centre,show)
    # 目線と炎の位置関係を保ったまま、腕を伸ばして映る像を少し近くで試す。
    p = p.lerp(LIGHT,.437*ease(1785.,1806.,g))
    # 炎が観察者側の面に映り込む手首の角度。この近くで前後に転がす。
    # 目から炎へ引く線は光軸とは異なるため、別途 player.sightline で確かめる。
    camera = desk_shot(g)[0]
    normal = ((camera-p).normalized() + (LIGHT-p).normalized()).normalized()
    axis = Vector((0.,-1.,.0)).rotation_difference(normal)
    tilt = Euler((.157*turn, -.054+.139*cos(.091*t), .158*sin(.113*t-.511)))
    target = axis @ tilt.to_quaternion()
    return p,r.to_quaternion().slerp(target,face).to_euler()


def holding(g):
    if g < 1849:
        return inspection(g)
    a,r = inspection(1849)
    b,s = inspection(1848)
    zero = (.0,)*3
    t = (g-1892)*.272
    spin=-.189+.064*ease(1892.,1905.,g)*sin(.47*t)+.021*ease(1892.,1912.,g)*sin(t)
    end = Vector((pi*.5,0.,spin))
    p = path(g,[(1849,a,a-b), (1866,(-.076,.11,1.063),(.0057,.001,-.0116)),
                (1882,(.012,.084,.87),(.0012,-.0031,-.0076)),(1896,REST,zero)])
    q = path(g,[(1849,r,Vector(r)-Vector(s)), (1873,(1.006,-.019,-.153),(.043,.006,.02)),
                (1892,end,zero)])
    # 磨き終えると、焦点を移すより少し先に筒口へガラスを差し出す。
    lift=path(g,[(1955,zero,zero),(1969,(.019,-.041,.069),(.0023,-.008,.0041)),
                 (1982,(.052,-.211,.092),(.0019,-.013,-.0015)),
                 (1994,(.069,-.303,.052),(.0,-.0043,-.0029)),
                 (2007,(.063,-.342,.043),(-.00041,-.00039,.0))])
    # 布が離れた側へまず人差し指を回し、縁を両側からはっきり支える。
    q.z-=.276*(ease(1948.,1960.,g)-ease(1960.,1975.,g))
    q+=Vector((-1.239,.115,-.287))*ease(1963.,1990.,g)
    # 取り上げた面に上の明かり取りをひとすじ映してから、受け金の向きへ起こす。
    q.x-=.552*(ease(1965.,1985.,g)-ease(1991.,2004.,g))
    q.z+=.246*(ease(1968.,1980.,g)-ease(1988.,1999.,g))
    # 指先が口金を越える前にガラスを持ち直す。
    lift.z+=.012*(ease(1980.,1988.,g)-ease(1991.,1999.,g))
    lift+=Vector((-.006,.001,.0106))*ease(1992.,2001.,g)
    return p+lift, Euler(q)


def polishing(g):
    """研磨布の中心。皿上ではレンズ曲面の法線に沿って手首も傾く。"""
    rest = Vector((-.142,.041,DESK_Z+.00072))
    t = g-1902.
    radius = .0093+.0021*sin(.149*t-.371)
    angle = .311*t + .24*sin(.137*t)
    x = -.0125+radius*cos(angle)
    y = .77*radius*sin(angle)
    p = REST + Vector((x,y,half_sag(hypot(x,y))))
    f = ease(1887.,1902.,g)
    centre = path(g,[(1866,rest,(0.,0.,0.)),
                      (1879,(-.108,.062,.846),(.0046,.0022,.00314)),
                      (1891,(-.029,.078,.862),(.0062,-.001,-.0023)),
                      (1902,REST+Vector((-.003,0.,.007)),(.0,.0,.0))])
    centre = centre.lerp(p,f)
    normal = Vector((x/CURVE,y/CURVE,1.)).normalized()
    q = Vector((.0,.0,1.)).rotation_difference(normal)
    grip = Quaternion((0.,0.,1.),.056*sin(.238*t)+.028*cos(.151*t))
    idle = Quaternion((0.,0.,1.),-.112+.009*sin(.126*t))
    carry = idle @ Quaternion((1.,0.,0.),-.113*sin(pi*smooth(1865.,1902.,g)))
    release=ease(1948.,1973.,g)
    centre=centre.lerp(rest,release)
    centre.z+=.065*(ease(1948.,1964.,g)-ease(1964.,1987.,g))
    return centre, carry.slerp(q@grip,f).slerp(idle,release)


def knuckles(g):
    # 皿に寝かせるときだけ、指先を軸にして手のひらを起こす。
    pivot = Vector((.00396,-.00013,0.))
    q = Quaternion((0.,0.,1.), .274*ease(1864.,1887.,g))
    roll = .49*(ease(1775.,1821.,g)-ease(1853.,1873.,g))
    lift = Quaternion((0.,1.,0.),-1.581*ease(1946.,1988.,g))
    return lift@(pivot-q@pivot), lift@q@Quaternion((0.,1.,0.),roll)


def wrists(g):
    a,r = holding(g)
    b,q = polishing(g)
    delta,bend = knuckles(g)
    return a + r.to_matrix() @ (delta + bend @ LEFT_WRIST), b + q @ RIGHT_WRIST
