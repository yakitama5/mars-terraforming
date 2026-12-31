"""03。航海用アストロラーベ。円板の正面は局所の XY 面、手前が +Z。"""
import math
import numpy as np
from mathutils import Vector
import stage as s
import craft as c

RADIUS=.147
SUSPENSION=.176
NEAR,FAR=-.084,.11
STAND=.0181
# 照準板は定規に直交する。船上で暗い星を捉えるために孔を長くとる。
SLOT_RISE=Vector((0.,.705,math.sqrt(1.-.705**2)))
SLOT_ORIGIN=Vector((0.,0.,STAND))
HOLE=SLOT_ORIGIN+SLOT_RISE*.0233
THICKNESS=.00192


def medal(parent,name,material,profile,n=144):
    return c.lathe(name,profile,material,parent,n)


def circle(parent,mat,r,z,thick):
    c.thread("Incision",[(r*math.cos(a),r*math.sin(a),z)
                         for a in np.linspace(0.,math.tau,420,endpoint=False)],
             thick,mat,parent,2,True)


def spoke(parent,brass):
    # ベゼルから十字の芯へ連続する凹状の腕。真鍮を残して四つの風抜きを作る。
    def curve(p,a,b,q):
        t=np.linspace(0.,1.,19,endpoint=False)[:,None]
        return (1.-t)**3*p+3.*(1.-t)**2*t*a+3.*t*t*(1.-t)*b+t**3*q
    top=curve([.007,.126],[.042,.12],[.011,.124],[.0076,.058])
    low=curve([.0076,.058],[.007,.041],[.011,.029],[.014,.017])
    side=np.concatenate((top,low))
    loop=np.r_[side,[[.014,.004],[-.014,.004]],side[::-1]*[-1,1]][::-1]
    n=len(loop)
    v=[(x,y,z) for z in (-.0048,.0048) for x,y in loop]
    faces=[list(range(n))[::-1],list(range(n,2*n))]
    for i in range(n):
        a=(i+1)%n
        faces.append((i,a,a+n,i+n))
    for i in range(4):
        part=c.mesh("Wheel • cast arms",v,faces,brass,parent,.00078)
        part.rotation_euler.z=i*math.pi*.5


def engrave(parent,dull,bright):
    # 彫りの奥と片側だけ光を返す肩。5°、10°で長さを変える。
    for inverse,ink in enumerate((dull,bright)):
        verts,faces=[],[]
        def cut(a,b,normal,width):
            v=normal*width
            i=len(verts)
            verts.extend([a,b,b+v,a+v])
            faces.append((i,i+1,i+2,i+3))
        for k in range(360):
            t=k*math.pi/180.
            radial=Vector((math.cos(t),math.sin(t),0.))
            tangent=Vector((-math.sin(t),math.cos(t),0.))
            # 手彫りの肩の摩耗幅だけを変え、刻みの中心角を保つ。
            weight=(.000254 if k%5 else .00039)*(1.+.12*math.sin(k*1.987)+.046*math.sin(k*.196))
            offset=Vector((0.,0.,.006715))+tangent*(.5 if inverse else -.5)*weight
            stop=.1308 if k%10==0 else (.1351 if k%5==0 else .13943+.00023*math.cos(k*1.874))
            cut(radial*stop+offset,radial*.1444+offset,tangent,weight*(.44 if inverse else 1))
            if k%5==0:
                cut(radial*.1236+offset,radial*(.1298 if not k%10 else .1267)+offset,
                    tangent,weight*(.32 if inverse else .91))
        c.mesh("Degree marks",verts,faces,ink,parent)


