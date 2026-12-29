"""実寸の65骨。関節中心から到達余裕と両手の支点を解く。座標は射場・月面の拡大前。"""
from base06 import *
import numpy as np
from math import radians as rad,sin,cos,sqrt,exp,pi
from functools import lru_cache
L,R='Left','Right'
SIDES=(L,R)
sign={L:1,R:-1}
C=94
I=np.eye(3)
Z=I[2]
def rz(v):
    t=rad(v);c,s=cos(t),sin(t)
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def ry(v):
    t=rad(v);c,s=cos(t),sin(t)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rx(v):
    t=rad(v);c,s=cos(t),sin(t)
    return np.array([[1.,0,0],[0,c,-s],[0,s,c]])
def unit(x):return x/np.linalg.norm(x)
def ortho(a,b):
    x=unit(a);z=unit(np.cross(x,b))
    return np.stack([x,np.cross(z,x),z],axis=1)
def cross(v):
    a,b,c=v
    return np.array([[0,-c,b],[c,0,-a],[-b,a,0]])
def turn(a,b):
    u,v=unit(a),unit(b);m=cross(np.cross(u,v))
    return I+m+m@m/(1+u@v)
def spin(R,u):
    from math import acos
    a=acos(np.clip((np.trace(R)-1)/2,-1.,1.))
    if a<1.e-7:return I
    m=(R-R.T)*(.5/sin(a))
    return I+m*sin(a*u)+m@m*(1-cos(a*u))
def blend(A,B,u):return spin(B@A.T,u)@A
def step(t,a,b):
    u=min(max((t-a)/(b-a),0.),1.)
    return u**3*(10+u*(-15+6*u))
class Curve:
    def __init__(self,rows,slopes=None):
        data=np.array(rows,float)
        self.x=x=data[:,0];self.y=y=data[:,1:]
        h=np.diff(x)[:,None];d=np.diff(y,axis=0)/h
        self.v=v=np.zeros_like(y)
        left,right=d[:-1],d[1:]
        v[1:-1]=np.where(left*right>0,2*left*right/np.where(left+right==0,1,left+right),0)
        for t,b in (slopes or {}).items():v[list(x).index(t)]=b
    def __call__(self,t):
        i=int(np.clip(np.searchsorted(self.x,t)-1,0,len(self.x)-2))
        h=self.x[i+1]-self.x[i];u=min(max((t-self.x[i])/h,0.),1.)
        return (1-u)**2*((1+2*u)*self.y[i]+u*h*self.v[i])+u*u*((3-2*u)*self.y[i+1]+(u-1)*h*self.v[i+1])
# 深さは変位地表で求めた接触面を基準にする。c−9から下降中の打撃。
shaft=Curve([(-20,-.036,.021,.208),(29,-.032,.012,.209),(48,-.017,.005,.198),(63,-.012,-.004,.189),
             (75,.003,.001,.196),(82,0,0,.201),(85,0,0,.19),(94,0,0,0),(98,0,0,-.048),(119,0,0,-.067),
             (124,0,0,-.074),(143,0,0,-.222),(149,0,0,-.220)],{94:(0,0,-.0217)})
def pressure(f):return max(0.,-float(shaft(f)[2]))
def planted(f,z):
    p=shaft(f);p[2]+=z
    return p
def cloth(f,i):
    def mode(b,k):
        t=(f-b-i*1.22)/30
        return 0. if t<=0 else k*exp(-1.82*t)*sin((11.4+i*6.1)*t)
    return (mode(85,-.35)+mode(94,.84)+mode(124,-.14)+mode(142,.51)+mode(158,.09)+mode(177,.08))*(1-step(f,220,298))
