"""甲板で右手の吊り環を捉え、背をかすめて灯のほやへ抜ける。"""
import math
from mathutils import Vector

from clock9 import ease, smooth, blend
from sea.course import track, approach, moment
from sea.stern import lamp_view

UP = Vector((0.,0.,1.))


def camera(g,actor,ship,orbit):
    """船の動きには手前の檣を過ぎてから同期。レンズと焦点距離は接線を共有。"""
    final,target,mm,fl,stop,shutter = lamp_view(1597)
    def key(f,p,v):
        return f,Vector(p),Vector(v)
    f = moment(g)
    eye = track(f,[
        key(1415,(.686,7.184,6.93),(-.047,-.527,-.119)),
        key(1419,(.42,5.26,6.41),(-.22,-.41,-.13)),
        key(1431,(-2.36,1.03,5.31),(-.208,-.198,-.094)),
        key(1441,(-3.573,-.395,4.636),(-.073,-.068,-.026)),
        key(1457,(-4.068,-.743,4.517),(-.019,-.01,.001)),
        key(1482,(-4.381,-.881,4.574),(-.011,-.005,.0048)),
        key(1487,(-4.439,-.909,4.623),(-.013,.0,.014)),
        # 盤を立てているうちに上昇を始め、舷側へ踏み替える動きの外側を滑る。
        key(1498,(-4.758,-.88,5.148),(-.057,.005,.062)),
        key(1509,(-5.459,-.793,5.732),(-.05,.018,.035)),
        key(1516,(-5.726,-.647,5.875),(-.023,.022,-.008)),
        key(1524,(-5.676,-.508,5.393),(.018,.0,-.084)),
        key(1533,(-5.582,-.603,4.922),(.001,-.002,-.007)),
        key(1544,(-5.649,-.568,4.918),(-.01,.009,-.003)),
        key(1551,(-5.764,-.41,4.887),(-.019,.033,.003)),
        key(1561,(-5.873,-.114,5.003),(-.002,.021,.018)),
        key(1571,(-5.86,-.003,5.015),(-.017,.001,-.006)),
        key(1584,(-6.207,-.411,4.938),(-.081,-.023,-.004)),
        key(1597,final,(-.015,0.,-.015*.035/.68))])
    catch=ease(1542.,1565.,g)-ease(1570.,1595.,g)
    over=ease(1551.,1564.,g)-ease(1577.,1591.,g)
    arc=ease(1521.,1537.,g)-smooth(1548.,1572.,g)
    cheek=ease(1517.,1534.,g)-ease(1554.,1568.,g)
    aside=ease(1548.,1559.,g)
    lens = track(f,[(1415,19.6,.36),(1431,26.,.51),(1443,30.,.23),
        (1463,33.4,.18),(1487,37.8,.22),(1500,40.8,.19),(1518,46.1,.042),
        (1534,36.06,-.71),(1551,32.41,-.188),(1565,30.69,-.127),(1581,35.1,1.52),
        (1597,mm,.0)])
    # 船の揺れに追従する上半身の微動を、手持ちに見えない幅で受け止める。
    lens*=1.-.307*catch-.095*over
    reading=ease(1525.,1543.,g)-ease(1552.,1566.,g)
    lens*=1.+(.473-.082*(1.-ease(1543.,1551.,g)))*reading-(.204+.039*aside)*cheek
    # 目が灯をとらえた直後に一度画角を緩め、どちらも枠に掛からないところから前へ出る。
    lens*=1.-.103*(ease(1567.,1579.,g)-ease(1579.,1595.,g))
    pts,_ = actor.states[g]
    def smoothed(label):
        weights = [math.exp(-.5*(j/4.6)**2) for j in range(-12,13)]
        return sum((actor.states[g+j][0][label]*w for j,w in zip(range(-12,13),weights)), Vector())/sum(weights)
    pupil = smoothed("eye.L")*.64 + smoothed("eye.R")*.36
    centre = smoothed("centre")
    entering = smooth(1419.,1465.,f)
    to_scale = smooth(1494.,1519.,g)
    lit = smooth(1565.,1596.,g)
    shift = smooth(1519.,1537.,g)
    at = pupil.lerp(centre,.696-.23*entering+.31*to_scale)
    at.y += -.05+.093*entering-.042*to_scale+.162*shift
    at.z += -.239+.21*entering+.053*to_scale+.067*shift
    bearing = (at-eye).normalized()
    lamp = (target-eye).normalized()
    # 追い越した手を振り返らない。手前の人から奥の炎へ、視線の接線を保つ。
    if g>=1540:
        # 灯と瞳への方位の間へ振る。頭を上げ切る前に灯を画面奥へ残し、瞳が抜けてから追う。
        sight=(pupil-eye).normalized()
        both=(sight*.551+lamp*.449).normalized()
        both.z=-.233-.112*smooth(1548.,1566.,g)
        back=both.lerp(Vector((-.698,-.716,-.354)),smooth(1568.,1588.,g))
        bearing=bearing.lerp(back.normalized(),smooth(1540.,1557.,g)).normalized()
    dial=(centre-eye).normalized()
    bearing=bearing.lerp(dial,.598*reading).normalized()
    # 解く直前までは、盤の中央から頬の間で焦点を待つ。
    bearing=bearing.lerp((centre.lerp(pupil,.157)-eye).normalized(),.641*arc).normalized()
    toward=(centre.lerp(pupil,.401)-eye).normalized()
    bearing=bearing.lerp(toward,.81*cheek).normalized()
    direction = bearing.lerp(lamp,lit).normalized()
    # 顔と盤の間に入る船尾灯の笠を残す。目が上がってからは頭上にも空間を取る。
    lift = .006*(smooth(1522.,1533.,g)-smooth(1534.,1545.,g))
    # 腕と同時に向きを変えると受け止めが遅れるので、下げる指針の先を追う。
    lift-=.056*(ease(1521.,1532.,g)-ease(1532.,1543.,g))
    lift-=.012*(ease(1531.,1537.,g)-ease(1546.,1557.,g))
    lift -= .019*reading
    lift += .018*(smooth(1528.,1538.,g)-smooth(1580.,1591.,g))
    lift += .034*(smooth(1555.,1566.,g)-smooth(1579.,1593.,g))
    direction = (direction+UP*lift).normalized()
    gaze = eye+direction
    plane = pts['eye.L'].lerp(pts['centre'],.412+.51*to_scale)
    focus = (plane-eye).dot(direction)
    focus = blend(focus,(pts['eye.R']-eye).dot(direction),.958*smooth(1553.,1562.,g))
    focus = blend(focus,(target-eye).length,ease(1577.,1591.,g))
    stop = 7.1-1.53*entering+3.89*shift-3.86*lit
    stop+=3.8*(smooth(1450.,1474.,g)-smooth(1499.,1511.,g)) + 8.84*reading
    if f<1437:
        # 同時刻で外洋の飛行経路を甲板のローカル座標に戻しておく。
        position,aim,width,depth,aperture,shutter = approach(f,orbit)
        inverse = ship.rotation_euler.to_quaternion().inverted()
        point = inverse@(position-ship.location)
        ray = inverse@(aim-position).normalized()
        along = ease(1415.,1437.,f)
        eye = point.lerp(eye,along)
        gaze = eye+ray.lerp(direction,along)
        lens = blend(width,lens,along)
        focus = blend(depth,focus,along)
        stop = blend(aperture,stop,along)
    shutter *= 1.-.243*(smooth(1323.,1333.,g)-smooth(1345.,1357.,g))
    shutter *= 1.-.411*(smooth(1406.,1419.,g)-smooth(1435.,1446.,g))
    shutter *= 1.-.405*(smooth(1499.,1516.,g)-smooth(1582.,1597.,g))
    shutter *= 1.-.263*(smooth(1579.,1591.,g)-smooth(1592.,1597.,g))
    shutter *= 1.-.29*(smooth(1547.,1559.,g)-smooth(1582.,1596.,g))
    return eye,gaze,lens,focus,stop,shutter
