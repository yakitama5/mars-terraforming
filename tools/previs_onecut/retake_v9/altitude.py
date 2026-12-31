"""03。実際に二孔の中心を通る視線と北極星の向きを折り返しで合わせる。"""
import math
from math import sin, cos, pi, radians
from mathutils import Matrix,Vector,Quaternion
import bpy

import stage as s
import craft as c
import brass
import marine
import rigging
import ocean
from clock9 import check,smooth,ease,blend

TURN=66
STAR=(1168.,61.)
CENTER=(698.,373.)
FOCAL=554.
UP=Vector((0.,0.,1.))
EYE=Vector((0.,0.,5.83))
PITCH=math.atan2(552.-360.,FOCAL)


def sight(x,y):
    return Vector((x-640.,FOCAL*cos(PITCH)-(360.-y)*sin(PITCH),
                   FOCAL*sin(PITCH)+(360.-y)*cos(PITCH)))


POLARIS=sight(*STAR).normalized()
ELEVATION=math.asin(POLARIS.z)
AZIMUTH=math.atan2(POLARIS.y,POLARIS.x)
CENTER3=EYE+sight(*CENTER)*(brass.RADIUS/419.)
PIVOT=CENTER3+UP*brass.SUSPENSION


def basis(bearing):
    x=Vector((cos(bearing),sin(bearing),0.))
    return Matrix((x,UP,x.cross(UP))).transposed().to_quaternion()


def rail():
    oak=c.spar()
    mat=rigging.hemp(.75,True)
    mast=Vector((-1.274,1.,EYE.z))
    c.rod("Capstan • oak",mast-3.*UP,mast+4.*UP,.174,oak,None,.137,64)
    # 円錐に合わせて巻く一本の三つ撚りの縄。前後の巻きの間にわずかにマストが覗く。
    for strand in range(3):
        path = []
        for i in range(1025):
            turn = i/256.
            theta = math.tau*turn
            pitch = 5.65*theta+math.tau*strand/3.
            height = .294-.0387*turn+.0088*sin(pitch)
            radius = .174-.037*(height+3.)/7.+.0162+.0087*cos(pitch)
            path.append(mast+Vector((radius*cos(theta),radius*sin(theta),height)))
        c.thread("Lashing",path,.0092,mat,None,3)
    rigging.cable("Deck",(-1.86,.878,3.71),(-.186,1.186,9.74),.024,mat)
    rigging.cable("Stay",(-.89,1.,2.68),(-3.04,1.3,8.89),.02,mat)


def light():
    o=CENTER3
    s.world((.183,.295,.48),.286)
    s.light("Moonlight","SUN",(.47,.68,1.),.297,(-16.,9.,10.),(0.,0.,0.),6.2)
    s.light("Path","SUN",(.56,.76,1.),.012,(1.,32.,2.68),(0.,0.,0.),18.9)
    s.light("Deck lantern","AREA",(1.,.649,.349),2.56,o+Vector((-.31,-.32,.181)),o,(.128,.31))
    s.light("Gunwale","AREA",(.385,.612,1.),2.11,o+Vector((.27,.22,.49)),o,(.45,.095))
    s.light("Oak return","AREA",(1.,.682,.368),.726,o+Vector((.42,-.164,.054)),o,(.192,.28))
    # 革とマストには舷灯の返りを残す。星がかかる側の空を明るくしない。
    glimmer=s.light("Mast • lee", "AREA", (1.,.761,.602), 6.28,
            (-.632,.49,5.64), (-1.27,1.,6.12), (.45,.621))
    lee=bpy.data.collections.new("Mast • bounced light")
    for post in bpy.context.scene.objects:
        if post.name.startswith(("Capstan","Lashing","Deck","Stay")) and post.type in ("MESH","CURVE"):
            lee.objects.link(post)
    check(len(lee.objects)>0,"船縁の反射の対象")
    glimmer.light_linking.receiver_collection=lee
    return s.light("Catch","AREA",(1.,.745,.463),1.,o+Vector((.28,-.07,.13)),o,(.046,.029))


def attitude(f):
    t=(f-TURN)/30.
    # 吊り輪自体の揺れに、短周期で減衰する本体の遅れを重ねる。
    arc=-radians(3.87)*(1.-cos(t*2.44))-radians(.716)*(1.-cos(t*5.86))*math.exp(-.206*t)
    # 折り返しでは測定者が竿を軽く支え、帆の上下動は続く。
    arc *= .254+.746*smooth(.09,.57,abs(t))
    yaw=AZIMUTH+radians(.86)*(1.-cos(t*2.37))
    yaw=blend(AZIMUTH,yaw,.379+.621*smooth(.135,.584,abs(t)))
    tilt=.019*(1.-cos(5.86*t))*(.36+.64*smooth(.15,.56,abs(t)))
    q=basis(yaw)@Quaternion((0.,0.,1.),arc)@Quaternion((1.,0.,0.),tilt)
    sway=Vector((.0051*sin(t*2.09),.0047*sin(3.07*t),.083*sin(1.77*t)))
    anchor=PIVOT+sway+Vector((.0017*sin(t*3.8),0.,.0052*sin(t*2.6)))
    origin=anchor-q@(Vector((0.,brass.SUSPENSION,0.)))
    return t,arc,q,sway,origin