def wheel(parent,brass,dull,bright):
    # 鋳型から抜いた円輪。面取りと上下の縁を旋盤でさらう。
    medal(parent,"Cast ring",brass,[(-.0059,.146),(-.0051,.147),(.00496,.147),
          (.00624,.1465),(.0067,.14541),(.0067,.12312),(.00619,.12205),(.00542,.12148),
          (.00463,.12128),(-.00471,.12128),(-.0061,.1224),(-.0061,.145)],420)
    for r in (.1235,.12986,.13037,.13946,.14445):
        circle(parent,dull,r,.00669,.000115)
        circle(parent,bright,r-.000216,.006664,.000074)
    engrave(parent,dull,bright)
    spoke(parent,brass)
    medal(parent,"Cast hub",brass,[(-.006,.025),(-.005,.027),(.0056,.027),(.0063,.0266),
        (.007,.0259),(.007,.0232),(.0065,.0228),(.0065,.0218),(.0076,.0211),(.0076,.004),
        (-.006,.004)])
    c.box("Suspension block",(0.,.148,0.),(.014,.012,.0098),brass,parent,.0017)
    c.rod("Pivot",(0.,.15,0.),(0.,.158,0.),.0046,bright,parent)
    profile=[(.0033*math.sin(a),.0173+.0033*math.cos(a)) for a in np.linspace(0,math.tau,24,endpoint=False)]
    medal(parent,"Suspension ring",bright,profile).location=(0.,SUSPENSION,0.)
    # 掴む位置はフレーム外。上の環に短い革紐を二重に掛ける。
    hide=s.pigment("Leather",(.045,.022,.012),.06,.58)[0]
    for side in (-.0023,.0023):
        path=[(side,SUSPENSION+.114,-.0054),(side,SUSPENSION+.021,-.0047)]
        path+=[(side,SUSPENSION+.0169-.0051*math.sin(a),-.0047*math.cos(a)) for a in np.linspace(0.,math.pi,23)]
        path.append((side,SUSPENSION+.119,.0054))
        c.thread("Leather loop",path,.00224,hide,parent,3)


def vane(parent,brass,x):
    # 外側と穴の両方に内壁があり、中心線は厚みの全域で開いている。
    wide=Vector((0.,SLOT_RISE.z,-SLOT_RISE.y))
    def capsule(r,low,high,dx):
        points=[]
        for a in np.linspace(0.,math.tau,68,endpoint=False):
            h=(high if a<math.pi else low)+r*math.sin(a)
            points.append(SLOT_ORIGIN+Vector((x+dx,0.,0.))+wide*(r*math.cos(a))+SLOT_RISE*h)
        return points
    n=68
    h=THICKNESS*.5
    v=capsule(.0092,.005,.034,-h)+capsule(.0092,.005,.034,h)
    v+=capsule(.0055,.0126,.034,h)+capsule(.0055,.0126,.034,-h)
    faces=[]
    for i in range(4):
        for j in range(n):
            a=i*n+j
            b=i*n+(j+1)%n
            faces.append((a,b,(b+n)%(4*n),(a+n)%(4*n)))
    c.mesh("Pinnule • open sight",v,faces,brass,parent,.00031)
    c.box("Vane foot",(x,0.,.0167),(.0086,.0186,.0054),brass,parent,.00068)


