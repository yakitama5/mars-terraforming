"""筆記・光学器具。卓上は組立中、窓辺の望遠鏡は完成品。"""
from math import cos, sin, pi, tau, sqrt
import random

import bpy
import numpy as np
from mathutils import Vector

import craft as c
import stage as s
import sleeve
from bench.surfaces import chestnut, hide
from bench.candle import DESK_Z


DISH = Vector((.016,.066,DESK_Z+.001))
REST = DISH + Vector((0.,0.,.0356))


def circle(radius,z=0.,n=72):
    return [(radius*cos(tau*j/n),radius*sin(tau*j/n),z) for j in range(n)]


def strokes(name, lines, width, mat, parent, closed=False):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = width
    data.bevel_resolution = 1
    for line in lines:
        spl = data.splines.new('POLY')
        spl.points.add(len(line)-1)
        for p,xyz in zip(spl.points,line,strict=True):
            p.co = (*xyz,1.)
        spl.use_cyclic_u=closed
    data.materials.append(mat)
    return s.obj(name,data,parent)


def armillary(room, loc, scale=1.):
    base = s.obj("Armillary sphere",parent=room.root)
    base.location = loc
    base.scale = (scale,)*3
    metal = room.brass
    c.lathe("Sphere • base",[(.0,.0001),(.0,.071),(.002,.074),(.007,.074),(.013,.065),
            (.014,.046),(.017,.039),(.026,.026),(.035,.016),(.041,.016),(.045,.021),
            (.053,.019),(.058,.012),(.096,.01),(.101,.014),(.109,.007),(.108,.0001)],metal,base,56)
    globe = s.obj("Ecliptic",parent=base)
    globe.location.z=.218
    for k,(r,angles,w) in enumerate([(.116,(1.498,0.,.286),.0062),(.107,(.372,.496,.178),.0044),
                               (.107,(1.842,.421,1.672),.0037),(.093,(1.44,0.,.874),.0025),
                               (.091,(.348,.889,.249),.0032),(.077,(.55,.14,.823),.0041)]):
        ring = c.lathe("Equinoctial • armilla",[(-w,r-.0031),(-w,r),(w,r),(w,r-.0031)],metal,globe,64)
        ring.rotation_euler=angles
    c.rod("Pole",(-.051,-.03,-.102),(.051,.03,.102),.00237,room.iron,globe)
    c.lathe("Orb",[(.018*cos(t*pi/20.),.018*sin(t*pi/20.)) for t in range(19,0,-1)],
            room.brass,globe,32,False)


def caliper(room,loc,rotation):
    root = s.obj("Sight calipers",parent=room.root)
    root.location,root.rotation_euler.z=loc,rotation
    for sign in (-1,1):
        a = sign*.291
        piece = s.obj("Swinging leg",parent=root)
        piece.rotation_euler.z=a
        # 角形の脚から可能な限り細い針まで絞る。
        c.box("Divider • blade",(0.,-.046,.0047),(.0088,.094,.0084),room.brass,piece,.00073)
        c.rod("Tang",(0.,-.09,.0047),(0.,-.126,.0047),.0047,room.brass,piece,.0031,12)
        c.rod("Point",(0.,-.125,.0047),(-sign*.004,-.162,.0011),.00288,room.iron,piece,.00019,12)
    c.rod("Knuckle",(0.,0.,0.),(0.,0.,.0119),.0136,room.brass,root,.0123)
    c.rod("Pintle",(0.,0.,.011),(0.,0.,.0146),.0064,room.iron,root,.006)
    c.box("Slot",(0.,0.,.0144),(.011,.0012,.0008),room.dark,root,.00015,.29)
    for r in (.061,.064):
        pts=[(r*sin(.789*(j/32.-.5)),-r*cos(.789*(j/32.-.5)),.0099) for j in range(33)]
        c.thread("Quadrant",pts,.00169,room.brass,root)
    c.rod("Clamp",(.018,-.06,.008),(.018,-.06,.014),.0039,room.brass,root,.0049)
    marks = []
    for j in range(25):
        a=(j-12)*.0297
        marks.append([(r*sin(a),-r*cos(a),.01158) for r in (.062 if j%4 else .061,.0646)])
    strokes("Quarter marks",marks,.000124,room.dark,root)


def brass_ring(root, tag, z, r, width, mat, depth=.002):
    # 立口の内面を外側より暗く残し、両縁は引きの動きで光る。
    a,b = z-width*.5,z+width*.5
    t = min(depth*.31,.00084)
    shape = [(a,r-depth),(a,r-t),(a+t,r),(b-t,r),(b,r-t),(b,r-depth)]
    return c.lathe(tag,shape,mat,root,96)


