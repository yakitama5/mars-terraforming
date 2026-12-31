"""工房の対角に穿った半円アーチ。厚みと内壁、石ごとの目地を作る。"""
import math
from math import pi, cos, sin, sqrt
import random

import craft as c
import stage as s


CENTER = (2.95,1.22,.0)
RADIUS = .71
SILL = .84
SPRING = 2.18
WALL = .432
CEILING = 3.27


def limestone(name, grey=1., scale=1.):
    m, bs, p = s.pigment(name)
    p = s.vec(m,'MULTIPLY',p,(scale,)*3)
    seam = s.noise(m, p, 4.67, 5.2, .611, .739)
    coarse = s.noise(m,p,31.9,4.7,.673,.319)
    chalk = s.noise(m,p,248.1,3.1,.588,.089)
    pore = s.noise(m,p,791.,2.,.567,.017)
    def mad(a,b,c):
        return s.mathnode(m,"MULTIPLY_ADD",a,b,c)
    wear = mad(seam,.436,mad(coarse,.371,mad(chalk,.223,-.018)))
    tint = s.ramp(m,wear,[(.19,(.047,.033,.021)),(.349,(.143,.097,.065)),
                          (.471,(.281,.211,.153)),(.566,(.383,.321,.242)),
                          (.669,(.537,.481,.397)),(.861,(.649,.576,.467))])
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',tint,(grey,)*3))
    s.feed(m,bs,'Roughness',mad(chalk,.264,.645))
    s.feed(m,bs,'Specular IOR Level',.159)
    relief = mad(coarse,.674,mad(chalk,.299,mad(pore,.184,-.075)))
    s.bump(m,bs,relief,.0114,.728)
    return m


def through(name, parent, outline, lo, hi, mat, bevel):
    # XZ平面の反時計回りを手前に、真の見込み方向+Yへ押し出す。
    verts = [(x,y,z) for y in (lo,hi) for x,z in outline]
    n = len(outline)
    faces = [tuple(range(n)),tuple(reversed(range(n,2*n)))]
    for k in range(n):
        j = (k+1)%n
        faces.append((k,k+n,j+n,j))
    return c.mesh(name,verts,faces,mat,parent,bevel)


def arch(parent):
    rng = random.Random(11943)
    root = s.obj("Window • lancet wall",parent=parent)
    root.location = CENTER
    root.rotation_euler.z = -pi/4.
    stones = [limestone("Limestone • block", v) for v in (.577,.713,.839,.928,.991,1.12)]
    mortar = limestone("Masonry • recessed lime", .357,1.74)
    outer = RADIUS+.232

    def material(pale=False):
        return rng.choice(stones[2:] if pale else stones[:4])

    def rough(name, form, pale=False, depth=.0):
        return through(name,root,form,depth+rng.uniform(-.0047,.0036),
                       WALL+rng.uniform(.0,.007),material(pale),rng.uniform(.0042,.0077))

    def ring(a, r):
        return r*cos(a),SPRING+r*sin(a)

    # 鉤状の見切りは17個。内側の面も室内から見えるので開口裏まで通す。
    for k in range(17):
        angle = k*pi/17.
        keystone = k == 8
        r = outer + (.027 if keystone else .0)
        half = .0038
        a, b = angle+half, angle+pi/17.-half
        points = [ring(a+(b-a)*j/5.,r) for j in range(6)]
        points.extend(ring(b-(b-a)*j/5.,RADIUS) for j in range(6))
        rough("Crown • keystone" if keystone else "Voussoir",points,True,-.041 if keystone else -.023)
        outer_face = [ring(angle,r+.008),ring(angle+pi/17.,r+.008),
                      ring(angle+pi/17.,RADIUS+.007),ring(angle,RADIUS+.007)]
        through("Arch • joint",root,outer_face,.006,WALL-.012,mortar,0.)
    for sign in (-1,1):
        for j in range(6):
            low = SILL+(SPRING-SILL)*j/6.+.0029
            high = SILL+(SPRING-SILL)*(j+1)/6.-.0029
            a,b=sorted([sign*RADIUS,sign*outer])
            shape=[(a,low),(b,low),(b,high),(a,high)]
            rough("Jamb • limestone",shape,True,-.027)
            x = sign*(RADIUS+.124)
            c.box("Jamb • mortar",(x,.21,.5*(low+high)),(.223,.426,high-low+.007),mortar,root,0.)
    c.box("Sill • broad return",(0.,.155,.783),(2.031,.613,.114),stones[-1],root,.0074)
    c.box("Sill • bed moulding",(0.,.141,.705),(2.081,.555,.047),stones[2],root,.0051)

    def limit(z):
        rise = max(0.,min(z-SPRING,outer))
        return sqrt(max(0.,outer**2-rise**2))

    # 頂部へ近づくほど目地を短く刻み、円形の石と外側の組積の隙間を塞ぐ。
    top = SPRING+outer
    lines = [.0,.258,.517,.73,1.017,1.338,1.587,1.888,SPRING,2.448,2.671,2.88,3.029,top,CEILING]
    for j,(bottom,cap) in enumerate(zip(lines,lines[1:])):
        for sign,length in ((-1,1.216),(1,3.10)):
            def cut(z):
                if cap <= .735 or bottom >= top-.0001:
                    return 0.
                return limit(z)
            stop = length
            end = cut(bottom)
            while True:
                left = stop-rng.uniform(.319,.578)
                curved = left < end+.174
                lo,hi = bottom+.004,cap-.004
                shape = [(stop-.004,lo),(stop-.004,hi)]
                if curved:
                    shape.extend((cut(hi+(lo-hi)*k/9.)+.004,hi+(lo-hi)*k/9.) for k in range(10))
                else:
                    shape.extend([(left+.004,hi),(left+.004,lo)])
                if sign < 0:
                    shape = [(-x,z) for x,z in reversed(shape)]
                rough("Corner wall • block",shape)
                if curved:
                    break
                stop = left
            line = [(length,bottom),(length,cap)]
            line.extend((cut(cap+(bottom-cap)*k/19.)-.004,cap+(bottom-cap)*k/19.) for k in range(20))
            if sign < 0:
                line = [(-x,z) for x,z in reversed(line)]
            through("Mortar • shadow gap",root,line,.011,WALL-.015,mortar,0.)
    return root
