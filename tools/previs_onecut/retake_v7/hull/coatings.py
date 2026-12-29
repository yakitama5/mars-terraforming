"""往路と帰路で同じ船体に張った膜。シーン番号を使うのは既存層と長さの換算だけ。"""
from hashlib import sha256
import sys

import bpy
import numpy as np

from takes import HERE, V6, STORE

sys.path.append(str(V6))
from foil72.relief import atlas, W, H
from materials import Shader


SILVER = 'AUR_silver_MLI'
WINGS = ('wing_aft_L', 'wing_aft_R', 'wing_fwd_L', 'wing_fwd_R')
HABITATS = ('hab_A', 'hab_B')
FOLD = .84
TUCK = .16
SHADE = .25
FINISH = (.371, .477)


def scripts():
    return (HERE / 'run.py', HERE / 'takes.py', HERE / 'coatings.py',
            V6 / 'foil72/relief.py')


def survey():
    return STORE / 'survey' / sha256((HERE / 'coatings.py').read_bytes()).hexdigest()[:12]


def channel(bs, key):
    pin = bs.inputs[key]
    if pin.is_linked:
        return pin.links[0].from_socket
    assert pin.type == 'VALUE'
    return pin.default_value


def linear_map(shader, key):
    tex, = [n for n in shader.tree.nodes
            if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith(key)]
    return tex.outputs['Color']


def foil(material, craft, scale):
    s = Shader(material.node_tree)
    bs = craft.principled(material)
    welt = channel(bs, 'Normal').node
    assert welt.type == 'BUMP'
    weather = channel(welt, 'Normal').node
    base = channel(weather, 'Normal').node
    stack = [layer.inputs['Distance'].default_value / scale for layer in (base, weather, welt)]
    assert np.allclose(stack, [.08 / 14.5, .00019, .0114], atol=1.e-7)
    # 旧7章の圧延筋は残し、1章で翼の座から立ち上がる大きな折り目と重ねる。
    welt.inputs['Strength'].default_value = .51
    data = atlas()
    image = bpy.data.images.new('AURORA | MLI tension', W, H, float_buffer=True, is_data=True)
    image.pixels.foreach_set(data.ravel())
    image.update()
    xyz = s.node('TexCoord').outputs['Generated']
    x, y, z = s.node('SeparateXYZ', xyz).outputs
    angle = s.calc('ARCTAN2', s.add(y, -.5), s.add(x, -.5))
    coord = s.node('CombineXYZ', s.add(.5, s.mul(angle, 1/(2*np.pi))),
                   s.add(.5/H, s.mul(z, 1-1/H)), 0.).outputs[0]
    tex = s.node('TexImage', coord, image=image, extension='REPEAT')
    du, dz, valley = s.node('SeparateXYZ', tex.outputs['Color']).outputs
    tangent = s.node('CombineXYZ', s.mul(-1., s.calc('SINE', angle)),
                     s.calc('COSINE', angle), 0.).outputs[0]

    def axis(v):
        world = s.node('VectorTransform', v, vector_type='VECTOR',
                       convert_from='OBJECT', convert_to='WORLD').outputs[0]
        return s.node('VectorMath', world, operation='NORMALIZE').outputs[0]

    # 引っ張られた広い面に対して、強く折り込んだ裏側の曲がりだけは元の深さを保つ。
    bend = s.add(FOLD, s.mul(TUCK, valley))
    pu, pz = [s.mul(bend, s.add(-1., s.mul(2., v))) for v in (du, dz)]
    slope = s.plus(s.scale(axis(tangent), pu), s.scale(axis((0., 0., 1.)), pz))
    normal = s.node('VectorMath', s.plus(channel(bs, 'Normal'), slope),
                    operation='NORMALIZE').outputs[0]
    ridge = s.range(s.vec('DOT_PRODUCT', slope, slope), .0007, .088)
    pressure = s.noise(s.vec('MULTIPLY', xyz, (1., 1., .51)), 5.3, 2., .53, .12)
    gloss = s.mix(.59, channel(bs, 'Roughness'), s.range(pressure, .26, .74, *FINISH))
    gloss = s.add(gloss, s.add(s.mul(.071, ridge), s.mul(.066, valley)))
    color = s.scale(channel(bs, 'Base Color'), s.add(1., s.mul(-SHADE, valley)))
    s.set(bs, Normal=normal, Coat_Normal=normal, Base_Color=color,
          Roughness=gloss, Coat_Roughness=s.mul(.84, gloss))
    return dict(bump_m=stack, image=sha256(data.tobytes()).hexdigest(),
                fold=FOLD, tuck=TUCK, pressure=list(FINISH),
                darkening=SHADE, grain=welt.inputs['Strength'].default_value)


