"""窓辺の屈折望遠鏡。脚、雲台、仰角の回転軸、革巻き鏡筒の実際の位置を共有。"""
from math import radians,cos,sin,pi,tau
from mathutils import Matrix, Quaternion, Vector
import bpy
import stage as s
import craft as c
import sleeve
import tube
from optics import barrel
from clock9 import smooth,ease
from optics.path import curve

SHIFT=Vector((.527,.042,.0))
PIVOT=Vector((2.023,.275,1.507))+SHIFT
X,Y,Z=Vector((1.,0.,0.)),Vector((0.,1.,0.)),Vector((0.,0.,1.))
AZIMUTH=radians(23.8)
ELEVATION=radians(16.64)
BASE=Matrix(((-1.,0.,0.),(0.,0.,1.),(0.,1.,0.))).to_quaternion()
T=Matrix.Translation
OFFSET=.392
HEIGHT=.085
TURN_DEG=35.6
LOCK=.461


def radial(angle):
    return Vector((cos(angle),sin(angle),0.))


def angles(g):
    # 先に鏡筒を振り、支点を押さえて一度行き過ぎた高度を戻す。
    bearing=curve(g,((2000,53.3,.0),(2041,52.81,-.064),(2075,42.48,-.009),
                     (2091,43.12,.002),(2107,43.,0.)))
    elevation=curve(g,((2000,8.3,0.),(2026,8.79,.069),(2041,11.51,.2),(2068,16.41,.098),
                       (2078,17.04,.005),(2093,16.47,-.007),(2106,16.64,0.)))
    return radians(bearing-43.)+AZIMUTH,radians(elevation)


def trim(g):
    """行き過ぎてわずかに戻す。真鍮の送りと右手の角度を共有する。"""
    # 行き過ぎたところで2コマほど指をため、すぐに反対へ送る。
    # 革を押したまま止めるので、ための間にもわずかなねじれは続く。
    def twist(start,end,wait,coast,ramp):
        t=g-start-wait
        d=end-start-wait-coast
        def step(x):
            u=min(1.,max(.0,x/ramp))
            return ramp*u**3*(1.-.5*u)+max(.0,x-ramp)
        shift=(step(t)-step(t-d+ramp))/(d-ramp)
        return .979*min(1.,max(.0,shift))+.021*smooth(start,end,g)
    return twist(2178.,2196.,0.,1.8,3.65)-(1.-LOCK)*twist(2196.,2208.,1.12,0.,3.1)


def stroke(g):
    # 目から遠ざけてから最良像へ戻す。停止時の位置が鏡筒を通過する時の原点。
    return .00328*(trim(g)-LOCK)


