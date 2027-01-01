"""02〜04の船尾灯。船の取付面を原点、前を−Y、上を+Zとする。"""
import math
from math import sin, cos, pi

import bpy
from mathutils import Vector

import craft as c
import stage as s
from clock9 import smooth, ease, blend
from bench.combustion import Flame


def hermite(g, keys):
    """位置と一コマの速度を指定。ショットの外まで同じ接線で延長。"""
    if g < keys[0][0]:
        a, x, dx = keys[0]
        return x + dx*(g-a)
    for (a, x, dx), (b, y, dy) in zip(keys, keys[1:]):
        if g <= b:
            u = (g-a)/(b-a)
            return blend(x, y, u*u*(3.-2.*u)) + (b-a)*u*(1.-u)*(dx*(1.-u)-dy*u)
    a, x, dx = keys[-1]
    return x + dx*(g-a)


def lantern_camera(g):
    """G1620で前進15 mm/G。玻璃の外にカメラを留め、最後は画角を絞る。"""
    d = hermite(g, [(1620, .68, -.015), (1663, .247, -.006),
                    (1688, .1395, -.00169), (1710.5, .119, 0.)])
    z = .155 - .005*ease(1632., 1678., g)
    elevation = .035/.68*(1. - smooth(1620., 1687., g))
    mm = math.exp(hermite(g, [(1620, math.log(55.), 0.), (1668, math.log(62.), .0057),
                              (1685, math.log(71.), .019), (1710.5, math.log(151.), .0)]))
    stop = 5.6 + 5.7*smooth(1620., 1661., g) + 4.1*smooth(1661., 1687., g)
    return (0., -d, z + d*elevation), (0., 0., z), mm, stop


def patinated_iron():
    m, bs, p = s.pigment("Wrought hoop • scorched iron", metal=.89)
    stain = s.noise(m, p, 37., 6., .62, .197)
    forge = s.noise(m, p, 413., 4., .62, .25)
    grain = s.noise(m, p, 1961., 3., .56, .087)
    patina = s.mathnode(m, 'MULTIPLY_ADD', stain, .752, s.mathnode(m, 'MULTIPLY', forge, .271))
    tint = s.ramp(m, patina, [(.24,(.147,.059,.033)), (.419,(.045,.032,.024)),
                             (.52,(.106,.088,.074)), (.638,(.212,.204,.184)), (.798,(.262,.216,.16))])
    s.feed(m, bs, 'Base Color', tint)
    s.feed(m, bs, 'Roughness', s.mathnode(m, 'MULTIPLY_ADD', forge, -.39, .553))
    s.bump(m, bs, s.mathnode(m, 'MULTIPLY_ADD', grain, .53, forge), .000175, .42)
    return m


def soot_glass():
    """吹きガラス。油煙は上に溜まり、下の冷たい面には塩水が筋を引く。"""
    m, bs, p = s.pigment("Chimney • smoke and sea salt")
    coord = s.node(m, 'TexCoord').outputs["Generated"]
    z = s.channel(m, 'SeparateXYZ', coord, port=2)
    stretch = s.vec(m, "MULTIPLY", p, (1., 1., .227))
    gather = s.noise(m, stretch, 36., 4., .61, .31)
    scale = s.noise(m, p, 326., 4., .532, .23)
    fleck = s.noise(m, p, 1436., 2., .58, .27)
    soot = s.ramp(m, z, [(0., (.49,)*3), (.091, (.19,)*3), (.254, (.018,)*3),
                         (.431, (.001,)*3), (.78, (.139,)*3), (1., (.573,)*3)])
    smudge = s.mathnode(m, "MULTIPLY_ADD", gather, .64, s.mathnode(m, 'MULTIPLY', scale, .36))
    crystal = s.ramp(m, smudge, [(.26, (.0,)*3), (.57, (.002,)*3), (.658, (.094,)*3), (.742, (.78,)*3)])
    dust = s.mathnode(m, 'MULTIPLY_ADD', crystal, .57, s.mathnode(m,'MULTIPLY', soot, gather))
    color = s.ramp(m, dust, [(0., (.995,.991,.972)), (.12, (.941,.901,.843)),
                             (.286, (.616,.463,.323)), (.67, (.257,.134,.074))])
    s.feed(m, bs, "Base Color", color)
    s.feed(m, bs, "Transmission Weight", s.mathnode(m, 'MULTIPLY_ADD', dust, -.599, 1.))
    s.feed(m, bs, "IOR", 1.501)
    s.feed(m, bs, "Roughness", s.mathnode(m, 'MULTIPLY_ADD', dust, .314, .0049))
    s.bump(m, bs, s.mathnode(m, 'MULTIPLY_ADD', fleck, crystal,
                             s.mathnode(m, "MULTIPLY_ADD", gather, .75, crystal)), .000021, .31)
    return m


