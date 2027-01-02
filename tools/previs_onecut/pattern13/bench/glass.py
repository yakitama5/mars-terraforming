"""手磨きの両凸ガラス。界面は2球面と幅4.75 mmの研削面。"""
import math
import random

import bpy
from mathutils import Vector

import craft as c
import stage as s


RADIUS = .0392
BEVEL = .00083
RIM = .00475
CURVE = .193
IOR = 1.52


def half_sag(r):
    a = math.sqrt(CURVE**2 - (RADIUS - BEVEL)**2)
    return RIM*.5 + BEVEL + math.sqrt(CURVE**2-r**2) - a


def paraxial_length():
    """厚肉レンズの主点基準焦点距離。前後の曲率半径の符号は逆。"""
    d = 2.*half_sag(0.)
    power = (IOR-1.) * (2./CURVE - (IOR-1.) * d/(IOR*CURVE**2))
    return 1./power


def _crystal(ground=False):
    m = bpy.data.materials.new("Emery • cut edge" if ground else "Convex • hand polished 1.52")
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    p = s.node(m, 'TexCoord').outputs['Object']
    # 縁だけを摺り曇りにし、面には極小の気泡と研磨の残りを置く。
    polish = s.noise(m, p, 411., 3., .456, .17)
    pits = s.noise(m, p, 1842., 3., .63, .009)
    if ground:
        rough = s.mathnode(m, 'MULTIPLY_ADD', polish, .073, .023)
    else:
        rough = s.ramp(m, polish, [(.31,(.006,)*3),(.64,(.009,)*3),
                                  (.732,(.016,)*3),(.779,(.137,)*3),(.86,(.29,)*3)])
    gl = s.node(m, "BsdfGlass")
    s.feed(m, gl, 'Color', (.988,.994,.991,1.) if not ground else (.937,.942,.916,1.))
    s.feed(m, gl, 'Roughness', rough)
    s.feed(m, gl, 'IOR', IOR)
    s.bump(m, gl, pits, .000011 if ground else .0000012, .23)
    out = s.node(m, 'OutputMaterial')
    output = gl.outputs[0]
    if not ground:
        s.feed(m,gl,'Color',(.843,.994,.849,1.))
        for n,col in ((1.516,(.145,.0,.0,1.)),(1.525,(.0,.0,.142,1.))):
            tint=s.node(m,'BsdfGlass')
            s.feed(m,tint,'Color',col)
            s.feed(m,tint,'Roughness',rough)
            s.feed(m,tint,'IOR',n)
            output=s.channel(m,'AddShader',output,tint.outputs[0])
    if ground:
        frost=s.channel(m,'BsdfDiffuse',(.412,.581,.511,1.),.57)
        roughness=s.mathnode(m,'MULTIPLY_ADD',pits,.052,.018)
        output=s.channel(m,'MixShader',roughness,output,frost)
    s.feed(m, out, 'Surface', output)
    absorb = s.channel(m, 'VolumeAbsorption', (.491,.784,.672,1.), 4.47)
    s.feed(m, out, 'Volume', absorb)
    return m


def build_lens(parent=None, draft=True):
    # 中心軸はピンホールを残さず単頂点に集約。入射角の変化を正しく保つ。
    rings, sides = (48, 160) if draft else (108, 272)
    surf = [(i*(RADIUS-BEVEL)/rings, -half_sag(i*(RADIUS-BEVEL)/rings)) for i in range(1,rings+1)]
    roll = [(RADIUS-BEVEL*(1.-math.sin(t)), -RIM*.5-BEVEL*math.cos(t))
            for t in (math.pi/8., math.pi/4., math.pi*3./8., math.pi/2.)]
    profile = surf+roll + [(r,-z) for r,z in reversed(surf+roll)]
    verts = [(0., 0., -half_sag(0.))]
    faces = []
    for j,(r,z) in enumerate(profile):
        for k in range(sides):
            a = math.tau*k/sides
            verts.append((r*math.cos(a),r*math.sin(a),z))
            cur, adj = 1+j*sides+k,1+j*sides+(k+1)%sides
            if j:
                faces.append((cur-sides,adj-sides,adj,cur))
            else:
                faces.append((0,adj,cur))
    end = len(verts)
    verts.append((0., 0., half_sag(0.)))
    for k in range(sides):
        faces.append((end-sides+k,end-sides+(k+1)%sides,end))
    disc = c.mesh("Biconvex crown • 78.4 mm", verts, faces, _crystal(), parent, smooth=True)
    disc.data.materials.append(_crystal(True))
    band = max(1,round(.000856*rings/(RADIUS-BEVEL)))
    for q in disc.data.polygons[(rings-band)*sides:(rings+8+band)*sides]:
        q.material_index = 1
    disc.data.set_sharp_from_angle(angle=.20)
    disc.rotation_euler.x = math.pi*.5
    bubbles(disc)
    return disc



def bubbles(root):
    """鋳込みのとき閉じ込めた小気泡。ほとんどを研削面に近い位置に残す。"""
    m=bpy.data.materials.new("Potash glass • air inclusions")
    m.use_nodes=True
    m.node_tree.nodes.clear()
    air=s.node(m,'BsdfGlass')
    s.feed(m,air,'Color',(.989,.991,.985,1.))
    s.feed(m,air,'Roughness',.016)
    s.feed(m,air,'IOR',1./IOR)
    s.feed(m,s.node(m,'OutputMaterial'),'Surface',air.outputs[0])
    rng=random.Random(314647)
    shape,faces=[],[]
    n=12
    for k in range(49):
        a=rng.uniform(.0,math.tau)
        r=.0373*rng.random()**(.461 if k<12 else .127)
        z=rng.uniform(-.67,.67)*half_sag(r)
        centre=Vector((r*math.cos(a),r*math.sin(a),z))
        rad=rng.uniform(.000069,.000243)
        if not k%11:
            rad*=1.827
        for j in range(9):
            t=math.pi*(j+.01)/8.02
            for i in range(n):
                b=math.tau*i/n
                d=Vector((math.cos(b)*math.sin(t),1.3*math.sin(b)*math.sin(t),math.cos(t)))
                shape.append(centre+rad*d)
                if j:
                    x=len(shape)-1
                    y=x+1 if i+1<n else x+1-n
                    faces.append((x-n,x,y,y-n))
    c.mesh("Seed bubbles",shape,faces,m,root,smooth=True)
