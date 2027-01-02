"""06〜10 共通工房。+Xが画面右、−Y手前、床Z=0。"""
import math
import random
from math import pi,sin,cos

from mathutils import Vector

import craft as c
import stage as s
from bench import masonry
from bench.instruments import armillary, caliper, barrel, grinding_dish
from bench.surfaces import chestnut, hide, paper
from bench.candle import CANDLE, DESK_Z, build_candle
from bench.lantern import patinated_iron
from bench.catchlight import transom
from bench.study import library, vellum, bottle
from bench.folios import dress

POST = Vector((1.,-.67,0.))


def beam(parent, a, b, section, mat):
    diff = Vector(b)-Vector(a)
    p = c.box("Timber • keyed strut", (Vector(a)+Vector(b))*.5, (section,section,diff.length),
              mat,parent,.0034)
    p.rotation_mode = 'QUATERNION'
    p.rotation_quaternion = diff.to_track_quat('Z','Y')
    return p


def shell(room):
    root = room.root
    rng = room.rng
    t = room.timbers
    wall = masonry.limestone("Umber plaster • trowel",.714)
    floor = [masonry.limestone("Flagstone",value) for value in (.51,.562,.617,.684)]
    c.box("Rear plaster",(-.39,2.124,1.645),(5.172,.246,3.31),wall,root,.007)
    c.box("Gable",(-2.79,-.422,1.641),(.261,5.116,3.339),wall,root,.008)
    c.box("Right wall",(5.15,-1.805,1.62),(.261,2.97,3.33),wall,root,.007)
    room.arch = masonry.arch(root)
    c.box("Mortar • paving",(1.,-.472,-.105),(8.,5.85,.116),floor[0],root,.0)
    for j in range(13):
        x = -2.86
        while x < 5.086:
            size = rng.uniform(.464,.856)
            y = .382*j-2.644
            if x+y < 4.67:
                c.box("Flagstone",(x+size*.5,y,-.041+rng.uniform(-.0013,0.)),
                      (size-.007,.375,.082),rng.choice(floor),root,.0034)
            x += size
    for k in range(19):
        c.box("Ceiling • planks",(1.226,-2.77+.268*k,3.308),(8.02,.266,.086),t[0],root,.0026)
    for x in (-2.43,-1.463,-.376,.78,1.874,2.949,4.018):
        c.box("Joist",(x,-.244,3.169),(.152,4.63,.193),t[1],root,.0048)
    c.box("Rear tie",(-.16,1.919,3.022),(4.754,.174,.219),t[0],root,.003)
    for x in (-2.491,-.704,.794,2.046):
        c.box("Rear post",(x,1.903,1.465),(.147,.18,2.93),t[2],root,.0042)
        for sign in (1,-1):
            if not -2.56 < x+sign*.54 < 2.14:
                continue
            beam(root,(x,1.909,2.339),(x+sign*.591,1.909,2.969),.116,t[2])
    c.box("Chair rail",(-.228,1.931,.731),(4.723,.17,.128),t[0],root,.003)
    c.box("Window tie",(1.003,-.68,2.954),(7.836,.204,.251),t[0],root,.0049)
    post = c.box("Foreground post",POST+Vector((0.,0.,1.419)),(.205,.205,2.838),t[2],root,.0043)
    for sign in (-1,1):
        beam(root,(1.,-.67,2.253),(1.+sign*.611,-.67,2.877),.126,t[2])
    c.box("Foot • bolster",POST+Vector((0.,0.,.12)),(.263,.268,.24),floor[3],root,.005)
    # 横切るカメラの高さを避ける。木目の途中に黒い段が入らない位置で鉄帯を締める。
    for z in (.284,.774,1.398,2.133):
        c.box("Post • tie",POST+Vector((0.,0.,z)),(.213,.216,.049),room.iron,root,.003)
        for x in (-.061,.057):
            c.rod("Rose nail",(1.+x,-.777,z),(1.+x,-.786,z),.009,room.iron,root,.007,8)
    room.post = post


def table(room):
    root = room.root
    for j in range(5):
        x0 = -1.1
        x1 = .91
        centre = -.4+j*.16 if j<4 else .20835
        width = .1586 if j<4 else .0953
        c.box("Worktop • planed plank",(.5*(x1+x0),centre,DESK_Z-.036),
              (x1-x0,width,.072),chestnut(0,.89+.093*cos(j*4.63),.49*j,True),root,.00187)
    for q in (-.968,.776):
        for y in (-.336,.169):
            c.box("Workbench • leg",(q,y,.356),(.126,.124,.712),room.timbers[2],root,.0037)
            c.box("Workbench • shoe",(q,y,.033),(.147,.148,.066),room.timbers[2],root,.0032)
            for z in (.189,.627):
                c.rod("Mortise • peg",(q,y-.06,z),(q,y-.065,z),.008,room.dark,root,.0072)
        c.box("Stretcher",(q,-.083,.191),(.106,.579,.139),room.timbers[1],root,.0028)
    for y in (-.331,.177):
        c.box("Table • apron",(-.095,y,.644),(1.68,.079,.127),room.timbers[0],root,.0026)
    c.box("Cross member",(-.096,-.082,.166),(1.882,.084,.143),room.timbers[0],root,.0034)


