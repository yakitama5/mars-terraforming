"""Cradle01 の素材だけを変える。頂点や輪郭、照明を動かさない。"""
import numpy as np
from designer_source import BODY
from finish29 import blend, bump, layer
from materials import Shader
from workshop import drive


def valleys(body):
    # 姿勢で変わる皺の深さ。変形後の表面の近傍平均との差を法線へ射影する。
    tree = body.modifiers['K40 Profile'].node_group
    s = Shader(tree)
    output = next(n for n in tree.nodes if n.bl_idname == 'NodeGroupOutput')
    position = tree.nodes.new('GeometryNodeInputPosition').outputs[0]
    normal = tree.nodes.new('GeometryNodeInputNormal').outputs[0]
    smooth = tree.nodes.new('GeometryNodeBlurAttribute')
    smooth.data_type = 'FLOAT_VECTOR'
    smooth.inputs['Iterations'].default_value = 6
    tree.links.new(position, smooth.inputs['Value'])
    delta = s.vec('SUBTRACT', smooth.outputs['Value'], position)
    scale = body.matrix_world.to_scale()
    assert abs(max(scale)-min(scale)) < 1.e-5
    mm = s.mul(s.vec('DOT_PRODUCT', delta, normal), 1000.*scale.x)
    field = tree.nodes.new('GeometryNodeStoreNamedAttribute')
    field.domain = 'POINT'
    field.data_type = 'FLOAT'
    field.inputs['Name'].default_value = 'C7 valley'
    tree.links.new(output.inputs[0].links[0].from_socket, field.inputs['Geometry'])
    tree.links.new(mm, field.inputs['Value'])
    tree.links.new(field.outputs['Geometry'], output.inputs[0])
    assert all(link.is_valid for link in tree.links)
    tree.update_tag()
    body.update_tag()


def amount(s):
    # 同じ素材の旧版へ切り替わる区間で反応を徐々に戻す。
    value = s.value('C7 exposure', 0.)
    for frame, level in ((45, 0.), (59, 1.), (161, 1.), (176, 0.)):
        value.default_value = level
        value.keyframe_insert(data_path='default_value', frame=frame)
    return value


def yarn(s, p, base, fold, raise_mm):
    # 旧来の 1mm 以下の肌理を残し、その上へ長く続く糸束を通す。
    # 三次元の素材座標を使い、肩や肘を動かした際の滑りを避ける。
    along = s.vec('MULTIPLY', p, (1., .11, 1.))
    across = s.vec('MULTIPLY', p, (.23, 1., .28))
    warp = layer(s, along, .165, 1.6, 6.)
    weft = layer(s, across, .242, 1.5, 12.)
    slack = layer(s, s.vec('MULTIPLY', p, (1., .26, .88)), .039, 1.3, 16.)
    nap = blend(s, .35, warp, weft)
    shade = s.add(s.range(nap, .18, .82, .865, 1.081), s.mul(-.213, fold))
    tint = s.scale((1., 1.003, 1.023), shade)
    rough = s.add(s.range(nap, .21, .78, .755, .538), s.mul(.094, fold))
    sheen = s.mul(s.range(slack, .19, .79, .131, .267), s.add(1., s.mul(-.51, fold)))
    height = s.add(slack, s.mul(.214, nap))
    return tint, rough, sheen, bump(s, base, height, raise_mm*.001)


def sleeve(s, node, when, rest, valley):
    field = s.node('Attribute', attribute_name='Cuff weave').outputs['Fac']
    mask = s.mul(when, s.range(field, .51, .96))
    # 左右上腕の静止形状の主軸を揃え、肩・袖口の境界でも向きが飛ばないようにする。
    x, y, z = s.node('SeparateXYZ', rest).outputs
    local = s.node('CombineXYZ', s.calc('ABSOLUTE', x), y, z).outputs[0]
    local = s.plus(local, (-272., -65., -1206.))
    axes = ((.928, .114, .354), (.371, -.321, -.871), (.014, .940, -.341))
    p = s.node('CombineXYZ', *(s.vec('DOT_PRODUCT', local, v) for v in axes)).outputs[0]
    fold = s.range(valley, -.34, 2.19)
    normal = drive(node, 'Normal')
    tint, rough, sheen, fine = yarn(s, p, normal, fold, 1.17)
    s.set(node, Base_Color=s.mix(mask, drive(node, 'Base Color'), tint, op='MULTIPLY'),
          Roughness=blend(s, mask, drive(node, 'Roughness'), rough),
          Sheen_Weight=blend(s, mask, drive(node, 'Sheen Weight'), sheen),
          Normal=s.plus(s.scale(normal, s.add(1., s.mul(-1., mask))), s.scale(fine, mask)))


