"""握りを保ち、肘を畳んだ一瞬だけ右前腕の皮膚を逃がす。"""
from mathutils import Vector
from timing import source

VERTEX = 2058
# 590.93 で2組の分離軸を共有できる向き。変形後のオブジェクト座標、単位 m。
OFFSET = (5.6e-6, -1.2e-6, 5.1e-6)
WEIGHTS = [(590.25, 0.), (590.50, 1.), (591.125, 1.), (591.50, 0.)]


def install(body):
    reference = Vector((.01799628, -.17441195, .6365043))
    # 組み立て時の頂点番号は、単体検査用の保存と開き直しで変わることがある。
    # 同じ原点の前腕上の点を座標から特定し、一意なときだけ補正する。
    hits = [v.index for v in body.data.vertices if (v.co - reference).length < 1.e-6]
    assert len(hits)==1,hits
    vertex,=hits
    # 既存の屈曲・平滑化すべての後段。隣接点へ変位が広がるのを防ぐ。
    tree = body.modifiers['Folding | cubital fossa'].node_group
    assert tree.users == 1 and 'Elbow clearance' not in tree.nodes
    target = next(n for n in tree.nodes if n.type == 'GROUP_OUTPUT').inputs['Geometry']
    prior = target.links[0].from_socket
    index = tree.nodes.new('GeometryNodeInputIndex')
    select = tree.nodes.new('FunctionNodeCompare')
    select.data_type = 'INT'
    select.operation = 'EQUAL'
    left, right = [v for v in select.inputs if v.type == 'INT' and v.enabled]
    tree.links.new(index.outputs[0], left)
    right.default_value = vertex
    patch = tree.nodes.new('GeometryNodeSetPosition')
    patch.name = 'Elbow clearance'
    tree.links.new(prior, patch.inputs['Geometry'])
    tree.links.new(select.outputs[0], patch.inputs['Selection'])
    tree.links.new(patch.outputs['Geometry'], target)
    offset = patch.inputs['Offset']
    for f, w in WEIGHTS:
        offset.default_value = Vector(OFFSET) * w
        offset.keyframe_insert('default_value', frame=source(f))
    return dict(vertex=vertex, reference_vertex=VERTEX, local_offset_m=OFFSET, timing=WEIGHTS)
