"""紙、指図、薬瓶と書棚。視線の動線を開けたまま暮らしの痕跡を置く。"""
from math import pi, sin, cos, tau
import random

import bpy
import numpy as np
from mathutils import Vector

import craft as c
import stage as s
from bench.candle import DESK_Z, build_candle
from bench.instruments import strokes, circle
from bench.surfaces import hide


def _sheet(root, mat, x0, x1, y0, y1, seed):
    rng = random.Random(seed)
    coords = []
    for j in range(57):
        v = j/56.
        line = []
        for k in range(83):
            u = k/82.
            grain = .000263*sin(15.*u+6.*v)*sin(12.*v+seed)
            edge = ((2.*u-1.)**14+(2.*v-1.)**16)
            z = .00046+grain+edge*(.0013+.00079*sin(18.*u+16.*v))
            line.append((x0+u*(x1-x0)+edge*rng.uniform(-.00064,.00064),
                         y0+v*(y1-y0)+edge*rng.uniform(-.00083,.00083),z))
        coords.append(line)
    page = s.grid("Vellum • deckle",np.asarray(coords),mat,parent=root)
    thick=page.modifiers.new("Rag paper",'SOLIDIFY')
    thick.thickness=.00027
    return page


def diagram(room):
    p=s.obj("Folio • dioptrics",parent=room.root)
    p.location=(.014,.021,DESK_Z)
    p.rotation_euler.z=-.091
    _sheet(p,room.paper,-.188,.373,-.221,.195,19)
    ink,bs,_=s.pigment("Sepia • faded oak gall",(.081,.033,.011),rough=.78)
    lines, hair = [],[]
    def arc(x,y,r,a=0.,b=tau):
        return [(x+r*cos(a+(b-a)*k/72.),y+r*sin(a+(b-a)*k/72.),.000856) for k in range(73)]
    def line(x1,y1,x2,y2):
        return [(x1,y1,.00086),(x2,y2,.00086)]
    # 同じ正のレンズの断面を、平行光と発散光で二度記す。
    for j,(x,y) in enumerate(((.145,-.128),(.222,.099))):
        for sign in (-1,1):
            a = pi if sign>0 else .0
            lines.append(arc(x+sign*.116,y,.127,a-.505,a+.505))
        lines.append(line(x-.119,y,x+.139,y))
        for k in (-2,-1,1,2):
            v=.024*k
            hair.append(line(x-.119,y+(.0 if j else v),x-.006,y+v))
            hair.append(line(x-.006,y+v,x+.007,y+v))
            hair.append(line(x+.007,y+v,x+.105,y))
            hair.append(line(x+.105,y,x+.139,y-.28*v))
        for v in (-.105,.0,.105):
            lines.append(line(x+v,y-.0025,x+v,y+.0025))
            hair.append(arc(x+v,y,.00149))
    x,y=-.109,-.111
    for r in (.058,.062,.037,.011):
        lines.append(arc(x,y,r))
    for j in range(72):
        a=tau*j/72.
        r=.051 if j%6==0 else .057
        hair.append(line(x+r*cos(a),y+r*sin(a),x+.062*cos(a),y+.062*sin(a)))
    for k in range(5):
        a = tau*k/5. - .18
        hair.append(arc(x+.036*cos(a),y+.036*sin(a),.021))
    for k in range(14):
        hair.append(line(.111+.012*k,-.028,.113+.012*k,-.03))
    strokes("Optical studies • pen",lines,.000381,ink,p)
    strokes("Optical studies • rule",hair,.000178,ink,p)


def scroll(parent, mat, pos, length, radius, roll):
    root = s.obj("Letter • roll",parent=parent)
    root.location = pos
    root.rotation_euler.z = roll
    u = np.linspace(-1.,1.,43)
    coords = []
    for j,t in enumerate(np.linspace(0.,1.,117)):
        a = -.5*pi - 3.56*tau*(1.-t)
        r = (.379+.621*t)*radius
        coords.append([(q*length*.5+.0015*sin(11.*t),r*cos(a),
                        radius+r*sin(a)+.00083*sin(6.73*q+2.9*t)*(.9-t)) for q in u])
    leaf = s.grid("Wrapped parchment",np.asarray(coords),mat,parent=root)
    sheet = leaf.modifiers.new("Wrapped edge",'SOLIDIFY')
    sheet.thickness = .000691


def vellum(room):
    diagram(room)
    sheet = s.obj("Map", parent=room.root)
    sheet.location = (-.488,.019,DESK_Z)
    sheet.rotation_euler.z=.146
    _sheet(sheet,room.paper,-.128,.14,-.228,.157,9)
    scroll(room.root, room.paper,(-.465,.147,DESK_Z),.275,.033,.137)
    scroll(room.root, room.paper,(-.731,-.181,DESK_Z),.192,.024,-.424)
    scroll(room.root, room.paper,(.461,.182,DESK_Z),.291,.027,-.233)


