"""甲板で右手の吊り環を捉え、背をかすめて灯のほやへ抜ける。"""
import math
from mathutils import Vector

from clock9 import ease, smooth, blend
from sea.course import track, approach, moment
from sea.stern import lamp_view

UP = Vector((0.,0.,1.))


def camera(g,actor,ship,orbit):
    """船の動きには手前の檣を過ぎてから同期。レンズと焦点距離は接線を共有。"""
    from sea.reach import clock
    stamp=g
    g=clock(g)
    final,target,mm,fl,stop,shutter = lamp_view(1597)
    def key(f,p,v):
        return f,Vector(p),Vector(v)
    # 目線が角度尺に移るまで上昇をわずかに待つ。背を越す間を長めに取り、盤の裏を正面から読む前に元の軌道へ戻す。
    f = moment(g)-2.42*(ease(1474.,1497.,g)-ease(1497.,1526.,g))
    # 肩の外側を先に通って、指を動かす前に盤の正面へ向く。
    f+=2.18*(ease(1506.,1523.,g)-ease(1523.,1540.,g))
    eye = track(f,[
        key(1415,(.686,7.184,6.93),(-.047,-.527,-.119)),
        key(1419,(.42,5.26,6.41),(-.22,-.41,-.13)),
        key(1431,(-2.36,1.03,5.31),(-.208,-.198,-.094)),
        key(1441,(-3.573,-.395,4.636),(-.073,-.068,-.026)),
        key(1457,(-4.068,-.743,4.517),(-.019,-.01,.001)),
        key(1482,(-4.381,-.881,4.574),(-.011,-.005,.0048)),
        key(1487,(-4.439,-.909,4.623),(-.013,.0,.014)),
        # 盤を立てているうちに上昇を始め、舷側へ踏み替える動きの外側を滑る。
        key(1498,(-4.804,-.88,5.069),(-.061,.005,.061)),
        key(1509,(-5.429,-.839,5.684),(-.052,.017,.046)),
        key(1516,(-5.702,-.697,5.86),(-.023,.022,-.007)),
        key(1524,(-5.676,-.508,5.393),(.018,.0,-.084)),
        key(1533,(-5.582,-.587,4.922),(.001,.003,-.007)),
        key(1544,(-5.654,-.532,4.913),(-.004,.003,-.001)),
        key(1554,(-5.684,-.498,4.898),(-.006,.008,.001)),
        key(1565,(-5.868,-.113,4.986),(-.003,.022,.014)),
        key(1571,(-5.86,-.003,5.015),(-.017,.001,-.006)),
        key(1584,(-6.207,-.411,4.938),(-.081,-.023,-.004)),
        key(1597,final,(-.015,0.,-.015*.035/.68))])
    # 視線を手元へ落とす間は目尻の手前に回り、続けて甲板と両腕を見下ろす。
    front=ease(1436.,1483.,g)-ease(1500.,1524.,g)
    eye+=Vector((-.022,-.2915,-.07425))*front
    eye.z-=.044*(ease(1472.,1499.,g)-ease(1501.,1517.,g))
    catch=ease(1551.,1568.,g)-ease(1570.,1595.,g)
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
    reading=ease(1525.,1536.,g)-ease(1556.,1569.,g)
    lens*=1.+(.588+.069*(1.-ease(1536.,1548.,g)))*reading-(.204+.039*aside)*cheek
    # 目が灯をとらえた直後に一度画角を緩め、どちらも枠に掛からないところから前へ出る。
    lens*=1.-.103*(ease(1567.,1579.,g)-ease(1579.,1595.,g))
    pts,_ = actor.states[stamp]
    def smoothed(label):
        weights = [math.exp(-.5*(j/4.6)**2) for j in range(-12,13)]
        return sum((actor.states[stamp+j][0][label]*w for j,w in zip(range(-12,13),weights)), Vector())/sum(weights)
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
    bearing=bearing.lerp(dial,.718*reading).normalized()
    # 解く直前までは、盤の中央から頬の間で焦点を待つ。
    bearing=bearing.lerp((centre.lerp(pupil,.157)-eye).normalized(),.641*arc).normalized()
    toward=(centre.lerp(pupil,.401)-eye).normalized()
    bearing=bearing.lerp(toward,.81*cheek*(1.-.164*reading)).normalized()
    direction = bearing.lerp(lamp,lit).normalized()
    # 顔と盤の間に入る船尾灯の笠を残す。目が上がってからは頭上にも空間を取る。
    lift = .006*(smooth(1522.,1533.,g)-smooth(1534.,1545.,g))
    # 腕と同時に向きを変えると受け止めが遅れるので、下げる指針の先を追う。
    lift-=.056*(ease(1521.,1532.,g)-ease(1532.,1543.,g))
    lift-=.012*(ease(1531.,1537.,g)-ease(1546.,1557.,g))
    lift -= .019*reading
    lift += .018*(smooth(1528.,1538.,g)-smooth(1580.,1591.,g))
    lift += .034*(smooth(1555.,1566.,g)-smooth(1579.,1593.,g))
    # 目盛りを読む間は回り込みより刻みを優先。
    listen=ease(1519.,1535.8,g)-ease(1555.,1567.2,g)
    lift+=.013*listen
    direction = (direction+UP*lift).normalized()
    if listen:
        # 盤を読んでいる間は刻みに合わせて撮影機の向きを保つ。
        # 真横の尺度を保つ分だけ画角を緩め、指の運びと回り込みが相殺されるのを防ぐ。
        ray=pts["centre"]-eye
        axis=ray.normalized()
        across=axis.cross(UP).normalized()
        high=across.cross(axis)
        fixed=36.*ray.length*(.148+.04*ease(1519.,1536.,g))/.096
        lens=blend(lens,fixed,.95*listen)
        mark=axis-(across*(98.+42.*ease(1530.,1545.,g))-high*(34.+9.*ease(1531.,1547.,g)))*(36./1280./lens)
        direction=direction.lerp(mark.normalized(),.96*listen).normalized()
    gaze = eye+direction
    plane = pts['eye.L'].lerp(pts['centre'],.412+.51*to_scale)
    focus = (plane-eye).dot(direction)
    focus = blend(focus,(pts['eye.R']-eye).dot(direction),.958*smooth(1556.,1565.,g))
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
    # 眼と盤が近づく数コマは露光を短めに保って、視線の移動を追いやすくする。
    shutter *= 1.-.327*(ease(1489.,1501.,g)-ease(1506.,1518.,g))
    shutter *= 1.-.405*(smooth(1499.,1516.,g)-smooth(1582.,1597.,g))
    shutter *= 1.-.263*(smooth(1579.,1591.,g)-smooth(1592.,1597.,g))
    shutter *= 1.-.29*(smooth(1547.,1559.,g)-smooth(1582.,1596.,g))
    return eye,gaze,lens,focus,stop,shutter
