"""左手の節の血色と散乱、伸筋腱の細いハイライト。支給肌の座標に追従。"""


def install(shot):
    from designer_source import BODY
    from finish29 import bump, blend, layer
    from materials import Shader
    from workshop import drive

    body = shot.sc.objects[BODY]
    tree = body.modifiers['K40 Profile'].node_group
    shape = Shader(tree)
    out = next(n for n in tree.nodes if n.bl_idname == 'NodeGroupOutput')
    frame = tree.nodes.new('GeometryNodeInputSceneTime').outputs['Frame']
    # カットを跨ぐ材質差を避ける。左手がまだフレーム外の間に入れ、紙面で解除。
    amount = shape.mul(shape.range(frame, 45., 51.), shape.range(frame, 172., 147.))
    store = tree.nodes.new('GeometryNodeStoreNamedAttribute')
    store.domain = 'POINT'
    store.data_type = 'FLOAT'
    store.inputs['Name'].default_value = 'Support V7'
    tree.links.new(out.inputs[0].links[0].from_socket, store.inputs['Geometry'])
    tree.links.new(amount, store.inputs['Value'])
    tree.links.new(store.outputs[0], out.inputs[0])
    assert all(link.is_valid for link in tree.links)
    tree.update_tag()

    s = Shader(body.active_material.node_tree)
    plus, mul, ramp = s.add, s.mul, s.range

    def field(name):
        return s.node('Attribute', attribute_name=name).outputs['Fac']

    p = s.node('Attribute', attribute_name='T75 local').outputs['Vector']
    fingers = field('K40 L fingers')
    region = s.calc('MAXIMUM', fingers, field('T75 skin'))
    y = s.node('SeparateXYZ', p).outputs['Y']
    region = mul(field('Support V7'), mul(ramp(y, -88., -6.), ramp(region, .12, .97)))
    tendon = s.calc('MAXIMUM', field('K40 tendon'), field('P56 crest'))
    valley = field('P56 hollow')
    knuckle = field('P56 warmth')
    tone = layer(s, p, .062, 3., 44.)
    grain = layer(s, p, .37, 2., 31.)
    # 手の甲を一枚の白い面にせず、指先は散乱光を少し多めに通す。
    scale = plus(ramp(tone, .18, .82, .74, .96), mul(.22, tendon))
    scale = plus(scale, plus(mul(-.23, valley), mul(.48, fingers)))
    mask = mul(region, ramp(knuckle, .12, .96))
    height = plus(mul(.3, grain), plus(mul(.97, tendon), mul(-.86, valley)))
    node = s.tree.nodes['Principled BSDF']
    normal = drive(node, 'Normal')
    fine = bump(s, normal, height, .00049)
    albedo = drive(node, 'Base Color')
    hue = s.vec('MULTIPLY', albedo, s.scale((1., 1.045, 1.11), scale))
    tint = s.mix(mul(.23, mask), hue, (.48, .138, .083))
    rough = drive(node, 'Roughness')
    s.set(node, Base_Color=s.mix(region, albedo, tint),
          Normal=s.plus(s.scale(normal, plus(1., mul(-1., region))), s.scale(fine, region)),
          Roughness=plus(rough, mul(region, plus(mul(-.09, tendon), mul(.03, valley)))),
          Subsurface_Weight=blend(s, region, drive(node, 'Subsurface Weight'),
                                  plus(.11, mul(.119, fingers))))
    assert all(link.is_valid for link in s.tree.links)
    s.tree.update_tag()
    body.update_tag()
    shot.office.update()
