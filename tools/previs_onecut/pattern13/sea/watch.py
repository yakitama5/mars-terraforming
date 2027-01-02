"""天体の方角と海面の鉛直を基準に、航海士が測り、目盛りを読んで船尾に向く。"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector
import brass
import stage as s
from clock9 import check, ease, smooth
from people.actor import Actor, swing
from sea import deck, pointer, portrait, reach as reading
from sea.hold import Grip, SCALE, DIAMETER, RING, POINTER, CRADLE, contacts

X,Y,Z = (Vector(t) for t in ((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)))
from sea.latitude import REFERENCE, ELEVATION

STAR = Vector(REFERENCE)
HEIGHT = ELEVATION
ORIGIN = Vector((-5.89,-1.127,deck.floor(-5.89)))
INITIAL = Quaternion(Z,.967)
TURN = -2.978
SIGHT_SIDE = 'L'


def shoulder(g):
    """体重が移る前に顔を向け、胸を等角速で横切らせてから肩で受け止める。"""
    a,b=7.,9.
    t=max(.0,min(44.,g-1496.))
    if t<a:return .5*t*t/a/36.
    if t>44.-b:return 1.-.5*(44.-t)**2/b/36.
    return (t-.5*a)/36.


def attitude(g,ship_q):
    """波を待つ姿勢、測定中に首と手で鉛直を保つ姿勢、右へ回り込む二歩。"""
    phase = g-1462.
    scan = smooth(1382.,1442.,g)-smooth(1499.,1522.,g)
    measure = ease(1414.,1477.,g)-ease(1498.,1521.,g)
    # 舷側へ寄る前に右足で波を受け、左足を踏みしめてから盤を上げる。
    brace=smooth(1406.,1424.,g)*smooth(1438.,1426.,g)
    transfer=smooth(1425.,1441.,g)*smooth(1464.,1443.,g)
    read = smooth(1515.,1534.,g)-smooth(1564.,1579.,g)
    first = ease(1500.,1522.,g)
    second = ease(1518.,1541.,g)
    finish = ease(1538.,1555.,g)
    yaw = TURN*(.46*first+.54*second)
    torso = TURN*shoulder(g) - yaw
    base = Quaternion(Z,yaw)
    inv = (ship_q@INITIAL).inverted()
    up = inv@Z
    steady = Z.rotation_difference(up)
    recover = Quaternion().slerp(steady,.58)
    hip = recover@base
    lean = .079+.067*brace-.041*transfer+.032*math.sin(.122*phase)+.086*read
    body = Quaternion(Z,torso-.141*scan-.091*read)@Quaternion(X,lean)
    body=body@Quaternion(Y,-.052*brace+.043*transfer)
    nod = .109*(smooth(1522.,1533.,g)-smooth(1534.,1543.,g))
    head = (Quaternion(Z,-.117-.125*scan-.016*read-.183*second)
            @Quaternion(X,.018-lean-.157*scan+.628*read+nod))
    head=head@Quaternion(X,.182*brace+.067*transfer)
    # 盤の裏を読むときは首も手元に振る。眼だけが瞼の端に寄って白目にならないようにする。
    study=smooth(1524.,1541.,g)*smooth(1566.,1553.,g)
    head=head@Quaternion(Z,.123*study)@Quaternion(X,.173*study)
    # 先に視線が動く。右足を軸にする前に左足へ、左足の踏み替え時に右足へ乗る。
    weight = (-.065*brace+.073*transfer+.082*math.sin(math.pi*first)-.103*math.sin(math.pi*second)
              +.054*math.sin(math.pi*finish))
    slip = Vector((.028*math.sin(.083*phase),-.034-.032*scan,-.086-.013*math.cos(.073*phase)))
    slip += Vector((weight,-.018*math.cos(.22*phase),-.043*(abs(weight)*10.)))
    shift = base@slip + Vector((.096*second,.038*first,0.))
    shift.z += -.149*(INITIAL@shift).x
    foot = {}
    slope = INITIAL.inverted()@Quaternion(Y,math.atan(.149))@INITIAL
    for side,sgn in (('R',-1.),('L',1.)):
        move = first if side=='R' else second
        theta = TURN*(.602*first+.398*finish) if side=='R' else TURN*second
        roll = math.sin(math.pi*move) + (math.sin(math.pi*finish) if side=='R' else 0.)
        step = Quaternion(Z,theta)
        # 右足を後ろ、左足を舷側へずらし、両脚で横揺れを受ける。靴底が離れるまで滑らせない。
        brace_offset=.097*(1.-move)
        shoe = step@Vector((.215*sgn,.044-(.066+brace_offset)*sgn,0.))
        shoe += Vector((.096*(finish if side=='R' else second),.038*move,0.))
        shoe.z = -.149*(INITIAL@shoe).x+.087*roll
        # 身体を返す直前に後ろの踵を板へ着け、踏み出す足を爪先から少し浮かせる。
        if side=='R':
            shoe.z-=.000379*(1.-first)
        else:
            shoe.z+=.00129*smooth(1515.,1518.,g)*smooth(1524.,1519.,g)
        turn = slope@step@Quaternion(Z,.105*sgn)@Quaternion(X,.149*roll)
        knee = shoe+step@Vector((.067*sgn,-.63,.38))
        foot[side] = shoe,turn,knee
    # 目が先に燃焼点を捉え、読み終わった顎を上げてからカメラが横を通る。
    lamp = INITIAL.inverted()@(deck.LAMP+Z*.155-ORIGIN)
    beam = (lamp-shift-base@Vector((.0,-.131,1.62))).normalized()
    # 照準を止める間、眼球を回す中心と左眼の表面を共に二孔の軸へ置く。
    breathe = math.cos(.051*phase)
    skull = hip@body@Quaternion(X,breathe*.007)
    star = inv@STAR
    facing = Quaternion(Z,math.atan2(star.x,-star.y))@Quaternion(X,-math.asin(star.z))
    head = head.slerp(skull.inverted()@facing,ease(1450.,1476.,g)-ease(1499.,1515.,g))
    # 読み終わりに眼が先に灯を捉える。頭は肩が回った分だけ正面側に残す。
    turn = math.atan2(beam.x,-beam.y)-.367-.039*smooth(1558.,1565.,g)
    chin = Quaternion(Z,turn)@Quaternion(X,-math.asin(beam.z)-.034)
    head = head.slerp(skull.inverted()@chin,smooth(1554.5,1565.2,g))
    pose = dict(shift=shift,pelvis=hip,chest=body,head=head,feet=foot,
                breathe=breathe,
                blink=sum(math.exp(-((g-f)*.64)**2) for f in (1403.,1442.,1507.6,1537.,1619.)))
    full = pose['blink']
    wink = smooth(1468.,1478.,g)-smooth(1495.,1502.,g)
    pose['blink'] = {'L':max(full,.045*wink),'R':max(full,.854*wink)}
    pose['wonder'] = .57*scan+.433*read+.664*ease(1553.,1561.,g)
    # 星を探す → 目を細めて孔の先を見る → 星をとらえて目が開く → 手元へ。
    inspect=ease(1453.,1466.,g)-ease(1470.,1477.,g)
    hold=ease(1470.,1480.,g)-ease(1498.,1502.,g)
    down=ease(1498.,1502.,g)-ease(1507.,1516.,g)
    pose['blink']['L']=max(full,.321*inspect+.049*wink+.079*down)
    pose['wonder']=max(.0,min(1.,pose['wonder']-.551*inspect+.417*hold-.356*down))
    return pose,up,inv@STAR,measure,scan,read


def sighting_eye(actor,pose):
    """手のIKの解を求める前に頭の角度から照準に使う方の目を求める。"""
    r = actor.initial
    neck = Matrix.Translation(pose['shift'])@swing(r['Hips'],pose['pelvis'])
    chest = pose['chest']@Quaternion(X,pose['breathe']*.007)
    for name,angle in (('Spine',.24),('Spine1',.43),('Spine2',.33),('Neck',.46),('Head',.54)):
        q = chest if name.startswith('Spine') else pose['head']
        neck = neck@swing(r[name],Quaternion().slerp(q,angle))
    return neck@actor.sides[SIGHT_SIDE]


def cradle_turn(g):
    # 手首だけで目盛りへ寄せず、読み手の肘を先に逃がす。
    return smooth(1521.,1534.,g)-smooth(1534.,1548.,g)


def bearing(g,actor,pose,up,toward,measure,scan,read):
    phase = g-1462.
    chest = pose['pelvis']@pose['chest']
    # 目から見て近い照準板を通り、遠い照準板の向こうに星が来る。
    horizontal = -(toward-up*toward.dot(up)).normalized()
    aligned = Matrix((horizontal,up,horizontal.cross(up))).transposed().to_quaternion()
    rule = math.pi-HEIGHT
    offset = Quaternion(Z,rule)@(brass.HOLE*SCALE)
    eye = sighting_eye(actor,pose)
    at = eye+toward*(.243+.007*math.sin(.092*phase))-aligned@offset
    # まず低い位置で星の方角へ向け、船の揺れに遅れて眼の高さまで引き上げる。
    comp = ease(1389.,1453.,g)-ease(1499.,1522.,g)
    stow = chest@Quaternion(X,math.pi*.5-.331*read)@Quaternion(Y,.186+.497*ease(1501.,1526.,g)+.028*math.cos(phase*.175))
    stow = stow@Quaternion(Z,.037*math.sin(.197*phase))
    # 回頭の終わりに裏の指針を上に向ける。背面が器具の鉛直から
    # 読み手の方へ傾き、奥の船尾灯が縁まで届く。
    reading = smooth(1509.,1535.,g)
    normal = -(INITIAL.inverted()@Vector((.818,.253,.515))).normalized()
    side = Z.cross(normal).normalized()
    behind = Matrix((side,normal.cross(side),normal)).transposed().to_quaternion()
    behind = behind@Quaternion(Z,1.249+.047*math.sin(.09*phase)+.084*smooth(1525.,1536.,g)-.18*smooth(1557.,1569.,g)
                               +.164*(smooth(1521.,1535.,g)-smooth(1555.,1569.,g))
                               +.071*(smooth(1525.,1535.,g)-smooth(1535.,1546.,g)))
    q = stow.slerp(aligned,comp).slerp(behind,reading)
    # 目盛りを読んだら、手の中で盤を引き起こして胸に戻す。
    return_angle=.244*(smooth(1554.,1568.,g)-smooth(1572.,1593.,g))
    # 右の手首をひねり、指針の端を眼の側へ起こしてから指を進める。
    return_angle-=(.044*ease(1524.,1534.,g)+.142*ease(1534.,1542.,g)-.186*ease(1555.,1570.,g))
    q=Quaternion(Z,return_angle)@q
    sternum = pose['shift'] + Z*.919 + pose['pelvis']@Vector((.0,.0,.341))
    # 回頭時に両肘を上げたままにし、旋回を終える間に胸元へ降ろす。
    raised = smooth(1497.,1513.,g)-smooth(1519.,1534.,g)
    hand = sternum + chest@Vector((.014-.091*ease(1502.,1531.,g),-.287-.018*read-.046*raised,
                                   .093+.051*read+.026*scan+.316*raised))
    hand += Vector((.009*math.sin(phase*.114),.011*math.sin(phase*.167),.012*math.cos(phase*.142)))
    # 盤を一度みぞおちの下で受ける。構えをほどくときと同じ握りを保つ。
    cradle=smooth(1384.,1412.,g)*smooth(1444.,1426.,g)
    hand+=chest@Vector((-.023,-.019,-.104))*cradle
    reach=measure+.197*smooth(1429.,1445.,g)*smooth(1469.,1445.,g)
    p = hand.lerp(at,reach)
    # 足の回転より先に測角器を肩の外へ送り、傾いた盤の縁が視界を横切る。
    side = smooth(1510.,1519.,g)-smooth(1523.,1535.,g)
    p += (INITIAL.inverted()@Vector((-.014,.073,.011)))*side
    # 指針が手前へ来るのに合わせて盤を少し上げ、両眼が同じ刻みに届く位置で止める。
    p += (INITIAL.inverted()@Vector((-.016,.0,.042)))*smooth(1520.,1534.,g)
    lower=smooth(1554.,1566.,g)-smooth(1572.,1590.,g)
    p += (INITIAL.inverted()@Vector((.016,-.035,.01)))*lower
    q = q@Quaternion(Y,(1.-measure)*.069*math.sin(.123*phase))
    # 握りの軸に対して左の手首が折れ過ぎないよう、両手で傾けながら降ろす。
    carrying = 1.-smooth(1414.,1442.,g)
    turning = smooth(1513.,1525.,g)-smooth(1525.,1535.,g)
    q = q@Quaternion(X,(.181+(-0.085)*cradle)*carrying+.398*turning)@Quaternion(Y,(.598+(0.206)*cradle)*carrying+.135*turning)
    # 盤を傾けて体へ寄せる。上の輪から両手まで、指針と一体の姿勢を保つ。
    tuck=cradle_turn(g)
    p+=q@Vector((-0.012,0,-0.019))*tuck
    q=q@Quaternion(X,0.099*tuck)@Quaternion(Z,-0.098*tuck)
    lamp = INITIAL.inverted()@(deck.LAMP+Z*.155-ORIGIN)
    tip = Quaternion(Z,rule)@(POINTER*SCALE)
    reading_point = Vector((.065,.025,.0)).lerp(tip,smooth(1512.,1532.,g))
    # 盤が止まる前に指の少し先を目で追い、指が来る前に針先へ目を据える。
    scan_shift=.162*(ease(1519.,1528.,g)-ease(1528.,1534.,g))
    scan_shift+=.492*(ease(1525.,1534.,g)-ease(1534.,1544.,g))
    reading_point=Quaternion(Z,scan_shift)@reading_point
    # 目と角度尺の間で一度確かめてから、頭より先に星へ視線を送る。
    toward_star=eye+toward*4.7
    handward=eye+(p+q@reading_point-eye).normalized()*4.7
    gaze=toward_star.lerp(handward,.46*(1.-smooth(1441.,1448.,g)))
    # 手を上げたところで一度、星の手前の照準板へ目を落とす。水平に構える前に星へ戻す。
    settle=ease(1454.,1466.,g)-ease(1471.,1477.,g)
    gaze=eye+Quaternion(Z,-.041*settle)@Quaternion(X,.089*settle)@(gaze-eye)
    # 二孔に星を入れてから、下縁を支える指、裏の指針と視線だけを先に戻す。
    # 距離の違う2点の線形補間では焦点が星に残る。向きと輻輳を別々に送る。
    check_rim=Vector((-.013,-.072,.005)).lerp(reading_point,ease(1506.,1518.,g))
    glance=smooth(1498.,1502.6,g)
    src,dst=gaze-eye,p+q@check_rim-eye
    gaze=eye+src.normalized().lerp(dst.normalized(),glance).normalized()/(
        (1.-glance)/src.length+glance/dst.length)
    # 距離の違う目盛りと炎の間で、視線の角度と輻輳を別々に動かす。
    lift=smooth(1554.,1560.,g)
    x,y=gaze-eye,lamp-eye
    gaze=eye+x.normalized().lerp(y.normalized(),lift).normalized()/((1.-lift)/x.length+lift/y.length)
    return p,q,rule,gaze


class Watch:
    def __init__(self,root,draft,detail=True):
        actor = self.actor = Actor('navigator',height=1.76,parent=root,trim=('R','L'),detail=detail)
        actor.root.location = ORIGIN
        actor.root.rotation_mode = 'QUATERNION'
        actor.root.rotation_quaternion = INITIAL
        self.grip = Grip(actor.root,draft)
        portrait.cuffs(actor)
        portrait.salt_air(actor)
        portrait.sockets(actor)
        portrait.light_in_eyes(actor)
        self.flash=portrait.reflected_light(actor)
        from sea.wool import Sleeves
        self.sleeves = Sleeves(actor)
        self.brow=portrait.forehead(actor)
        self.states = {}
        self.prev = None
        self.root = root

    def pose(self,g):
        actor,grip = self.actor,self.grip
        stamp=g
        g=reading.clock(g)
        args = attitude(g,self.root.rotation_euler.to_quaternion())
        pose,up,toward,measure,scan,read = args
        p,q,rule,gaze = bearing(g,actor,*args)
        if self.prev and self.prev.dot(q)<0.:
            q.negate()
        self.prev = q.copy()
        grip.root.location = p
        grip.root.rotation_quaternion = q
        grip.rule.rotation_euler.z = rule
        # 同じ吊り環へ人差し指を通したまま手の甲を横へ開き、裏の目盛りを覗く。
        grip.upper.rotation_euler.z = -.528*ease(1503.,1530.,g)-.358*ease(1553.,1566.,g)-.512*(ease(1515.,1536.,g)-ease(1553.,1569.,g))
        # 親指と中指の腹を周縁に沿わせ、戻りで人差し指を裏指針の先へ送る。
        trace = -.058*smooth(1511.,1527.,g)+.226*smooth(1523.,1536.,g)
        trace -= .244*smooth(1536.,1546.,g)-.044*smooth(1557.,1567.,g)
        # 盤を裏返しながら針の先の目盛りまで指腹を送ってから、読みの位置へ戻る。
        trace+=.352*(ease(1521.,1534.,g)-smooth(1534.,1545.,g))
        # 胸元では左手を盤の下の縁に沿って回し、手の甲と前腕をそろえる。
        trace+=(0.224)*(smooth(1371.,1405.,g)-smooth(1426.,1446.,g))
        # 手首で尺を送り、最後の刻みは人差し指の関節を開く。
        trace+=reading.ANGLE*reading.reach(stamp)
        grip.lower.rotation_euler.z = trace + (.20467-HEIGHT)
        s.key(grip.upper,stamp,'rotation_euler')
        s.key(grip.lower,stamp,'rotation_euler')
        s.key(grip.root,stamp,'location','rotation_quaternion')
        def arm(side):
            sign = -1. if side=='R' else 1.
            # 持ち替えずに肘を身体の外へ回し、人差し指を掛けている金の輪を見せる。
            show = read if side=='R' else .0
            drop = (.105+.148*smooth(1566.,1552.,g))*show
            outside = Vector((.61*sign-.099*show,-.17+.017*show,.031))
            pole = pose['shift'] + Z*(.94-drop) + pose['pelvis']@pose['chest']@outside
            # 先に肘が開き、後を追って吊り環が上がる。
            lead=smooth(1421.,1431.,g)*smooth(1449.,1433.,g)
            pole+=pose['pelvis']@Vector((sign*.132,.012,.141 if side=='R' else .076))*lead
            if side=='L':
                pole+=pose['pelvis']@Vector((-0.06,-0.12,-0.14))*(smooth(1384.,1412.,g)*smooth(1444.,1426.,g))
            wrist = grip.wrist(side)
            hand = grip.upper if side=='R' else grip.lower
            wrist = hand.location + hand.rotation_euler.to_quaternion()@(wrist-hand.location)
            # 盤を顔に向けた分だけ肘を送り、前腕から指までの線を整える。
            amt=ease(1524.,1536.,g)-ease(1554.,1569.,g)
            palm=Vector((-24.,39.,-43.) if side=='L' else (-4.,55.,56.))
            line=q@hand.rotation_euler.to_quaternion()@palm.normalized()
            pole-=line*((0.248 if side=='L' else 0.136)*amt)
            if side=='L':
                pole-=line*(0.375*cradle_turn(g))
            return p+q@wrist,None,pole
        stats = actor.pose(stamp,right=arm('R'),left=arm('L'),gaze=gaze,**pose)
        g=stamp
        self.sleeves.flex(actor,g,grip)
        self.flash(g,pose['blink'])
        self.brow(g)
        grip.cuffs(actor,g)
        pt = lambda x: ORIGIN + INITIAL@x
        pts = {label:pt(actor.landmark(label)) for label in (
            'eye.R','eye.L','wrist.R','wrist.L','elbow.R','elbow.L',
            'shoulder.R','shoulder.L','ankle.R','ankle.L','head','pelvis')}
        pts.update(centre=pt(p),ring=pt(p+q@(Y*RING)),look=pt(gaze),
                   rim=pt(p+q@(X*(DIAMETER*.5))))
        err = (actor.landmark('eye.'+SIGHT_SIDE)-sighting_eye(actor,pose)).length
        check(err<.00005,"首の追従")
        self.states[g] = pts,stats
        return pts

    def card(self,sc,g):
        pts,stats = self.states[g]
        ship = self.root.matrix_world
        eye = ship@pts["eye."+SIGHT_SIDE]
        near,far = (self.grip.aperture(d) for d in (brass.NEAR,brass.FAR))
        delta = [(x-eye).cross(STAR).length*1000. for x in (near,far)]
        ray = (far-near).normalized()
        gap = (far-near).length
        deps = bpy.context.evaluated_depsgraph_get()
        seen = sc.ray_cast(deps,near-ray*.007,ray,distance=gap+.014)
        obstacles = None
        if 1477<=g<=1498:
            sky = sc.ray_cast(deps,eye+STAR*.023,STAR,distance=64.)
            if sky[0]:
                obstacles = dict(object=sky[4].name, hit=list(ship.inverted()@sky[1]))
            check(max(delta)<.2 and not seen[0],f'二孔の実視線 G{g}')
        tip=self.grip.back_index.matrix_world@pointer.TIP
        front=self.grip.front_index.matrix_world@pointer.TIP
        index=self.grip.lower.matrix_world@reading.tip(g,CRADLE['index'])
        return dict(actor=self.actor.record,actor_pose=stats,frame={name:s.follow(sc,ship@pt)
                     for name,pt in pts.items()},deck={name:list(pt) for name,pt in pts.items()},
                    readout=dict(pointer=s.follow(sc,tip),finger=s.follow(sc,index),
                                 altitude_deg=math.degrees(HEIGHT),pointer_deck=list(ship.inverted()@tip),
                                 front_pointer_deck=list(ship.inverted()@front),
                                 index_deck=list(ship.inverted()@index)),
                    star=list(STAR),sighting_eye=SIGHT_SIDE,sky_obstacle=obstacles,sight_delta_mm=delta,view_block=seen[4].name if seen[0] else None,
                    contact=contacts(self.grip),hole=[list(near),list(far)],diameter=DIAMETER)


def build(sc,draft,picks):
    """航海士の測定姿勢、両手の掛かりと向き直りを同じ船の揺れで検査する。"""
    from sea.orbit import ride
    from sea.stern import key_camera
    root = s.obj("Stance • deck")
    subject = Watch(root,draft)
    s.world((.176,.284,.417),.36)
    s.light("Moon","AREA",(.793,.889,1.),168.,(-3.,-2.7,6.),(-5.9,-1.12,4.87),(.72,1.38))
    s.light("Sea","AREA",(.518,.702,1.),68.,(-5.,.64,5.67),(-5.91,-1.12,4.7),(1.,1.94))
    s.light("Edge","AREA",(.6,.734,1.),124.,(-7.79,-2.1,5.54),(-5.79,-1.16,4.8),(.61,1.86))
    sc.render.film_transparent = False
    for g in range(min(picks)-2,max(picks)+3):
        root.location,root.rotation_euler = ride(g)
        s.key(root,g,'location','rotation_euler')
        pts = subject.pose(g)
        target = (pts['eye.'+SIGHT_SIDE]+pts['centre'])*.5
        pos = ORIGIN+Vector((1.17,.47,1.61))
        key_camera(sc.camera,root,(pos,target,44.,(pos-target).length,5.6,.41))
        s.camera_key(sc.camera,g)
    return lambda g:None,subject.card
