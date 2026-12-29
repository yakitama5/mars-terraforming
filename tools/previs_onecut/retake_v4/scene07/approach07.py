"""首の支点を定め、飛行とカメラの時計を分ける。単位は月面実寸m。"""
from base07 import *
from orbital_path import V,Q,M,X,Y,Z,ORBIT,NECK,STEM,GOLD,WINDOW,CENTER,RADIUS,dolly,gaze,view,attitude,progress,framing,curve
from math import atan,atan2,asin,cos,sin,degrees,radians
from functools import lru_cache
import stunt06 as suit,numpy as np
from stunt06 import Curve
from orbital_checks import projection
def slope(fn,t,h=.01):return (np.array(fn(t+h))-fn(t-h))/(2*h)
def angles(q):
    e=q.to_euler()
    return np.degrees([e.z,-e.y,e.x])
def natural(f):
    P,D,_=suit.pose(360+f)
    m=M(suit.helmet(P,D).tolist())
    return m.translation,m.to_quaternion()
def q0(f):return angles(natural(f)[1])
g0=q0(16)
turn=Curve([(16,*g0),(19,-72.13,2.67,-.26),(35,-87.44,1.93,1.25),(45,*gaze(85))],
   {16:np.array([.26,.002,.011]),45:slope(gaze,85)})
def facing(f):
    if f<=16:return natural(f)[1]
    return attitude(*(turn(f)if f<45 else gaze(f+40)))
def breathe(f):
    p=max(0.,f-16.)
    u=min(p/36.,1.)
    return 376.+36.*(u-2.5*u**4+3.*u**5-u**6)
def adjust(P,D,q):
    target=np.array(q.to_matrix())@np.linalg.inv(suit.baseHead[:3,:3])
    delta=target@D['Head'].T
    D['Neck']=suit.spin(delta,.48)@D['Neck']
    P['Head']=P['Neck']+D['Neck']@(suit.B['Head']-suit.B['Neck'])
    D['Head']=target
    return V(suit.helmet(P,D)[:3,3])
@lru_cache(None)
def support(f):
    q=facing(f)
    if f<=16:h=natural(f)[0]
    else:
        P,D,_=suit.pose(breathe(f))
        h=adjust(P,D,q)
    return h-q@STEM
PIN=support(69.)
def pin(f):
    if f>=69:return PIN
    return support(f).lerp(PIN,curve(f,45.,24.))
def standing(f):
    p=breathe(f)
    P,D,margins=suit.pose(p)
    q=facing(f)
    head=adjust(P,D,q)
    shift=np.array(pin(f)+q@STEM-head)
    for k in P:P[k]+=shift
    yaw=suit.body(p)[3]
    for side in suit.SIDES:
        pole=suit.rz(suit.feet[side][2]+suit.sign[side]*3)@np.array([1.,0.,0.])
        margins[side+'Knee']=suit.chain(P,D,side,'UpLeg','Leg','Foot',suit.ankle(side),pole,suit.rz(yaw-suit.rest_yaw),.51)
    return P,D,margins,shift
TIMING=Curve([(168,0),(190,-2.6),(206,-3.55),(233,.27),(253,3.5),(277,4),(302,.8),(321,-2.3),(337,-2.5),
              (351,-1),(371,1.3),(393,2),(416,.6),(432,0)])
DRAFT=Curve([(432,0.),(470,3.),(497,4.8),(535,0.),(562,-3.9)],{562:[-.145]})
def clock(f):
    u=40.+f
    s=u+TIMING(f)[0]
    delay=1.5*curve(f,185.,42.)*(1.-curve(f,227.,43.))
    follow=2.*curve(f,315.,31.)*(1.-curve(f,363.,47.))
    return u,s,s-delay,s-follow
def far_eye(u,look,d,lens):
    sx,sy,mx,my=framing(look)
    el=-atan((.5-my)*20.25/lens)
    az=atan((mx-.5)*36./lens*cos(el))
    initial=Q(Z,az)@Q(X,np.pi*.5+el)
    offset=V(((sx-.5)*36./lens,(.5-sy)*20.25/lens,-1.)).normalized()*-d
    target=CENTER-Y*progress(u)
    q=initial
    for _ in range(3):q=Y.rotation_difference((target-q@offset).normalized())@initial
    return q@offset,q
def cockpit(u):
    a=WINDOW.lerp(V((.59,12.978,.444)),curve(u,205.,68.))
    a=a.lerp(V((0.,.93,.06)),curve(u,248.,87.))
    return a.lerp(V((0.,0.,0.)),curve(u,322.,38.))
def aim_offset(x,y,lens):
    return V(((x-640)*36./1280,(360-y)*36./1280,-lens)).rotation_difference(-Z)
def entry(cam,f):
    p=V(cam['position_m'])/S
    a=Q(cam['rotation_quaternion_wxyz'])
    point=natural(f)[0]+natural(f)[1]@GOLD
    lens=cam['lens_mm']
    x,y=np.multiply(projection(M.LocRotScale(p,a,None),point,lens),[1280,720])
    ray=(p-point).normalized()
    spin=view(-ray).inverted()@a@aim_offset(x,y,lens).inverted()
    if spin.w<0:spin.negate()
    return np.array([(p-point).length,degrees(atan2(ray.y,ray.x)),degrees(asin(ray.z)),degrees(2*atan2(spin.z,spin.w)),
                     lens,cam['fstop']*S,cam['exposure_ev'],x,y,cam['focus_m']/S])
def params(f):
    vals=dolly(f+40.)
    return np.array([*vals,640.,360.,vals[0]-.024])
class Passage:
    def __init__(self,h):
        self.origin=V();self.spin=Q()
        self.root=PIN-ORBIT@NECK
        a=entry(h['samples'][-1],16.)
        b=entry(h['samples'][-2],15.875)
        self.join=Curve([[16,*a],[27,1.75,-89.6,1.90,.35,45.6,7.6,-.55,668.,337.,1.734],[45,*params(45)]],
            {16:(a-b)*8,45:slope(params,45)})
    def ship(self,u):return pin(u-40)-ORBIT@NECK+(ORBIT@Y)*progress(u)
    def head(self,u):
        q=facing(u-40)
        return pin(u-40)+(ORBIT@Y)*progress(u)+q@STEM,q
    def camera(self,f):
        u,s,look,far=clock(f)
        if f<45:d,az,el,roll,lens,stop,ev,x,y,focus=self.join(f)
        else:
            d,az,el,roll,lens,stop,_=dolly(s)
            ev=dolly(u)[6];d+=DRAFT(f)[0]
            x=640.;y=360.
        ray=attitude(az,el,0.)@X
        h,b=self.head(u)
        pivot=h+b@GOLD
        ship=self.ship(u)
        eye=pivot.lerp(ship+ORBIT@cockpit(s),curve(s,166.,75.))+ray*d
        aim=pivot.lerp(ship+ORBIT@cockpit(look),curve(look,181.,59.))
        q=view(aim-eye,roll)@aim_offset(x,y,lens)
        if f>=45:
            focus=(pivot-eye).lerp(ship+ORBIT@cockpit(look-1.)-eye,curve(look-1.,199.,92.)).dot(q@-Z)-.024*(1.-curve(f,125,30))
        if s>343:
            p,r=far_eye(u,far,d,lens)
            t=curve(s,343.,55.)
            eye=eye.lerp(ship+ORBIT@p,t)
            q=q.slerp(ORBIT@r,t)
        return eye*S,q,lens,focus*S,stop/S,ev