def library(room):
    room.bindings = [hide("Binding • calf",tone) for tone in
                     ((.043,.013,.009),(.093,.026,.013),(.115,.046,.015),(.182,.077,.02),
                      (.053,.043,.021),(.066,.084,.063),(.067,.021,.011))]
    room.page_block,bs,_=s.pigment("Vellum • fore edge",(.426,.274,.125),rough=.783)
    room.cork = hide("Stopper • cork",(.237,.154,.067))
    room.bottles = []
    for col in ((.584,.743,.692),(.532,.287,.12),(.216,.284,.163),(.652,.696,.746)):
        m,bs,p = s.pigment("Phial • potash glass",col,rough=.085)
        s.feed(m,bs,'IOR',1.47)
        s.feed(m,bs,'Transmission Weight', .819)
        s.bump(m,bs,s.noise(m,p,67.,3.,.527,.23),.000137,.26)
        room.bottles.append(m)

    def books(x,y,z,count,scale):
        rng = room.rng
        for k in range(count):
            w = rng.uniform(.034,.067)*scale
            h = rng.uniform(.189,.298)*scale
            d = rng.uniform(.148,.208)*scale
            o=s.obj("Codex • binding",parent=room.root)
            o.location=(x+w*.5,y+rng.uniform(-.028,.028),z)
            o.rotation_euler.z = rng.uniform(-.052,.052)
            angle=.0 if k<count-1 else rng.uniform(.154,.282)
            o.rotation_euler.y = angle
            o.location.z += .5*w*sin(angle)
            dye = rng.choice(room.bindings)
            c.box("Sewn leaves",(0.,.0,h*.5),(w-.009,d-.011,h-.006),room.page_block,o,.0016)
            for sign in (-1,1):
                c.box("Board",(sign*(w-.005)*.5,.0,h*.5),(.0049,d,h),dye,o,.00067)
            c.box("Spine",(0.,-.493*d,h*.5),(w,.014,h),dye,o,.00392)
            for j in (.051,.22,.73,.876,.952):
                c.box("Raised band",(0.,-.527*d,h*j),(w+.0003,.0098,.0034),room.brass if j in (.22,.73) and k%3 else dye,o,.000791)
            x+=w+.004
    for args in ((-.436,1.809,.789,7,.93),(.063,1.821,1.234,6,1.),(-.484,1.808,1.664,9,1.16),
                 (.973,1.793,.789,6,1.02),(1.411,1.785,1.234,7,1.037),(1.062,1.81,1.664,6,.95),
                 (-1.976,1.814,1.664,8,1.04),(-1.449,1.807,1.234,6,.896)):
        books(*args)
    for args in ((.42,1.841,.789,.333,.036,-.12),
                 (.341,1.824,1.664,.364,.047,-.037)):
        x,y,z,l,r,a=args
        scroll(room.root,room.paper,(x,y,z),l,r,a)
        scroll(room.root,room.paper,(x,y-.107,z),l*.84,r*.72,-a)

    for x,y,z,count in ((-2.236,1.869,.789,5),(-2.106,1.827,1.234,4),(-1.396,1.864,1.664,3),
                        (-.55,1.834,2.123,4),(.281,1.823,2.123,2),(.968,1.843,1.234,3),(1.51,1.866,.789,2)):
        for j in range(count):
            r=room.rng.uniform(.028,.051)
            height=room.rng.uniform(2.88,5.48)*r
            bottle(room,(x+j*.128,y+room.rng.uniform(-.058,.036),z),r,height,j)
    room.secondary=build_candle((-1.262,1.59,.789))
    room.secondary.root.scale=(.77,)*3
    room.secondary.root.parent=room.root


def bottle(room,pos,r,h,k):
    parent = s.obj("Reagent",parent=room.root)
    parent.location = pos
    form = [(0.,.001),(.0,.791),(.015,.916),(.061,.991),(.489,1.),
            (.558,.989),(.613,.934),(.666,.792),(.725,.49),(.748,.387),
            (.811,.36),(.926,.36),(.939,.425),(.967,.427),(.982,.402),
            (.982,.216),(.964,.207),(.884,.199),(.873,.001)]
    c.lathe("Glass • blown flask",[(a*h,b*r) for a,b in form],room.bottles[k%4],parent,36)
    c.rod("Cork",(.0,.0,.954*h),(.0,.0,1.053*h),r*.236,room.cork,parent,r*.285,16)
    return parent
