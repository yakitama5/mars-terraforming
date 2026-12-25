"""原本の24 fpsの周回軌道を30 fpsのシャッターへ。最終カットは噴煙の中を抜ける。"""
from math import atan,atan2,radians,floor,cos,sin,sqrt,exp
import bpy
from mathutils import Quaternion, Vector
from projection import COUNT,FOOT,ORBIT,DECK,UP,X,morning,fuse,lens,pchip
from flight import curve,key
from camera_path import align,mix,linear
from mobile import articulation

ORIGINAL={}
FRAMES=360
PORTS=((0.,0.),(5.135,0.),(-5.135,0.),(0.,5.135),(0.,-5.135))


def select(sc):
    cam=sc.camera
    for n in range(355):
        t=1.+.8*n
        sc.frame_set(floor(t),subframe=t-floor(t))
        optics=cam.data
        if abs(optics.shift_x)>1.e-6 or optics.sensor_width!=36.:
            raise ValueError('原本のフィルムゲート')
        p=cam.matrix_world.translation-DECK
        q=cam.matrix_world.to_quaternion()@Quaternion(X,atan(36*optics.shift_y/optics.lens))
        ORIGINAL[n]=p,q,optics.lens
    cam.parent=None
    sc.world=None
    sc.animation_data_clear()
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    sc.timeline_markers.clear()
    sc.render.use_freestyle=False
    sc.render.use_simplify=False
    sc.frame_start=1
    cam.data.shift_y=0.
    bpy.data.batch_remove(ids=[o for o in bpy.data.objects if o!=cam])
    bpy.data.orphans_purge(do_recursive=True)
    return sc


def altitude(n):
    t=max(0.,(n-248.5)/30.)
    return t*t*(1.675+.04*t)


def thrust(n):
    return curve(n,240.,5.)*(1.+.041*sin(n*1.371)+.028*cos(n*1.918))


def end(n):
    # n=360 の光軸を次シーンの座標の基底としても使用する。
    t=(n-FRAMES)/30.
    p=Vector((-.46-.62*t,-.42-.52*t,6.55+.73*t))
    q=lens(-225.5-2.2*t,91.35)
    return FOOT+ORBIT@p, ORBIT@q, 30., 3.28,1.35,-.84


def tilt(n,d,z):
    h=altitude(n-2.7)
    guided=max(radians(9.),atan2(2.25+h,19.8))
    rise=atan2(altitude(n)-z-1.12,max(.001,d))
    centre=radians(6.41)*curve(n,315,18)*(1.-curve(n,335,9))
    return mix(guided,rise,curve(n,302,24))+centre


APERTURE=pchip([(0,0.),(42,0.),(149,-.496),(209,-.264),(232,-.48),(261,-.93),
                (305,-1.11),(327,-1.22),(354,-.84),(366,-.84)])


def path(base,n):
    if n<=3:
        return align(base,n,24,morning(COUNT+n))
    if n>=354:
        return end(n)
    p,q,mm=ORIGINAL[n]
    p=p.copy()
    # 灯火とアンテナも構図に入れ、90枚の全景が終わってから頂部を送る。
    mm*=1.-.139*curve(n,43,48)*(1.-curve(n,91,54))
    if 298<=n<=318:
        # 24fpsの原本のF240は298.75枚経過。三脚固定は30fpsの300枚目まで。
        t=298. if n<=300 else n-1.25*(1.-curve(n,300.,18.))
        i=floor(t)
        p=ORIGINAL[i][0].lerp(ORIGINAL[i+1][0],t-i)
    d=sqrt(p.x*p.x+p.y*p.y)
    # 三脚と光学部を越す余裕を取り、中心線の視線を保つ。
    clearance=2.81*exp(-((n-196.)/21.6)**4)
    p.z+=clearance
    q=q@Quaternion(X,-atan(clearance/max(1.,d)))
    if n>=240:
        # 方位は原本の周回に従い天頂では直前の224度から連続。
        az=atan2(-p.x,-p.y) if d>.001 else radians(224.)
        q=Quaternion(UP,-az)@Quaternion(X,radians(90.)+tilt(n,d,p.z))
        mm=19.-6.16*curve(n,306,29)
    dist=sqrt(d*d+max(0.,altitude(n)-p.z)**2)
    focus=1./mix(1./dist,1./3.28,curve(n,334,20))
    stop=16.-9.7*curve(n,56,113)-4.95*curve(n,316,38)
    view=(FOOT+ORBIT@p,ORBIT@q,mm,focus,stop,float(APERTURE(n)[0]))
    if n<37:
        return align(base,n,33,view)
    if n>336:
        return fuse(view,end(n),curve(n,336,18))
    return view


def hardware(sc,cape):
    hero=cape.hero
    for n in range(244,FRAMES+4):
        key(hero,n,location=(0.,0.,altitude(n)))
    linear(hero)
    for i,z in enumerate((88.,63.,36.)):
        arm=sc.objects['Swing arm '+str(z)]
        for n in range(84+32*i,138+32*i):
            key(arm,n,**articulation(arm,curve(n,85+32*i,51)))
        linear(arm)
    hinges=sorted((o for o in sc.objects if o.name.startswith('Clamp hinge')),key=lambda o:o.name)
    if len(hinges)!=4:
        raise ValueError('クランプ軸')
    for i,o in enumerate(hinges):
        for n in range(235,264):
            key(o,n,rotation_euler=(0.,0.,-2.55*curve(n,242.75+i*.105,17)))
        linear(o)


def timeline(sc,origin,count=FRAMES):
    """シーン境界ではグレインも水面も同時刻。フィルムの通し番号へまとめて移す。"""
    from retime import curves
    owners=[sc,sc.camera.data,*sc.objects,*bpy.data.shape_keys]
    actions={o.animation_data.action for o in owners if o.animation_data and o.animation_data.action}
    for act in actions:
        for fc in curves(act):
            for k in fc.keyframe_points:
                a,b,c=k.handle_left.x,k.co.x,k.handle_right.x
                k.co.x=b+origin
                k.handle_left.x=a+origin
                k.handle_right.x=c+origin
            fc.update()
    sc.frame_end=count+origin
    sc.frame_start=origin+1
    sc.frame_set(origin)
