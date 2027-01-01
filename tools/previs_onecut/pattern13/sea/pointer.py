"""二孔の定規を横に保ち、表裏の高度指針を同じ心棒に取り付ける。"""
import math
from mathutils import Vector

import craft as c
import stage as s


# ローカル座標の−X側。銀の象嵌の上面で、刃先の面取りの内側。
TIP=Vector((-.1426,.0,.01573))


def plate(root,name,outline,low,high,alloy,bevel):
    n=len(outline)
    vertices=[(x,y,z) for z in (low,high) for x,y in outline]
    faces=[tuple(range(n))[::-1],tuple(range(n,2*n))]
    for j in range(n):
        k=(j+1)%n
        faces.append((j,k,k+n,j+n))
    return c.mesh(name,vertices,faces,alloy,root,bevel)


def calibrate(wheel,reverse,ink):
    # 両面とも鉛直が零、水平が90度。基準の頂点は真鍮の縁の中へ収める。
    for face in (wheel,reverse):
        for j in range(12):
            theta=j*math.pi/6.
            def mark(r,t):
                return (r*math.sin(theta)+t*math.cos(theta),r*math.cos(theta)-t*math.sin(theta))
            wide=.00361 if j%3==0 else .00226
            verts=[(*mark(r,t),.00698) for r,t in ((.125,-wide),(.125,wide),(.1322,.0))]
            c.mesh('Altitude • quadrant',verts,[(0,1,2)],ink,face)


def install(alidade,reverse,alloy,ink):
    obverse=s.obj('Altitude • front hand',parent=alidade)
    obverse.rotation_euler.z=-math.pi*.5
    silver,bs,p=s.pigment('Altitude • silver inlay',(.754,.687,.524),.64,.314)
    s.bump(silver,bs,s.noise(silver,p,1779.,3.4,.68,.34),.000034,.23)
    # 表側は観測孔を持つ定規の直角方向に細い台金を足す。裏側は元の台金を使う。
    for sign in (-1.,1.):
        def shape(points):
            return [(sign*x,sign*y) for x,y in points]
        arm=shape([(.013,-.00484),(.119,-.00484),(.119,-.00762),(.144,0.),
                   (.119,.00762),(.119,.00484),(.013,.00484)])
        plate(obverse,"Altitude • rail",arm,.00911,.01504,alloy,.000317)
        for face,label in ((obverse,'Obverse'),(reverse,'Reverse')):
            arrow=shape([(.021,-.0026),(.121,-.0026),(.121,-.00653),(.1434,.0),
                        (.121,.00653),(.121,.0026),(.021,.0026)])
            plate(face,label+" • altitude arrow",arrow,.01502,.01573,silver,.00013)
            c.thread(label+' • sight line',[(sign*.024,.0,.01574),(sign*.1398,.0,.01574)],
                     .000318,ink,face,2)
            # 丸い打ち込みは読む側の針にだけ入れる。
            if sign<0.:
                c.rod(label+' • niello dot',(-.1259,.0,.01523),(-.1259,.0,.01586),
                      .00244,ink,face,sides=20)
    return obverse
