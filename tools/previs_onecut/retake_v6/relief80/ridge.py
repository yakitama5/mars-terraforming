"""顎を支える橈側の輪郭と伸筋。T75 の局所座標は手首原点、単位 mm。"""
from designer_source import BODY
from materials import Shader, connect
from finish29 import blend, bump, layer
from workshop import drive


def install(shot, *, web=False):
    body = shot.sc.objects[BODY]
    tree = body.modifiers['K40 Profile'].node_group
    new = tree.nodes.new
    s = Shader(tree)
    add, mul, ramp = s.add, s.mul, s.range

    def field(name, kind='FLOAT'):
        n = new('GeometryNodeInputNamedAttribute')
        n.data_type = kind
        n.inputs['Name'].default_value = name
        return n.outputs['Attribute']

    def product(a, *others):
        for b in others:
            a = mul(a, b)
        return a

    def bell(delta, width):
        u = mul(delta, 1./width)
        return s.calc('EXPONENT', mul(-1., mul(u, u)))

    x, y, z = s.node('SeparateXYZ', field('T75 local', 'FLOAT_VECTOR')).outputs[:3]
    frame = new('GeometryNodeInputSceneTime').outputs['Frame']
    area = product(ramp(frame, 155., 133.), ramp(field('T75 skin'), .52, .96),
                   ramp(x, 1., 21.), ramp(y, -107., -62.), ramp(y, 121., 91.),
                   ramp(z, -39., -22.), ramp(field('K40 digit'), .45, .015))
    # 母指中手骨と示指中手骨の間も重量タグは digit。全指を外すと、
    # カメラに向く甲の大部分がマスクから抜け落ちる。末節は実寸で除外。
    extend = web
    if extend:
        base = product(ramp(frame, 155., 133.), ramp(field('T75 skin'), .52, .96),
                       ramp(x, 8., 27.), ramp(x, 81., 61.), ramp(y, 123., 93.),
                       ramp(y, 8., 28.), ramp(z, -49., -28.))
        area = s.calc('MAXIMUM', area, base)

    def sweep(center, length, height, slope, width):
        # 長軸に沿って手首断面上の頂点を移動。前腕では骨に沿い、甲で分岐する。
        v = add(y, -center)
        u = add(add(z, -height), mul(-slope, v))
        return mul(bell(v, length), bell(u, width))

    # 橈骨の遠位端、手根のくびれ、示指中手骨の背側。輪郭にも届く幅を持たせる。
    radius = sweep(-38., 48., 4., .13, 13.)
    head = sweep(-3., 14., 10., -.14, 14.)
    waist = sweep(18., 14., 8., -.21, 21.)
    index = sweep(68., 44., 16., -.085, 8.)
    joint = sweep(101., 15., 13., -.17, 12.)
    # 橈側の母指伸筋に囲まれた谷と、第一背側骨間筋から母指球への折れ。
    hollow = sweep(37., 23., -3., -.22, 9.)
    web = sweep(72., 21., 1., -.16, 10.)
    fold = sweep(72., 20., -11., -.27, 6.5)
    load = sweep(68., 19., -23., -.25, 12.)
    cord = sweep(43., 45., 6., -.32, 4.9)
    border = sweep(30., 37., -14., -.26, 5.1)
    crest = add(index, add(cord, mul(.68, border)))
    cap = add(head, add(load, joint))
    valley = add(mul(.66, waist), add(hollow, fold))
    arch = add(add(mul(2.4, radius), mul(2.85, cap)), mul(2.55, web))
    depth = add(arch, add(mul(2.22, crest), mul(-3.45, valley)))
    depth = mul(4.3, s.calc('TANH', mul(.23256, depth)))
    if extend:
        # 指間膜に乗る滑らかな隆起、二指の骨へ抜ける筋。既存の接触保護を維持。
        depth = mul(depth, ramp(field('K40 digit'), .06, .425, 1., .435))

    # T75 の広がった変位には足さず、隣接平均後に元の法線に沿って断面を置換。
    # 直後の K40 距離保護と mm 換算を引き継ぐ。指の巻き込みは平均の外で遮断。
    blur, = [n for n in tree.nodes if n.bl_idname == 'GeometryNodeBlurAttribute'
             and n.data_type == 'FLOAT_VECTOR' and n.inputs['Iterations'].default_value == 4]
    old = blur.outputs[0]
    dest, = [link.to_socket for link in old.links]
    normal = blur.inputs['Value'].links[0].from_node.inputs[0].links[0].from_socket
    move = s.plus(s.scale(old, add(1., mul(-1., area))), s.scale(normal, mul(area, depth)))
    connect(tree, dest, move)
    out = next(n for n in tree.nodes if n.bl_idname == 'NodeGroupOutput')
    geo = out.inputs[0].links[0].from_socket
    for name, kind, value in [('R80 area', 'FLOAT', area),
                              ('R80 form', 'FLOAT_VECTOR', s.node('CombineXYZ', crest, cap, valley).outputs[0])]:
        store = new('GeometryNodeStoreNamedAttribute')
        store.domain = 'POINT'
        store.data_type = kind
        store.inputs['Name'].default_value = name
        tree.links.new(geo, store.inputs['Geometry'])
        tree.links.new(value, store.inputs['Value'])
        geo = store.outputs[0]
    tree.links.new(geo, out.inputs[0])
    assert all(link.is_valid for link in tree.links)
    tree.update_tag()
    skin(body)
    body.update_tag()
    shot.office.update()


def skin(body):
    s = Shader(body.active_material.node_tree)
    add, mul, ramp = s.add, s.mul, s.range
    area = s.node('Attribute', attribute_name='R80 area').outputs['Fac']
    form = s.node('Attribute', attribute_name='R80 form').outputs['Vector']
    p = s.node('Attribute', attribute_name='T75 local').outputs['Vector']
    crest, cap, valley = s.node('SeparateXYZ', form).outputs[:3]
    grain = layer(s, p, .49, 2., 22.)
    mottling = layer(s, p, .085, 3., 33.)
    # 引っ張られる面は淡く、屈曲部には血色を残す。溝は形状の陰影と同じ位置。
    tint = s.mix(ramp(mottling, .2, .79), (.307, .103, .059), (.376, .132, .084))
    tint = s.mix(mul(.53, crest), tint, (.518, .216, .139))
    tint = s.mix(mul(.59, cap), tint, (.395, .094, .049))
    tint = s.mix(mul(.72, valley), tint, (.137, .042, .031))
    height = add(mul(.34, grain), add(mul(1.32, crest), mul(-1., valley)))
    rough = add(ramp(grain, .2, .78, .46, .64), mul(-.11, crest))
    node = s.tree.nodes['Principled BSDF']
    normal = drive(node, 'Normal')
    detail = bump(s, normal, height, .00059)
    s.set(node, Base_Color=s.mix(area, drive(node, 'Base Color'), tint),
          Roughness=blend(s, area, drive(node, 'Roughness'), rough),
          Normal=s.plus(s.scale(normal, add(1., mul(-1., area))), s.scale(detail, area)))
    s.tree.update_tag()
    assert all(link.is_valid for link in s.tree.links)
