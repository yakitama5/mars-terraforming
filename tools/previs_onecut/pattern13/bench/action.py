"""目の前で回す、皿まで下ろす、布で小さな楕円を描く。距離の単位はm。"""
from math import sin, cos, pi, hypot, asin, atan2
from bench.saddle import EXTENSION

from mathutils import Vector, Euler, Quaternion
from clock9 import smooth, ease
from bench.candle import DESK_Z, LIGHT
from bench.glass import half_sag, CURVE
from bench.hand import WRIST
from bench.lantern import hermite
from bench.instruments import REST
from bench.tracking import handglass
from bench.pursuit import slide, study, lowering

LEFT_WRIST = Vector(WRIST)*.001
RIGHT_WRIST = Vector((-.116,.093,.081))
# 筒の位置と寸法。開口縁はローカルの Z=.935、軸方向の拡縮は .647。
TUBE_BASE=Vector((.704,-.050,DESK_Z+.028247))
TUBE_AXIS=Vector((-.948,-.317,.022715)).normalized()
TUBE_MOUTH=TUBE_BASE+(.935*.647)*TUBE_AXIS


def path(g, keys):
    return Vector(hermite(g, [(t,xyz[k],v[k]) for t,xyz,v in keys]) for k in range(3))


def inspection(g):
    # 視線の軸に載せたまま、僅かに傾けて面のうねりを確かめる。
    # 手首を止めて面の見えを一拍確かめる。頭とまぶたはその間も動く。
    if g>1844:
        g=hermite(g,[(1844,1844.,1.),(1849,1847.,0.)])
    base,r = slide(g,handglass)
    show = ease(1790.,1814.,g)
    face = ease(1786.,1804.,g)
    if not face:
        return base,r
    t = g-1822.
    turn = sin(.122*t+.311)
    p = base.lerp(study(g),show)
    # 炎が観察者側の面に映り込む手首の角度。この近くで前後に転がす。
    # 目から炎へ引く線は光軸とは異なるため、別途 player.sightline で確かめる。
    from bench.look import framing
    camera = framing(g)[0]
    normal = ((camera-p).normalized() + (LIGHT-p).normalized()).normalized()
    axis = Vector((0.,-1.,.0)).rotation_difference(normal)
    tilt = Euler((.076*turn, -.045+.099*cos(.091*t), .068*sin(.113*t-.511)))
    target = axis @ tilt.to_quaternion()
    return p,r.to_quaternion().slerp(target,face).to_euler()


def holding(g):
    if g < 1849:
        return inspection(g)
    a,r = inspection(1849)
    zero = (.0,)*3
    t = (g-1892)*.272
    spin=-.189+.064*ease(1892.,1905.,g)*sin(.47*t)+.021*ease(1892.,1912.,g)*sin(t)
    end = Vector((pi*.5,0.,spin))
    p = lowering(g,a,REST)
    q = path(g,[(1854,r,zero), (1875,(.937,-.019,-.153),(.053,.006,.02)),
                (1892,end,zero)])
    # 磨き終えると、焦点を移すより少し先に筒口へガラスを差し出す。
    q.z-=.276*(ease(1948.,1960.,g)-ease(1960.,1975.,g))
    if g<=1955:
        return p,Euler(q)
    # 二つの下受けの間に仮組みする。縁が受けに触れる前に傾きと出寸法を揃える。
    seated=TUBE_MOUTH+EXTENSION*TUBE_AXIS
    rise=TUBE_AXIS.to_track_quat('Z','Y')@Vector((0.,1.,0.))
    ready=seated+rise*.044
    p=path(g,[(1955,REST,zero),
              (1966,(.032,.014,.909),(.0021,-.0125,.0058)),
              (1972,(.056,-.146,.926),(.0041,-.022,-.0043)),
              (1978,ready,rise*-.0101),
              (1982,seated+rise*.0062,rise*-.00489),(1985,seated,zero)])
    # 明かり取りを横切るとき、光を拾うまで指先で面を返す。
    q=q.lerp(Vector((asin(-TUBE_AXIS.z),.0,atan2(TUBE_AXIS.x,-TUBE_AXIS.y))),ease(1957.,1977.,g))
    q.z+=.233*(ease(1961.,1968.,g)-ease(1968.,1977.,g))
    q.x-=.291*(ease(1959.,1969.,g)-ease(1969.,1977.,g))
    return p, Euler(q)


def polishing(g):
    """研磨布の中心。皿上ではレンズ曲面の法線に沿って手首も傾く。"""
    rest = Vector((-.142,.041,DESK_Z+.00072))
    t = g-1902.
    radius = .0093+.0021*sin(.149*t-.371)
    angle = .311*t + .24*sin(.137*t)
    x = -.0125+radius*cos(angle)-.00461*ease(1905.,1922.,g)
    y = .77*radius*sin(angle)+.0069*ease(1907.,1926.,g)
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
    # 握りを下へ回して右の瞳を見通し、つまんだ二点を軸に掌を手前へ寄せる。
    checking=ease(1779.,1806.,g)-ease(1857.,1878.,g)
    q = Quaternion((0.,0.,1.),-.382*checking+.274*ease(1864.,1887.,g)-.38*ease(1959.,1977.,g))
    # 目の高さでは前腕に近い向きで受け、皿へ下ろす前に指先を瞳の脇へ返す。
    lower=.274*(ease(1844.,1856.,g)-ease(1859.,1869.,g))
    lift = Quaternion((0.,1.,0.),1.211*checking+lower-2.206*ease(1948.,1980.,g))
    # 指の圧を抜き、側面を擦らないように縁の接線方向へ掌を引き上げる。
    departure=Vector((.052,-.0014,.0))*ease(1987.,1999.,g)
    return lift@(pivot+departure-q@pivot), lift@q


def wrists(g):
    a,r = holding(g)
    b,q = polishing(g)
    delta,bend = knuckles(g)
    return a + r.to_matrix() @ (delta + bend @ LEFT_WRIST), b + q @ RIGHT_WRIST
