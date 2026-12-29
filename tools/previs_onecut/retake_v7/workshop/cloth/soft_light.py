"""Cloth02 で顔の材質の効きだけを調整する。照明・手・袖・髪は Cloth01 と同じ。"""
import textile
from finish29 import blend
from workshop import drive
from materials import Shader
from designer_source import BODY


class FaceResponse:
    """肌の4入力を結線するところだけ、元の反応に近づける。"""
    weights = dict(Base_Color=.554, Roughness=.621, Specular_IOR_Level=.615, Sheen_Weight=.56)

    def __init__(self, shader, node):
        self.shader, self.principled = shader, node
        self.changes = 0

    def __getattr__(self, key):
        return getattr(self.shader, key)

    def set(self, node, **values):
        if node == self.principled and 'Sheen_Weight' in values:
            assert set(values)==set(self.weights)
            self.changes += 1
            for key, factor in self.weights.items():
                raw = drive(node, key.replace('_',' '))
                target = values[key]
                if key == 'Base_Color':
                    # 元の肌の領域マスクを維持し、乗算量を下げる。
                    mix = target.node
                    assert mix.type == 'MIX_RGB' and mix.blend_type == 'MULTIPLY'
                    self.out(mix, 0, self.mul(factor,drive(mix,0)))
                else:
                    values[key] = blend(self.shader, factor, raw, target)
        return self.shader.set(node, **values)


def install(shot):
    body = shot.sc.objects[BODY]
    textile.valleys(body)
    s = Shader(body.active_material.node_tree)
    node = s.tree.nodes['Principled BSDF']
    rest = s.node('Attribute', attribute_name='NB rest').outputs['Vector']
    valley = s.node('Attribute', attribute_name='C7 valley').outputs['Fac']
    when = textile.amount(s)
    textile.sleeve(s, node, when, rest, valley)
    face = FaceResponse(s, node)
    textile.complexion(face, node, when, rest, valley)
    assert face.changes == 1
    trees = (s.tree, textile.cuff(shot.sc.objects['Sleeve turnback']),
             textile.fibres(shot.sc.objects['Brushed hair']))
    for tree in trees:
        assert all(link.is_valid for link in tree.links)
        tree.update_tag()
    shot.office.update()
    return trees
