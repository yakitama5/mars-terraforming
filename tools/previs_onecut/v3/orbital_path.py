"""月面の同一装具を基準に窓と操縦士を登録し、船を追い越した視線を火星へ送る。"""
from math import atan,cos,sin,log,exp,radians
import numpy as np
from mathutils import Vector as V,Matrix as M,Quaternion as Q,Euler
from flight import curve
from moon_path import tangents,hermite,world,SCALE
from camera_path import inherit,align

COUNT=600
X,Y,Z=(V(v) for v in ((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)))
NECK=V((.2347,14.5929,.5191))
STEM=V((.043,0.,.14))
GOLD=V((.185,0.,-.022))
WINDOW=V((.8168,14.738,.8012))
ORBIT=Q(Z,radians(-110))
CENTER=Y*70000.
RADIUS=17400.
TITLE=(498,45)


def spline(rows,log_distance=False):
    a=np.array(rows,dtype=float)
    if log_distance:
        a[:,1]=np.log(a[:,1])
    v=tangents(a)
    def get(t):
        vals=hermite(a,v,max(a[0,0],min(a[-1,0],t)))
        if log_distance:
            vals[0]=exp(vals[0])
        return tuple(map(float,vals))
    return get


# 軌道半径は対数で補間する。近接端で横移動と視線が同時には止まらない。
# 中央までの距離、方位、仰角、横傾き、焦点距離、換算絞り、露出。
dolly=spline([
 [0,5.75,-93.46,-.462,0,35.2,5.46,-.55],
 [10,5.598,-92.685,-.368,0,35.27,5.49,-.55],
 [25,4.959,-90.24,.193,.27,36.5,5.81,-.55],
 [47,3.058,-85.73,1.918,.86,40.75,6.3,-.55],
 [67,1.755,-85.55,3.15,1.17,45.17,7.32,-.55],
 [85,1.096,-90.15,2.817,.855,50.236,10.71,-.55],
 [103,.764,-94.65,4.379,.295,55.85,14.65,-.55],
 [123,.647,-95.28,7.352,-.46,58.53,18.14,-.51],
 [137,.624,-93.69,8.729,-1.15,58.78,19.,-.46],
 [153,.664,-91.13,10.49,-1.47,57.766,18.184,-.39],
 [172,.912,-90.26,11.76,-1.78,55.55,13.48,-.318],
 [188,1.462,-94.95,12.86,-2.39,51.9,9.365,-.325],
 [208,2.929,-104.5,14.9,-3.64,47.35,7.714,-.337],
 [230,5.212,-111.66,16.84,-4.35,44.93,6.762,-.31],
 [250,8.43,-117.82,19.93,-3.879,41.6,6.322,-.27],
 [270,13.57,-127.31,23.54,-2.080,38.43,6.27,-.24],
 [290,21.1,-138.32,25.11,-.46,36.7,6.17,-.24],
 [311,30.92,-149.33,23.85,1.28,36.01,6.16,-.24],
 [336,42.48,-156.39,20.76,1.24,36.8,6.11,-.24],
 [358,51.57,-160.93,18.052,.62,38.17,6.12,-.24],
 [380,63.28,-166.22,15.95,.07,40.64,6.25,-.24],
 [403,83.52,-173.57,13.,0,43.38,6.42,-.24],
 [430,132.92,-177.55,10.5,0,42.46,6.69,-.24],
 [456,197.35,-179.5,9.5,0,37.82,6.88,-.24],
 [494,288.09,-180.,9.,0,37.21,7.14,-.24],
 [543,361.1,-180.,8.5,0,37.02,7.435,-.24],
 [580,405.5,-180.,8.,0,36.95,7.678,-.24],
 [612,443.9,-180.,7.,0,36.95,7.678,-.24]
],True)

# 左右の見渡しで窓の上縁を追い、操縦席へ戻るときは一拍おいて正面へ。
gaze=spline([
 [0,-90.1194,4.0059,-.6743],[11,-90.1194,4.0059,-.6743],
 [26,-82.164,5.684,-1.783],[44,-72.41,9.205,-3.182],
 [53,-71.758,9.477,-2.54],[65,-78.146,6.069,-.437],
 [84,-100.648,1.48,2.62],[94,-102.34,2.98,2.95],
 [111,-96.055,7.827,.72],[130,-90.109,9.17,-1.65],
 [153,-84.788,12.93,-2.764],[166,-84.356,12.78,-2.55],
 [183,-78.71,8.377,-1.16],[211,-52.977,1.746,1.148],
 [227,-46.43,.864,.712],[252,-38.253,3.321,-.68],
 [277,-34.46,4.13,-1.45],[330,-34.75,4.29,-.427]
])

