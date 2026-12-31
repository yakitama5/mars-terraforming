"""04。ディバイダーの両脚を剛体として解き、上端を共有する。"""
import math
from mathutils import Vector,Quaternion
import stage as s
import craft as c
from clock9 import smooth,ease,blend,check

UP=Vector((0.,0.,1.))
CONTACT=93


def axis_pin(metal):
    pin=s.obj("Dividers • single hinge")
    gild=c.aging("Polished rim",1.,.187)
    oxide=s.pigment("Clasp • worn iron",(.074,.045,.016),.82,.32)[0]
    c.lathe("Boss",[(-.005,.0087),(-.004,.0096),(.004,.0096),(.005,.0087),
            (.005,.00031),(-.005,.00031)],metal,pin)
    for side in (-1.,1.):
        for k,(z1,z2,r,mat) in enumerate([(.0047,.0063,.0084,oxide),(.0062,.0072,.0075,gild),
                   (.007,.0077,.0067,metal),(.0075,.00793,.0058,oxide),
                   (.00786,.0094,.0053,gild),(.00939,.00945,.0029,metal)]):
            c.rod(f"Pivot • {k}",(0.,0.,side*z1),(0.,0.,side*z2),r,mat,pin,r*.94,64)
        c.box("Key",(0.,0.,side*.00952),(.0054,.0005,.00023),oxide,pin,.00007,.47)
    return pin


def solve(meta,f):
    # 左の測点へ開き、船の動きと一緒に角度を直して針を下ろす。
    a,b=[Vector((*meta[key],0.)) for key in ("first","second")]
    along=(b-a).normalized()
    cross=UP.cross(along)
    right=b
    extension=1.-ease(4.,76.,f)
    open_height=1.-smooth(65.,CONTACT,f)
    left=a+along*(.026*extension)+cross*(.0067*extension+.00174*math.sin(f*.142)*open_height)
    left+=UP*((.011+.009*math.sin(f/73.*math.pi))*open_height)
    d=(right-left).normalized()
    above=(UP-d*d.dot(UP)).normalized()
    above=Quaternion(d,.334*ease(72.,0.,f))@above
    length=meta['arm']
    half=(right-left).length*.5
    pivot=(left+right)*.5+math.sqrt(length**2-half**2)*above
    return left,right,pivot


def dividers(cam,leg,mat,lamp,meta):
    # 動いていた剛体が静止した最初のコマで、Cyclesのデータを再利用すると
    # 金属の反射だけが1コマ落ちる。毎回同じ状態から評価して撮影順に依存させない。
    import bpy
    bpy.context.scene.render.use_persistent_data=False
    short=c.needle(mat,meta["arm"])
    short.name="Brass leg • fixed"
    pin=axis_pin(mat)
    # 蝶番の上に回転用の柄を残す。支える位置は画面上端の外。
    handle=c.lathe('Divider handle',[(.006,.0038),(.010,.0041),(.0108,.0049),(.012,.0051),
       (.0126,.0047),(.013,.0039),(.017,.0034),(.021,.0041),(.022,.0048),(.023,.00475),
       (.024,.0045),(.025,.005),(.058,.00445),(.061,.0046),(.062,.0054),(.064,.0047),
       (.068,.002),(.0682,.00005),(.006,.00005)],mat,sides=64)
    first=Vector((*meta['first'],0.))
    nudge=smooth(-2.,65.,0.)
    end=Vector((-.026-.036*nudge,-.128-.098*nudge,.191+.136*nudge))
    initial=Vector((-.013,-.286,.256))
    def move(f):
        left,right,pivot=solve(meta,f)
        c.align(leg,left,pivot)
        c.align(short,right,pivot)
        s.key(short,f,'location','rotation_quaternion')
        rotation=(pivot-left).cross(right-left).normalized()
        c.align(pin,pivot,pivot-rotation)
        s.key(pin,f,'location','rotation_quaternion')
        c.align(handle,pivot,pivot+(pivot-left).normalized()+(pivot-right).normalized())
        s.key(handle,f,'location','rotation_quaternion')
        approach=ease(8.,106.,f)
        rock=(1.-smooth(51.,102.,f))
        # 針が着いた後はカメラを止め、05の最初の姿勢へ完全に一致させる。
        target=first+(left-first)*(.65+.35*approach)
        eye=target+initial.lerp(end,approach)
        eye+=Vector((.009*math.sin(f*.083),.004*math.cos(f*.069),.008*math.cos(f*.073)))*rock
        c.off_axis(cam,eye,target,blend(.309,.4,approach),blend(.785,.5,approach),
                blend(59.,57.,approach),blend(31.,8.5+2.*nudge,approach),.009*rock)
        cam.rotation_quaternion=cam.rotation_quaternion@Quaternion((0.,0.,1.),.038*math.sin(f*.084)*rock)
        # 針が止まってからは船の揺れや火の明滅で落影を動かさない。
        s.look(lamp,first)
        lamp.data.energy=3.86*(1.+.018*math.sin(.147*f)*rock)

    def report(sc,f):
        def tip(o):
            return o.matrix_world.translation
        left,right=tip(leg),tip(short)
        hinge=tip(pin)
        length=meta['arm']
        hit=[(o.matrix_world@Vector((0.,0.,length))-hinge).length for o in (leg,short)]
        check(max(hit)<.000001 and min(left.z,right.z)>=-.000001,("ディバイダー",hit))
        marks=[s.follow(sc,(*meta[key],0.)) for key in ('first','second')]
        return dict(tip=s.follow(sc,left),fixed=s.follow(sc,right),altitude=left.z,other=right.z,
              pivot=s.follow(sc,hinge),marks=marks,hinge_error=hit,point=list(left),bearing=list(hinge-left),
              paper=meta["sha256"])
    return move,report
