"""目の前で回す、皿まで下ろす、布で小さな楕円を描く。距離の単位はm。"""
from math import sin, cos, pi, hypot, asin, atan2
from bench.saddle import EXTENSION

from mathutils import Vector, Euler, Quaternion
from clock9 import smooth, ease
from bench.candle import DESK_Z, LIGHT
from bench.glass import half_sag, CURVE
from bench.lens_grip import WRIST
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
    show = ease(1789.,1812.,g)
    face = ease(1783.,1794.,g)
    # 炎を抜けて掌を先に送り、親指と示指の間に瞳が見える角度へ起こす。
    # 序盤と検品の境界で玉の位置が跳ねないよう、両側に同じ軌道を足す。
    passage=Vector((.023,0.,-.010))*(ease(1774.,1782.,g)-ease(1785.,1793.,g))
    # 直視へ戻る手前で縁を少し早く通す。芯の光が研削面の陰だけに入るのを避ける。
    passage.x+=.01274*(ease(1776.07,1778.4,g)-ease(1778.4,1787.25,g))
    if g<=1779:
        return base+passage,r
    t = g-1822.
    turn = sin(.122*t+.311)
    # 炎を抜けて横へ払う間に玉を眉へ上げる。瞳と睫毛が焦点を横切り、
    # 頬の色だけが円盤状に残らないよう、手の加速より先に視線を合わせる。
    approach=ease(1779.,1785.,g)-ease(1834.,1845.,g)
    p=base.lerp(study(g),show)
    if approach:
        eye_line=path(g,[
            (1779,(-.208,-.156,1.119),(.009,.003,.002)),
            (1783,(-.139,-.137,1.156),(.0232,.0061,.0169)),
            (1787,(-.0661,-.099,1.1831),(.0074,.0169,.00015)),
            (1790,(-.0483,-.017,1.1893),(.00737,.034,.00246)),
            (1794,(-.0209,.103,1.2016),(.00634,.0242,.00209)),
            (1797,(-.005,.156,1.2052),(.0034,.0118,.00082)),
            (1800,(.0015,.182,1.2077),(.0021,.0064,.00063)),
            (1808,(.0093,.207,1.211),(.00031,.0021,.00077)),
            (1816,(.0082,.221,1.215),(-.00045,.00092,.00014)),
            (1827,(.0012,.23,1.215),(-.00055,.00072,-.00031)),
            (1838,(-.0031,.238,1.212),(-.00024,.00088,-.00029)),
            (1845,(-.004,.243,1.209),(-.00009,.00053,-.00016))])
        p=p.lerp(eye_line,approach)
    # 目を開いた後も、机へ下ろし始めるまでは焦点を瞳に残す。
    p+=passage
    # 焦点の前後で瞳が視野を埋める間は頬の外を通り、左眼の下から上げる。
    p.x+=.0117*(ease(1779.,1787.,g)-ease(1787.,1798.,g))
    # 持ち上げの頂点を広げ、G1782で手首の鉛直速度を跳ね返さない。
    p.z-=.0228*(ease(1779.,1785.,g)-ease(1785.,1791.,g))
    p.z+=.0042*(ease(1779.,1782.,g)-ease(1782.,1786.,g))
    p.x+=.0017*(ease(1787.,1792.,g)-ease(1792.,1797.,g))
    # レンズの焦点面に重なる間は眉の下・目尻を通す。瞳を先に黒一色へ広げない。
    p.x+=.00247*(ease(1788.,1794.,g)-ease(1793.,1798.,g))
    p.z+=.00205*(ease(1788.,1792.,g)-ease(1793.,1798.,g))
    # 焦点を横切る前に瞼の目尻を入れ、虹彩の縁から見せる。
    p.x-=.00386*(ease(1786.,1791.,g)-ease(1792.,1796.,g))
    p.z+=.00142*(ease(1786.,1791.,g)-ease(1791.5,1794.4,g))
    p.z+=.0096*(ease(1828.,1845.,g)-ease(1846.,1858.,g))
    p.x+=.00327*(ease(1832.,1846.,g)-ease(1849.,1855.,g))
    # 点を見付けて握り直し、レンズを指ごと手前へ引いて傾ける。
    turn_over=ease(1808.,1823.,g)-ease(1825.,1843.,g)
    confirm=ease(1820.,1833.,g)-ease(1834.,1849.,g)
    p+=Vector((-.0066,.0088,.0024))*turn_over+Vector((.0019,-.017,-.0048))*confirm
    # 炎が観察者側の面に映り込む手首の角度。この近くで前後に転がす。
    # 目から炎へ引く線は光軸とは異なるため、別途 player.sightline で確かめる。
    from bench.look import framing
    camera = framing(g)[0]
    normal = ((camera-p).normalized() + (LIGHT-p).normalized()).normalized()
    axis = Vector((0.,-1.,.0)).rotation_difference(normal)
    # 炎の像は眼の端を避け下側へ送る。光点の位置を描き込まず面の法線を動かす。
    read=ease(1798.,1814.,g)-ease(1832.,1845.,g)
    tilt = Euler((.076*turn-.086*read, -.045+.099*cos(.091*t), .068*sin(.113*t-.511)))
    # 焦点を横切る数コマは、燃える芯の反射を下から瞼の外へ払う。
    sweep=ease(1786.,1791.,g)-ease(1794.,1802.,g)
    tilt.x-=.098*sweep
    tilt.z+=.122*sweep
    # 螺旋を追う手首を少し傾ける。摺り目はガラスと一緒に回り、窓の反射だけが横切る。
    tilt.y+=.255*turn_over-.137*confirm
    tilt.z-=.072*turn_over-.086*confirm
    tilt.x+=.053*turn_over-.021*confirm
    # 反射を外して目を開く間はレンズの光軸を変えず、下側の親指を少し送り返す。
    centre=ease(1820.,1836.,g)-ease(1836.,1849.,g)
    target = axis @ tilt.to_quaternion() @ Quaternion((.0,1.,.0),.148*centre)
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
    # 玉を瞼の高さに一拍残し、頬の横を抜けて縁を先に皿へ向ける。
    p.z+=.0281*(ease(1854.,1860.,g)-ease(1860.,1872.,g))
    p.x+=.067*(ease(1855.,1866.,g)-ease(1866.,1884.,g))
    # レンズが頬を横切る間に手首を外へ返し、目の前の影から窓の反射へ受け渡す。
    q.x-=.196*(ease(1855.,1862.,g)-ease(1862.,1876.,g))
    q.z-=.435*(ease(1854.,1863.,g)-ease(1863.,1878.,g))
    # 傷を見た目を離れる間、頬だけが拡大される玉に芯の鏡像を残す。
    q.x-=.354*(ease(1861.,1867.,g)-ease(1867.,1875.,g))
    q.z+=.141*(ease(1855.,1861.,g)-ease(1861.,1867.,g))
    # 磨き終えると、焦点を移すより少し先に筒口へガラスを差し出す。
    q.z-=.132*(ease(1953.,1963.,g)-ease(1963.,1975.,g))
    if g<=1955:
        return p,Euler(q)
    # 二つの下受けの間に仮組みする。縁が受けに触れる前に傾きと出寸法を揃える。
    seated=TUBE_MOUTH+EXTENSION*TUBE_AXIS
    rise=TUBE_AXIS.to_track_quat('Z','Y')@Vector((0.,1.,0.))
    ready=seated+rise*.044
    p=path(g,[(1955,REST,zero),
              (1960,(.0158,.065,.8213),(.00097,-.00171,.00245)),
              (1967,(.034,.003,.906),(.0026,-.0149,.0063)),
              (1972,(.056,-.146,.926),(.0041,-.022,-.0043)),
              (1978,ready,rise*-.0101),
              (1982,seated+rise*.00481,rise*-.00272),(1985,seated,zero)])
    # 明かり取りを横切るとき、光を拾うまで指先で面を返す。
    q=q.lerp(Vector((asin(-TUBE_AXIS.z),.0,atan2(TUBE_AXIS.x,-TUBE_AXIS.y))),ease(1957.,1977.,g))
    q.z+=.233*(ease(1961.,1968.,g)-ease(1968.,1977.,g))
    # 片縁を起こし、爪がガラスを支える一拍を挟んでから筒口に正対させる。
    q.y+=.076*(ease(1956.,1962.,g)-ease(1961.,1973.,g))
    q.x-=.045*(ease(1956.,1961.,g)-ease(1960.,1968.,g))
    q.x-=.288*(ease(1958.,1967.,g)-ease(1967.,1977.,g))
    return p, Euler(q)