# 骨盤中心(x,y,z)、腰、胸、前傾、頭部方位・俯角、胸の横傾き。奥の左足と手前の右足を固定。
body=Curve([
 (-20,-.464,.005,.874,-18,-6,4,-15,17,1),
 (29,-.460,.001,.880,-17,-5,4,-15,16,1),
 (52,-.453,.006,.868,-16,-3,6,-11,21,2),
 (69,-.442,.012,.858,-16,-2,7,-8,20,2),
 (81,-.457,.005,.876,-17,-4,4,-11,17,1),
 (85,-.450,.008,.868,-17,-4,5,-12,19,1),
 (94,-.427,.014,.833,-15,-1,11,-14,26,2),
 (99,-.423,.018,.828,-15,-1,12,-14,27,2),
 (113,-.433,.014,.840,-16,-3,10,-17,24,1.2),
 (122,-.424,.021,.833,-16,-2,11,-14,26,1),
 (140,-.423,.031,.789,-14,1,12,-11,31,3.2),
 (144,-.423,.027,.793,-14,1,12,-10,30,2.4),
 (150,-.430,.017,.806,-16,-2,11,-12,26,1.3),
 (161,-.430,.018,.827,-18,-4,10,-15,24,1),
 (175,-.427,.011,.836,-22,-9,11,-19,23,0),
 (190,-.453,.000,.857,-27,-31,7,-40,18,-1),
 (205,-.463,-.009,.867,-33,-54,4,-62,26,-2),
 (214,-.467,-.011,.861,-34,-57,5,-67,26,-2),
 (228,-.461,-.008,.873,-33,-58,3,-69,10,-1),
 (244,-.457,-.005,.876,-30,-49,2,-42,2,0),
 (268,-.449,.003,.875,-24,-32,1,-9,-10,1.5),
 (285,-.445,.010,.869,-22,-25,1,14,-16,1.8),
 (299,-.450,.004,.874,-24,-28,1,10,-12,1.1),
 (319,-.462,-.008,.876,-32,-51,2,-55,-4,-1),
 (331,-.469,-.010,.871,-36,-62,3,-79,3,-2),
 (352,-.463,-.008,.878,-36,-64,1,-83,-1,-1),
 (379,-.455,-.006,.871,-34,-60,2,-72,-4,0)])
rest_yaw=-65.
raw=read(HOME/'survey01/rig.json')
rig=raw['bones']
B={k:np.array(v['rest'])[:3,3]for k,v in rig.items()}
baseHead=np.linalg.inv(np.array(rig['Head']['world'])@np.linalg.inv(rig['Head']['rest']))@np.array(raw['objects']['p2_07_hero_helmet_shell']['source'])
def canonical(s):
    b=s+'Hand'
    u=unit(np.mean([B[b+n+'1']for n in ('Index','Middle','Ring','Pinky')],axis=0)-B[b])
    up=B[b+'Index1']-B[b+'Pinky1']
    v=unit(np.cross(up,u))
    return np.stack([u,v,np.cross(u,v)],axis=1)
glove={s:canonical(s)for s in SIDES}
# 手袋内の局所座標。Y軸だけ鏡映した正規系で左と右を整合する。
offset={L:np.array([.119,-.044,0.]),R:np.array([.119,.044,0.])}
grip_h={L:1.352,R:1.135}
release={R:(153,164,169),L:(169,181,188)}
def opening(s,t):
    a,b,c=release[s]
    return step(t,a,b)
# 足裏の中心と向き。右足は体の開きに備えて外側に置く。
feet={L:(-.315,.168,-3.),R:(-.553,-.153,-48.)}
boot_centers={L:np.array([-.356,.145,-.004]),R:np.array([-.746,-.032,-.00342723])}
boot_rot={L:rz(feet[L][2]+50),R:rz(feet[R][2]+80)}
def ankle(s):
    x,y,z=feet[s]
    return np.array([x,y,-.00171])+boot_rot[s]@(B[s+'Foot']-boot_centers[s])