def cases(room):
    t,root = room.timbers,room.root
    for x,span in ((-1.572,1.631),(.029,1.291),(1.43,1.049)):
        for j,z in enumerate((.789,1.234,1.664,2.123)):
            deep=.558 if not j else .349
            c.box("Cabinet • plank",(x,1.973-.5*deep,z-.018),(span,deep,.036),t[0],root,.00194)
            if j:
                for k in (-1,1):
                    q=x+k*.373*span
                    beam(root,(q,1.94,z-.247),(q,1.674,z-.037),.041,t[2])
            else:
                c.box("Cabinet • chest",(x,1.746,.384),(span-.066,.396,.748),t[2],root,.003)
                for k in (-1,1):
                    q=x+k*.238*span
                    c.box("Door",(q,1.532,.376),(span*.465,.041,.654),t[2],root,.003)
                    c.box("Raised panel",(q,1.508,.38),(span*.346,.023,.511),t[2],root,.0032)
                    c.rod("Brass knob",(x+k*.044,1.513,.565),(x+k*.044,1.463,.565),
                          .009,room.brass,root,.014,16)


def room_light(room):
    s.world((.104,.163,.278),.064)
    def area(tag, rgb, power, xyz, target, span):
        lamp = s.light(tag,'AREA',rgb,power,xyz,target,span)
        lamp.parent = room.root
        return lamp

    anchor = Vector((-.06,.333,1.124))
    room.warm = area("Lamplight • reader", (1.,.633,.367),17.9,(-.693,-.513,1.442),
                     anchor,(.418,.361))
    area("Cold sky • arch",(.391,.597,1.),52.8,(3.14,1.441,1.984),
         (.14,.656,.781),(1.31,1.76))
    area("Moon • lintel",(.503,.711,1.),23.2,(2.16,.838,2.396),
         (3.098,1.261,1.169),(.629,.473))
    area("Floor return",(1.,.823,.652),5.85,(.684,-.488,1.384),
         (-.258,.311,1.164),(.333,.711))
    area("Top light",(1.,.771,.528),11.2,(-.861,.367,2.467),
         (-.498,1.914,1.305),(.79,.426))
    area("Shelf • wick",(1.,.467,.167),7.93,(-1.22,1.126,1.123),
         (-1.439,1.768,1.236),(.41,.372))
    area("Window side • lamplight",(1.,.573,.318),10.27,(1.357,.668,1.193),
         (1.261,1.836,1.356),(.478,.441))
    # 角柱は低い位置から暖色の照り返しを受け、手元から窓へ出る間に月光へ移る。
    area("Post • reflected flame",(1.,.571,.281),.59,(.718,-1.113,.882),
         (1.,-.662,1.038),(.154,.543))


class Workshop:
    def __init__(self,draft):
        self.draft = draft
        self.rng = random.Random(5673)
        self.root = s.obj("Optician • workshop")
        self.timbers = [chestnut(j,.639,.334*j) for j in range(3)]
        self.brass = c.aging("Brass • old stock",.72,.324)
        self.iron = patinated_iron()
        self.dark = hide("Ebony • horn",(.032,.018,.012))
        self.paper = paper()
        shell(self)
        table(self)
        cases(self)
        library(self)
        vellum(self)
        # 研磨液は天球儀の左手にまとめる。接眼口の稜線を薬瓶で横切らない。
        for desc in ((-.975,-.069,.033,.097,1),(-.912,.006,.024,.094,2),(-.994,.051,.036,.147,3),
                     (-.641,-.079,.038,.121,2),(-.458,-.079,.027,.082,1)):
            x,y,r,h,k = desc
            bottle(self,(x,y,DESK_Z+.0005),r,h,k)
        dress(self)
        barrel(self)
        self.dish = grinding_dish(self)
        armillary(self,(-.723,.132,DESK_Z))
        armillary(self,(-.907,1.61,.789),.873)
        caliper(self,(-.336,.112,DESK_Z+.001),-.481)
        self.candle = build_candle(bridge=True)
        self.candle.root.parent = self.root
        self.transom = transom()
        self.transom.parent = self.root
        room_light(self)

    def pose(self,g):
        self.candle.pose(g)
        self.secondary.pose(g+39)
        self.warm.data.energy = 17.9*(.852+.148*self.candle.light.data.energy/.239)


def build_room(draft):
    return Workshop(draft)