def polishing(g):
    """研磨布の中心。皿上ではレンズ曲面の法線に沿って手首も傾く。"""
    rest = Vector((-.142,.041,DESK_Z+.00072))
    t = g-1902.
    radius = .0093+.0021*sin(.149*t-.371)
    angle = .311*t + .24*sin(.137*t)
    # 指が皿を押さえてから弧を刻み、離れるときに速度をゆるめる。
    # 光軸の近くへ押し戻して二往復。左右端で圧がかかるので進みを抑える。
    angle+=7.58*(smooth(1904.,1948.,g)-smooth(1949.,1990.,g))
    drive=ease(1905.,1923.,g)-ease(1946.,1951.,g)
    angle-=.097*drive*sin(2.*angle)
    x = -.0125+radius*cos(angle)-.00461*ease(1905.,1922.,g)
    y = .77*radius*sin(angle)+.0069*ease(1907.,1926.,g)
    # 体重を移すごとに、ガラスの中央を横切って外周に抜ける。
    stroke=ease(1901.,1912.,g)-ease(1947.,1955.,g)
    x+=stroke*(.00057+.00182*sin(angle))
    y+=stroke*(.00387*sin(angle)-.00371)
    # 面の端で押しを確かめたあと手首を少し返し、最後の一周で中心を越える。
    # 圧点をX方向に37 mm、Y方向に19 mm送る。布の右耳は押さえ指の手前で返す。
    reach=ease(1905.,1923.,g)-ease(1944.,1950.,g)
    x+=(-.00745+(.0185+.00081*sin(.149*t-.371))*cos(angle)+.00109*sin(angle)-x)*reach
    y+=(.00237+.00948*sin(angle)-y)*reach
    p = REST + Vector((x,y,half_sag(hypot(x,y))))
    f = ease(1887.,1902.,g)
    centre = path(g,[(1866,rest,(0.,0.,0.)),
                      (1879,(-.108,.062,.846),(.0046,.0022,.00314)),
                      (1891,(-.029,.078,.862),(.0062,-.001,-.0023)),
                      (1902,REST+Vector((-.003,0.,.007)),(.0,.0,.0))])
    centre = centre.lerp(p,f)
    normal = Vector((x/CURVE,y/CURVE,1.)).normalized()
    q = Vector((.0,.0,1.)).rotation_difference(normal)
    sweep=-.09+.081*sin(angle-.31)-.036*cos(angle)
    grip = Quaternion((0.,0.,1.),.056*sin(.238*t)+.028*cos(.151*t)+reach*sweep)
    idle = Quaternion((0.,0.,1.),-.112+.009*sin(.126*t))
    carry = idle @ Quaternion((1.,0.,0.),-.113*sin(pi*smooth(1865.,1902.,g)))
    release=ease(1948.,1967.,g)
    centre=centre.lerp(rest,release)
    centre.y-=.038*(ease(1948.,1960.,g)-ease(1960.,1982.,g))
    centre.z+=.096*(ease(1948.,1961.,g)-ease(1961.,1987.,g))
    return centre, carry.slerp(q@grip,f).slerp(idle,release)