def focuser(glass,gold,ebony):
    """接眼部、革巻きの調節環、固定筒を分ける。環の割り線は外径を越えない。"""
    drive=s.obj("Grip • screw",parent=glass)
    draw=s.obj("Ocular • rack",parent=glass)
    for ob in tuple(glass.children):
        if ob.type!="MESH":
            continue
        k=ob.name.split('.')[0]
        if k in ("Cuff","Filet","Lozenge","Tool"):
            ob.parent=drive
        if k in ("Ferrule","Chased bead"):
            start=min(v.co.z for v in ob.data.vertices)
            if .066<start<.091:
                ob.parent=drive
            elif start<.019:
                ob.parent=draw
        if k.startswith(("Eye •","Eye glass","Eye well","Turned line")):
            ob.parent=draw
    # 巻革を押さえる細い真鍮に、手で切った割り線と長い基準線が回り込む。
    mark=3.073+radians(TURN_DEG*LOCK)
    for j in range(52):
        ang=2.813+j*tau/52
        if abs(ang-mark)<.076:
            continue
        t=radial(ang)
        a=.071 if j%4==0 else .0742
        c.rod("Score • draw",t*.02535+Z*a,t*.02535+Z*.0804,
              .000364 if j%4==0 else .000234,ebony,drive,sides=12)
    for a in (2.813,2.813+pi):
        t=radial(a)
        c.rod("Stud • draw",t*.02532+Z*.0753,t*.02605+Z*.0753,
              .00172,gold,drive,end=.00138,sides=32)
        c.rod("Stud • kerf",t*.02596+Z*.07414,t*.02596+Z*.07646,
              .000221,ebony,drive,sides=12)
    # 磨かれた指当ての目盛りを固定側の口金と対にして、回転の向きを残す。
    z=.097
    r=sleeve.radius(z+.009)
    tube.rim("Grip • brass",drive,gold,z,.018,r+.000671,r-.00053)
    for j in range(12):
        t=radial(.36+j*tau/12)
        c.rod("Grip • index",t*(r+.00071)+Z*(z+.0016),
              t*(r+.00071)+Z*(z+(.0163 if not j%3 else .007)),
              .000283,ebony,drive,sides=12)
        if not j%3:
            c.rod("Grip • pin",t*(r+.00055)+Z*(z+.0123),t*(r+.00112)+Z*(z+.0123),
                  .00249,gold,drive,end=.00161,sides=28)
    # 右手が覆う目盛りの手前で、固定の指標と送りねじを見比べられるようにする。
    # 伸縮側の口金は最大に繰り出しても回転筒に接触しない。
    tube.rim("Datum • shoe",draw,ebony,.032,.0108,.0207,.01879)
    tube.rim("Datum • edge",draw,gold,.0324,.00152,.021,.02034)
    bone=s.pigment("Dial • worn ivory",(.907,.794,.635),.037,.39)[0]
    # 右の示指が掛かる送り環にも、同じ子午線に象嵌を一筋入れる。
    # 真鍮面からの出は0.12 mm。刻みと同じように送り環と一体で動く。
    tip=radial(mark)
    c.rod("Score • ivory",tip*.02455+Z*.0708,tip*.02518+Z*.08096,
          .001258,bone,drive,end=.000545,sides=20)
    point=radial(3.073)
    c.rod("Datum • line",point*.02068+Z*.0354,point*.02068+Z*.0426,
          .00248,bone,draw,end=.000571,sides=16)
    tube.rim("Dial • shoulder",drive,gold,.0451,.0223,.02152,.01892)
    tube.rim("Dial • recess",drive,ebony,.0464,.00667,.02173,.02121)
    tube.rim("Dial • lip",drive,ebony,.0637,.00092,.0218,.02121)
    for j in range(36):
        v=radial(mark+j*tau/36)
        p=.04661 if j%3==0 else .04936
        c.rod("Dial • division",v*.02171+Z*p,v*.02171+Z*.05296,
              .00047 if j%3 else .00072,gold,drive,sides=10)
    for j in range(4):
        v=radial(mark+j*pi*.5)
        c.rod("Dial • rivet",v*.02126+Z*.05818,v*.02222+Z*.05818,
              .00287,ebony,drive,end=.00236,sides=28)
        c.rod("Dial • gilt",v*.02217+Z*.05818,v*.02247+Z*.05818,
              .00129,gold,drive,end=.00092,sides=28)
    # 非回転の象嵌を受ける一番長い目盛り。行き過ぎた線を合わせ直す。
    ray=radial(mark)
    c.rod("Dial • witness",ray*.02174+Z*.04564,ray*.02173+Z*.05448,
          .001045,bone,drive,end=.001764,sides=16)
    c.rod("Dial • split",ray*.02245+Z*.0564,ray*.02245+Z*.05996,
          .000417,bone,drive,sides=12)
    # 指腹の荷重を受ける送り環のビード。接眼側の細い刻みに近い側だけ太くする。
    bead,=[o for o in drive.children if o.name.startswith("Chased bead")
           and .081<min(v.co.z for v in o.data.vertices)<.083]
    for v in bead.data.vertices:
        v.co.x*=1.0131
        v.co.y*=1.0131
    bead.data.update()
    return drive,draw


def focus(g):
    return .0145*ease(2117.,2151.,g)-.0045*ease(2151.,2167.,g)


