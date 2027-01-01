"""灯に向き直る甲板と舷側の艤装。各種ロープは甲板に結んだ端まで張る。"""
import math

import numpy as np
from mathutils import Vector

import craft as c
import rigging
import stage as s
from sea.deck import floor,LAMP

TAU = math.tau
UP = Vector((.0,.0,1.))


def wind(root,a,b,r,mat,turns=5):
    """索を引き締めた端。主に舷側のビレイピンに使う。"""
    start,stop = Vector(a),Vector(b)
    axis = (stop-start).normalized()
    side = axis.cross(Vector((1.,0.,0.))).normalized()
    edge = side.cross(axis)
    pts = []
    for z in np.linspace(0.,1.,int(18*turns)+1):
        phase = z*turns*TAU
        pts.append(start.lerp(stop,z)+r*(math.cos(phase)*side+math.sin(phase)*edge))
    c.thread("Mooring • seize",pts,.0125,mat,root,1)


def turn(root,point,heading,line,slack=.56,count=5):
    """桁の端で下げた綱は巻きの長さと風向きに合わせて振れる。"""
    w = s.obj("Belaying • bight",parent=root)
    w.rotation_euler.z = heading
    w.location = point
    turns = np.linspace(0.,TAU,count*22,endpoint=False)*count
    pts=[]
    for j,t in enumerate(turns):
        a = j/len(turns)
        x = (.061+.014*math.cos(t*.96))*math.sin(t)
        y = .133*a-.034*math.cos(t)-.028*math.sin(.91*t)
        z = .012-(.49-.49*math.cos(t))*(slack+.067*a)+.007*math.sin(1.721*t)
        pts.append((x,y,z))
    c.thread("Mooring • coil",pts,.0149,line,w)
    for height in range(3):
        path = [(.076*math.cos(t),.064+.076*math.sin(t),-.067+.03*height)
                for t in np.linspace(0.,TAU,30,endpoint=False)]
        c.thread("Mooring • serving",path,.0145,line,w,2,True)


def pinrail(root,wood,post,iron,line,side):
    # 桁から伸びた動索を舷の内側で止め、余りを下げる。
    rail = s.obj("Pin rail • wing",parent=root)
    rail.location = (-5.935,side*2.654,floor(-5.935))
    rail.rotation_euler.y = math.atan(.149)
    c.box("Pinrail • stock",(0.,0.,.662),(2.83,.292,.121),wood,rail,.012)
    c.box("Pinrail • waterway",(0.,side*.263,.093),(3.114,.423,.178),wood,rail,.012)
    for j in (-1.,0.,1.):
        x = 1.179*j
        c.box("Pinrail • knee",(x,side*.082,.389),(.184,.232,.827),post,rail,.009)
        c.box("Pinrail • collar",(x,side*.082,.772),(.196,.242,.044),iron,rail,.007)
        c.rod("Pinrail • bolt",(x,-side*.053,.56),(x,side*.171,.56),.045,iron,rail)
    profile = [(-.22,.001),(-.22,.018),(-.194,.026),(-.028,.026),
               (.0,.042),(.023,.042),(.043,.032),(.092,.035),(.172,.046),(.186,.04),(.208,.002)]
    for j in (-4,-3,-2,-1,1,2,3,4):
        x = j*.287
        c.lathe("Pinrail • pin",profile,post,rail,16,False).location=(x,-side*.066,.721)
        if j in (-4,-1,2,3):
            turn(rail,(x,-side*.119,.773),0. if side<0. else math.pi,line,.411+.13*math.cos(j*.64))
            wind(rail,(x,-side*.066,.721),(x,-side*.066,.797),.046,line,3)