def build(sc,draft,cut):
    cam=sc.camera
    cam.data.clip_end=2400.
    cam.data.lens=FOCAL*36./1280
    cam.data.dof.use_dof=True
    cam.data.dof.aperture_blades=8
    frame=s.obj("Suspended wheel")
    frame.rotation_mode='QUATERNION'
    alidade=s.obj("Turning rule",None,frame)
    alidade.rotation_euler.z=ELEVATION
    brass.astrolabe(frame,alidade)
    ocean.mesh(sc,draft,deck=True)
    rail()
    moving=light()
    place,stay=marine.stay(cam,sc,True)
    initial=sight(640.,360.).to_track_quat('-Z','Y')
    for f in range(sc.frame_end+2):
        t,arc,q,sway,origin=attitude(f)
        frame.location,frame.rotation_quaternion=origin,q
        s.key(frame,f,'location','rotation_quaternion')
        # 相対運動する吊り具、船と遠い地平線。天球の向きは変えない。
        drift=.022*(sin(t*2.18+.6)-sin(.6))
        roll=.038*(sin(t*2.04-.4)+sin(.4))
        turn=Quaternion(UP,drift)@initial@Quaternion((0.,0.,1.),roll)
        turn=turn@Quaternion((1.,0.,0.),.028*sin(t*1.92))
        approach=ease(78.,126.,f)
        aim=origin+q@(Quaternion(UP,ELEVATION)@Vector((-.057,0.,.015)))
        eye=EYE+sway+Vector((-.0042*sin(t*2.02),.0051*sin(t*1.38),.0023*sin(t*3.14)))
        cam.location=eye+Vector((-.023,.003,.016))*approach+Vector((-.029,-.071,-.022))*ease(50.,-7.,f)
        cam.rotation_mode='QUATERNION'
        static=(aim-cam.location).to_track_quat('-Z','Y')@Quaternion((0.,0.,1.),-.094)
        cam.rotation_quaternion=turn.slerp(static,approach)
        cam.data.lens=(FOCAL+681.*approach)*36./1280.
        along=cam.rotation_quaternion@Vector((0.,0.,-1.))
        distance=((origin+q@Vector((0.,0.,.024)))-cam.location).dot(along)
        cam.data.dof.focus_distance=blend(distance,(aim-cam.location).dot(along),approach)
        cam.data.dof.aperture_fstop=13.+3.8*approach
        s.camera_key(cam,f)
        place(f)
        # 星が二つの孔に重なる瞬間、目盛りに灯りが入り、指方規を追って走る。
        sweep=radians(106.+142.*smooth(53.,80.,f))
        patch=origin+q@Vector((.133*cos(sweep),.133*sin(sweep),.0067))
        reflected=(patch-cam.location).normalized().reflect(q@UP)
        moving.location=patch+.354*reflected
        s.look(moving,patch)
        s.key(moving,f,"location","rotation_quaternion")
        moving.data.energy= .433*math.exp(-((f-TURN-1.1)/4.79)**2)
        s.key(moving.data,f,"energy")

    def card(sc,f):
        t,arc,_,_,_=attitude(f)
        pts=[alidade.matrix_world@(brass.HOLE+Vector((d,0.,0.))) for d in (brass.NEAR,brass.FAR)]
        direction=(pts[1]-pts[0]).normalized()
        pole=s.follow(sc,cam.location+POLARIS*900.)
        a,b=[s.follow(sc,p) for p in pts]
        dx,dy=b[0]-a[0],b[1]-a[1]
        error=((pole[0]-a[0])*dy-(pole[1]-a[1])*dx)/math.hypot(dx,dy)
        mismatch=math.degrees(math.atan2(direction.cross(POLARIS).length,direction.dot(POLARIS)))
        if f==TURN:
            check(abs(error)<.025 and mismatch<.001,("北極星",a,b,pole,error,mismatch))
            # 穴を通すので本体、軸、二枚の照準板いずれにも遮られないこと。
            hit=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),pts[0]-direction*.03,POLARIS,distance=.39)
            check(not hit[0],hit[4].name if hit[4] else '孔')
        return dict(view=marine.optical(cam),near=a,far=b,pole=pole,aperture=list(map(list,pts)),
                    ray=list(direction),target=list(POLARIS),elevation=math.degrees(ELEVATION),
                    center=s.follow(sc,frame.location),swing=math.degrees(arc),error_px=error,
                    error_degrees=mismatch,rope=stay())
    return lambda f:None,card
