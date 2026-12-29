"""肘の荷重による布のつぶれを、左袖だけに紙面からの距離で付ける。"""
import numpy as np


def install(shot):
    from frame04 import LOCATION, ROTATION
    from desk_check import PAPER
    from mathutils import Vector
    from knuckle40.fingers import BODY, PREFIX

    body = shot.sc.objects[BODY]
    mesh = body.data
    mask = 'Cradle left sleeve'
    names = [g.name for g in body.vertex_groups]
    tags = [names[max(v.groups, key=lambda w: w.weight).group] if v.groups else ''
            for v in mesh.vertices]
    selected = np.isin(tags, ('L_Upperarm', 'L_Forearm'))
    assert selected.any() and not mesh.attributes.get(mask)
    field = mesh.attributes.new(mask, 'FLOAT', 'POINT')
    field.data.foreach_set('value', np.ascontiguousarray(selected, 'f'))
    mesh.update()

    # K40の露光検査に入る前に布だけを押す。従来版の全頂点照合時は
    # K40ごと無効になるため、元のシーンの検査と撮影時の検査を分けられる。
    group = body.modifiers[PREFIX+'Profile'].node_group
    source, = [node for node in group.nodes if node.bl_idname == 'NodeGroupInput']
    destinations = [link.to_socket for link in source.outputs[0].links]
    assert len(destinations) == 1
    new = group.nodes.new

    def plug(node, key, value):
        if hasattr(value, 'is_output'):
            group.links.new(value, node.inputs[key])
        else:
            node.inputs[key].default_value = value

    def calc(op, a, b, vector=False):
        node = new('ShaderNodeVectorMath' if vector else 'ShaderNodeMath')
        node.operation = op
        plug(node, 0, a)
        plug(node, 'Scale' if op == 'SCALE' else 1, b)
        return node.outputs['Value' if op == 'DOT_PRODUCT' else 0]

    # 人物の原点自体も動く。描画中のサブフレームの人物から見た紙面を使う。
    sheet = shot.sc.objects['WS_Blueprint_Sheet']
    assert (sheet.matrix_world.translation-(LOCATION+ROTATION @ Vector(PAPER))).length < .0001
    relative = new('GeometryNodeObjectInfo')
    relative.transform_space = 'RELATIVE'
    plug(relative, 'Object', sheet)
    orient = new('FunctionNodeRotateVector')
    up = sheet.matrix_world.to_quaternion().inverted() @ (ROTATION @ Vector((0., 0., 1.)))
    plug(orient, 'Vector', up)
    plug(orient, 'Rotation', relative.outputs['Rotation'])
    normal = orient.outputs[0]
    origin = relative.outputs['Location']
    unit = 1000.*body.matrix_world.to_scale().x
    position = new('GeometryNodeInputPosition').outputs[0]
    arm = new('GeometryNodeInputNamedAttribute')
    arm.data_type = 'FLOAT'
    plug(arm, 'Name', mask)

    # mm。紙面の0.46mm上に漸近する滑らかな下限。微分を正に保ち、
    # 低い皺も平らに潰し切らない。紙から4〜12mmで原形に戻す。
    delta = calc('SUBTRACT', position, origin, True)
    height = calc('MULTIPLY', calc('DOT_PRODUCT', delta, normal, True), unit)
    y = calc('SUBTRACT', height, .46)
    radius = calc('SQRT', calc('ADD', calc('MULTIPLY', y, y), 1.6**2), 0.)
    lift = calc('MULTIPLY', calc('SUBTRACT', radius, y), .5/unit)
    fade = new('ShaderNodeMapRange')
    fade.interpolation_type = 'SMOOTHERSTEP'
    fade.clamp = True
    for i, value in enumerate((height, 4., 12., 1., 0.)):
        plug(fade, i, value)
    gate = calc('MULTIPLY', fade.outputs[0], arm.outputs['Attribute'])
    adjust = new('GeometryNodeSetPosition')
    adjust.label = 'Cradle left sleeve on paper'
    plug(adjust, 'Geometry', source.outputs[0])
    plug(adjust, 'Offset', calc('SCALE', normal, calc('MULTIPLY', gate, lift), True))
    for dest in destinations:
        group.links.new(adjust.outputs[0], dest)
    group.update_tag()
    assert all(link.is_valid for link in group.links)
    shot.office.update()
