"""暗室から発射台への相似変換。角速度の符号と定規の投影を保持する。"""
from math import radians,degrees,atan2,atan,pi,sin,cos,exp,log
import numpy as np
from mathutils import Vector,Quaternion
from camera_path import align,inherit,mix
from flight import curve
from workshop import UP,ROOM_Q,space,SHEET,ORBIT,DAY_CUT

COUNT=690
FRAME=511
HEIGHT=110.54
INK=Vector((SHEET.x+.5625*(.8462-.5),SHEET.y+.0615,SHEET.z))
TOP=Vector((SHEET.x-.5625*(.5-.0897),INK.y,SHEET.z))
MODEL=(INK-TOP).length/HEIGHT
FOOT=space(INK)
X=Vector((1.,0.,0.))
Y=Vector((0.,1.,0.))
DECK=Vector((800.,0.,20.))


def pchip(keys):
    """単調3次補間。画角の変化に逆走や行き過ぎを作らない。"""
    data=np.array(keys,float)
    f,v=data[:,0],data[:,1:]
    df=np.diff(f)
    m=np.diff(v,axis=0)/df[:,None]
    u=np.zeros_like(v)
    u[0],u[-1]=m[0],m[-1]
    for i,(p,q) in enumerate(zip(m,m[1:]),1):
        a,b=df[i-1],df[i]
        u[i]=np.divide(3*(a+b)*p*q,(2*b+a)*q+(2*a+b)*p,where=p*q>0,out=np.zeros_like(p))
    def value(n):
        if n<=f[0]:
            return v[0]+(n-f[0])*u[0]
        if n>=f[-1]:
            return v[-1]+(n-f[-1])*u[-1]
        i=int(np.searchsorted(f,n))-1
        h=df[i]
        t=(n-f[i])/h
        return ((1-t)**2*((1+2*t)*v[i]+t*h*u[i])
               +t**2*((3-2*t)*v[i+1]+(t-1)*h*u[i+1]))
    return value


# 局所 +Y は窓越しの月。フィルムゲートのシフトは傾きへ織り込む。
room_path=pchip([
    # f, x, y, z, yaw, altitude, lens, inverse focus, fstop, EV
    (0,0,2.35,1.62,0,2.20,43.50,1/480,128,0),
    (18,0,1.962,1.614,-.036,2.15,43.19,1/480,128,0),
    (49,-.014,.96,1.515,-.43,1.32,36.7,1/104,87.,0),
    (76,-.108,-.22,1.315,-2.84,.72,29.9,.325,39.,.04),
    (116,-.336,-1.108,1.133,-6.60,-1.16,29.95,.586,26.,.04),
    (144,-.429,-1.169,1.142,-9.86,-2.23,30.32,.548,25.,.06),
    (181,-.454,-1.051,1.176,-15.21,-4.32,29.29,.609,21.,.08),
    (215,-.423,-.813,1.208,-19.61,-6.30,27.22,.704,18.,.13),
    (236,-.353,-.662,1.341,-20.80,-12.51,26.52,.757,16.,.15),
    (261,-.221,-.435,1.686,-18.16,-36.61,26.91,.776,16.,.18),
    (285,-.125,-.222,1.994,-15.18,-56.87,30.07,.717,16.,.21),
    (314,-.081,.007,2.092,-12.85,-68.58,33.18,.703,18.,.26),
    (339,.097,.141,2.187,10.14,-72.91,34.91,.685,18.,.32),
    (361,.306,.262,2.225,38.86,-75.65,36.28,.674,17.,.36),
    (401,.340,.474,2.249,75.45,-81.44,43.66,.679,18.,.42),
    (450,.136,.54,2.22,90,-90.,49.25,.696,20.,.49),
    (491,.136,.54,2.193,90,-90.,49.50,.709,20.,.53),
    (511,.136,.54,2.1714,90,-90.,49.58,.72,20.,.55),
    (541,.136,.54,2.125,90,-90.,49.7,.753,20.,.56),
])


def lens(q,tilt,roll=0.):
    return Quaternion(UP,radians(q))@Quaternion(X,radians(90+tilt))@Quaternion(UP,radians(roll))


def rise(n):
    return curve(n,520.,65.)


def scale(n):
    return exp(log(MODEL)*(1.-curve(n,DAY_CUT,681.-DAY_CUT)))


def day(n):
    return curve(n,574.,DAY_CUT-574.)


def expansion(n):
    # 局所Xが紙面の右。カメラは起き上がる骨格より先に斜め上へ逃げる。
    return scale(n),FOOT,ORBIT


def room(n):
    x,y,z,yaw,alt,f,inv,stop,ev=room_path(n)
    return space((x,y,z)),ROOM_Q@lens(yaw,alt),float(f),float(1./inv),float(stop),float(ev)


def morning(n):
    # Scene 5の旧全景を入口とし、ゲート内の光学シフトを実際の仰角へ置き換える。
    t=(n-COUNT)/30.
    a=radians(5.5)
    v=Vector((-sin(a),-cos(a),0))
    right=Vector((-cos(a),sin(a),0))
    pos=v*(256.+11.4*t)+right*(256.*radians(1.21)*t)+UP*(65.-2.84*t)
    return FOOT+ORBIT@pos,ORBIT@lens(-5.5-1.21*t,degrees(atan(-.046))),36.,256.,16.,0.


def reveal(n):
    a=rise(n)*pi/2
    centre=Vector((0.,cos(a),sin(a)))*(HEIGHT*.5)
    clearance=curve(n,550.,35.)*(1.-curve(n,624.,51.))
    centre.z+=5.1*clearance
    u=curve(n,510,97)
    w=curve(n,569,101)
    distance=360.8-151.*u+59.*w+15.4*clearance
    bearing=radians(-26.*curve(n,512,79)+31.5*curve(n,590,97))
    heading=Quaternion(UP,-bearing)
    # 仰角低下に合わせて骨格を画角に収める。投影を横切るときにも先端を追う。
    elev=radians(90.-64.*curve(n,514,92)-24.*curve(n,581,100))
    local=centre+heading@Vector((0.,-distance*cos(elev),distance*sin(elev)))
    early=curve(n,510,28)
    local.x+=(-.0615/MODEL)*(1.-early)
    local.y+=(.5625*.3462/MODEL-HEIGHT*.5)*(1.-early)
    mag,origin,frame=expansion(n)
    p=origin+frame@(local*mag)
    q=frame@heading@Quaternion(X,pi/2-elev)
    focal=49.58-17.42*u+3.84*w
    return p,q,focal,distance*mag,20.+18.*u-22.*w,.55*(1.-day(n))


def fuse(a,b,t):
    p,q,*v=a
    r,s,*w=b
    return p.lerp(r,t),q.slerp(s,t),*(mix(x,y,t) for x,y in zip(v,w,strict=True))


def move(base,n):
    if n<=510:
        return align(base,n,22,room(n))
    if n>=682:
        return morning(n)
    shot=reveal(n)
    if n<538:
        return fuse(room(n),shot,curve(n,510,28))
    if n>626:
        p,q,l,f,stop,ev=morning(n)
        factor=scale(n)
        return fuse(shot,(FOOT+(p-FOOT)*factor,q,l,f*factor,stop,ev),curve(n,626,56))
    return shot