def aim(g):
    az,alt=angles(g)
    yaw=Quaternion(Z,-az)
    pitch=Quaternion(X,alt)
    pivot=T(PIVOT)@(yaw@pitch).to_matrix().to_4x4()
    optic=pivot@T(Vector((0.,-OFFSET-focus(g),HEIGHT)))@BASE.to_matrix().to_4x4()
    return optic,pivot


def knurled(name,p,a,b,r,mat,inner,n=42):
    origin=Vector(a)
    axis=Vector(b)-origin
    o=s.obj(name,parent=p)
    c.align(o,origin,b)
    d=axis.length
    c.rod("Boss",(.0,.0,.0),(.0,.0,d),r,inner,o,sides=72)
    for i in range(n):
        unit=radial(i*tau/n)
        c.rod("Flute",unit*r*.991+Z*d*.061,unit*r*.991+Z*d*.939,
              min(.00075,r*1.33/n),mat,o,sides=7)
    for h in (.0,d-.00072):
        tube.rim("Edge bead",o,mat,h,.00072,r*1.013,r*.742)
    return o


def legs(parent,bronze,gold,dark):
    wood=[tube.plank((k*.211,-.17,-.024*k),706.+k*49.,axis=2,pale=(.926,.727,.497))
          for k in range(3)]
    c.lathe("Axis • brass socket",[(-.136,.008),(-.136,.022),(-.131,.032),(-.123,.034),
        (-.121,.047),(-.112,.049),(-.084,.049),(-.077,.046),(-.074,.036),
        (-.072,.027),(-.066,.022),(-.036,.021),(-.031,.018),(-.031,.009)],bronze,parent,160)
    c.rod("Column",(.0,.0,-.472),(.0,.0,-.032),.0149,dark,parent,sides=88)
    for z,r in [(-.474,.022),(-.461,.019),(-.417,.028),(-.396,.027),
                (-.149,.021),(-.137,.025),(-.106,.051),(-.089,.051),(-.052,.023)]:
        tube.rim("Stop",parent,gold,z,.006,r,.0138)
    for k in range(3):
        angle=radians(-36.)+k*tau/3.
        r=radial(angle)
        p=Z.cross(r)
        head=r*.059-Z*.102
        foot=r*.488-Z*(PIVOT.z-.007)
        length=(foot-head).length
        leg=s.obj("Stand • walnut",parent=parent)
        down=(foot-head).normalized()
        leg.location=head
        leg.rotation_mode="QUATERNION"
        leg.rotation_quaternion=Matrix((p,down.cross(p),down)).transposed().to_quaternion()
        # 締め金に挟んだ二枚の脚の間から、角の取れた伸長脚を出す。
        for h in (-1.,1.):
            c.box("Fork",(.021*h,0.,.426),(.019,.046,.858),wood[k],leg,.00272)
            c.box("Strap",(.031*h,0.,.047),(.004,.048,.134),bronze,leg,.00135)
            for z in (.054,.098,.371,.694,.827):
                c.rod("Cross pin • head",(.028*h,0.,z),(.034*h,0.,z),.0044,gold,leg,sides=32)
        c.rod("Leg • pin",(-.038,0.,0.),(.038,0.,0.),.012,gold,leg,sides=60)
        for d in (-1.,1.):
            c.rod("Spigot",(.037*d,0.,0.),(.0425*d,0.,0.),.008,bronze,leg,sides=40)
            c.box("Slot",(.0423*d,0.,0.),(.0012,.0015,.013),dark,leg,.00022)
        c.box("Slider",(0.,0.,.5*(length+.154)),(.023,.043,length-.171),wood[2-k],leg,.0027)
        for z in (.712,.837):
            for sign in (-1.,1.):
                c.box("Band • lip",(.032*sign,0.,z),(.005,.053,.034),bronze,leg,.0013)
                c.box("Band • return",(0.,.024*sign,z),(.068,.005,.034),bronze,leg,.0013)
                c.rod("Stud",(.031*sign,0.,z),(.037*sign,0.,z),.00435,gold,leg,sides=32)
        c.rod("Ferrule • pad",(0.,0.,length-.047),(0.,0.,length-.004),.017,bronze,leg,.008,36)
        c.rod("Foot • sole",foot-Z*.007,foot+Z*.009,.0129,dark,parent,.0107,36)
        c.rod("Tie • brace",Z*(-.414)+r*.018,head+down*.496,.0063,bronze,parent,sides=24)
        c.rod("Brace • pin",head+down*.496-.037*p,head+down*.496+.037*p,
              .0081,gold,parent,sides=24)