def cuff(obj):
    s = Shader(obj.active_material.node_tree)
    node = next(n for n in s.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    weight = amount(s)
    p = s.scale(s.node('Attribute', attribute_name='Weave').outputs['Vector'], 1000.)
    normal = drive(node, 'Normal')
    tint, rough, sheen, fine = yarn(s, p, normal, 0., .62)
    s.set(node, Base_Color=s.mix(weight, drive(node, 'Base Color'), tint, op='MULTIPLY'),
          Roughness=blend(s, weight, drive(node, 'Roughness'), rough),
          Sheen_Weight=blend(s, weight, drive(node, 'Sheen Weight'), sheen),
          Normal=s.plus(s.scale(normal, s.add(1., s.mul(-1., weight))), s.scale(fine, weight)))
    return s.tree


def complexion(s, node, when, rest, valley):
    def attribute(name):
        return s.node('Attribute', attribute_name=name).outputs['Fac']

    head = s.mul(when, s.range(attribute('Portrait head'), .58, .98))
    skin = s.range(drive(node, 'Subsurface Weight'), .008, .122)
    face = s.mul(head, s.mul(skin, s.range(attribute('S04_HairZone'), .89, .25)))
    # 制作済みの目、瞼、眉毛の反射を保護。支給8K UVでの範囲。
    uv = s.node('TexCoord').outputs['UV']
    px = s.plus(s.vec('MULTIPLY', uv, (-8192.,8192.,0.)), (5250.,-6312.,0.))
    for x, y in ((613.,523.), (258.,515.)):
        d = s.vec('MULTIPLY', s.plus(px, (-x,-y,0.)), (.008,.0118,0.))
        face = s.mul(face, s.range(s.vec('DOT_PRODUCT',d,d), .67, 1.43))
    oil = s.range(attribute('S04_Tzone'), .026, .673)
    pocket = s.range(valley, .048, .84)
    tone = layer(s, rest, .058, 1.8, 22.)
    hue = s.mix(s.range(tone, .22, .76), (.905,.853,.852), (1.057,1.049,1.082))
    hue = s.scale(hue, s.add(1., s.mul(-.128, pocket)))
    gloss = s.add(s.range(tone, .2, .81, .565, .456), s.mul(-.161, oil))
    level = s.add(.298, s.mul(.148, oil))
    s.set(node, Base_Color=s.mix(face, drive(node, 'Base Color'), hue, op='MULTIPLY'),
          Roughness=blend(s, s.mul(.76, face), drive(node, 'Roughness'), gloss),
          Specular_IOR_Level=blend(s, face, drive(node, 'Specular IOR Level'), level),
          Sheen_Weight=blend(s, face, drive(node, 'Sheen Weight'), .078))
    # 頭髪の地の部分。生え際を避け、地肌から十分離れたところでだけ反応させる。
    hair = s.mul(head, s.range(attribute('S04_HairDepth'), .35, .99))
    pigment = layer(s, s.vec('MULTIPLY', rest, (1.,.34,.65)), .058, 2., 27.)
    light = s.range(pigment, .17, .824, .815, 1.096)
    s.set(node, Base_Color=s.mix(hair, drive(node,'Base Color'), s.scale((1.,1.,1.029),light), op='MULTIPLY'),
          Roughness=blend(s, hair, drive(node,'Roughness'), s.range(pigment,.18,.82,.524,.342)),
          Specular_IOR_Level=blend(s, hair, drive(node,'Specular IOR Level'), .384))


def fibres(obj):
    # 既存の5断面リボンそれぞれで、根元から毛先へ V、毛幅方向へ U を渡す。
    # 接線を実際の変形後の面から得るので、髪を縁取る光が頭について動く。
    data = obj.data
    assert not data.uv_layers and len(data.vertices) == 549000
    index = np.empty(len(data.loops), 'i')
    data.loops.foreach_get('vertex_index', index)
    assert np.all(np.diff(index.reshape(-1,4),axis=1) == (1,2,-1))
    coords = np.stack((index % 2, (index % 10//2)/4.), axis=-1).astype('f')
    uv = data.uv_layers.new(name='C7 fibre', do_init=False)
    uv.uv.foreach_set('vector', coords.ravel())
    data.update()
    s = Shader(obj.active_material.node_tree)
    node = next(n for n in s.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    when = amount(s)
    pigment = s.node('Attribute', attribute_name='pigment').outputs['Fac']
    tangent = s.node('Tangent', direction_type='UV_MAP', uv_map=uv.name).outputs[0]
    tip = s.node('SeparateXYZ', s.node('UVMap', uv_map=uv.name).outputs['UV']).outputs['Y']
    sheen = s.range(tip, .01, .96, .126, .289)
    tone = s.scale((1.,1.01,1.03), s.range(tip,.04,.97,.75,1.131))
    rough = s.range(pigment, .04, .66, .464, .312)
    s.set(node, Base_Color=s.mix(when, drive(node,'Base Color'), tone, op='MULTIPLY'),
          Roughness=blend(s, when, drive(node,'Roughness'), rough),
          Sheen_Weight=blend(s, when, drive(node,'Sheen Weight'), sheen),
          Specular_IOR_Level=blend(s, when, drive(node,'Specular IOR Level'), .441),
          Anisotropic=s.mul(.47, when), Tangent=tangent)
    return s.tree


def install(shot):
    body = shot.sc.objects[BODY]
    valleys(body)
    s = Shader(body.active_material.node_tree)
    node = s.tree.nodes['Principled BSDF']
    rest = s.node('Attribute', attribute_name='NB rest').outputs['Vector']
    valley = s.node('Attribute', attribute_name='C7 valley').outputs['Fac']
    when = amount(s)
    sleeve(s, node, when, rest, valley)
    complexion(s, node, when, rest, valley)
    trees = (s.tree, cuff(shot.sc.objects['Sleeve turnback']), fibres(shot.sc.objects['Brushed hair']))
    for tree in trees:
        assert all(link.is_valid for link in tree.links)
        tree.update_tag()
    shot.office.update()
    return trees