def barrel(room):
    """Tripoの革張り外筒を卓上の仮組みに転用。大小2枚の座金の下端で接地。"""
    root = s.obj("Draw tube • half assembled",parent=room.root)
    root.location = (.704,-.117,DESK_Z+.028247)
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion=Vector((-.948,-.317,.022715)).normalized().to_track_quat('Z','Y')
    root.scale = (1.,1.,.647)
    room.barrel = root
    before = (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)
    room.barrel_source = sleeve.install(root)
    bpy.context.scene.render.fps,bpy.context.scene.render.fps_base = before
    # ガラスと接眼部はまだ入らない。黒染めの内壁と押さえの環だけが見える。
    brass = c.aging("Eyepiece • polished brass",.891,.292)
    # 目に触れる側だけ艶を抑え、斜光を受けるときの二筋の白飛びを防ぐ。
    satin = c.aging("Eyepiece • brushed brass",1.017,.394)
    inner = hide("Baffled tube • soot",(.0061,.0048,.0031))
    c.lathe("Hollow draw tube",[(.043,.0161),(.043,.0205),(.821,.0264),(.869,.0264),
                              (.875,.0247),(.875,.0192),(.495,.0188)],inner,root)
    for t in (.794,.728,.661,.604,.546):
        brass_ring(root,"Draw tube • stop",t,.0217,.004,inner,.0041)
    for z,w,extra in ((.125,.003,.003),(.139,.003,.002),
                      (.438,.005,.00075),(.465,.032,.00161),(.493,.005,.0013),
                      (.513,.009,.001),(.771,.005,.001),(.785,.005,.001),
                      (.833,.071,.00496)):
        r = sleeve.radius(z)
        brass_ring(root,"Embossed brass ring",z,r+extra,w,satin if z<.14 else brass,extra+.00163)
    brass_ring(root,"Seat • shoulder",.867,.03993,.029,brass,.0107)
    brass_ring(root,"Seat • open",.905,.04075,.061,brass,.00147)
    for k in range(9):
        brass_ring(root,"Inside thread",.899+.00387*k,.03951,.00172,brass,.00037)
    # 接眼筒を受ける口金は一つの絞り筒。首を切り落とさず、先の面から
    # z=.05134で卓に触れる座金へ同じ勾配でつなぐ。軸寸法は短縮前の値。
    collar=[(-.0045,.0174),(-.0045,.02627),(-.0041,.02701),(-.0033,.02753),
            (-.0014,.02796),(.041,.028716),(.049,.028833),
            (.05134,.029002),(.115,.029002),(.1166,.028811),
            (.1175,.02816),(.1175,.02261),(.05,.02261),(.049,.0174)]
    c.lathe("Eyepiece • lip",collar,satin,root,112)
    for z in (.802,.855,.86,.892,.923):
        r = .0392 if z<.879 else .04134
        brass_ring(root,"Turned fillet",z,r,.0034,brass,.00134)
    for angle in (.56,2.52,4.714):
        a = Vector((cos(angle),sin(angle),0.))
        c.rod("Keeper pin",a*.037+Vector((0.,0.,.833)),a*.04+Vector((0.,0.,.833)),
              .0027,brass,root,.0021,16)


def pumice():
    m, bs, p = s.pigment("Tripoli • damp grinding powder",rough=.519)
    lumps = s.noise(m,p,174.,4.,.53,.381)
    grains = s.noise(m,p,2252.,2.4,.62,.0)
    t = s.mathnode(m,'MULTIPLY_ADD',lumps,.56,s.mathnode(m,'MULTIPLY',grains,.43))
    dust = s.ramp(m,t,[(.29,(.161,.102,.061)),(.429,(.342,.233,.143)),
                        (.55,(.572,.469,.337)),(.72,(.838,.793,.591))])
    s.feed(m,bs,'Base Color',dust)
    s.feed(m,bs,"Coat Weight",.246)
    s.feed(m,bs,"Coat Roughness",.317)
    s.bump(m,bs,t,.000136,.362)
    return m


def grinding_dish(room):
    dish = s.obj("Grinding bowl",parent=room.root)
    dish.location = DISH
    profile = [(.0,.0001),(.0,.085),(.001,.09),(.003,.095),(.008,.101),(.016,.1065),
               (.023,.108),(.026,.108),(.027,.107),(.028,.108),(.032,.109),
               (.036,.108),(.038,.106),(.038,.1),(.037,.098),(.034,.096),(.028,.094),
               (.019,.089),(.016,.085),(.012,.078),(.012,.0001)]
    wood = chestnut(0,.794,.763,True)
    c.lathe("Turned walnut • grinding dish",profile,wood,dish,128)
    for z,r in ((.021,.1077),(.023,.108),(.03,.1089)):
        c.thread("Tool mark",circle(r,z,128),.00042,room.dark,dish,closed=True)
    abrasive = pumice()
    rng = random.Random(743)
    v, f = [],[]
    n = 168
    for j in range(74):
        r = .0001+.094*j/73.
        for k in range(n):
            a = k*tau/n
            z = .02858 - .0042*min(1.,r/.049)**3
            z += .000418*sin(1431*r+2.*a)*min(1.,r/.042)
            z += .00146*cos(573*r+1.84*a)*max(0.,min(1.,(r-.057)/.012))
            z += .000317*cos(667*r+a) + rng.uniform(-.00034,.00034)
            z += .004*(r/.094)**5
            v.append((r*cos(a),r*sin(a),z))
            if j:
                x,y=j*n+k,j*n+(k+1)%n
                f.append((x-n,x,y,y-n))
    c.mesh("Stirred pumice", v, f, abrasive, dish, smooth=True)
    # 研磨皿から飛んだ砂粒。右手の動く範囲には盛らない。
    beads,faces=[],[]
    for k in range(219):
        a=rng.uniform(-2.448,-.155)
        r=rng.gauss(.126,.013)
        if r<.111:
            continue
        x,y=r*cos(a), r*sin(a)
        w=rng.uniform(.000123,.000831)
        q=len(beads)
        beads.extend([(x-w,y-w,.0),(x+w,y-w,.0),(x,y+w,.0),(x+.27*w,y,.89*w)])
        faces.extend([(q,q+1,q+3),(q+1,q+2,q+3),(q+2,q,q+3)])
    c.mesh("Emery • dust",beads,faces,abrasive,dish)
    return dish