def _arc(radius, a, z):
    return radius*cos(a), radius*sin(a), z


def _rivet(root, radius, a, z, mat, r=.0048):
    return c.rod("Domed rivet", _arc(radius, a, z), _arc(radius+.0047, a, z),
                 r, mat, root, end=r*.66, sides=12)


def _lug(root, a, mat):
    # 8本の帯鉄が球面から浮かないよう外半径に沿って曲げる。
    points, faces = [], []
    for j in range(33):
        q = (j-1)/30.
        z = .086 + .18*q
        r = .074 + .033*sin(q*pi) if 0. < q < 1. else .074
        for depth, shift in ((0.,-.005),(.005,-.005),(.005,.005),(0.,.005)):
            points.append(_arc(r+depth, a+shift/r, z))
        if j:
            for k in range(4):
                x,y = 4*j+k, 4*j+(k+1)%4
                faces.append((x-4,y-4,y,x))
    faces.extend([(3,2,1,0), (128,129,130,131)])
    c.mesh("Curved guard", points, faces, mat, root, .00082, smooth=True)


def _slots(root, mat, r1, r2, z, width, height, count):
    # 側面の吸気口と排煙口は実際の隙間として作り、リムから燈の光を落とす。
    v, f = [], []
    for k in range(count):
        base = len(v)
        for j in range(9):
            u = j/8.
            for dz, rr in ((0.,r1), (0.,r1+.002), (height,r2+.002), (height,r2)):
                a = (k + (u-.5)*width)*math.tau/count
                v.append(_arc(rr, a, z+dz))
            if j:
                for h in range(4):
                    x, y = base+j*4+h, base+j*4+(h+1)%4
                    f.append((x-4,x,y,y-4))
        f.append(tuple(base+j for j in range(4)))
        f.append(tuple(base+j for j in (35,34,33,32)))
    c.mesh("Pierced vents", v, f, mat, root, .000488, smooth=True)


def _wick(root, mat):
    """実際に交差する綿の芯。上端は燃えて縮み、熱い部分をところどころ残す。"""
    m, bs, p = s.pigment("Embers • plaited cotton", rough=.889)
    z = s.channel(m, 'SeparateXYZ', p, port=2)
    tread = s.noise(m, p, 1006., 4., .56, .187)
    char = s.mathnode(m, 'MULTIPLY_ADD', z, 122., s.mathnode(m, 'MULTIPLY_ADD', tread, .603, -14.77))
    ash = s.ramp(m, char, [(.011, (.237,.124,.037)), (.458,(.081,.048,.026)),
                            (.623,(.032,.014,.009)), (.862,(.002,.001,.0002))])
    s.feed(m, bs, "Base Color", ash)
    s.feed(m, bs, "Emission Color", (1., .125, .008, 1.))
    s.feed(m, bs, "Emission Strength", s.ramp(m, char, [(.486, (.0,)*3), (.66, (.095,)*3),
                                                        (.748,(.837,)*3), (.822,(.026,)*3)]))
    s.bump(m, bs, tread, .000217, .51)
    c.lathe("Weft • fuel wick", [(.114,.012),(.12,.0127),(.124,.0114),(.125,.0002)],m,root)
    # 燃えた糸の先には灰と熾を残す。端で高さが揃わないよう束をほどく。
    from random import Random
    rng=Random(946)
    for d in (-1,1):
        for k in range(43):
            braid=[]
            az=math.tau*k/43.+d*.0321
            end=.0101+rng.uniform(-.000194,.00106)+.00053*sin(2.13*k)
            for j in range(25):
                t=j/24.
                a=az+d*(.328*t+.011*sin(t*5.+k))
                r=.01286+.000411*t+d*.000286*sin(t*12.21+.47)
                r+=.00037*sin(5.*az+t*4.41)*t-.000647*t**4
                braid.append(_arc(r,a,.114+t*end))
            c.thread("Oil-soaked plait",braid,.000536,m,root,1)
            for j in range(5):
                w=rng.uniform(.000035,.000169)
                reach=rng.uniform(.00045,.00246)
                puff=rng.uniform(-.00189,.00041)
                bend=rng.uniform(-.071,.116)
                curl=rng.uniform(0.,math.tau)
                hair=[]
                for step in range(11):
                    t=step/10.
                    hair.append(_arc(r+.00019*sin(t*6.39+curl)+puff*t,
                                     a+bend*t+.0093*sin(9.31*t+curl),
                                     .11345+end+t*reach+.00017*sin(t*6.46+curl)))
                c.thread("Char • staple",hair,w,m,root,1)
    c.lathe("Wick collar", [(.102,.023),(.109,.0224),(.111,.0216),(.112,.0186),
            (.114,.017),(.115,.0167),(.115,.0145),(.114,.0137),(.103,.0137)], mat, root)


