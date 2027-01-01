"""カラックの船尾楼の手前。甲板の舷弧と両側の梯子、灯具の取付面。"""
import math

from mathutils import Vector

import craft as c
from sea import transom
import stage as s
from bench.lantern import build_lantern

LAMP = Vector((-8.14, -.64, 4.67))


def floor(x):
    return 3.37-.149*(x+5.9)


def brine(material):
    """濡れた板の水膜。舷弧に沿って流れ、乾いた木目とまだらに隣り合う。"""
    bs=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p=s.node(material,'TexCoord').outputs['Object']
    stretch=s.vec(material,'MULTIPLY',p,(2.1,9.5,5.2))
    water=s.noise(material,stretch,1.76,5.,.61,.29)
    spray=s.noise(material,p,54.,3.,.67,.18)
    wet=s.mathnode(material,'MULTIPLY_ADD',water,.838,s.mathnode(material,'MULTIPLY',spray,.162))
    mask=s.ramp(material,wet,[(.337,(.0,)*3),(.451,(.086,)*3),(.517,(.59,)*3),
                             (.537,(.958,)*3),(.697,(1.,)*3)])
    s.feed(material,bs,'Coat Weight',s.mathnode(material,'MULTIPLY_ADD',mask,.672,.183))
    s.feed(material,bs,'Coat Roughness',s.mathnode(material,'MULTIPLY_ADD',mask,-.211,.301))
    tone=bs.inputs['Base Color'].links[0].from_socket
    s.feed(material,bs,'Base Color',s.vec(material,'MULTIPLY',tone,
                      s.mathnode(material,'MULTIPLY_ADD',mask,-.332,1.061)))
    grain=s.node(material,'Bump')
    s.feed(material,grain,'Distance',.00076)
    s.feed(material,grain,'Strength',.653)
    s.feed(material,grain,'Height',s.mathnode(material,'MULTIPLY_ADD',water,.61,
                                   s.mathnode(material,'MULTIPLY',spray,.39)))
    s.feed(material,bs,'Coat Normal',grain.outputs[0])


def oak(root):
    plank = c.wood("Wet elm • planks",wet=.79,dark=.44)
    brine(plank)
    rail = c.wood("Oak • handrail",axis=1,wet=.58,dark=.53)
    post = c.wood("Oak • stanchion",axis=2,wet=.47,dark=.466)
    iron = c.aging("Iron • salt",dark=.12,rough=.47)
    for i in range(-13,14):
        y = i*.228
        start = -9.82+.35*max(0.,abs(y)-2.05)
        end = -3.63
        split = -6.47+.95*math.sin(47.1*i)
        for a,b in ((start,split),(split,end)):
            x = (a+b)/2.
            board = c.box("Quarterdeck • plank",(x,y,floor(x)-.032),
                          ((b-a)*math.hypot(1.,.149)-.006,.224,.064),plank,root,.003)
            board.rotation_euler.y=math.atan(.149)
            for t in (a+.061,b-.061):
                c.rod("Trunnel",(t,y-.034,floor(t)-.007),(t,y-.034,floor(t)+.0016),
                      .0165,iron,root,sides=9)
    # 甲板高と同じ面から立てる低い手摺。灯を実寸で置く幅だけ中央の天端を広げる。
    x = LAMP.x
    z = LAMP.z
    dz = z-floor(x)
    c.box("Lantern rail • crown",(x,0.,z-.064),(.236,3.58,.112),rail,root,.009)
    c.box("Lantern rail • shelf",(x,LAMP.y,z-.012),(.265,.38,.024),iron,root,.004)
    c.box("Lantern rail • heel",(x,0.,floor(x)+.071),(.162,3.59,.12),rail,root,.007)
    for i in range(-6,7):
        y = .282*i
        if abs(i)==6:
            c.box("Quarterdeck • rail post",(x,y,z-.47),(.19,.191,.99),post,root,.01)
            c.box("Quarterdeck • rail cap",(x,y,z+.048),(.214,.214,.047),rail,root,.01)
        else:
            profile = [(0.,.06),(.071,.063),(.114,.074),(.135,.063),(.151,.05),
                       (.224,.039),(.323,.043),(.418,.071),(.485,.08),(.55,.067),
                       (.576,.052),(.606,.058),(.634,.064),(.662,.058),(dz-.102,.051)]
            p = c.lathe("Baluster",profile,post,root,20,False)
            p.location = (x,y,floor(x)+.031)
    # 高い船尾楼に続く二本の階段。傾いた縦桁に踏板を渡す。
    for side in (-1.,1.):
        y = side*2.19
        for j in range(12):
            p = Vector((-8.054-.237*j,y,3.823+.258*j))
            c.box("Stern stair • tread",p,(.311,.79,.073),plank,root,.006)
        for offset in (-.367,.367):
            c.rod("Stern stair • stringer",(-7.93,y+offset,3.58),(-10.87,y+offset,6.74),.083,post,root)
    return plank,rail,post,iron


