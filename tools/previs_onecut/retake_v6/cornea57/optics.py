"""支給原画の白い反射を着色から外し、窓の照りは涙膜の鏡面に残す。"""
from designer_source import BODY
from materials import Shader
from workshop import drive


def install(shot):
    sc = shot.sc
    tree = sc.objects[BODY].active_material.node_tree
    s = Shader(tree)
    outer = drive(tree.nodes['Principled BSDF'], 'Base Color').node
    inner = drive(outer, 1).node
    assert inner.type == outer.type == 'MIX_RGB'
    assert not any(n.label == 'C57 lamp' for n in tree.nodes)
    for mix in (inner, outer):
        # portrait41 の半径から視線補正済みUVを逆引き。左右のノード順に依存しない。
        iris = drive(mix, 2)
        radius = drive(drive(iris.node, 0).node, 0)
        assert radius.node.operation == 'DISTANCE'
        q = drive(radius.node, 0).node
        uv = drive(drive(q, 0).node, 0)
        src, = [l.to_node for l in uv.links if l.to_node.type == 'TEX_IMAGE']
        assert src.image.name.startswith("tripo_image_fda613f5_0")
        _, green, blue = s.node('SeparateXYZ', src.outputs[0]).outputs
        # 明るく無彩色に近い原画の芯のみ。外縁や白目を拾わない。
        white = s.range(s.calc('MINIMUM', green, blue), .052, .238)
        glint = s.mul(white, s.range(radius, .43, .76, 1., 0.))
        glint.node.label = 'C57 lamp'
        # 元の放射模様と上瞼の影を通し、褐色を外側ほど深くする。
        falloff = s.range(radius, .49, .86)
        tint = s.mix(falloff, (.54, .68, .98), (.29, .47, .74))
        pigment = s.vec('MULTIPLY', iris, tint)
        pupil = s.range(radius, .38, .53)
        depth = s.mix(pupil, (.003, .0025, .0022), pigment)
        # 着色の手前の原画へ戻す。反射にも元の照明と瞼が掛かる。
        original = drive(mix, 1)
        lamp = s.scale(original, 1.24)
        s.out(mix, 2, s.mix(glint, depth, lamp))
    film, = {m for ob in sc.objects if ob.type == 'MESH' for m in ob.data.materials
             if m and m.name.startswith('Mat_S04_CorneaFilm')}
    f = Shader(film.node_tree)
    wet, = [n for n in f.tree.nodes if n.type == 'BSDF_GLOSSY']
    assert not wet.inputs['Color'].is_linked
    # 同じ角膜・同じまぶたの透過率。鏡面の向きが上向きの領域に夜空の色を残す。
    reflected = f.node('TexCoord').outputs['Reflection']
    elevation = f.vec('DOT_PRODUCT', reflected, (0., 0., 1.))
    sky = f.range(elevation, -.12, .29)
    sky.node.label = 'C57 window'
    f.set(wet, Color=f.mix(sky, (.37, .385, .405), (.49, .69, .94)))
    for graph in (tree, film.node_tree):
        graph.update_tag()
        assert all(link.is_valid for link in graph.links)
    return dict(iris=2, film=film.name)