def hatch(root,wood,post,iron):
    sill = s.obj("Grate • hatch",parent=root)
    x = -6.715
    sill.location = (x,.407,floor(x)+.031)
    sill.rotation_euler.y = math.atan(.149)
    black = s.pigment("Hold below",(.00135,.0018,.002),rough=.93)[0]
    c.box("Hatch • depth",(0.,0.,-.023),(1.012,1.618,.01),black,sill)
    for k in (-1.,1.):
        c.box("Hatch • lip",(0.,k*.821,.032),(1.044,.068,.105),wood,sill,.005)
        c.box("Hatch • coaming",(k*.55,.0,.032),(.089,1.712,.105),post,sill,.005)
        for j in (-1.,1.):
            c.box("Hatch • plate",(k*.549,j*.778,.084),(.091,.14,.007),iron,sill,.001)
            c.rod("Hatch • rivet",(k*.549,j*.762,.082),(k*.549,j*.762,.092),.012,iron,sill)
    for i in range(-9,10):
        c.box("Hatch • rung",(.0,.081*i,.03),(1.03,.023,.065),wood,sill,.002)
    for j in range(-5,6):
        c.box("Hatch • light",(.083*j,.0,.033),(.022,1.58,.062),post,sill,.002)


def cask(root,x,y,size,wood,iron):
    barrel = s.obj("Barrel • oak",parent=root)
    barrel.location = (x,y,floor(x)+.011)
    barrel.scale = (size,)*3
    barrel.rotation_euler.y = math.atan(.149)
    c.lathe("Barrel • staves",[(.0,.219),(.019,.222),(.176,.259),(.345,.268),
        (.56,.244),(.647,.222),(.666,.221),(.666,.191),(.627,.191),(.627,.003)],wood,barrel,24,False)
    for z,r in ((.033,.229),(.172,.262),(.507,.258),(.611,.233)):
        c.lathe("Barrel • band",[(z,r-.006),(z,r+.007),(z+.036,r+.007),(z+.036,r-.009)],iron,barrel,32)


def waist(root,wood,rail,black,iron):
    """主檣の基部から前甲板へ続く船床。船体の反りに合わせ、中央の開口は残す。"""
    heights=(2.845,2.813,2.783,2.756,2.732,2.704,2.679,2.662,
             2.648,2.634,2.619,2.605,2.594,2.586,2.583,2.583)

    def level(x,y):
        u=(x+3.5)*2.
        i=max(0,min(len(heights)-2,math.floor(u)))
        return heights[i]+(u-i)*(heights[i+1]-heights[i])+.03-.00239*y*y
    for j in range(-16,17):
        y=j*.211
        cut=.34+.543*math.sin(3.76*j)
        spans=((-3.629,-2.413),(.242,3.779)) if abs(j)<5 else ((-3.629,cut),(cut,3.779))
        for a,b in spans:
            centre=(a+b)*.5
            n=math.ceil((b-a)*3.)+1
            edges=[]
            faces=[(0,3,2,1)]
            for i,x in enumerate(np.linspace(a+.004,b-.004,n)):
                for h,z in ((-.101,-.055),(.101,-.055),(.101,.0),(-.101,.0)):
                    edges.append((x-centre,h,z+level(x,y+h)))
                if i:
                    for k in range(4):
                        base=(i-1)*4
                        l=base+(k+1)%4
                        faces.append((base+k,l,l+4,base+k+4))
            faces.append(tuple(range(len(edges)-4,len(edges))))
            plank=c.mesh("Waist • elm strake",edges,faces,wood,root,.0034)
            plank.location=(centre,y,0.)
            for x in (a+.048,b-.048):
                h=level(x,y)
                c.rod("Waist • trenail",(x,y,h-.014),(x,y,h+.0013),.015,black,root,sides=9)
    # 主檣根元の楔締めと、横木を組んで落下を防ぐ明かり取り。
    c.box("Partners • elm",(-2.18,0.,2.834),(.914,1.629,.116),rail,root,.019)
    collar=c.lathe("Partners • mast collar",[(0.,.305),(0.,.433),(.027,.463),
                 (.066,.443),(.143,.381),(.155,.321)],black,root,52)
    collar.location=(-2.188,0.,2.89)
    for j in range(9):
        t=j*TAU/9.
        x,y=-2.188+.374*math.cos(t),.374*math.sin(t)
        c.rod("Partners • dog",(x,y,2.961),(x,y,3.017),.0214,iron,root,sides=8)
    grate=s.obj("Waist • grating",parent=root)
    grate.location=(-.828,0.,2.767)
    grate.rotation_euler.y=.041
    for side in (-1.,1.):
        c.box("Grate • rim",(.859*side,0.,.013),(.103,1.681,.103),rail,grate,.01)
        c.box("Grate • rim",(0.,.792*side,.013),(1.717,.097,.103),wood,grate,.01)
    for j in range(-6,7):
        c.box("Grate • batten",(j*.124,0.,.004),(.041,1.516,.053),rail,grate,.004)
        c.box("Grate • rib",(0.,j*.115,-.031),(1.644,.036,.046),wood,grate,.004)