def hinge(yaw,tilt,gold,bronze,ebony):
    # 2枚の耳金が鏡筒下の板を横軸で挟む。
    c.rod("Altazimuth shaft",(0.,0.,-.068),(0.,0.,-.019),.019,bronze,yaw,end=.026,sides=72)
    for sign in (-1.,1.):
        h=.0275*sign
        c.box("Fork • hinge",(h,0.,-.022),(.0118,.042,.052),gold,yaw,.0041)
        c.rod("Crown • cap",(h-.005,0.,0.),(h+.005,.0,.0),.0242,gold,yaw,sides=96)
        c.rod("Trunnion",(h,0.,0.),(.043*sign,.0,.0),.0177,bronze,yaw,sides=80)
        knurled("Clamp • wheel",yaw,(.041*sign,0.,0.),(.052*sign,0.,0.),.0158,gold,bronze)
        c.rod("Cap screw",(.052*sign,0.,.0),(.057*sign,.0,.0),.0089,gold,yaw,sides=36)
        c.box("Screw • slot",(.05699*sign,0.,0.),(.00056,.012,.0016),ebony,yaw,.00018)
    c.rod("Bearing",(-.0197,.0,.0),(.0197,0.,0.),.027,bronze,tilt,sides=96)
    c.box("Shoe",(0.,0.,.032),(.0321,.057,.037),bronze,tilt,.0043)
    c.box("Rest",(0.,.0,.0467),(.0375,.19,.012),gold,tilt,.0047)
    for station in (-.081,.081):
        local=s.obj("Cradle",parent=tilt)
        local.location=(.0,station,HEIGHT)
        local.rotation_mode='QUATERNION'
        local.rotation_quaternion=BASE
        radius=sleeve.radius(OFFSET+station)
        tube.rim("Yoke",local,bronze,-.013,.026,radius+.0058,radius-.00034)
        for end in (-.0127,.0104):
            tube.rim("Yoke • edge",local,gold,end,.00249,radius+.00653,radius-.00054)
        c.box("Tenon",(0.,-radius-.005,.0),(.02,.018,.022),bronze,local,.0027)
        c.rod("Tenon • pin",(-.013,-radius-.006,0.),(.013,-radius-.006,0.),.004,gold,local,sides=40)


def finder(tube_root,gold,bronze,ebony):
    finder=s.obj("Finder • sight",parent=tube_root)
    # 補助筒の眼側は眩しい反射を抑えるため、くすませた真鍮を用いる。
    satin=c.aging("Finder • satin",.316,.661)
    finder.location=(-.006,.055,.185)
    for z in (.048,.203):
        r=sleeve.radius(z+.185)
        tube.rim("Mount • band",tube_root,bronze,z+.181,.009,r+.00273,r-.0004)
        c.box("Saddle • foot",(0.,r+.006,z+.185),(.012,.012,.009),gold,tube_root,.0013)
        c.rod("Stanchion",(.006,-.055+r, z),(0.,-.008,z),.0046,bronze,finder,sides=42)
        tube.rim("Mount • cap",finder,gold,z-.005,.01,.0156,.01001)
        c.rod("Post screw",(0.,.008,z),(0.,.018,z),.00194,gold,finder,sides=24)
        c.rod("Post • head",(0.,.018,z),(0.,.0196,z),.0036,bronze,finder,sides=18)
    tube.rim("Sighting tube",finder,bronze,.006,.255,.0107,.0072)
    for z,d,r in ((0.,.012,.0127),(.012,.024,.0117),(.221,.009,.0111),
                  (.232,.044,.0136),(.274,.009,.0145)):
        tube.rim("Boss • sight",finder,satin if z<.05 else gold,z,d,r,.0069)
        tube.rim("Return • sight",finder,satin if z<.05 else bronze,z,.0014,r+.00072,.0068)
    c.rod("Sight • glass",(0.,0.,.005),(0.,0.,.251),.009,ebony,finder,sides=60)
    for z in (.196,.41,.612,.826):
        r=sleeve.radius(z)
        tube.rim("Thin hoop",tube_root,gold,z,.0078,r+.00195,r-.00076)
        for k in (0.,.0068):
            tube.rim("Hoop • crease",tube_root,bronze,z+k,.00092,r+.00237,r)


