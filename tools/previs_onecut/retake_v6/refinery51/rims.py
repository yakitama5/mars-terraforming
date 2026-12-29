"""I26b。遮熱帯、継ぎ板、油圧系の反射。光を受ける部品だけを登録する。"""
from math import sin
import bpy
from mathutils import Vector
from materials import Shader
from ascent import smooth, height
from ignition26.countdown import SHIFT, IGNITION, thrust


def surface(mat, kind, hero):
    s = Shader(mat.node_tree)
    p = next(n for n in s.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    def prior(key):
        slot = p.inputs[key]
        if slot.is_linked:
            return slot.links[0].from_socket
        return tuple(slot.default_value) if key == 'Base Color' else slot.default_value
    base, rough, metal = map(prior, ('Base Color', 'Roughness', 'Metallic'))
    amount = s.value('I26b | finish', 0.)
    geo = s.node('NewGeometry').outputs
    xyz = s.node('TexCoord').outputs['Object']
    grain = s.noise(s.vec('MULTIPLY', xyz, (1., 1., .24)), 6.8, 2, .56)
    weight = amount
    if kind in ('nickel', 'skin'):
        loc = s.node('TexCoord', object=hero).outputs['Object']
        z = s.node('SeparateXYZ', loc).outputs[2]
        if kind == 'nickel':
            # ベルは二重壁。噴口をのぞいたときに内壁が鏡にならないよう、
            # 各ベルの断面半径方向と法線が同じ側を向く面だけを磨く。
            normal = s.node('VectorTransform', geo['True Normal'], vector_type='NORMAL',
                            convert_from='WORLD', convert_to='OBJECT').outputs[0]
            radial = s.vec('MULTIPLY', xyz, (1., 1., 0.))
            outer = s.range(s.vec('DOT_PRODUCT', radial, normal), .06, .67)
            mask = s.mul(outer, s.range(z, 3.97, 4.21, 1., 0.))
            weight = s.mul(amount, mask)
            alloy = s.mix(s.range(grain, .32, .68), (.19,.205,.237), (.33,.237,.147))
            color = s.mix(s.range(z, .04, 1.97, .29, .59), base, alloy)
            gloss = s.range(grain, .29, .69, .244, .418)
            metallic = .854
        else:
            # 外皮黒帯と白い塗膜は色を変えず、翼根近くの縦方向の艶を分ける。
            weight = s.mul(amount, s.range(z, 5., 17., .67, 0.))
            color = base
            gloss = s.range(grain, .28, .66, .31, .492)
            metallic = metal
    elif kind == 'feed':
        color = s.mix(.23, base, (.339,.363,.397))
        gloss = s.range(grain, .33, .68, .236, .376)
        metallic = .811
    else:
        # Cycles のシェーダーベベル。ポリゴンの追加・移動なし。
        plate = kind == 'plate'
        radius = .021 if plate else .011 if kind == 'manifold' else .014
        normal = prior('Normal') if p.inputs['Normal'].is_linked else geo['Normal']
        fillet = s.node('Bevel', s.mul(amount, radius), normal, samples=4).outputs[0]
        s.set(p, Normal=fillet)
        edge = s.range(s.vec('DOT_PRODUCT', normal, fillet), .86, .998, 1., 0.)
        # 谷側には油や錆が溜まる。角の摩耗は空に開いた箇所だけ。
        ao = s.node('AmbientOcclusion', samples=3, only_local=True)
        s.set(ao, Distance=.135 if plate else .082)
        open_air = ao.outputs['AO']
        lip = s.mul(edge, open_air)
        if plate:
            # 一枚のメッシュに全ナットと継ぎ板。島ごとに別々に酸化する。
            island = geo['Random Per Island']
            tint = s.scale(base, s.range(island, .07, .95, .62, 1.07))
            stock = s.mix(lip, tint, (.318,.283,.246))
            gloss = s.mix(lip, s.add(.317, s.mul(.194, island)), .249)
            metallic = s.mix(lip, metal, .815)
        elif kind == 'manifold':
            # 黒塗装を残し、既存の8K画像と金属マスクから管と継手を分ける。
            exposed = s.range(metal, .36, .86)
            pos = s.node('TexCoord').outputs['Generated']
            z = s.node('SeparateXYZ', pos).outputs[2]
            tube = s.mul(s.range(z, .262, .357), s.range(z, .621, .719, 1., 0.))
            alloy = s.mix(tube, (.461,.289,.123), (.375,.421,.49))
            stock = s.mix(s.mul(exposed, s.add(.23, s.mul(.39, lip))), base, alloy)
            buff = s.range(grain, .35, .68, .202, .312)
            gloss = s.mix(exposed, rough, s.mix(tube, s.add(buff, .047), buff))
            metallic = metal
        else:
            stock = s.mix(s.mul(.48, lip), base, (.389,.37,.337))
            gloss = s.mix(lip, rough, .303)
            metallic = s.mix(lip, metal, .795)
        color = s.scale(stock, s.range(open_air, .09, .94, .586, 1.))
    # 浮動小数のroughnessはRGBへの往復を避ける。
    def blend(old, new):
        if old is new:
            return old
        return s.add(old, s.mul(weight, s.calc('SUBTRACT', new, old)))
    s.set(p, Base_Color=s.mix(weight, base, color), Roughness=blend(rough, gloss),
          Metallic=blend(metal, metallic))
    return amount


def build(shot):
    objects = shot.sc.objects
    ports = [ob for port in shot.cape.ports for ob in port.children
             if ob.name.startswith(('Inconel wall', 'Bell rib'))]
    assert sum(ob.name.startswith('Inconel wall') for ob in ports) == 5
    skin = [objects['Section 1 '+str(side)] for side in (-1,1)]
    anchors = [objects[name] for name in shot.bay_log['brackets']]
    casting = list(anchors[0].instance_collection.objects)
    clamps = [o.parent for o in shot.pistons]
    plates = shot.structural[0]
    targets = bpy.data.collections.new('I26b | metal receivers')
    for obj in dict.fromkeys([*ports, *skin, *(o for o,k in shot.straps), *shot.detail.detail,
                              *clamps, plates, *anchors, *casting]):
        targets.objects.link(obj)
    mats = {objects['Inconel wall'].active_material:'nickel',
            clamps[0].active_material:'shoe'}
    mats.update((m, 'skin') for m in list(skin[0].data.materials)[:3])
    mats.update((m, 'plate') for m in plates.data.materials)
    for o in casting:
        m = o.active_material
        mats[m] = 'manifold' if m.name.startswith('Steel manifold') else 'shoe'
    for o in shot.detail.detail:
        if o.type == 'CURVE' and o.parent in shot.cape.ports:
            mats[o.active_material] = 'feed'
    shot.rim_finish = [surface(m, k, shot.cape.hero) for m,k in mats.items()]
    shot.rim_lights = []
    for name, parent, rgb, w, h in [
        ('Cloud at sea', shot.cape.root, (.536,.754,1.), 5., 14.),
        ('Left spray', shot.cape.hero, (1.,.574,.292), 4.7, 5.2),
        ('Right spray', shot.cape.hero, (1.,.676,.403), 4.1, 5.6)]:
        data = bpy.data.lights.new('I26b | '+name, 'AREA')
        data.color, data.energy = rgb, 0.
        data.shape, data.size, data.size_y = 'RECTANGLE', w, h
        data.volume_factor = 0.
        ob = bpy.data.objects.new(data.name, data)
        ob.parent = parent
        ob.visible_camera = False
        ob.visible_volume_scatter = False
        ob.light_linking.receiver_collection = targets
        shot.sc.collection.objects.link(ob)
        shot.rim_lights.append(ob)
    shot.dawn.update()
    return dict(receivers=len(targets.objects), materials={m.name:k for m,k in mats.items()})


def update(shot, f):
    a = f-SHIFT
    fade = 1.-smooth(f, 519, 602)
    finish = smooth(f, 195, 259)*fade
    for value in shot.rim_finish:
        value.default_value = finish
    # 光束は圧力と露光に従う。低露光時も全段は戻さない。
    ev = shot.sc.view_settings.exposure
    gain = min(1.13, max(.55, 2.**(-.73*(ev+1.09))))
    lift = smooth(height(f), .14, 7.3)
    gas = (.23*smooth(a, IGNITION+7, IGNITION+34)+.77*thrust(a))*fade
    scatter = gain*gas*(.41+.59*lift)
    def place(lamp, pos, aim, watts):
        lamp.location = pos
        lamp.rotation_euler = (Vector(pos)-Vector(aim)).to_track_quat('Z','Y').to_euler()
        lamp.data.energy = watts
    place(shot.rim_lights[0], (-17., 16., 9.), (0., 2., 5.), 2450.*finish*gain)
    for i, lamp in enumerate(shot.rim_lights[1:]):
        sign = 2*i-1
        # 混合層の流れを2周期でずらし、細長い反射が軸上を一斉に走らないようにする。
        drift = .48*sin(.101*a+2.3*i)+.21*sin(.243*a-1.3*i)
        loc = (sign*(10.17+.62*drift), 10.04+sign*drift, -.29-1.56*lift+.54*drift)
        place(lamp, loc, (0., 1., 3.24), (1070.-i*230.)*scatter*(1.+.088*drift))
    return dict(finish=finish, ev=ev, gain=gain, gas=gas, lift=lift,
                watts=[lamp.data.energy for lamp in shot.rim_lights],
                centers=[list(lamp.location) for lamp in shot.rim_lights])
