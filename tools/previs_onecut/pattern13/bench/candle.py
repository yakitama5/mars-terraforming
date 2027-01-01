"""真鍮の燭台、手巻き蜜蝋と炎。工房の基準座標はメートル。"""
import math
from math import cos, sin

from mathutils import Vector

import craft as c
import stage as s
from bench.combustion import Flame


DESK_Z = .78
CANDLE = Vector((-.24,-.07,DESK_Z))
HEIGHT = .312
WIDTH = .0158
RISE = .044
LIGHT = CANDLE + Vector((0., 0., HEIGHT + RISE*.39))


def honey():
    m, bs, p = s.pigment("Rolled beeswax • tallow and pollen", rough=.46)
    goop = s.noise(m, p, 79., 4., .54, .17)
    speck = s.noise(m, p, 1171., 3., .55, .29)
    base = s.ramp(m, goop, [(.215, (.612,.361,.121)), (.447, (.872,.574,.219)),
                             (.59, (.89,.663,.341)), (.761, (.975,.784,.451))])
    s.feed(m, bs, 'Base Color', base)
    s.feed(m, bs, 'Roughness', s.mathnode(m, 'MULTIPLY_ADD', goop, .43, .154))
    s.feed(m, bs, 'Subsurface Weight', .276)
    s.feed(m, bs, 'Subsurface Scale', .0032)
    s.feed(m, bs, 'Subsurface Radius', (1.,.493,.224))
    s.feed(m, bs, 'Coat Weight', .147)
    s.bump(m, bs, s.mathnode(m,'MULTIPLY_ADD',speck,.43,goop), .000198, .42)
    return m


def _turn(root):
    brass = c.aging("Candlestick • polished foot", .739,.293)
    # 底盤、くびれ、装飾の玉、蝋受けと筒を連続した断面から挽く。
    profile = [(0,.24), (0,63), (.64,65), (2,66), (3.5,66), (4.5,65.5), (5,63.4),
        (6,63.4), (7,62.3), (7.6,59.5), (8.5,58.9), (10,59.2), (12,58.8),
        (13.4,57.4),(14.5,55.2),(15.4,52.1),(15.7,49.8),(16,48.2),(16.8,47.4),
        (17.4,45.6),(17,44.7),(17.8,42.1),(19.8,38.1),(24.6,32.1),(31,26.2),
        (36,22.2),(38,20.6),(38.4,18.4),(40,18.4),(41.7,20.1),(43,20.1),
        (44,19.8),(45,17.3),(49,14.7),(54.7,13.8),(60.2,14.5),(63.4,18.7),
        (68,20.1),(72.7,20.4),(77.1,19.7),(82.8,16.6),(86.1,13.8),(91,12.8),
        (95,13.4),(97,15.1),(98,15.2),(99,14.7),(101,14.7),(111,10.6),
        (116,10.5),(120,11.4),(122.4,14.3),(123,15.9),(124,16.6),(125,16.7),
        (126,13.3),(130.6,13.4),(134,15.6),(136,23.1),(139,32.1),(141.7,36.8),
        (143.1,38.5),(145.3,39.2),(146.4,38.2),(146.2,37.1),(144.7,35.7),(143,32.2),
        (141,27.4),(140,23.7),(139.4,19.2),(139.4,16.4),(142,14.1),(148,12.3),
        (151,12.5),(155.3,14.9),(157.6,19.3),(158.2,22.7),(160,23.4),(162,23.2),
        (163,22.5),(164,21.4),(165,21.4),(166,21.7),(167,22.2),(169,22.2),
        (170,21.8),(171,21.2),(195,21.4),(196,22.3),(198,22.6),(199,22.3),
        (201,22.3),(202,23.8),(204,24.7),(206,24.3),(207,22.9),(207,19.1),(206,18.8),
        (204,18.5),(175,18.5),(171,17.9),(170,.24)]
    c.lathe("Candlestick • brass", [(z*.001,r*.001) for z,r in profile], brass,root,128)


