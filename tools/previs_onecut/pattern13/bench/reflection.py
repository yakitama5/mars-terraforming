"""燭台の風防。磨いた内面を使い、一本の蝋燭を直視と反射・屈折の二つの経路で見る。"""
from math import cos,sin,pi

from mathutils import Matrix,Vector
import craft as c
import stage as s
from bench.candle import CANDLE,LIGHT

# 燭芯と、平面反射だけでできる虚像の位置差から面の向きと位置を決める。
# 左の小像だけを鏡で返し、右で拡大を続ける炎は同じ芯から直接ガラスへ送る。
SHIFT=Vector((-.0625,.059,.0016))
NORMAL=SHIFT.normalized()
TANGENT=NORMAL.cross(Vector((0.,0.,1.))).normalized()
UP=TANGENT.cross(NORMAL)
CENTRE=LIGHT+.5*SHIFT-.0329*TANGENT+.0021*UP
BASIS=Matrix((TANGENT,NORMAL,UP)).transposed()
HALF_WIDTH=.01875
HALF_HEIGHT=.0334


def diagram():
    return dict(centre=list(CENTRE),normal=list(-NORMAL),u=list(TANGENT),v=list(UP),
                width=2.*HALF_WIDTH,height=2.*HALF_HEIGHT)


def windbreak(candle):
    root=s.obj("Candle • silvered draught guard",parent=candle.root)
    root.location=CENTRE-CANDLE
    root.rotation_mode='QUATERNION'
    root.rotation_quaternion=BASIS.to_quaternion()
    brass=c.aging("Draught guard • beaten brass",.569,.319)
    tin,bs,p=s.pigment("Draught guard • burnished tin",(.516,.472,.381),metal=.966,rough=.022)
    polish=s.noise(tin,p,271.,3.,.56,.16)
    s.feed(tin,bs,'Roughness',s.mathnode(tin,'MULTIPLY_ADD',polish,.023,.008))
    s.bump(tin,bs,polish,.000025,.086)
    # 単独の火に見えないよう、反射する面を囲む象嵌とフレームの断面にも照りを返す。
    rim,rbs,_=s.pigment("Guard • rolled rim",(.348,.216,.081),metal=.857,rough=.274)
    s.feed(rim,rbs,'Emission Color',(.062,.029,.008,1.))
    s.feed(rim,rbs,'Emission Strength',.579)
    for sign in (-1.,1.):
        c.rod("Guard • rolled border",(.01894*sign,-.00021,-.0336),
              (.01894*sign,-.00021,.0336),.00045,rim,root,sides=18)
    c.box("Guard • return",(.0,.0023,.0),(.0412,.0031,.0706),brass,root,.00137)
    c.box("Guard • flat polished face",(.0,.00061,.0),
          (2.*HALF_WIDTH+.0006,.00122,2.*HALF_HEIGHT+.0006),tin,root,.0003)
    for side in (-1.,1.):
        x=.01975*side
        c.rod("Guard • turned bead",(x,.0,-.0336),(x,.0,.0336),.00075,brass,root)
        c.rod("Guard • edge fillet",(.01901*side,-.00024,-.0336),
              (.01901*side,-.00024,.0336),.00031,brass,root)
        for z in (.0317,.013,-.013,-.0317):
            c.rod("Guard • driven stud",(x,.0015,z),(x,-.00129,z),.00111,brass,root,.00079)
        # 鍛金の曲げ縁に細い渦巻を留め、正面から見ても板の支持点を残す。
        scroll=[]
        for j in range(49):
            a=j*pi/32
            r=.0036-.00149*a/pi
            scroll.append((side*(.0121+r*cos(a)),.00049,.0365+r*sin(a)))
        c.thread("Guard • scroll",scroll,.00054,brass,root,3)
        c.rod("Guard • rivet",(.0121*side,.00129,.0365),(.0121*side,-.00044,.0365),
              .00131,brass,root,.00083)
    for z in (.03415,-.03415):
        c.rod("Guard • bead",(-.0198,.0004,z),(.0198,.0004,z),.00082,brass,root)
    c.thread("Guard • crown",[(.0182*cos(a*pi/40),.001,.034+.0055*sin(a*pi/40))
                             for a in range(41)],.00071,brass,root)
    c.rod("Guard • crest",(0.,.001,.034),(0.,.001,.0397),.00179,brass,root,.00104)
    # 風防の柄は燭台の口金から出し、ほぞを火の反対側へ傾ける。
    top=CENTRE-CANDLE+BASIS@Vector((.0,.002,-.031))
    foot=Vector((top.x,top.y,.199))
    start=Vector((-.0137,-.001,.199))
    handle=[start,foot]
    # 根元は燭台の口金と一体。柄に珠縁を挽く。
    mount=start.lerp(foot,.217)
    c.rod("Guard • mortise",start,mount,.0048,brass,candle.root,.00279)
    for u in (.17,.236,.705,.77):
        c.rod("Guard • ferrule",start.lerp(foot,u),start.lerp(foot,u+.033),
              .00321,brass,candle.root,.00314)
    for j in range(1,15):
        a=j*pi/28.
        handle.append(foot+Vector((-.005*sin(a),.0,.005*(1.-cos(a)))))
    handle.append(top)
    c.thread("Guard • handle",handle,.00211,brass,candle.root,3)
    c.rod("Guard • collet",top-Vector((.0,.0,.011)),top,.0031,brass,candle.root)
    return root