# 船の中央と火星の中心を、カメラから見た画面位置で制御。原点は左上。
framing=spline([
 [338,.478,.533,1.545,-.144],
 [359,.45,.58,1.265,.034],
 [381,.404,.632,1.131,.174],
 [402,.325,.685,.989,.289],
 [428,.232,.731,.78,.405],
 [455,.196,.762,.643,.459],
 [492,.178,.807,.535,.49],
 [534,.178,.84,.5,.5],
 [568,.187,.851,.5,.5],
 [610,.196,.854,.5,.5]
])


def view(forward,roll=0.):
    return forward.to_track_quat('-Z','Y')@Q(Z,radians(roll))


def attitude(yaw,pitch,roll):
    return Euler(tuple(map(radians,(roll,-pitch,yaw)))).to_quaternion()


def progress(n):
    u=max(n-163.,0.)
    return .000346*u*u+.000000637*u**3


def final_view(n,d,lens):
    sx,sy,mx,my=framing(n)
    fy=(.5-my)*20.25/lens
    el=-atan(fy)
    az=atan((mx-.5)*36./lens*cos(el))
    initial=Q(Z,az)@Q(X,np.pi*.5+el)
    offset=V(((sx-.5)*36./lens,(.5-sy)*20.25/lens,-1.)).normalized()*-d
    target=CENTER-Y*progress(n)
    q=initial
    for _ in range(3):
        p=q@offset
        # サブピクセルでも火星の中心がカメラ並進に引かれないよう遠方の視差を補正。
        correction=Y.rotation_difference((target-p).normalized())
        q=correction@initial
    return q@offset,q


class Route:
    def __init__(self,base,prior,head):
        self.base=base
        self.origin=V(prior['origin'])
        self.spin=Q(prior['spin'])
        self.reference=head.to_quaternion()
        self.pin=head.translation-self.reference@STEM
        self.root=self.pin-ORBIT@NECK
        p,q,*_=inherit(base,0)
        initial=self.spin.inverted()@(p-self.origin)/SCALE
        self.mark=initial+self.spin.inverted()@q@V((0.,0.,-5.92))
        # 遠景では座標が大きい。最後の等速区間は単精度で正確に表現できる刻みにする。
        a,*_=self.path(589.)
        b,self.q,self.lens,_,self.fstop,self.ev=self.path(590.)
        self.v=V(tuple(round(c*2048.)/2048. for c in b-a))
        self.p=V(tuple(round(c*2048.)/2048. for c in b))

    def ship(self,n):
        return self.root+ORBIT@Y*progress(n)

    def head(self,n):
        q=self.reference.slerp(attitude(*gaze(n)),curve(n,8.,5.))
        return self.ship(n)+ORBIT@NECK+q@STEM,q

    def path(self,n):
        if n<=3:
            return inherit(self.base,n)
        if n>590:
            return self.p+self.v*(n-590),self.q.copy(),self.lens,dolly(n)[0]*SCALE,self.fstop,self.ev
        d,az,el,roll,lens,stop,ev=dolly(n)
        ray=attitude(az,el,0.)@X
        h,b=self.head(n)
        pivot=h+b@GOLD
        u=curve(n,166.,75.)
        frame=WINDOW.lerp(V((.59,12.978,.444)),curve(n,205.,68.))
        frame=frame.lerp(V((0.,.93,.06)),curve(n,248.,87.))
        frame=frame.lerp(V((0.,0.,0.)),curve(n,322.,38.))
        frame=self.ship(n)+ORBIT@frame
        eye=pivot.lerp(frame,u)+d*ray
        aim=self.mark.lerp(pivot,curve(n,3.,63.)).lerp(frame,curve(n,181.,59.))
        q=view(aim-eye,roll)
        focus=(pivot-eye).lerp(frame-eye,curve(n,199.,92.)).dot(q@-Z)
        if n>343.:
            p,r=final_view(n,d,lens)
            t=curve(n,343.,55.)
            eye=eye.lerp(self.ship(n)+ORBIT@p,t)
            q=q.slerp(ORBIT@r,t)
        local=eye,q,lens,focus,stop,ev
        return align(self.base,n,17.,world(self.origin,self.spin,local))

    def __call__(self,n):
        return self.path(n)
