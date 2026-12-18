"""Scene 6 F24。Scene 3/4 の NASA LRO 色と高解像度の標高を使い、月縁を斜光で見せる。"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import bpy
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, zoom

# 絵コンテの中心・半径（1664 × 936）。右手前の大径盆地と小クレーターの位置。
_DISC = (2037.65, 1644.89, 1640.95)
_IMPACTS = (
    (1480, 624, 158),
    (1217, 576, 55),
    (1470, 414, 48),
    (1629, 206, 35),
    (1149, 669, 28),
    (1081, 637, 17),
    (1243, 845, 31),
    (1348, 865, 47),
    (1605, 391, 29),
    (1103, 374, 50),
    (822, 660, 43),
    (767, 817, 40),
)
_SPAN = 1.70
_NORMAL = np.array((-0.53, -0.50, 0.683), dtype=np.float32)
_NORMAL /= np.linalg.norm(_NORMAL)
_RIGHT = np.cross(_NORMAL, (0, -1, 0)).astype(np.float32)
_RIGHT /= np.linalg.norm(_RIGHT)
_UP = np.cross(_NORMAL, _RIGHT)


def _direction(x, y):
    cx, cy, r = _DISC
    dx, dz = (x - cx) / r, (cy - y) / r
    return np.array((dx, -np.sqrt(max(0, 1 - dx * dx - dz * dz)), dz), dtype=np.float32)


def _terrain(size=2600):
    """画角内を接平面へ写像。色と標高は同じ月面経緯度を参照する。"""
    local = Path(__file__).resolve().parents[3] / ".previs_colab_dist/s06_step_a"
    nasa = Path(os.environ.get("V4_ENV_CACHE", local)) / "nasa"
    dem = np.asarray(Image.open(nasa / "ldem_16.tif"), dtype=np.float32)
    albedo = np.asarray(
        Image.open(nasa / "lroc_color_poles_4k.tif").convert("L"), dtype=np.float32
    )
    axis = ((np.arange(size, dtype=np.float32) + 0.5) / size - 0.5) * _SPAN
    u, v = axis[None, :], axis[:, None]
    z = np.sqrt(np.maximum(0, 1 - u * u - v * v))

    def sample(source):
        rows, cols = source.shape
        uv = np.broadcast_arrays(
            rows * (0.69 - v / np.pi), cols * (0.57 + u / (2 * np.pi))
        )
        return map_coordinates(source, uv, order=3)

    elevation = sample(dem)
    basalt = np.clip((sample(albedo) - 80) / 100, 0.18, 1.12)
    rng = np.random.default_rng(62024)

    def noise(n):
        return zoom(rng.standard_normal((n, n), dtype=np.float32), size / n, order=3)

    coarse, medium = noise(32), noise(160)
    grit = noise(450) + 0.4 * noise(880) + 0.2 * noise(size)
    # 絵コンテの月縁と手前の間にある暗く滑らかな「海」。
    sea = np.exp(
        -(((v - 0.081 + 0.029 * coarse + 0.009 * medium) / 0.108) ** 4)
        - ((u + 0.012) / 0.383) ** 6
    )
    ground = (
        0.00105 * elevation + 0.00085 * coarse + 0.00029 * medium + 0.000104 * grit
    ) * (1 - 0.69 * sea)
    reflectance = (0.32 + 0.68 * basalt) * (1 - 0.89 * sea)
    reflectance *= np.clip(1 + 0.074 * medium + 0.066 * grit, 0.55, 1.4)

    # 大きな衝突痕は球面上の距離で掘り下げる。底、内壁、噴出物、中央丘。
    for x, y, radius in _IMPACTS:
        center = _direction(x, y)
        scale = radius / _DISC[2]
        a, b = center @ _RIGHT, center @ _UP
        i, j = [round((0.5 + coord / _SPAN) * size) for coord in (a, b)]
        margin = int(size * scale * 1.65 / _SPAN)
        patch = np.s_[max(0, j - margin) : j + margin, max(0, i - margin) : i + margin]
        dot = u[:, patch[1]] * a + v[patch[0]] * b + z[patch] * (center @ _NORMAL)
        r = np.sqrt(np.maximum(0, 2 - 2 * dot)) / scale
        r *= 1 + 0.014 * coarse[patch] + 0.017 * medium[patch] + 0.009 * grit[patch]
        bowl = np.clip((1 - r**3) * 1.34, 0, 1)
        rim = np.exp(-(((r - 1.017) / 0.115) ** 2))
        peak = (
            np.exp(-((r / 0.082) ** 2))
            * (1 + 0.22 * medium[patch] + 0.13 * grit[patch])
            if radius >= 30
            else 0.0
        )
        ground[patch] *= 1 - 0.67 * bowl
        ground[patch] += scale * (-0.088 * bowl + 0.027 * rim + 0.033 * peak)
        reflectance[patch] += 0.18 * rim + 0.35 * peak
    return ground, reflectance


def _base():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "moon.obj"
        subprocess.run(
            ["forma", "eval", "--strict", "--out", str(path)],
            input="lunar = sphere(1, segs=96)\n",
            text=True,
            check=True,
        )
        bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Y", up_axis="Z")
    obj = bpy.context.active_object
    obj.name = "S06_Moon"
    modifier = obj.modifiers.new("LRO", "SUBSURF")
    modifier.levels = 3
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    return obj


def _surface(ground, reflectance, radius):
    mat = bpy.data.materials.new("S06_LRO")
    mat.use_nodes = True
    mat.cycles.emission_sampling = "NONE"
    nt = mat.node_tree
    nt.nodes.clear()
    node, link = nt.nodes.new, nt.links.new
    uv = node("ShaderNodeTexCoord").outputs["UV"]

    def texture(name, field):
        size = len(field)
        image = bpy.data.images.new(name, width=size, height=size, float_buffer=True)
        image.colorspace_settings.name = "Non-Color"
        rgba = np.ones((size, size, 4), dtype=np.float32)
        rgba[:, :, :3] = field[..., None]
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        tex = node("ShaderNodeTexImage")
        tex.image = image
        tex.interpolation = "Cubic"
        link(uv, tex.inputs["Vector"])
        return tex.outputs["Color"]

    height = texture("S06_LRO_height", 0.5 + ground)
    color = texture("S06_LRO_reflectance", reflectance)
    bump = node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = radius * 1.11
    link(height, bump.inputs["Height"])
    # カメラによるズーム中も縁の色温度の変化を同じ角度に保つ。
    edge = node("ShaderNodeLayerWeight")
    edge.inputs["Blend"].default_value = 0.5
    ramp = node("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    stops[0].color = (0.040, 0.046, 0.063, 1)
    stops[1].color = (5.5, 4.4, 2.52, 1)
    for pos, value in (
        (0.19, 0.04),
        (0.30, 0.095),
        (0.45, 0.29),
        (0.69, 0.47),
        (0.91, 1.55),
    ):
        stops.new(pos).color = (value, value * 0.84, value * 0.63, 1)
    link(bump.outputs["Normal"], edge.inputs["Normal"])
    link(edge.outputs["Facing"], ramp.inputs["Fac"])
    tint = node("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    link(color, tint.inputs[0])
    link(ramp.outputs["Color"], tint.inputs[1])
    diffuse = node("ShaderNodeBsdfDiffuse")
    link(tint.outputs[0], diffuse.inputs["Color"])
    link(bump.outputs["Normal"], diffuse.inputs["Normal"])
    fill = node("ShaderNodeEmission")
    fill.inputs["Strength"].default_value = 0.038
    fill.inputs["Color"].default_value = (0.53, 0.66, 0.92, 1)
    add = node("ShaderNodeAddShader")
    link(diffuse.outputs[0], add.inputs[0])
    link(fill.outputs[0], add.inputs[1])
    link(add.outputs[0], node("ShaderNodeOutputMaterial").inputs["Surface"])
    return mat


def build_moon(center, radius):
    ground, reflectance = _terrain()
    obj = _base()
    mesh = obj.data
    xyz = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz.ravel())
    xyz /= np.linalg.norm(xyz, axis=1, keepdims=True)
    uv = 0.5 + xyz @ np.stack((_RIGHT, _UP), axis=1) / _SPAN
    elev = map_coordinates(ground, uv[:, ::-1].T * len(ground) - 0.5, order=1)
    # 縁の曲率を保ち、大きな衝突痕には実際の落ち影を付ける。
    strength = np.clip((-xyz[:, 1] - 0.06) * 3, 0.10, 0.95)
    xyz *= (radius * (1 + strength * elev))[:, None]
    mesh.vertices.foreach_set("co", xyz.ravel())
    loops = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    mesh.uv_layers.new(name="LRO").data.foreach_set("uv", uv[loops].ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    mesh.update()
    obj.location = center
    obj.data.materials.clear()
    obj.data.materials.append(_surface(ground, reflectance, radius))
    return obj