def rule(parent,brass,dull,bright):
    edge=[(.144,0.),(.125,.0087),(.021,.0087),(.014,.012),(-.014,.012),
          (-.021,.0087),(-.125,.0087),(-.144,0.),(-.125,-.0087),(-.021,-.0087),
          (-.014,-.012),(.014,-.012),(.021,-.0087),(.125,-.0087)]
    n=len(edge)
    v=[(x,y,z) for z in (.00832,.01514) for x,y in edge]
    f=[list(range(n))[::-1],list(range(n,2*n))]
    for i in range(n):
        a=(i+1)%n
        f.append((i,a,a+n,i+n))
    c.mesh("Alidade",v,f,brass,parent,.00063)
    for side in (-1.,1.):
        x=side*.125
        c.thread("Rule border",[(x,.00728,.01512),(x*1.127,0.,.01512),(x,-.00728,.01512),
                   (.018*side,-.00728,.01512)],.000122,dull,parent)
        c.thread("Scribed axis",[(.018*side,0.,.01513),(.142*side,0.,.01513)],.000112,dull,parent)
        for i in range(39):
            pos=(.022+i*.00264)*side
            c.thread("Rule scale",[(pos,-.00725,.0151),(pos,-.0021 if i%5==0 else -.0049,.0151)],
                     .000137,dull,parent,1)
    for x in (NEAR,FAR):
        vane(parent,bright,x)
    medal(parent,"Collar",brass,[(.015,.0193),(.0158,.0196),(.0167,.0194),(.018,.018),
             (.018,.0146),(.0176,.0139),(.01798,.013),(.019,.0124),(.019,.003),(.015,.003)])
    circle(parent,dull,.014,.018,.000218)
    medal(parent,"Domed pin",bright,[(.0188,.0109),(.0192,.0116),(.0209,.0116),
           (.023,.0103),(.025,.0084),(.0264,.0061),(.027,.003),(.0269,.00001),(.0188,.00001)])
    c.rod("Rivet",(0.,0.,.02693),(0.,0.,.0277),.00157,brass,parent,.0013)


def instrument(name, wheel=False, polish=False):
    """塩分の残る刻みの底と、手で繰り返し拭いた部分を分ける。"""
    m=c.aging(name,.918 if polish else .716,.233 if polish else .323)
    bs=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    p=s.node(m,"TexCoord").outputs["Object"]
    def mad(a,b,c):
        return s.mathnode(m,"MULTIPLY_ADD",a,b,c)
    def prod(a,b):
        return s.mathnode(m,"MULTIPLY",a,b)
    def closest(distance,marks):
        d=1.
        for mark in marks:
            u=s.mathnode(m,"ABSOLUTE",s.mathnode(m,"SUBTRACT",distance,mark))
            d=s.mathnode(m,"MINIMUM",u,d)
        return d
    radius=s.channel(m,"VectorMath",s.vec(m,"MULTIPLY",p,(1.,1.,0.)),port=1,operation="LENGTH")
    film=s.noise(m,p,58.,4.1,.67,.28)
    scale=s.noise(m,p,684.,3.,.55,.18)
    split=s.node(m,"SeparateXYZ")
    s.feed(m,split,0,p)
    y=s.mathnode(m,"ABSOLUTE",split.outputs[1])
    if wheel:
        gap=closest(radius,[.0217,.0267,.1222,.12986,.13946,.14445])
    else:
        gap=closest(y,[.0001,.00718])
        gap=s.mathnode(m,"MINIMUM",gap,closest(radius,[.011,.013,.0181]))
    pocket=mad(gap,-391.,1.)
    shade=s.mathnode(m,'MAXIMUM',0.,pocket)
    dirt=mad(film,.704,mad(scale,.289,prod(shade,.311)))
    # 青緑は粉状の細かい斑点に限り、動く反射は黄色い地金の上を通す。
    worn=s.ramp(m,dirt,[(.19,(1.,.993,.982)),(.48,(.978,.946,.864)),
                (.596,(.718,.723,.687)),(.707,(.343,.348,.321)),(.802,(.195,.313,.371)),
                (.93,(.094,.159,.161))])
    color=bs.inputs['Base Color'].links[0].from_socket
    rough=bs.inputs['Roughness'].links[0].from_socket
    s.feed(m,bs,"Base Color",s.vec(m,"MULTIPLY",color,worn))
    s.feed(m,bs,"Roughness",mad(shade,.111,mad(scale,.075,mad(film,.091,mad(rough,1.,-.091)))))
    return m


def astrolabe(frame,alidade):
    brass=instrument("Cast brass",wheel=True)
    rule_metal=instrument("Alidade • hand polished")
    bright=instrument("Burnished brass",polish=True)
    dull=s.pigment("Niello",(.018,.013,.008),.51,.61)[0]
    wheel(frame,brass,dull,bright)
    rule(alidade,rule_metal,dull,bright)