def solve(p,a,b,q,pole):
    n=q-p;d=np.linalg.norm(n);n=n/d
    v=unit(pole-n*(pole@n))
    u=(a*a-b*b+d*d)/(2*d)
    return p+u*n+sqrt(max(0.,a*a-u*u))*v,a+b-d
def chain(P,D,side,name,second,tip,goal,pole,reference,twist=.7):
    k,j,h=[side+v for v in (name,second,tip)]
    a=B[j]-B[k];b=B[h]-B[j]
    v,margin=solve(P[k],np.linalg.norm(a),np.linalg.norm(b),goal,pole)
    P[j]=v
    A=turn(reference@a,v-P[k])@reference
    C=turn(A@b,goal-v)@A
    align=turn(D[h]@b,goal-v)@D[h]
    D[j]=blend(C,align,twist)
    D[k]=A
    P[h]=goal
    return margin
# t=202〜223の操作部の基準を胴に固定。掌側に実距離補正を加える。
reach=Curve([(178,.267,-.267,-.20,14,49),(190,.299,-.277,-.13,38,29),(198,.338,-.258,.001,64,13),
             (207,.294,-.253,.065,89,1),(208,.28796,-.253,.065,90,0),(219,.28796,-.253,.065,90,0),
             (226,.328,-.254,.045,70,12),(235,.237,-.265,-.155,34,47),(248,.121,-.286,-.279,14,72),
             (276,.112,-.288,-.267,8,75),(290,.140,-.279,-.278,15,67),(311,.144,-.281,-.272,18,70),
             (337,.144,-.285,-.27,17,69),(365,.139,-.275,-.273,15,72),(380,.129,-.279,-.269,14,75)])
balance=Curve([(183,.268,.28,-.193,-9,51),(198,.218,.310,-.253,-11,60),(220,.112,.340,-.26,2,66),
              (249,.105,.301,-.276,-3,73),(269,.152,.302,-.258,-10,67),(291,.174,.330,-.235,-13,58),
              (314,.162,.301,-.249,-12,62),(340,.117,.302,-.263,-8,69),(374,.118,.309,-.274,-6,73)])
def compression_pad(t):
    return .00138*step(t,208,212)*(1-step(t,215,219))
# pose03で示指先端とダイヤル面を投影交差した値。原板と法線の丸めを考慮する。
seat_residual=np.array([24.49,25.09,26.26,27.61,29.42,30.88,32.83,34.76,36.83,38.55,40.17,41.63,42.48,43.37,43.87,44.31,44.55,44.82,44.81,44.77,44.70,43.85,43.27])
seat_residual+=np.array([-79.073, -78.699, -78.45, -78.138, -78.286, -77.76, -77.691, -77.484, -77.508, -77.138, -76.875, -76.847, -76.616, -76.752, -76.411, -76.314, -76.23, -75.916, -75.767, -75.757, -75.567, -75.083, -74.97]) # pose05の手袋調整後
def seat(t):
    correction=(np.interp(t,np.arange(208,219.01,.5),seat_residual)-1.1)*1.e-6
    return (.000445-.000032*sin(pi*min(max((t-208)/11,0.),1.))-correction)*step(t,206,208)*(1-step(t,219,222))