def cells(material, craft):
    # 青い半導体の上にだけ反射防止ガラスを置く。白い母線とアルミ枠は原本の PBR。
    s = Shader(material.node_tree)
    bs = craft.principled(material)
    rgb = linear_map(s, 'model_basecolor')
    r, g, b = s.node('SeparateXYZ', rgb).outputs
    extra = s.add(b, s.add(s.mul(r, -.55), s.mul(g, -.45)))
    fraction = s.calc('DIVIDE', extra, s.add(.003, s.add(s.add(r, g), b)))
    cell = s.mul(s.range(fraction, .155, .398), s.range(b, .004, .024))
    xyz = s.node('TexCoord').outputs['Generated']
    lamination = s.noise(s.vec('MULTIPLY', xyz, (1., .13, .09)), 13., 2., .481, .1)
    # 斜めに見ると膜は青緑に寄る。ガラスの微小な反りはセルの並ぶ長手方向に従う。
    facing = s.node('LayerWeight', .45).outputs['Facing']
    streak = s.range(lamination, .231, .688)
    tint = s.mix(facing, (.93, 1.116, 1.083), (.814, 1.227, 1.146))
    color = s.mix(cell, channel(bs, 'Base Color'), tint, 'MULTIPLY')
    film = s.mul(cell, s.add(.26, s.mul(.148, streak)))
    s.set(bs, Base_Color=color, Coat_Weight=film, Coat_IOR=1.46,
          Coat_Normal=channel(bs, 'Normal'),
          Coat_Roughness=s.mix(streak, .167, .248),
          Roughness=s.mix(s.mul(.68, cell), channel(bs, 'Roughness'),
                          s.mix(streak, .20, .303)))
    return dict(ior=1.46, coating=[.26, .408], roughness=[.167, .248])


def habitat(material, craft):
    # 元の明度と金属度から目地と熱制御塗膜を分ける。追加摩耗はセクション両端に集中。
    s = Shader(material.node_tree)
    bs = craft.principled(material)
    value = s.node('RGBToBW', linear_map(s, 'model_basecolor')).outputs[0]
    alloy = s.node('RGBToBW', linear_map(s, 'model_metallic')).outputs[0]
    xyz = s.node('TexCoord').outputs['Generated']
    y = s.node('SeparateXYZ', xyz).outputs[1]
    grain = s.noise(s.vec('MULTIPLY', xyz, (1., .39, 1.)), 29., 3., .528, .184)
    mask = s.mul(s.range(value, .048, .126), s.range(alloy, .59, .085))
    rim = s.range(s.calc('ABSOLUTE', s.add(y, -.5)), .322, .467)
    seam = s.mul(mask, s.range(value, .349, .103))
    wear = s.mul(mask, s.mul(rim, s.range(grain, .383, .683)))
    shade = s.add(1., s.add(s.mul(-.186, seam), s.mul(-.093, wear)))
    rough = s.mix(s.mul(.57, mask), channel(bs, 'Roughness'),
                  s.range(grain, .244, .702, .36, .546))
    # 接合部だけ摩擦で少し磨かれる。凹みの中の塗料は艶が弱い。
    gloss = s.add(rough, s.add(s.mul(.086, seam), s.mul(-.126, wear)))
    s.set(bs, Base_Color=s.scale(channel(bs, 'Base Color'), shade), Roughness=gloss,
          Coat_Normal=channel(bs, 'Normal'), Coat_Roughness=s.mul(gloss, .826))
    return dict(roughness=[.36, .546], wear=.126, seam=.186)


def part(obj):
    if obj.type == 'MESH':
        return obj
    mesh, = [m for m in obj.children_recursive if m.type == 'MESH']
    return mesh


def install(items, shuttle, scene):
    assert scene in (1, 7) and shuttle.S == 14.5
    names = (SILVER, *HABITATS, *WINGS)
    objects = {name: part(items[name]) for name in names}
    assert len({obj.active_material for obj in objects.values()}) == 4
    assert len({objects[name].active_material for name in WINGS}) == 1
    for obj in objects.values():
        assert len(obj.material_slots) == 1
        # 太陽電池は4枚で1つのメッシュを共有する。窓や航法灯と材質が共用なら停止。
        assert all(o in objects.values() for o in bpy.data.objects if o.type == 'MESH'
                   and any(slot.material == obj.active_material for slot in o.material_slots))
    craft = shuttle.craft
    if scene == 1:
        for seed, name in enumerate(HABITATS, 623):
            m = objects[name].active_material
            shuttle.protect(m, False, seed)
            layer = channel(craft.principled(m), 'Normal').node
            layer.inputs['Distance'].default_value /= shuttle.S
    silver = objects[SILVER]
    assert np.allclose(silver.data.texspace_size, [2., 2., 2.5])
    assert np.allclose(silver.data.texspace_location, 0.)
    scale = 1. if scene == 1 else shuttle.S
    result = {SILVER: foil(silver.active_material, craft, scale)}
    result['solar'] = cells(objects[WINGS[0]].active_material, craft)
    for name in HABITATS:
        result[name] = habitat(objects[name].active_material, craft)
    transform = items['AURORA_ROOT'].matrix_world.inverted()
    bounds = {}
    for name, ob in objects.items():
        tree = ob.active_material.node_tree
        assert all(link.is_valid for link in tree.links)
        box = np.c_[np.asarray(ob.bound_box), np.ones(8)]
        local = np.asarray(transform @ ob.matrix_world)
        bounds[name] = dict(mesh=ob.data.name, order=len(ob.data.vertices),
                            corners=(box @ local.T).tolist(), material=ob.active_material.name,
                            nodes=len(tree.nodes), links=len(tree.links))
    return dict(stage=scene, space=scale, layers=result, bounds=bounds)