class Mount:
    def __init__(self,sc,parent):
        self.root=s.obj('Stand • fixed',parent=parent)
        self.root.location=PIVOT
        self.yaw=s.obj('Azimuth',parent=self.root)
        self.pitch=s.obj('Elevation',parent=self.yaw)
        self.glass,self.record=barrel.instrument(sc)
        tint(self.glass)
        self.glass.parent=self.pitch
        self.glass.rotation_mode="QUATERNION"
        self.glass.rotation_quaternion=BASE
        gold=c.aging("Brass • live edges",.714,.26)
        bronze=c.aging("Brass • seasoned",.48,.332)
        ebony=s.pigment('Metal • oiled',(.033,.019,.009),.641,.349)[0]
        self.drive,self.draw=focuser(self.glass,gold,ebony)
        legs(self.root,bronze,gold,ebony)
        hinge(self.yaw,self.pitch,gold,bronze,ebony)
        finder(self.glass,gold,bronze,ebony)
        lever(self.pitch,gold,bronze,ebony)

    def pose(self,g):
        az,el=angles(g)
        self.yaw.rotation_euler=(0.,0.,-az)
        self.pitch.rotation_euler=(el,0.,0.)
        self.glass.location=(0.,-OFFSET-focus(g),HEIGHT)
        for part in (self.yaw,self.pitch):s.key(part,g,'rotation_euler')
        s.key(self.glass,g,'location')
        self.drive.rotation_euler.z=radians(-TURN_DEG*trim(g))
        self.draw.location.z=stroke(g)
        s.key(self.drive,g,'rotation_euler')
        s.key(self.draw,g,'location')


HANDLE=Vector((.072,-.162,-.101))


def lever(tilt,gold,bronze,ebony):
    # 回転軸と一体の調整棒。左手がノブを固定し、右手で接眼筒だけを引き出す。
    top=HANDLE+Z*.061
    joint=Vector((.047,-.073,.0382))
    c.rod("Tilt • socket",(.013,-.041,.0467),joint,.0099,gold,tilt,end=.0067,sides=48)
    c.rod("Tilt • arm",joint,top,.0074,bronze,tilt,end=.0097,sides=48)
    knob=s.obj("Tilt • grip",parent=tilt)
    knob.location=HANDLE
    c.lathe("Handle • dark walnut",[(-.074,.00024),(-.073,.008),(-.071,.0125),(-.065,.014),
            (-.061,.0145),(-.054,.0131),(-.046,.0135),(-.039,.014),(.035,.014),(.046,.0136),
            (.053,.0153),(.058,.0153),(.062,.0131),(.067,.0094),(.068,.00021)],ebony,knob,96)
    for level in (-.061,.045):
        tube.rim("Foot • bright",knob,gold,level,.009,.0153,.0128)
        tube.rim("Foot • lip",knob,bronze,level+.006,.002,.01583,.0128)



def tint(glass):
    """月光を受けた後も染色した羊革の赤と箔の色を分ける。8Kの型押しと光沢は維持。"""
    group=next(ob.instance_collection for ob in glass.children if ob.instance_type=='COLLECTION')
    for case in group.objects:
        for m in case.data.materials:
            bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            a=bs.inputs["Base Color"].links[0].from_socket
            dyed=s.vec(m,'MULTIPLY',a,(2.164,.683,.427))
            s.feed(m,bs,"Base Color",s.vec(m,"ADD",dyed,(.039,.0063,.0014)))
            s.feed(m,bs,'Specular IOR Level',.263)
            s.feed(m,bs,'Coat Weight',.038)
