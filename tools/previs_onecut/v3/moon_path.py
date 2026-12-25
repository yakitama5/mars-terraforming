"""地上座標の連続性を保つ撮影台。計算と地形の単位は常に月面でのメートル。"""
from math import radians
from mathutils import Matrix,Vector
import numpy as np
from camera_path import inherit,align
from flight import axis

SCALE=14.5
SUN=(.679,.805,-1.)
COUNT=240
# 位置、左への角度、俯角、レンズ、焦点面まで、実寸換算F値、露出。
GUIDE=np.array([
 [0,.452,-1.614,.981,-23.71,46.38,30.,.226,19.575,-.84],
 [10,.428,-1.596,.956,-23.97,46.11,30.5,.345,17.27,-.729],
 [18,.369,-1.493,.902,-25.11,45.56,31.1,1.262,15.5,-.594],
 [27,.263,-1.344,.818,-30.47,43.14,32.28,1.196,14.72,-.55],
 [40,.081,-1.117,.682,-37.44,40.08,33.85,1.057,14.65,-.55],
 [52,-.042,-.927,.553,-40.95,38.76,35.16,.888,14.88,-.55],
 [65,-.119,-.728,.409,-40.62,36.62,36.31,.671,15.59,-.55],
 [80,-.154,-.536,.282,-36.47,30.67,36.38,.558,17.15,-.55],
 [89,-.173,-.454,.207,-34.11,22.71,35.29,.494,18.54,-.55],
 [96,-.169,-.395,.177,-32.89,17.7,34.7,.448,19.5,-.55],
 [105,-.155,-.347,.158,-31.596,15.859,34.144,.411,21.2,-.55],
 [114,-.136,-.337,.152,-31.07,15.26,34.26,.396,21.65,-.55],
 [123,-.128,-.369,.157,-29.64,14.81,33.72,.419,20.7,-.55],
 [132,-.137,-.589,.242,-20.76,14.1,35.49,.641,14.6,-.55],
 [143,-.191,-1.186,.454,-5.04,11.92,37.3,1.233,7.65,-.55],
 [155,-.342,-2.104,.868,2.09,10.61,38.3,2.165,6.45,-.55],
 [170,-.631,-3.564,1.312,1.91,8.748,37.8,3.671,5.6,-.55],
 [185,-.886,-4.962,1.51,.07,5.263,36.2,5.03,5.3,-.55],
 [203,-1.048,-5.721,1.548,-.961,3.256,35.5,5.78,5.4,-.55],
 [218,-1.064,-5.936,1.544,-1.36,2.98,35.2,5.93,5.46,-.55],
 [231,-.982,-5.919,1.551,-1.36,2.98,35.2,5.92,5.46,-.55],
 [240,-.91,-5.832,1.56,-1.36,2.98,35.2,5.92,5.46,-.55],
 [249,-.838,-5.745,1.569,-1.36,2.98,35.2,5.92,5.46,-.55]
])


def tangents(rows):
    # 勾配が変わる箇所でオーバーシュートを抑え、非等間隔で速度が飛ばないようにする。
    slopes=np.diff(rows[:,1:],axis=0)/np.diff(rows[:,0])[:,None]
    a,b=slopes[:-1],slopes[1:]
    good=a*b>0.
    middle=np.where(good,2.*a*b/np.where(good,a+b,1.),0.)
    return np.vstack((slopes[0],middle,slopes[-1]))


def hermite(rows,vel,t):
    a=np.clip(np.searchsorted(rows[:,0],t)-1,0,len(rows)-2)
    x,y=rows[a:a+2]
    dt=y[0]-x[0]
    s=(t-x[0])/dt
    h=s*s*(3.-2.*s)
    return (1.-h)*x[1:]+h*y[1:]+dt*s*(1.-s)*((1.-s)*vel[a]-s*vel[a+1])


DERIV=tangents(GUIDE)
DERIV[-3]=DERIV[-1]


def return_arc():
    """引きから横移動へ。転向点を軸別の極値に拘束せず、姿勢とは独立にC2でつなぐ。"""
    i,=np.flatnonzero(GUIDE[:,0]==185)
    p=GUIDE[i:i+4]
    v=DERIV[i:i+4,:3]
    # 区間両端で既存の速度と位置を保つ。旗・金面の投影から求めた中間位置。
    p[1:3,1:4]=[[-1.074,-5.7355,1.5243],[-1.079,-5.9347,1.5491]]
    a,b,c=np.diff(p[:,0])
    u,w,z=np.diff(p[:,1:4],axis=0)/np.array([[a],[b],[c]])
    v[1:3]=np.linalg.solve([[2.*(a+b),a],[c,2.*(b+c)]],
                             [3.*(b*u+a*w)-b*v[0],3.*(c*w+b*z)-b*v[3]])


return_arc()


def track(t):
    x,y,z,b,d,lens,focus,fstop,ev=hermite(GUIDE,DERIV,t)
    return Vector((x,y,z)),axis(-b,-d).to_track_quat('-Z','Y'),lens,focus,fstop,ev


def transform(base):
    p,q,*_=inherit(base,0)
    a,r,*_=track(0.)
    spin=q@r.inverted()
    spin.normalize()
    origin=p-(spin@a)*SCALE
    return origin,spin


def world(origin,spin,local):
    p,q,lens,focus,fstop,ev=local
    return origin+(spin@p)*SCALE,spin@q,lens,focus*SCALE,fstop/SCALE,ev


def path(base,n):
    if n<=3:
        return inherit(base,n)
    return align(base,n,12.,world(*transform(base),track(n)))


def inverse(root,camera):
    return (root.matrix_world.inverted()@camera).normalized()


def close(sc,moon,n):
    from eva import HEAD,POST
    a=moon.root.matrix_world.inverted()
    cam=sc.camera
    head=a@sc.objects[HEAD].matrix_world
    post=a@sc.objects[POST].matrix_world
    if n<123:
        p=Vector((.246,-.34,.113))
        c=Vector((0.,0.,.047))
        lens=66.
    elif n in (132,136,142):
        c=post@Vector((0,0,1.414))
        p=c+Vector((.26 if n==132 else -.325,-.425,.026))
        lens=66.
    elif n in (168,170):
        c=post@Vector((.579,0,1.96))
        p=c+Vector((.5,-2.433,.175))
        lens=62.
    else:
        c=head@Vector((.093,0.,-.027))
        x,y,z={176:(-.68,.092,.704),180:(.09,.88,.03),188:(.14,-.824,-.14),
               192:(.725,.12,-.24),204:(.81,-.16,.079),216:(.721,-.053,.035),
               240:(.681,0.,.018)}.get(n,(.937,.285,.055))
        p=head@Vector((x,y,z))
        if x<0:
            c=head.translation
        lens=72. if n not in (216,240) else 79.
    local=p,(c-p).to_track_quat('-Z','Y'),lens,(c-p).length,12.,sc.view_settings.exposure
    cam.location,cam.rotation_quaternion,cam.data.lens,cam.data.dof.focus_distance,cam.data.dof.aperture_fstop,_=world(
        moon.root.location,moon.root.rotation_quaternion,local)