def build_lantern():
    """返却値の root は船上の台底。pose(G) は光量・炎の形を任意の順で再現。"""
    root = s.obj("Stern light • base")
    iron, bronze = patinated_iron(), c.aging("Bell metal • annealed", .59, .338)
    c.lathe("Iron foot", [(.0,.002), (.0,.093), (.0012,.096), (.004,.096), (.006,.094),
        (.007,.088), (.01,.085), (.012,.083), (.014,.081), (.014,.002)], iron, root)
    _slots(root, bronze, .08,.076,.013,.634,.014,12)
    c.lathe("Oil reservoir", [(.026,.005), (.026,.08), (.028,.0825), (.031,.0825),
        (.033,.081), (.034,.078), (.037,.075), (.042,.062), (.051,.057),
        (.056,.058), (.059,.063), (.061,.0725), (.065,.074),(.069,.064),
        (.075,.048), (.079,.041), (.081,.04), (.084,.04), (.086,.039),
        (.089,.028), (.091,.022), (.094,.021), (.103,.022), (.103,.005)], bronze, root)
    for z in (.061,.263):
        c.lathe("Riveted collar", [(z,.066),(z,.075),(z+.002,.078),(z+.005,.078),
            (z+.006,.075),(z+.022,.075),(z+.023,.078),(z+.026,.078),(z+.028,.075),
            (z+.028,.068)], iron, root)
        for i in range(16):
            _rivet(root,.074, (i+.5)*math.tau/16., z+.014, bronze, .0034)
    for i in range(8):
        a = (i+.5)*pi/4.
        _lug(root, a, iron)
        for z in (.083,.268):
            _rivet(root,.077,a,z,iron)
    for z, r in ((.215,.106),):
        c.lathe("Cross brace", [(z-.0035,r-.006),(z-.0035,r+.002),(z-.003,r+.003),
                 (z+.0035,r+.003),(z+.004,r+.002),(z+.004,r-.006)],iron,root)
        for i in range(8):
            _rivet(root,r+.002,(i+.5)*pi/4.,z,bronze,.0031)
    glass = [(.085+.181*j/64., .069+.034*sin(j*pi/64.)) for j in range(65)]
    glass += [(z,r-.0022) for z,r in reversed(glass)]
    dome = c.lathe("Handblown chimney • 2.2mm", glass, soot_glass(),root,192)
    dome.visible_shadow = False
    c.lathe("Vent cover", [(.287,.069),(.287,.081),(.289,.084),(.292,.084),(.295,.079),
                             (.298,.076),(.298,.065)],bronze,root)
    _slots(root,bronze,.074,.055,.298,.69,.027,29)
    c.lathe("Chimney spacer", [(.324,.046),(.324,.06),(.326,.061),(.329,.06),
                               (.332,.055),(.336,.045),(.34,.044),(.342,.04)], iron, root)
    _slots(root,bronze,.043,.043,.339,.61,.012,21)
    c.lathe("Rain cap", [(.35,.013),(.35,.066),(.353,.068),(.356,.066),(.361,.052),
                        (.378,.031),(.387,.014),(.392,.012),(.396,.008),(.396,.002)],bronze,root)
    for z, r, a in ((.397,.018,.69),(.429,.026,0.)):
        points=[(r*cos(t*pi/24)*cos(a),r*cos(t*pi/24)*sin(a), z+r*sin(t*pi/24)) for t in range(48)]
        c.thread("Eye",points,.0046,iron,root,2,closed=True)
    _wick(root, bronze)
    gas = Flame(root, (0.,0.,.1165), oil=True, power=2.73, width=.046, height=.086)
    gas.root = root
    # 甲板の照り返しが枠の手前にも回る。燈の中身や航海士を再照明しない。
    braces = bpy.data.collections.new("Guard return • receivers")
    for item in root.children_recursive:
        if item.name.startswith(("Curved guard","Cross brace","Riveted collar","Domed rivet")):
            braces.objects.link(item)
    bounce = s.light("Flicker • hoop return", 'AREA',(1.,.508,.181),.159,
                     (.003,-.185,.153),(0.,0.,.149),(.147,.192))
    bounce.parent = root
    bounce.light_linking.receiver_collection = braces
    gas.bounce = bounce
    return gas