def pose(f,soil=0.,radio=0.):
    x,y,z,yaw,bearing,lean,look,pitch,bank=body(f)
    x-=.046*step(f,78,117)*(1-step(f,141,166))+.005*step(f,147,166)*(1-step(f,177,191))
    breathe=.0036*sin(.121*f-.36)+.0018*sin(.241*f+.79)
    z+=breathe;lean+=breathe*109
    P={'Hips':np.array([x,y,z])}
    D={'Hips':rz(yaw-rest_yaw)}
    def child(k,j):P[k]=P[j]+D[j]@(B[k]-B[j])
    for k,j,u in [('Spine','Hips',.33),('Spine1','Spine',.72),('Spine2','Spine1',1.)]:
        child(k,j)
        D[k]=rz(yaw+(bearing-yaw)*u)@ry(lean*u)@rx(bank*u)@rz(-rest_yaw)
    chest=D['Spine2']@rz(rest_yaw)
    child('Neck','Spine2')
    D['Neck']=rz(.52*bearing+.48*look)@ry(.58*lean+.42*pitch)@rx(.53*bank)@rz(-rest_yaw)
    child('Head','Neck')
    D['Head']=rz(look+.31*sin(.164*f))@ry(pitch+.44*sin(.119*f))@rx(bank*.82)@rz(-rest_yaw)
    post=planted(f,soil);margins={}
    for s in SIDES:
        m=sign[s]
        child(s+'UpLeg','Hips')
        D[s+'Foot']=boot_rot[s]
        pole=rz(feet[s][2]+m*3)@np.array([1.,0.,0.])
        margins[s+'Knee']=chain(P,D,s,'UpLeg','Leg','Foot',ankle(s),pole,rz(yaw-rest_yaw),.51)
        child(s+'Shoulder','Spine2')
        D[s+'Shoulder']=rz(-m*(8.+5.*step(f,75,95)-10.*step(f,158,194)))@D['Spine2']
        child(s+'Arm',s+'Shoulder')
        a,b,c=release[s]
        angle=-m*(41. if s==L else 30.)
        C0=rz(angle)
        origin=post+Z*grip_h[s]
        wrist=origin-C0@offset[s]
        clear=step(f,b-1,c+1)
        wrist+=C0@np.array([-.026*clear,.087*m*clear,-.017*clear])
        X,Y,H,A,Beta=(reach if s==R else balance)(f)
        if s==R:X+=radio*step(f,197,208)*(1-step(f,219,226))+seat(f)-compression_pad(f)
        if s==R:
            fade=step(f,230,249)
            X+=.025*fade
            Y-=.057*fade
        free=P['Spine2']+chest@np.array([X,Y,H])
        basis=chest@rz(A)@ry(Beta)
        u=step(f,b+2,c+12)
        goal=(1-u)*wrist+u*free
        if s==L:goal+=np.array([-.036,.121,.024])*step(f,184,194)*(1-step(f,194,205))
        D[s+'Hand']=blend(C0,basis,u)@glove[s].T
        pole=chest@np.array([-.46+.35*u,m*(1.25-.69*u),-.62-.38*u])
        if s==R:pole+=chest@np.array([.05,-1.05,.48])*step(f,187,207)*(1-step(f,219,238))
        if s==R:
            lift=(1-step(f,37,78))+step(f,129,154)*(1-step(f,167,182))
            pole+=chest@np.array([.58,-.11,.39])*lift
        margins[s+'Elbow']=chain(P,D,s,'Arm','ForeArm','Hand',goal,pole,D[s+'Shoulder'],.8)
    return P,D,margins
def helmet(P,D):
    m=np.eye(4)
    m[:3,:3]=D['Head']@baseHead[:3,:3]
    m[:3,3]=P['Head']+D['Head']@(baseHead[:3,3]-B['Head'])
    return m
if __name__=='__main__':
    rows=[];angles=[]
    for f in np.arange(-16,376.01,.5):
        P,D,M=pose(f)
        rows.append([f,*M.values()])
        angles.append([f,*[np.degrees(np.arccos(np.clip(unit(P[s+'Hand']-P[s+'ForeArm'])@(D[s+'Hand']@glove[s][:,0]),-1,1)))for s in SIDES]])
    a=np.array(rows);z=np.array(angles)
    for i,k in enumerate(M):print(k,a[a[:,i+1].argmin(),0],a[:,i+1].min())
    for i,s in enumerate(SIDES):print(s,'wrist bend',z[z[:,i+1].argmax(),0],z[:,i+1].max())
    for f in [20,94,124,143,165,184,208,250]:print(f,z[2*(f+16)],np.round(a[2*(f+16)],3))