def _wax(root):
    mat = honey()
    r0 = .0183
    n = 128
    verts, faces = [], []
    profile = [(.17,.0001),(.17,r0),(.192,r0),(.213,.018386),(.257,.01879),
               (.289,.018443),(.302,.018975),(.308,.01951),(.312,.01934),
               (.3132,.01879),(.3134,.01756),(.3126,.01649),(.3112,.01532),
               (.309,.01388),(.308,.01278),(.30729,.0115),(.3071,.009),(.307,.0001)]
    for j,(z,r) in enumerate(profile):
        for k in range(n):
            a = math.tau*k/n
            ridge = (.00031*sin(3*a+6*z) + .000197*sin(7*a+11*z) + .000094*cos(19*a+9*z))
            dh = .001063*sin(2*a+.917)+.000781*sin(3*a-.288)+.000221*cos(8*a)
            dh -= .00104*math.exp(6.76*(cos(a+1.217)-1.))
            rr = r+ridge*min(1., r/.006)
            zz = z+dh*max(0.,min(1.,(z-.297)*78.))*min(1.,(r/.016)**4)
            verts.append((rr*cos(a),rr*sin(a),zz))
            if j:
                x,y = j*n+k, j*n+(k+1)%n
                faces.append((x-n,y-n,y,x))
    o = c.mesh("Softened candle • melted crown",verts,faces,mat,root,smooth=True)
    o.modifiers.new("Soft rim",'SUBSURF').render_levels = 1
    for i,(a,l,r) in enumerate(((-2.61,.092,.00226),(-2.14,.024,.00279),
                         (-1.19,.059,.0021),(-.772,.118,.00327),(-.247,.033,.00216),
                         (.761,.071,.00268),(1.94,.119,.00221),(2.418,.037,.00236))):
        verts, faces = [], []
        for j in range(45):
            t = j/44.
            b = a + .031*sin(t*5.1+i*.32)+.047*sin(t*12.3+i*2.2)
            # 上端の小口は蝋の中から出す。露出した管の切り口が黒く映らないようにする。
            z = .3076-.00113*sin(i*1.96) - l*t
            radial = .01828 + .00076*cos(t*8.3+i)-.00196*max(0.,1.-t*12.)
            radial += min(1.,max(0.,(.212-z)*106.))*.00605
            w = r*(.81+.17*sin(17.4*t+.23*i)+.31*math.exp(-t*10.))
            w *= .03+.97*min(1.,t*12.)**.734
            w *= 1. + .72*math.exp(-((t-.946)/.037)**2)
            w *= min(1.,max(.013, (1.-t)*19.))**.43
            for k in range(16):
                theta = k*math.tau/16.
                verts.append((radial*cos(b)+w*cos(theta),radial*sin(b)+w*sin(theta),z))
                if j:
                    x,y = j*16+k, j*16+(k+1)%16
                    faces.append((x-16,x,y,y-16))
        faces.extend((tuple(reversed(range(16))),tuple(range(44*16,45*16))))
        c.mesh("Wax tear",verts,faces,mat,root,smooth=True)
    puddle,bs,p=s.pigment("Molten wax",(.728,.432,.173),rough=.121)
    s.feed(puddle,bs,'Coat Weight',.416)
    s.feed(puddle,bs,'Coat Roughness',.109)
    s.feed(puddle,bs,'Subsurface Weight',.153)
    s.feed(puddle,bs,'Subsurface Scale',.00116)
    c.lathe("Pool • capillary edge",[(.3069,.00061),(.30691,.011871),(.30822,.01286),
            (.30809,.01188),(.30777,.01018),(.307698,.00386),(.30773,.00154),
            (.30814,.00112),(.30819,.00078)],puddle,root,96)
    wick,bs,p = s.pigment("Charred wick",(.0041,.0022,.001),rough=.952)
    ember = s.ramp(wick, s.channel(wick, 'SeparateXYZ', p, port=2),
                   [(.312,(0.,)*3),(.316,(.014,)*3),(.3191,(.291,)*3)])
    s.feed(wick,bs,"Emission Color",(1.,.033,.001,1.))
    s.feed(wick,bs,"Emission Strength",ember)
    strands = []
    for j in range(17):
        t = j/16.
        strands.append((.00223*t*t-.00073*sin(t*4.31),.0001*t,.306+.01378*t))
    c.thread("Wick • carbon", strands, .00103, wick, root, 3)
    for k in range(4):
        curl=[]
        for j,pt in enumerate(strands):
            t=k*math.pi*.5+.43*j
            curl.append((pt[0]+.000972*cos(t),pt[1]+.000972*sin(t),pt[2]+.000136*sin(1.7*k)))
        c.thread("Soot • twist",curl,.000176,wick,root,2)


def build_candle(position=CANDLE, bridge=False):
    root = s.obj("Candle • base")
    root.location = position
    _turn(root)
    _wax(root)
    for piece in root.children:
        if piece.type == 'MESH' or piece.type == 'CURVE':
            if piece.name.startswith('Candlestick'):
                for v in piece.data.vertices:
                    scale = 1. - .241*min(1.,max(0.,(v.co.z-.146)/.018))
                    v.co.x *= scale
                    v.co.y *= scale
            else:
                piece.scale = (.759,.759,1.)
    gas = Flame(root, (0.,0.,HEIGHT), oil=False, power=.239, width=WIDTH, height=RISE, bridge=bridge)
    gas.root = root
    return gas
