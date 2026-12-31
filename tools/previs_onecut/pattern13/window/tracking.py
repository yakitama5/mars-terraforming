"""窓の柱から接眼まで、対象距離・仰角・画角・合焦位置を連続にする。"""
from math import sin,cos,radians
from mathutils import Vector, Quaternion
import stage as s
from clock9 import blend,smooth,ease
from optics.path import curve
from optics import barrel
from window.mount import aim,SHIFT
from bench.tracking import track_window


def ease_camera(g, knots):
    """不等間隔のHermite補間。速度の符号が逆転する点は一旦緩める。"""
    knots=list(knots)
    def through(i,j):
        a=max(0,i-1)
        b=min(len(knots)-1,i+1)
        before=knots[i][j]-knots[a][j]
        after=knots[b][j]-knots[i][j]
        if a<i<b and before*after<0:return .0
        return (knots[b][j]-knots[a][j])/(knots[b][0]-knots[a][0])
    return [curve(g,[(row[0],row[j],through(i,j)) for i,row in enumerate(knots)])
            for j in range(1,len(knots[0]))]


def establishing(g):
    if g<=2019:
        return track_window(g)
    eye,at,mm,stop,focus=track_window(2019)
    rows=[
        (2019,*eye,*at,mm,stop,focus),
        (2026,1.658,-1.155,1.288,2.044,.154,1.502,33.27,7.42,1.219),
        (2042,2.004,-1.64,1.327,1.868,.122,1.463,21.35,5.61,1.629),
        (2069,2.106,-1.83,1.333,1.893,.112,1.443,22.68,5.15,1.931),
        (2078,2.187,-1.881,1.383,1.906,.12,1.458,24.11,5.13,1.977),
        (2093,2.632,-1.804,1.46,1.948,.077,1.489,29.57,5.11,2.041),
        (2116,3.046,-1.127,1.462,1.915,.023,1.46,36.1,5.43,1.658),
        (2138,3.189,-.604,1.487,1.954,-.044,1.428,42.4,5.63,1.397),
        (2163,2.91,-.415,1.478,1.905,-.133,1.447,53.3,6.91,1.044),
        (2185,2.547,-.267,1.49,1.848,-.172,1.456,58.5,6.78,.689),
        (2202,2.233,-.432,1.493,1.791,-.137,1.477,61.8,6.42,.541)]
    a=ease_camera(g,rows)
    e=Vector(a[:3])+SHIFT*ease(2078.,2137.,g)
    t=Vector(a[3:6])+SHIFT*ease(2019.,2052.,g)
    if g<2027:
        p,v,l,b,f=track_window(g)
        k=ease(2019,2027,g)
        return p.lerp(e,k),v.lerp(t,k),blend(l,a[6],k),blend(b,a[7],k),blend(f,a[8],k)
    return e,t,*a[6:]


def close(g):
    # カメラが頬を通り抜けず、額と接眼部の横をかすめる。
    ring,_=aim(g)
    a=ease_camera(g,[
        (2178,.844,99.,.0,.069,58.5,7.2),
        (2196,.604,92.2,-.018,.049,60.3,8.2),
        (2211,.504,79.2,-.004,.037,60.7,9.73),
        (2223,.429,59.7,.007,.032,53.7,13.04),
        (2233,.359,36.2,.008,.024,42.48,12.54),
        (2241,.284,18.2,.007,.010,47.4,9.15),
        (2247,.196,7.18,.0065,.0,53.6,8.5)])
    radius,az,up,offset,f,stop=a
    az=radians(az)
    eye=ring@Vector((-radius*sin(az),up,-radius*cos(az)))
    target=ring@Vector((offset*.635,.0,-offset))
    q=(target-eye).to_track_quat('-Z','Y')
    if g<2201:
        prev,to,lens,b,focus=establishing(g)
        hold=ease(2178.,2201.,g)
        return (prev.lerp(eye,hold),(to-prev).to_track_quat('-Z','Y').slerp(q,hold),
                blend(lens,f,hold),blend(focus,radius+.021,hold),blend(b,stop,hold))
    if g>=2246:
        local,rot,mm,plane,b=barrel.movement(g)
        arrive=ease(2246.,2254.,g)
        return (eye.lerp(ring@local,arrive),q.slerp(ring.to_quaternion()@rot,arrive),
                blend(f,mm,arrive),blend(radius,plane,arrive),blend(stop,b,arrive))
    return eye,q,f,radius+.021*(1.-ease(2201.,2211.,g))-.014*(ease(2211.,2219.,g)-ease(2220.,2235.,g)),stop


def key(cam,g):
    if g<2178:
        eye,focus,mm,stop,plane=establishing(g)
        q=(focus-eye).to_track_quat('-Z','Y')
    else:
        eye,q,mm,plane,stop=close(g)
    if cam.rotation_quaternion.dot(q)<0.:q.negate()
    cam.location=eye
    cam.rotation_quaternion=q
    cam.data.lens=mm
    cam.data.dof.focus_distance=plane
    cam.data.dof.aperture_fstop=stop
    s.camera_key(cam,g)
