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
        (2042,2.029,-1.747,1.284,1.824,.116,1.401,21.13,5.61,1.694),
        (2065,2.152,-1.72,1.337,1.904,.112,1.401,21.31,5.75,1.797),
        (2089,2.294,-1.410,1.364,1.983,.113,1.481,22.29,6.67,1.47),
        (2107,2.37,-1.205,1.419,2.077,.109,1.546,26.12,7.49,1.239),
        (2119,2.573,-1.202,1.435,2.108,.119,1.502,28.47,7.21,1.304),
        (2134,2.933,-1.089,1.453,2.054,.052,1.465,31.42,6.77,1.352),
        (2148,3.159,-.574,1.501,1.954,-.072,1.449,40.63,7.13,1.387),
        (2163,2.996,-.274,1.543,1.899,-.104,1.452,52.1,8.17,1.117),
        (2185,2.618,-.103,1.557,1.854,-.129,1.46,58.9,9.07,.713),
        (2202,2.323,-.235,1.454,1.833,-.139,1.477,61.8,8.21,.541)]
    a=ease_camera(g,rows)
    e=Vector(a[:3])+SHIFT*ease(2107.,2146.,g)
    t=Vector(a[3:6])+SHIFT*ease(2019.,2052.,g)
    t.x-=.084*ease(2019.,2046.,g)*(1.-ease(2106.,2140.,g))
    if g<2027:
        p,v,l,b,f=track_window(g)
        k=ease(2019,2027,g)
        return p.lerp(e,k),v.lerp(t,k),blend(l,a[6],k),blend(b,a[7],k),blend(f,a[8],k)
    return e,t,*a[6:]


def close(g):
    # カメラが頬を通り抜けず、額と接眼部の横をかすめる。
    ring,_=aim(g)
    a=ease_camera(g,[
        (2178,.845,110.,.022,.069,58.5,9.12),
        (2196,.621,113.1,.034,.049,58.8,10.3),
        (2211,.547,111.5,.026,.043,59.3,11.03),
        (2223,.467,103.6,.021,.05,51.4,15.31),
        (2233,.371,73.6,.013,.041,43.8,15.54),
        (2241,.279,28.3,.008,.011,46.9,10.37),
        (2247,.196,7.18,.0065,.0,53.6,8.5)])
    radius,az,up,offset,f,stop=a
    az=radians(az)
    eye=ring@Vector((-radius*sin(az),up,-radius*cos(az)))
    # 目と手が離れるとき、指先の軌道と頬を同じ画角に残して接眼部を回る。
    opening=ease(2180.,2227.,g)-ease(2229.,2248.,g)
    f*=1.-.215*opening
    target=ring@Vector((offset*.635,.014*opening,-offset+.037*opening))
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
    # 驚いた右眼の奥行きを実際の演技から引く。接眼側へ送る間もピントを逆走させない。
    from window.observation import performance
    cornea=performance(g,ring)[0]
    plane=(q@Vector((0.,0.,-1.))).dot(cornea-eye)
    focus=blend(radius+.021*(1.-ease(2201.,2211.,g)),plane,ease(2201.,2211.,g))
    return eye,q,f,blend(focus,radius,ease(2227.,2238.,g)),stop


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