def knuckles(g):
    # 皿に寝かせるときだけ、指先を軸にして手のひらを起こす。
    pivot = Vector((.00396,-.00013,0.))
    # 握りを下へ回して左の瞳を見通し、つまんだ二点を軸に掌を手前へ寄せる。
    checking=ease(1779.,1806.,g)-ease(1857.,1878.,g)
    q = Quaternion((0.,0.,1.),-.177*(ease(1722.,1729.,g)-ease(1732.,1744.,g))-.268*checking+.329*(ease(1797.,1811.,g)-ease(1819.,1841.,g))+.274*ease(1864.,1887.,g)-.568*ease(1959.,1977.,g))
    q=Quaternion((0.,0.,1.),.407*(ease(1951.,1959.,g)-ease(1962.,1972.,g)))@q
    # 目の高さでは前腕に近い向きで受け、皿へ下ろす前に指先を瞳の脇へ返す。
    lower=.274*(ease(1844.,1856.,g)-ease(1859.,1869.,g))
    lift = Quaternion((0.,1.,0.),-.109*checking+.485*(ease(1764.,1783.,g)-ease(1784.,1799.,g))+lower-2.206*ease(1949.,1971.,g))
    # 指の圧を抜き、側面を擦らないように縁の接線方向へ掌を引き上げる。
    departure=Vector((.052,-.0014,.0))*ease(1988.,1999.,g)
    return lift@(pivot+departure-q@pivot), lift@q


def wrists(g):
    a,r = holding(g)
    b,q = polishing(g)
    delta,bend = knuckles(g)
    return a + r.to_matrix() @ (delta + bend @ LEFT_WRIST), b + q @ RIGHT_WRIST