def deckline(root,wood,iron,line):
    for side in (-1.,1.):
        x = -8.053
        y0 = side*1.808
        y1 = side*2.571
        for y in (y0,y1):
            for j in (0,4,8,11):
                at = Vector((x-.237*j,y,3.834+.258*j))
                c.rod("Stern stair • newel",at,at+UP*.723,.057,wood,root,.041,16)
                c.rod("Stern stair • step iron",at+UP*.112,at+UP*.161,.063,iron,root)
                if j==0:
                    c.lathe("Stern stair • finial",[(.686,.052),(.723,.067),(.771,.042),(.802,.002)],wood,
                            root,18,False).location=at
            c.rod("Stern stair • rail",(x,y,4.512),(x-.237*11,y,4.512+.258*11),.061,wood,root)
        turn(root,(LAMP.x+.087,side*1.087,LAMP.z),-math.pi/2.,line,.627,6)
        for j in range(5):
            y = side*1.067+.032*(j-2)
            pts=[(LAMP.x+.128*math.sin(t),y,LAMP.z-.072+.093*math.cos(t))
                 for t in np.linspace(0.,TAU,24,endpoint=False)]
            c.thread("Mooring • taffrail",pts,.0153,line,root,2,True)


def hawser(root,side,twine):
    """床に渦巻きで積んだ三つ撚り。外周で折り返し、上段の端へ一本で続く。"""
    t = np.linspace(0.,14.7,3780)
    turn = math.pi*2.*t
    step = np.clip(t/4.9,.0,3.)
    k = np.minimum(2,np.floor(step))
    radial = np.where(k==1.,k+1.-step,step-k)
    radius = .105+.188*radial+.0031*np.sin(1.74*turn)+.0042*np.cos(.74*turn)
    x = -7.628+radius*np.cos(turn)
    y = side*(.967+radius*np.sin(turn))
    layer = np.clip((step-.963)*14.,0.,1.)+np.clip((step-1.963)*14.,0.,1.)
    z = floor(x)+.018+.034*layer+.0013*np.cos(.371*turn)
    axis = np.stack((x,y,z),axis=1)
    delta = np.gradient(axis,axis=0)
    length = np.linalg.norm(delta,axis=1)
    direction = delta/length[:,None]
    across = np.cross(direction,(0.,0.,1.))
    across /= np.linalg.norm(across,axis=1,keepdims=True)
    top = np.cross(across,direction)
    advance = np.cumsum(length)*TAU/.121
    for i,line in enumerate(twine):
        heading = advance+i*TAU/3.
        strand = axis+.00949*(np.cos(heading)[:,None]*across+np.sin(heading)[:,None]*top)
        cord = c.thread("Mooring • hawser",strand,.00867,line,root,1)
        cord.data.use_fill_caps = True


