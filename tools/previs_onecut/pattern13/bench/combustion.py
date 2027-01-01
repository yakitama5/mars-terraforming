"""油灯・蝋燭の共用火焔。見える気体と、周囲へ落ちる暖色光を分ける。"""
import math

import bpy
from mathutils import Vector

import craft as c
import stage as s
from clock9 import blend, smooth


def pulse(g):
    # 船のゆっくりした傾きに重ねて、芯から立ち上がる気流には短い変化を残す。
    t = g - 1710.5
    lean = .072*math.sin(t*.137) + .031*math.sin(.388*t+1.8) + .019*math.sin(.62*t+.46)
    draw = 1 + .061*math.sin(t*.211+.28) + .042*math.sin(.513*t-1.21)
    heat = 1 + .071*math.sin(t*.214+.79) + .039*math.sin(.481*t+.93) + .025*math.sin(.683*t)
    return lean, draw, heat


def _fire_material(oil, bridge):
    # 1 m 幅の容器の自己座標を使う。半径 R(z) の内側で発光し、
    # 根元だけ可燃物の気化層に暗い空洞を残す。縦に流れる乱れは時間 G の関数。
    m = bpy.data.materials.new("Lampblack • buoyant flame" if oil else "Beeswax • buoyant flame")
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    m.cycles.volume_step_rate = .511
    n = m.node_tree
    n.nodes.clear()

    def scalar(op, *args):
        return s.mathnode(m, op, *args)

    def color(p, values):
        return s.ramp(m, p, [(x, (v,)*3 if isinstance(v, (float, int)) else v) for x,v in values])

    def clamped(p):
        return scalar('MINIMUM', 1., scalar('MAXIMUM', 0., p))

    oil_mix = s.node(m, 'Value').outputs[0]
    oil_mix.default_value = float(oil)

    def fuel(a,b):
        return scalar('MULTIPLY_ADD',oil_mix,b-a,a)

    xyz = s.node(m, 'TexCoord').outputs['Generated']
    z = s.node(m, 'SeparateXYZ')
    s.feed(m, z, 0, xyz)
    h = z.outputs[2]
    p = s.vec(m, 'SUBTRACT', xyz, (.5, .5, 0.))
    # 域の幅は火焔の直径の2倍。気流が上へ行くほど柱が細まり、先端は流される。
    flow = s.node(m, 'VectorMath', operation='ADD')
    s.feed(m, flow, 0, s.vec(m, 'MULTIPLY', p, (2.41, 1.73, 1.375)))
    drift = flow.inputs[1]
    eddy = s.node(m, 'TexNoise')
    s.feed(m, eddy, 'Vector', flow.outputs[0])
    for key, value in [('Scale', 1.628), ('Detail', 2.13), ('Roughness', .519), ('Distortion', .543)]:
        s.feed(m, eddy, key, value)
    field = s.vec(m, 'SUBTRACT', eddy.outputs[1], (.5, .5, .5))
    rise = scalar('MULTIPLY_ADD', h, fuel(.149,.389), fuel(.021,.094))
    warp = s.vec(m, 'ADD', p, s.vec(m, 'MULTIPLY', field, rise))
    xy = s.vec(m, 'MULTIPLY', warp, (1., 1., 0.))
    radius = s.channel(m, 'VectorMath', xy, operation='LENGTH', port=1)
    profile = color(h, [(0.,.015),(.035,.131),(.071,.192),(.132,.236),
                        (.197,.25),(.258,.249),(.321,.239),(.43,.209),(.592,.162),
                        (.711,.117),(.85,.062),(.94,.021),(.98,.004),(1.,.0)])
    profile.node.color_ramp.interpolation='B_SPLINE'
    # 油芯の直上は編み目から立ち、炎の肩でだけ広がる。
    swell=color(h,[(0.,.498),(.094,.493),(.171,.619),(.315,.876),
                   (.47,.872),(.68,.997),(1.,1.062)])
    swell.node.color_ramp.interpolation='B_SPLINE'
    profile=scalar('MULTIPLY',profile,scalar('MULTIPLY_ADD',oil_mix,scalar('SUBTRACT',swell,1.),1.))
    r = scalar('DIVIDE', radius, scalar('ADD', profile, .001))
    weight = color(r, [(0, .52), (.4, .78), (.57, 1.), (.76, .69), (.94, .023), (1, .0)])
    if oil or bridge:
        # 2〜3本の舌が寄って離れる。炎の内部は長く滑らかに、縁だけ細かな乱れを残す。
        tongue = s.vec(m, "ADD", flow.outputs[0], s.vec(m,"MULTIPLY",field,(1.21,.48,.247)))
        wave = s.noise(m, s.vec(m, 'MULTIPLY', tongue, (1.886,.168,.875)),
                       1.73, 1.9, .491, .174)
        streaks = color(wave, [(.20,.112), (.411,.14), (.486,.223), (.562,1.),
                                (.644,.824), (.765,.16), (1.,.061)])
        striations = s.noise(m, s.vec(m,'MULTIPLY',tongue,(4.52,1.229,.757)),
                              2.55,2.6,.511,.245)
        streaks = scalar('MULTIPLY',streaks,color(striations,[
            (.17,.44),(.407,.642),(.54,1.198),(.721,1.418)]))
        streaks = scalar('MULTIPLY_ADD',oil_mix,scalar('SUBTRACT',streaks,1.),1.)
        weight = scalar('MULTIPLY', weight, streaks)
        # 平芯の両端で分かれる二条の火。芯から立ち上がるまで母炎につなぎ、上部ほど
        # 別の渦で横へ流す。炎が蝋燭に受け渡されるに従って中心の一条に収束する。
        for sign,top in ((-1.,.819),(1.,.684)):
            phase=s.vec(m,'ADD',flow.outputs[0],(3.91*sign,6.31*sign,1.73*sign))
            wind=s.noise(m,s.vec(m,'MULTIPLY',phase,(1.72,.59,.87)),1.97,3.1,.529,.247)
            change=scalar('SUBTRACT',wind,.5)
            height=scalar('MULTIPLY_ADD',change,-.201,h)
            u=scalar('DIVIDE',height,top)
            centre=color(u,[(0.,.034),(.21,.078),(.41,.122),(.57,.156),
                             (.709,.169),(.83,.152),(.94,.143),(1.,.144)])
            centre.node.color_ramp.interpolation='B_SPLINE'
            gust=scalar('MULTIPLY',change,scalar('MULTIPLY_ADD',h,.294,.027))
            x=scalar('MULTIPLY_ADD',centre,sign,gust)
            origin=s.channel(m,'CombineXYZ',x,.037*sign,0.)
            delta=s.vec(m,'SUBTRACT',xy,origin)
            axial=s.vec(m,'MULTIPLY',delta,(1.,1.064,0.))
            radius=s.channel(m,'VectorMath',axial,operation='LENGTH',port=1)
            taper=color(u,[(0.,.0),(.149,.017),(.31,.041),(.436,.056),
                           (.548,.061),(.711,.038),(.835,.022),(.936,.009),(1.,.0)])
            edge=scalar('DIVIDE',radius,scalar('ADD',taper,.00035))
            roll=color(edge,[(0.,.713),(.448,1.),(.69,.829),(.876,.226),(1.,0.)])
            body=color(u,[(0.,.0),(.204,.0),(.39,.751),(.57,1.),
                          (.821,.843),(.958,.41),(1.,0.)])
            strength=scalar('MULTIPLY',oil_mix,scalar('MULTIPLY',roll,body))
            licks=color(wind,[(.21,.114),(.348,.412),(.46,.814),(.56,.573),(.647,.307),(.75,.194)])
            weight=scalar('MULTIPLY_ADD',strength,licks,weight)
            side=scalar('MULTIPLY_ADD',edge,.53,.143)
            outer=scalar('MINIMUM',r,side)
            r=scalar('MULTIPLY_ADD',oil_mix,scalar('SUBTRACT',outer,r),r)
    core = scalar('MULTIPLY_ADD', h, 3.22, scalar('MULTIPLY', r, .682))
    weight = scalar('MULTIPLY', weight, color(core, [(0., .021), (.55, .04), (.74, .32), (1., 1.)]))
    weight = scalar('MULTIPLY', weight, color(h, [(0., 0.), (.1,.47), (.24, 1.), (.59, .98), (.91, .59), (1, 0.)]))
    temp = scalar('MULTIPLY_ADD', eddy.outputs[0], .762, scalar('MULTIPLY_ADD', r, -.735, .467))
    gold = color(temp, [(.0, (1.,.067,.0008)), (.338, (1.,.256,.0034)),
                        (.581,(1.,.471,.021)), (.788,(1.,.734,.078)), (1.,(1.,.923,.284))])
    root = color(h, [(0., (.026, .069, .289)), (.105, (.053, .146, .326)), (.202, (.913, .343, .029))])
    foot=scalar('MULTIPLY_ADD',scalar('SUBTRACT',eddy.outputs[0],.5),.133,
                scalar('MULTIPLY_ADD',r,-.046,h))
    mix = clamped(scalar('MULTIPLY_ADD', foot, fuel(9.84,14.5), fuel(-.662,-1.413)))
    color_out = s.vec(m, 'ADD', root, s.vec(m, 'MULTIPLY', mix, s.vec(m, 'SUBTRACT', gold, root)))
    # 透過する光を琥珀に寄せ、弱い青を根本の薄い層に残す。
    amber=color(h,[(0.,(1.,1.,1.)),(.104,(1.,1.,1.)),(.18,(1.115,1.047,.429)),
                   (.27,(1.074,1.135,.293)),(.71,(1.013,1.159,.237)),(1.,(1.,.897,.256))])
    tone=s.vec(m,'ADD',(1.,1.,1.),s.vec(m,'MULTIPLY',oil_mix,s.vec(m,'SUBTRACT',amber,(1.,1.,1.))))
    color_out=s.vec(m,'MULTIPLY',color_out,tone)
    edge_gold=scalar('MULTIPLY',oil_mix,color(h,[(.1,.0),(.185,.047),(.314,.105),(.536,.089),(.94,.057)]))
    color_out=s.vec(m,'ADD',color_out,s.vec(m,'MULTIPLY',edge_gold,(0.,1.,.027)))
    flick = s.node(m, 'Math', operation='MULTIPLY')
    s.feed(m, flick, 0, weight)
    heat = flick.inputs[1]
    gas = s.channel(m, 'Emission', color_out, flick.outputs[0])
    s.feed(m, s.node(m, 'OutputMaterial'), 'Volume', gas)
    return m, drift, heat, oil_mix