def build(root):
    from sea import fittings
    fittings.build(root,*oak(root))
    gallery(root)
    lamp = build_lantern()
    from sea.moonlight import receiver
    wet = receiver("Lantern • wet rail",[obj for obj in root.children if obj.name.startswith(
            ("Lantern rail","Quarterdeck","Baluster","Stern stair","Mooring"))])
    shine = s.light("Lantern • oily reflection","POINT",(1.,.481,.157),6.4,(.0,.0,.155),(.0,.0,.0))
    shine.parent = lamp.root
    shine.light_linking.receiver_collection = wet
    shine.data.shadow_soft_size = .087
    shine.visible_transmission = False
    lamp.shine = shine
    lamp.root.parent = root
    lamp.root.location = LAMP
    lamp.root.rotation_euler.z = math.pi*.5
    # 甲板は月明かり。低く配置した灯具のほかには暖色光源を置かない。
    fill = s.light("Deck • sky gap","AREA",(.559,.745,1.),237.,(-2.9,-2.4,8.55),
                   (-6.,-.72,4.496),(4.7,3.6))
    fill.parent = root
    fill.visible_glossy = False
    return lamp


def gallery(root):
    # 回廊の大半に空を映し、船尾側の数枚だけを船室の霞んだ暖色にする。
    from sea.beacon import cabin,screen
    glow = cabin()
    wood = c.wood("Gallery • tarred oak",axis=1,dark=.73,wet=.52)
    bronze = c.aging("Gallery • patina",dark=.611,rough=.41)
    near = c.wood("Gallery • moulding",axis=0,dark=1.18,wet=.6)
    glass,bs,p = s.pigment("Bottle glass",(.013,.037,.041),.35,.18)
    waviness = s.noise(glass,p,6.1,4.,.58)
    s.bump(glass,bs,waviness,.018,.33)
    s.feed(glass,bs,"Coat Weight",.56)
    s.feed(glass,bs,"Emission Color",(.041,.082,.114,1.))
    s.feed(glass,bs,"Emission Strength",s.mathnode(glass,"MULTIPLY_ADD",waviness,.51,.11))
    dark,_,_ = s.pigment("Cabin • shadow",(.012,.008,.005),0.,.65)
    stern = s.obj("Poop • stern gallery",parent=root)
    stern.location = (-15.11,0.,5.89)
    def wall(parent,span,n):
        c.box("Cabin • backing",(.025,.0,.0),(.21,span,1.77),dark,parent,.01)
        for i in range(n):
            w = span/n
            y = (.5+i-.5*n)*w
            transom.arch(parent,w,y,wood,bronze,dark)
            lit = (parent==stern and i in (2,3)) or (parent!=stern and i==0 and parent.location.y>0.)
            c.box("Stern light • pane",(-.132,y,.224),(.058,w*.82,.926),glow if lit else glass,parent,.012)
            c.box("Stern light • mullion",(-.179,y,.224),(.061,.046,.917),wood,parent,.007)
            for z in (.025,.37):
                c.box("Transom",(-.182,y,z),(.064,.83*w,.048),wood,parent,.007)
            c.box("Half shutter",(-.187,y,-.475),(.131,.867*w,.362),wood,parent,.015)
            for a in (-.5,.5):
                c.box("Carved jamb",(-.179,y+.927*a*w,-.054),(.156,w*.071,1.61),near,parent,.009)
        transom.eaves(parent,span,n,near,bronze)
        for z in (.824,-.31,-.83):
            c.box("Gallery • stringer",(-.166,.0,z),(.246,span+.16,.148),wood,parent,.013)
            c.box("Gallery • inlay",(-.299,.0,z+.025),(.024,span+.16,.035),bronze,parent,.005)
    wall(stern,4.89,7)
    for k in (-1,1):
        side = s.obj("Gallery • quarter",parent=root)
        side.location = (-13.205,k*2.461,5.893)
        side.rotation_euler.z = -k*math.pi*.5 + k*.039
        wall(side,3.947,5)
    transom.crown(stern,near,bronze)
    screen(root,wood,near,bronze)