def build(root,wood,rail,post,iron):
    line = rigging.hemp(.472,True)
    for timber in (wood,rail,post):
        wet_plank(timber)
    black = c.wood("Quarterdeck • pitch",1,wet=.61,dark=.41)
    twine = [rigging.hemp(tone,True) for tone in (.734,.487,.863)]
    for material in twine:
        bs = next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        s.feed(material,bs,"Sheen Weight",.083)
        s.feed(material,bs,"Sheen Tint",(.872,.639,.443,1.))
        s.feed(material,bs,"Specular IOR Level",.219)
    for side in (-1.,1.):
        pinrail(root,wood,post,iron,line,side)
        cask(root,-7.538,side*2.124,.894,post,iron)
        cask(root,-4.087,side*2.302,1.14,post,iron)
        for y in (2.47,1.87):
            at = Vector((-3.617,side*y,2.909))
            c.box("Quarterdeck • step support",at,(.119,.136,.417),post,root,.008)
            c.rod("Quarterdeck • post",at+UP*.184,at+UP*.843,.092,post,root,.085)
            wind(root,at+UP*.679,at+UP*.81,.097,line)
        # 両舷の濡れた船縁を既存の曲率へ合わせて補強。
        edge = [(x,side*y,z) for x,y,z in [(-2.,3.507,3.531),(-4.,3.491,3.688),(-5.9,3.329,3.882),
                    (-6.481,3.282,3.958),(-6.743,3.264,4.425),(-7.031,3.17,4.733),
                    (-8.24,2.97,4.952),(-9.434,2.742,5.211)]]
        c.thread("Mooring • rail",edge,.089,wood,root,3)
        for j,p in enumerate(edge[1:-1]):
            a = Vector((p[0],p[1]-side*.104,p[2]))
            c.box("Mooring • strut",a-UP*.362,(.13,.111,.751),post,root,.008)
        hawser(root,side,twine)
    deckline(root,wood,iron,line)
    hatch(root,wood,rail,iron)
    waist(root,wood,rail,black,iron)
    # 取替えた板の小口と一段下の船床を、内側と同じかんぬきで渡す。
    c.box("Quarterdeck • sill",(-3.687,0.,2.928),(.211,6.118,.199),black,root,.008)
    c.box("Quarterdeck • tread",(-3.479,0.,2.925),(.292,3.63,.079),rail,root,.01)
    c.box("Quarterdeck • combing",(-3.513,0.,2.876),(.223,3.63,.092),black,root,.01)
    c.rod("Quarterdeck • mast rope",(-9.783,0.,3.628),(-9.807,0.,4.01),.292,post,root,.269)
    wind(root,(-9.801,0.,3.925),(-9.821,0.,4.147),.281,line,8)


def wet_plank(mat):
    """板ごとに吸水が異なる。継ぎ目近くに残る水と乾いた部分を同じ細い傷で区切る。"""
    bs = next(k for k in mat.node_tree.nodes if k.type=="BSDF_PRINCIPLED")
    co = s.node(mat,"TexCoord").outputs["Object"]
    kind = s.node(mat,"ObjectInfo").outputs["Random"]
    edge = s.vec(mat,"MULTIPLY",co,(.991,2.981,.83))
    worn = s.noise(mat,edge,4.39,5.2,.644,.46)
    crack = s.noise(mat,s.vec(mat,"MULTIPLY",co,(3.89,47.2,31.4)),2.03,4.5,.61,.19)
    def mad(x,a,b):
        return s.mathnode(mat,"MULTIPLY_ADD",x,a,b)
    dye = mad(kind,.344,mad(crack,.245,.703))
    color = bs.inputs["Base Color"].links[0].from_socket
    s.feed(mat,bs,"Base Color",s.vec(mat,"MULTIPLY",s.vec(mat,"MULTIPLY",color,dye),(.763,.828,.928)))
    moist = mad(worn,.67,mad(crack,.15,mad(kind,.18,0.)))
    strength = s.ramp(mat,moist,[(.165,(.01,)*3),(.363,(.012,)*3),(.47,(.076,)*3),
                                 (.504,(.41,)*3),(.519,(.851,)*3),(.726,(.95,)*3)])
    s.feed(mat,bs,"Coat Weight",strength)
    s.feed(mat,bs,"Coat Roughness",mad(strength,-.172,mad(crack,.094,.227)))
    s.feed(mat,bs,"Coat Normal",bs.inputs["Normal"].links[0].from_socket)
    s.feed(mat,bs,"Roughness",mad(strength,-.279,mad(crack,.18,.411)))
