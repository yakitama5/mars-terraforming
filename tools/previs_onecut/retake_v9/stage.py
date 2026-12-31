"""Blender 5.3 の撮影共通部。位置を指定したコマの中央で測る。"""
import math
import os
from pathlib import Path
import time

import bpy
from mathutils import Vector, Matrix, Quaternion
import numpy as np

from clock9 import ASSETS, OUT, HERE, INPUT, check, sha, save, load


def reset(width, samples, *, clean=True, cpu=False, shadow=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = width
    sc.render.resolution_y = width * 9 // 16
    sc.render.fps = 30
    sc.render.fps_base = 1.
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 14
    sc.render.dither_intensity = .72
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = .5
    sc.render.motion_blur_position = 'CENTER'
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    c = sc.cycles
    c.samples = samples
    c.use_adaptive_sampling = samples >= 16
    c.adaptive_min_samples = max(6, samples//4)
    c.adaptive_threshold = .023
    c.use_denoising = clean
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = not cpu
    c.use_animated_seed = False
    c.seed = 947
    c.use_light_tree = False
    c.max_bounces = 1 if shadow else 6
    c.diffuse_bounces = 0 if shadow else 2
    c.glossy_bounces = 0 if shadow else 3
    c.transparent_max_bounces = 6
    c.sample_clamp_indirect = 4.
    if not cpu:
        check(os.getenv('MARS_SERIAL_LOCK') == str(ASSETS/'v6_retake_assets/cycles.lock') and
              os.getenv('MARS_LEGACY_LOCK') == str(ASSETS/'v5_retake_assets/cycles.lock'), 'retake_v6/serial.py')
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = "METAL"
        devices = p.get_devices_for_type("METAL")
        check(any(d.type == "METAL" for d in devices), "Metal が見つかりません")
        for d in devices:
            d.use = d.type == "METAL"
        c.device = "GPU"
    sc.world = bpy.data.worlds.new("Earthshine")
    world((.1, .12, .17), .05)
    data = bpy.data.cameras.new("Voyage")
    data.lens = 55.
    data.sensor_width = 36.
    data.sensor_fit = 'HORIZONTAL'
    data.clip_start, data.clip_end = .001, 200.
    sc.camera = obj("Voyage", data)
    return sc


def world(color, strength):
    w = bpy.context.scene.world
    w.use_nodes = True
    n = w.node_tree.nodes.get('Background')
    n.inputs[0].default_value = (*color, 1.)
    n.inputs[1].default_value = strength


def obj(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def grid(name, coordinates, mat, smooth=True, parent=None):
    rows, cols, _ = coordinates.shape
    n = rows * cols
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(n)
    mesh.vertices.foreach_set('co', np.ascontiguousarray(coordinates, dtype='f').ravel())
    ll = np.arange(n, dtype='i').reshape(rows, cols)[:-1, :-1].ravel()
    corners = np.stack([ll, ll+1, ll+1+cols, ll+cols], axis=-1).ravel()
    mesh.loops.add(len(corners))
    mesh.loops.foreach_set('vertex_index', corners)
    mesh.polygons.add(len(ll))
    mesh.polygons.foreach_set('loop_start', np.arange(0, len(corners), 4, dtype='i'))
    mesh.polygons.foreach_set('use_smooth', np.full(len(ll), smooth, dtype=bool))
    mesh.update()
    mesh.materials.append(mat)
    return obj(name, mesh, parent)


def look(o, target):
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (Vector(target) - o.location).to_track_quat('-Z', 'Y')


def place(o, xyz, target):
    o.location = xyz
    look(o, target)
    return o


def light(name, kind, color, power, pos, target, span=None):
    d = bpy.data.lights.new(name, kind)
    d.color = color
    d.energy = power
    if kind == 'AREA':
        d.shape = 'RECTANGLE'
        d.size, d.size_y = span
    if kind == 'SUN':
        d.angle = math.radians(span)
    return place(obj(name, d), pos, target)


def node(mat, kind, **kwargs):
    n = mat.node_tree.nodes.new("ShaderNode" + kind)
    for attr, v in kwargs.items():
        setattr(n, attr, v)
    return n


def feed(mat, n, inlet, source):
    if isinstance(source, bpy.types.NodeSocket):
        mat.node_tree.links.new(source, n.inputs[inlet])
    else:
        n.inputs[inlet].default_value = source


def channel(mat, kind, *sources, port=0, **kwargs):
    n = node(mat, kind, **kwargs)
    for i, v in enumerate(sources):
        if v is not None:
            feed(mat, n, i, v)
    return n.outputs[port]


def mathnode(m, operation, *v):
    return channel(m, "Math", *v, operation=operation)


def vec(m, operation, *v):
    return channel(m, "VectorMath", *v, operation=operation)


def ramp(m, v, values):
    c = node(m, 'ValToRGB')
    feed(m, c, 0, v)
    cols = c.color_ramp.elements
    cols.remove(cols[1])
    for i, (s, rgb) in enumerate(values):
        el = cols.new(s) if i else cols[0]
        el.position = s
        el.color = (*rgb, 1.)
    return c.outputs[0]


def noise(m, coord, scale, detail=4., rough=.63, warp=.0):
    n = node(m, "TexNoise")
    for key, value in [("Vector", coord), ("Scale", scale), ("Detail", detail),
                       ("Roughness", rough), ("Distortion", warp)]:
        feed(m, n, key, value)
    return n.outputs[0]


def grain_cell(mat, coords, scale):
    node_ = node(mat, 'TexVoronoi', feature='DISTANCE_TO_EDGE')
    feed(mat, node_, 'Vector', coords)
    feed(mat, node_, 'Scale', scale)
    return node_.outputs["Distance"]


def pigment(name, color=(.5, .5, .5), metal=0., rough=.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    return mat, shader, node(mat, 'TexCoord').outputs['Object']


def image(m, path, coords, mono=False, wrap='EXTEND'):
    tex = bpy.data.images.load(str(path), check_existing=True)
    if mono:
        tex.colorspace_settings.name = 'Non-Color'
    return channel(m, 'TexImage', coords, image=tex, extension=wrap, interpolation='Cubic')


def bump(m, shader, source, dist, strength=.5):
    n = node(m, "Bump")
    feed(m, n, "Distance", dist)
    feed(m, n, "Height", source)
    feed(m, n, "Strength", strength)
    feed(m, shader, "Normal", n.outputs[0])


def key(o, f, *attrs):
    for attr in attrs:
        o.keyframe_insert(data_path=attr, frame=f)


def camera_key(o, f):
    key(o, f, 'location', 'rotation_quaternion')
    key(o.data, f, 'lens')
    if o.data.dof.use_dof:
        key(o.data.dof, f, 'focus_distance', 'aperture_fstop')


def follow(sc, point):
    from bpy_extras.object_utils import world_to_camera_view
    q = world_to_camera_view(sc, sc.camera, Vector(point))
    return [round(q.x*1280, 4), round((1-q.y)*720, 4), round(q.z, 6)]


def capture(sc, folder, g, f, setup, card, stamp):
    plate = folder / "raw" / f"{g:04}.png"
    receipt = folder / "camera" / f"{g:04}.json"
    if receipt.exists():
        prev = load(receipt)
        check(prev["stamp"] == stamp and prev["raw"] == sha(plate), f"撮り直しは別の出力先へ G{g}")
        return
    start = time.monotonic()
    plate.parent.mkdir(parents=True, exist_ok=True)
    tmp = plate.with_suffix(".writing.png")
    sc.frame_set(f)
    setup(f)
    bpy.context.view_layer.update()
    info = card(sc, f)
    sc.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    tmp.replace(plate)
    save(receipt, dict(G=g, F=f, camera=info, stamp=stamp, raw=sha(plate),
                       seconds=round(time.monotonic()-start, 3)))
    print("DONE", folder.name, g, round(time.monotonic()-start, 3), info, flush=True)
