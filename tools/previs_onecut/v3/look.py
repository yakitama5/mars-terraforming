"""共通の光学処理。レンダー寸法から生成し、原画に焼き込む。"""
import bpy
import numpy as np
from mathutils import Vector
from math import radians, sin, cos
from pathlib import Path

SKY = Path(__file__).resolve().parents[1]/'assets/cosmos/eso0932a_milky_way.jpg'


def sky(scene, azimuth, elevation, slope, gain):
    # ESO/S. Brunier, https://www.eso.org/public/images/eso0932a/ （回転、色調整）
    tree = scene.world.node_tree
    new, link = tree.nodes.new, tree.links.new
    bg = next(n for n in tree.nodes if n.type == 'BACKGROUND')
    stars = bg.inputs['Color'].links[0].from_socket
    coord = new('ShaderNodeTexCoord').outputs['Generated']
    a, e, i = map(radians, (azimuth, elevation, slope))
    center = Vector((sin(a)*cos(e), cos(a)*cos(e), sin(e)))
    right = Vector((cos(a), -sin(a), 0))
    tangent = right*cos(i) + right.cross(center)*sin(i)
    rot = new('ShaderNodeCombineXYZ')
    for socket, axis in zip(rot.inputs, (center, -tangent, tangent.cross(center))):
        dot = new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        link(coord, dot.inputs[0])
        dot.inputs[1].default_value = axis
        link(dot.outputs['Value'], socket)
    env = new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(str(SKY), check_existing=True)
    link(rot.outputs[0], env.inputs[0])
    color = new('ShaderNodeVectorMath')
    color.operation = 'MULTIPLY'
    color.inputs[1].default_value = (.68*gain, .86*gain, 1.24*gain)
    link(env.outputs[0], color.inputs[0])
    add = new('ShaderNodeVectorMath')
    add.operation = 'ADD'
    link(stars, add.inputs[0])
    link(color.outputs[0], add.inputs[1])
    select = new('ShaderNodeMixRGB')
    link(new('ShaderNodeLightPath').outputs['Is Camera Ray'], select.inputs[0])
    select.inputs[1].default_value = (.001, .0016, .003, 1)
    link(add.outputs[0], select.inputs[2])
    link(select.outputs[0], bg.inputs['Color'])


def weather(material):
    if not material.node_tree:
        return
    tree = material.node_tree
    new, link = tree.nodes.new, tree.links.new
    for bs in list(tree.nodes):
        if bs.type != 'BSDF_PRINCIPLED':
            continue
        xyz = new('ShaderNodeTexCoord').outputs['Generated']
        stretch = new('ShaderNodeVectorMath')
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (15, 1, 12)
        link(xyz, stretch.inputs[0])
        def noise(source, scale):
            n = new('ShaderNodeTexNoise')
            n.inputs['Scale'].default_value = scale
            n.inputs['Detail'].default_value = 4
            link(source, n.inputs[0])
            return n.outputs['Fac']
        def adjust(socket, typ, factor, source):
            n = new('ShaderNodeMixRGB')
            n.blend_type = typ
            n.inputs[0].default_value = factor
            if socket.is_linked:
                link(socket.links[0].from_socket, n.inputs[1])
            elif socket.type == 'VALUE':
                n.inputs[1].default_value = (*([socket.default_value]*3), 1)
            else:
                n.inputs[1].default_value = socket.default_value
            link(source, n.inputs[2])
            link(n.outputs[0], socket)
        dirt = noise(xyz, 8)
        adjust(bs.inputs['Base Color'], 'MULTIPLY', .24, dirt)
        adjust(bs.inputs['Roughness'], 'OVERLAY', .68, dirt)
        bump = new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .23
        bump.inputs['Distance'].default_value = .00019
        link(noise(stretch.outputs[0], 33), bump.inputs['Height'])
        if bs.inputs['Normal'].is_linked:
            link(bs.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
        link(bump.outputs[0], bs.inputs['Normal'])


def optics(scene):
    w, h = scene.render.resolution_x, scene.render.resolution_y
    tree = bpy.data.node_groups.new('Lens', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    new, link = tree.nodes.new, tree.links.new
    glare = new('CompositorNodeGlare')
    for k, value in dict(Type='Fog Glow', Quality='High', Threshold=1.35, Strength=.14, Size=.32).items():
        glare.inputs[k].default_value = value
    link(new('CompositorNodeRLayers').outputs['Image'], glare.inputs[0])
    image = bpy.data.images.new('Lens response', width=w, height=h, float_buffer=True)
    y, x = np.ogrid[-1:1:h*1j, -1:1:w*1j]
    edge = 1 - .032*(x*x + .78*y*y)**2
    rgba = np.ones((h,w,4), dtype='f')
    def refresh(f):
        rgba[:,:,:3] = (edge + np.random.default_rng(f).normal(0,.016,(h,w)))[:,:,None]
        image.pixels.foreach_set(rgba.ravel())
        image.update()
    refresh(0)
    plate = new('CompositorNodeImage')
    plate.image = image
    mix = new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    link(glare.outputs['Image'], mix.inputs[6])
    link(plate.outputs[0], mix.inputs[7])
    link(mix.outputs[2], new('NodeGroupOutput').inputs[0])
    return refresh