class Flame:
    """炎の根元を固定する。大きな鋭角の油灯と小さな蝋燭は同じ気流の位相で接続。"""

    def __init__(self, root, foot, *, oil, power, width, height, bridge=False):
        self.foot, self.oil = Vector(foot), oil
        self.power, self.width, self.height = power, width, height
        self.base = s.obj("Wick • origin", parent=root)
        self.base.location = foot
        self.bridge = bridge
        mat, self.drift, self.heat, self.oil_mix = _fire_material(oil, bridge)
        self.gas = c.box("Fuel vapour", (0.,0.,.5), (1.,1.,1.), mat, self.base, 0.)
        self.gas.visible_shadow = False
        self.gas.visible_diffuse = False
        self.light = s.light("Warm bounce • flame", 'POINT', (1., .415, .107), power, foot, (0.,0.,0.))
        # 屈折像に点光源の円盤が重ならないよう、透過・鏡面像は発光する気体が担う。
        self.light.visible_transmission = False
        self.light.visible_glossy = False
        self.light.parent = root
        self.light.data.shadow_soft_size = width*.412
        self.pose(1710)

    def pose(self, g):
        lean, draw, heat = pulse(g)
        mix = 1.-smooth(1712.,1722.,g) if self.bridge else float(self.oil)
        self.oil_mix.default_value = mix
        lean *= blend(.63,1.,mix)
        rise = blend(self.height, self.width*.086/.046, mix)
        self.base.location = self.foot + Vector((0.,0.,.39*(self.height-rise)))
        h = rise * draw
        w = 2.*self.width*(2.-draw)
        self.base.scale = (w, w, h)
        self.base.rotation_euler = (.47 * lean, lean, .0)
        self.light.location = self.foot + Vector((h*lean*.43, -.18*lean*h, h*.427))
        self.light.data.energy = self.power * heat
        if hasattr(self,'bounce'):
            self.bounce.data.energy = .159*heat
        self.drift.default_value = (.0, .0, -.0317*(g-1710.5))
        self.heat.default_value = blend(12.3,10.47,mix) * heat / self.width
        return self


def halation(sc):
    tree = bpy.data.node_groups.new("Warm peak • fog glow","CompositorNodeTree")
    sc.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    source = tree.nodes.new("CompositorNodeRLayers")
    out = tree.nodes.new("NodeGroupOutput")
    glare = tree.nodes.new("CompositorNodeGlare")
    for key,value in [("Type","Fog Glow"), ("Quality","High"), ("Size",.567), ("Smoothness",.338),
                      ("Threshold",1.54),("Saturation",1.09),("Tint",(1., .866, .412, 1.))]:
        glare.inputs[key].default_value = value
    tree.links.new(source.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], out.inputs["Image"])
    return glare.inputs["Strength"]


def set_flame(g, lamp, glow):
    lamp.pose(g)
    if glow is not None:
        glow.default_value = .118*smooth(1560.,1590.,g)+.261*smooth(1701.,1710.,g)
