"""Scene 04 researcher: MPFB 2 (CC0 assets) character with Geometry-Nodes hair, rebuilt vest/tie and Civ6-grade pose solver.

Design reference: .previs_colab_dist/civ6_char_plan.md (PoC6).  Rules that must not be broken (hard-won):
  * GN-generated curves MUST be hosted on a Curves object (a Mesh host is not rendered by Cycles 4.5).
  * Vertex groups are not readable from GN -> mask weights are copied to generic POINT attributes on the body.
  * Hair modifiers stay show_viewport=False (render only) or posing becomes ~15x slower.
  * MPFB humans face -Y; the character's left is +X (before yaw).
  * Never name a helper ``math`` (shadows the module).
"""
from __future__ import annotations

import math
import os
import time
from dataclasses import dataclass, field
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from .mpfb_env import CACHE, ensure_mpfb

USER_DATA = CACHE / "user_data"


_T_IMPORT = time.time()


def log(*a: Any) -> None:
    print(f"[S04 CHAR +{time.time() - _T_IMPORT:.0f}s]", *a, flush=True)


@dataclass
class EngineerRig:
    rig: Any
    body: Any
    meshes: list = field(default_factory=list)
    eyes: Any = None
    hair: list = field(default_factory=list)
    head_space: Any = None
    expr: dict = field(default_factory=dict)
    hand_ids: dict = field(default_factory=dict)
    materials: dict = field(default_factory=dict)
    ik: dict = field(default_factory=dict)
    parent: Any = None
    extra: dict = field(default_factory=dict)


# ====================================================================== phenotype
FACE_TARGETS = [
    # 50s researcher: brow ridge, carved cheekbones, lean cheeks, deep nasolabial folds, mature eye bags
    ("head-age-incr", 0.82), ("head-square", 0.35), ("head-scale-horiz-incr", 0.08), ("head-fat-decr", 0.40),
    ("chin-width-incr", 0.28), ("chin-prominent-incr", 0.32), ("chin-bones-incr", 0.34),
    ("l-cheek-bones-incr", 0.62), ("r-cheek-bones-incr", 0.62),
    ("l-cheek-volume-decr", 0.62), ("r-cheek-volume-decr", 0.62),
    ("l-cheek-inner-decr", 0.35), ("r-cheek-inner-decr", 0.35),
    ("l-eye-bag-incr", 0.58), ("r-eye-bag-incr", 0.58),
    ("l-eye-eyefold-down", 0.38), ("r-eye-eyefold-down", 0.38),
    ("l-eye-height1-decr", 0.18), ("r-eye-height1-decr", 0.18),
    ("eyebrows-trans-down", 0.25), ("eyebrows-angle-down", 0.18), ("eyebrows-trans-forward", 0.45),
    ("forehead-trans-forward", 0.25), ("forehead-nubian-incr", 0.40), ("forehead-temple-decr", 0.30),
    ("nose-hump-incr", 0.22), ("nose-greek-incr", 0.28), ("nose-scale-vert-decr", 0.10),
    ("nose-width1-decr", 0.15), ("nose-point-width-decr", 0.10),
    ("mouth-laugh-lines-in", 0.95), ("mouth-upperlip-volume-decr", 0.38), ("mouth-lowerlip-volume-decr", 0.18),
    ("mouth-angles-down", 0.16),
    ("neck-double-incr", 0.10), ("r-hand-fingers-diameter-incr", 0.2), ("l-hand-fingers-diameter-incr", 0.2),
]

ARM = ("upperarm", "lowerarm", "wrist", "finger", "metacarpal")
LEG = ("upperleg", "lowerleg", "foot", "toe")
HAND_PREFIX = ("wrist", "finger", "metacarpal")


def _vg_weights(obj: Any, patterns: tuple[str, ...]) -> np.ndarray:
    idx = {g.index for g in obj.vertex_groups if any(g.name.startswith(p) for p in patterns)}
    w = np.zeros(len(obj.data.vertices))
    for v in obj.data.vertices:
        s = 0.0
        for g in v.groups:
            if g.group in idx:
                s += g.weight
        w[v.index] = s
    return w


def _delete_faces(obj: Any, pred: Any) -> int:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if pred(f)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return len(kill)


def _copy_weights_nearest(src: Any, dst: Any, dst_coords: list[Vector]) -> None:
    """Copy skin weights from nearest vertex of ``src`` (rest coords) to freshly created ``dst`` verts."""
    kd = KDTree(len(src.data.vertices))
    for v in src.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    for vg in src.vertex_groups:
        if vg.name not in dst.vertex_groups:
            dst.vertex_groups.new(name=vg.name)
    names = [g.name for g in src.vertex_groups]
    for j, co in enumerate(dst_coords):
        _, i, _ = kd.find(co)
        for g in src.data.vertices[i].groups:
            dst.vertex_groups[names[g.group]].add([j], g.weight, "REPLACE")


def _add_armature_mod(obj: Any, rig: Any) -> None:
    m = obj.modifiers.new("Armature", "ARMATURE")
    m.object = rig


# ====================================================================== shader helpers
def _new_mat(name: str):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return m, nt, bsdf


def _img_node(nt: Any, path: Any, non_color: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        n.image.colorspace_settings.name = "Non-Color"
    return n


def _smath(nt: Any, op: str, a: Any, b: Any = None) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _bsdf_in(b: Any, *names: str) -> Any:
    for n in names:
        if n in b.inputs:
            return b.inputs[n]
    raise KeyError(names)


def _herringbone_vest() -> Any:
    m, nt, b = _new_mat("VB_Vest_HerringboneTweed")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    # weave pitch tuned for ~6-8 mm real-size herringbone on a vest UV that spans ~0.45 m: N bands per UV unit
    N = 420.0
    band = _smath(nt, "FLOOR", _smath(nt, "MULTIPLY", u, N))
    dirn = _smath(nt, "SUBTRACT", _smath(nt, "MULTIPLY", _smath(nt, "MODULO", band, 2.0), 2.0), 1.0)
    phase = _smath(nt, "ADD", _smath(nt, "MULTIPLY", v, N * 1.6), _smath(nt, "MULTIPLY", _smath(nt, "MULTIPLY", u, N), dirn))
    saw = _smath(nt, "FRACT", phase)
    twill = _smath(nt, "ABSOLUTE", _smath(nt, "SUBTRACT", saw, 0.5))
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 700.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["UV"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.008, 0.005, 0.003, 1)
    ramp.color_ramp.elements[1].color = (0.046, 0.027, 0.015, 1)
    mix_f = _smath(nt, "ADD", _smath(nt, "MULTIPLY", twill, 1.05), _smath(nt, "MULTIPLY", noise.outputs["Fac"], 0.45))
    nt.links.new(mix_f, ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    _bsdf_in(b, "Sheen Weight").default_value = 0.06
    _bsdf_in(b, "Sheen Roughness").default_value = 0.5
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.9
    bump.inputs["Distance"].default_value = 0.0007
    nt.links.new(mix_f, bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def _vest_edge_mat() -> Any:
    m, nt, b = _new_mat("VB_Vest_Piping")
    b.inputs["Base Color"].default_value = (0.018, 0.011, 0.008, 1)
    b.inputs["Roughness"].default_value = 0.55
    return m


def _button_mat() -> Any:
    m, nt, b = _new_mat("VB_Button_Horn")
    b.inputs["Base Color"].default_value = (0.030, 0.017, 0.010, 1)
    b.inputs["Roughness"].default_value = 0.28
    _bsdf_in(b, "Coat Weight").default_value = 0.5
    return m


def _tie_mat() -> Any:
    m, nt, b = _new_mat("VB_Tie_Rust")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    # diagonal rep stripes
    ph = _smath(nt, "MULTIPLY", _smath(nt, "ADD", sep.outputs[0], sep.outputs[2]), 46.0)
    st = _smath(nt, "GREATER_THAN", _smath(nt, "FRACT", ph), 0.62)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.115, 0.034, 0.016, 1)
    ramp.color_ramp.elements[1].color = (0.040, 0.016, 0.010, 1)
    nt.links.new(st, ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.42
    _bsdf_in(b, "Sheen Weight").default_value = 0.6
    _bsdf_in(b, "Sheen Roughness").default_value = 0.35
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(st, bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def _white_cotton(shirt_dir: Any) -> Any:
    m, nt, b = _new_mat("VB_Shirt_WhiteCotton")
    ao = _img_node(nt, shirt_dir / "male_casualsuit01_ao.png", True)
    nrm = _img_node(nt, shirt_dir / "male_casualsuit01_normal.png", True)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.2
    nt.links.new(nrm.outputs[0], nm.inputs["Color"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 0.9
    mul.inputs[6].default_value = (0.80, 0.79, 0.74, 1)
    nt.links.new(ao.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    weave = nt.nodes.new("ShaderNodeTexWave")
    weave.wave_type = "BANDS"
    weave.inputs["Scale"].default_value = 900.0
    nt.links.new(tc.outputs["UV"], weave.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(weave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(nm.outputs[0], bump.inputs["Normal"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.78
    _bsdf_in(b, "Sheen Weight").default_value = 0.4
    _bsdf_in(b, "Subsurface Weight").default_value = 0.10
    _bsdf_in(b, "Subsurface Scale").default_value = 0.002
    return m


def _meter_coords(nt: Any, obj: Any) -> Any:
    """Rest-stable texture coordinates in metres (Generated x bbox dims) -> no pore swimming under posing."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    d = obj["_dims"] if "_dims" in obj else (0.6, 0.35, 1.8)
    mp.inputs["Scale"].default_value = tuple(d)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _tint_by_attr(nt: Any, bsdf: Any, attr: str, tint: tuple[float, float, float], strength: float) -> None:
    """Multiply base colour toward ``tint`` where point attribute ``attr`` is high."""
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type = "GEOMETRY"
    a.attribute_name = attr
    fac = _smath(nt, "MULTIPLY", a.outputs["Fac"], strength)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    nt.links.new(fac, mix.inputs[0])
    inp = bsdf.inputs["Base Color"]
    if inp.is_linked:
        nt.links.new(inp.links[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = inp.default_value
    mix.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(mix.outputs[2], inp)


def _tint_rgb(nt: Any, bsdf: Any, tint: tuple[float, float, float]) -> None:
    """Multiply the (possibly textured) base colour by a constant tint."""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    inp = bsdf.inputs["Base Color"]
    if inp.is_linked:
        nt.links.new(inp.links[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = inp.default_value
    mix.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(mix.outputs[2], inp)


def _face_wrinkle_field(nt: Any) -> tuple[Any, Any]:
    """Groove depth (0..~1) and cheek bulge for a mid-50s face from the rest head-local attribute ``face_lc``.

    Landmarks (MPFB male, head-bone origin, -Y = front): brows z~0.055, eye centre (+-0.031, 0.039),
    outer canthus x~0.046, nose wing (+-0.019, -0.006), mouth corner (+-0.027, -0.038), hairline z~0.12.
    """
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_type = "GEOMETRY"
    at.attribute_name = "face_lc"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(at.outputs["Vector"], sep.inputs[0])
    x = _smath(nt, "ABSOLUTE", sep.outputs[0])
    y, z = sep.outputs[1], sep.outputs[2]
    front = _ramp_s(nt, y, -0.055, -0.080)                      # only the face side of the head

    def gauss(v: Any, c: float, w: float) -> Any:
        d = _smath(nt, "DIVIDE", _smath(nt, "SUBTRACT", v, c), w)
        return _smath(nt, "EXPONENT", _smath(nt, "MULTIPLY", _smath(nt, "MULTIPLY", d, d), -1.0))

    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 60.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(at.outputs["Vector"], nz.inputs["Vector"])
    brk = _smath(nt, "MULTIPLY", _ramp_s(nt, nz.outputs["Fac"], 0.35, 0.60), 1.0)   # line breaks
    # 1) forehead: 4 gently arched horizontal lines
    zf = _smath(nt, "SUBTRACT", z, _smath(nt, "MULTIPLY", _smath(nt, "MULTIPLY", x, x), 4.0))
    lines = _smath(nt, "POWER", _smath(nt, "ADD", _smath(nt, "MULTIPLY", _smath(nt, "COSINE", _smath(nt, "MULTIPLY", zf, 2 * math.pi / 0.0105)), 0.5), 0.5), 10.0)
    m_fh = _smath(nt, "MULTIPLY", _smath(nt, "MULTIPLY", _ramp_s(nt, z, 0.070, 0.080), _ramp_s(nt, z, 0.118, 0.106)), _ramp_s(nt, x, 0.050, 0.036))
    g = _smath(nt, "MULTIPLY", _smath(nt, "MULTIPLY", lines, m_fh), _smath(nt, "ADD", 0.35, _smath(nt, "MULTIPLY", brk, 0.65)))
    # 2) glabella: two short vertical frown grooves
    gl = _smath(nt, "MULTIPLY", gauss(x, 0.0058, 0.0011), _smath(nt, "MULTIPLY", _ramp_s(nt, z, 0.047, 0.052), _ramp_s(nt, z, 0.072, 0.064)))
    g = _smath(nt, "ADD", g, _smath(nt, "MULTIPLY", gl, 0.85))
    # 3) crow's feet: radial lines fanning out from the outer canthus
    dx = _smath(nt, "SUBTRACT", x, 0.046)
    dz = _smath(nt, "SUBTRACT", z, 0.040)
    r = _smath(nt, "SQRT", _smath(nt, "ADD", _smath(nt, "MULTIPLY", dx, dx), _smath(nt, "MULTIPLY", dz, dz)))
    ang = _smath(nt, "ARCTAN2", dz, dx)
    rad = _smath(nt, "POWER", _smath(nt, "ADD", _smath(nt, "MULTIPLY", _smath(nt, "COSINE", _smath(nt, "MULTIPLY", ang, 13.0)), 0.5), 0.5), 8.0)
    m_cf = _smath(nt, "MULTIPLY", _smath(nt, "MULTIPLY", _ramp_s(nt, r, 0.004, 0.007), _ramp_s(nt, r, 0.020, 0.013)), _ramp_s(nt, dx, -0.001, 0.004))
    g = _smath(nt, "ADD", g, _smath(nt, "MULTIPLY", _smath(nt, "MULTIPLY", rad, m_cf), 0.75))
    # 4) nasolabial fold: groove along nose wing -> past the mouth corner, soft cheek bulge on its lateral side
    ax_, az_, bx_, bz_ = 0.0195, -0.004, 0.032, -0.044
    vx, vz = bx_ - ax_, bz_ - az_
    ll = vx * vx + vz * vz
    tpar = _smath(nt, "MINIMUM", _smath(nt, "MAXIMUM", _smath(nt, "DIVIDE", _smath(nt, "ADD", _smath(nt, "MULTIPLY", _smath(nt, "SUBTRACT", x, ax_), vx), _smath(nt, "MULTIPLY", _smath(nt, "SUBTRACT", z, az_), vz)), ll), 0.0), 1.0)
    px = _smath(nt, "SUBTRACT", x, _smath(nt, "ADD", ax_, _smath(nt, "MULTIPLY", tpar, vx)))
    pz = _smath(nt, "SUBTRACT", z, _smath(nt, "ADD", az_, _smath(nt, "MULTIPLY", tpar, vz)))
    # signed lateral distance (positive = cheek side)
    sd = _smath(nt, "DIVIDE", _smath(nt, "ADD", _smath(nt, "MULTIPLY", px, -vz), _smath(nt, "MULTIPLY", pz, vx)), math.sqrt(ll))
    fade = _smath(nt, "MULTIPLY", _ramp_s(nt, tpar, 0.0, 0.15), _ramp_s(nt, tpar, 1.0, 0.80))
    nl = _smath(nt, "MULTIPLY", gauss(sd, 0.0, 0.0021), fade)
    g = _smath(nt, "ADD", g, _smath(nt, "MULTIPLY", nl, 1.25))
    bulge = _smath(nt, "MULTIPLY", gauss(sd, 0.0055, 0.0040), fade)
    # 5) lower-lid / tear-trough line under each eye
    ex, ez = _smath(nt, "SUBTRACT", x, 0.031), _smath(nt, "SUBTRACT", z, 0.039)
    er_ = _smath(nt, "SQRT", _smath(nt, "ADD", _smath(nt, "MULTIPLY", ex, ex), _smath(nt, "MULTIPLY", ez, ez)))
    tt = _smath(nt, "MULTIPLY", gauss(er_, 0.0165, 0.0012), _smath(nt, "MULTIPLY", _ramp_s(nt, ez, -0.004, -0.010), _ramp_s(nt, _smath(nt, "ABSOLUTE", ex), 0.016, 0.008)))
    g = _smath(nt, "ADD", g, _smath(nt, "MULTIPLY", tt, 0.6))
    return _smath(nt, "MULTIPLY", g, front), _smath(nt, "MULTIPLY", bulge, front)


def _ramp_s(nt: Any, v: Any, a: float, b: float) -> Any:
    """Shader-side clamp((v-a)/(b-a)) (works for a>b)."""
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY"
    n.use_clamp = True
    nt.links.new(_smath(nt, "SUBTRACT", v, a), n.inputs[0])
    n.inputs[1].default_value = 1.0 / (b - a)
    return n.outputs[0]


def _upgrade_skin(body: Any) -> None:
    mat = body.active_material
    found: list[tuple[Any, Any]] = []

    def walk(tree: Any, depth: int = 0) -> None:
        for n in tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                found.append((tree, n))
            elif n.type == "GROUP" and n.node_tree is not None and depth < 3:
                walk(n.node_tree, depth + 1)

    walk(mat.node_tree)
    log("skin principled", [(t.name, n.name) for t, n in found])
    for nt, b in found:
        try:
            b.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception as e:  # noqa: BLE001
            log("sss method", e)
        b.inputs["Subsurface Weight"].default_value = 0.48
        b.inputs["Subsurface Scale"].default_value = 0.0026
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.34, 0.15)
        if not b.inputs["Roughness"].is_linked:
            b.inputs["Roughness"].default_value = 0.48
        b.inputs["Coat Weight"].default_value = 0.08
        b.inputs["Coat Roughness"].default_value = 0.30
        # pores/wrinkles: rest-stable metric coordinates
        mc = _meter_coords(nt, body)
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 5200.0
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 900.0
        nz.inputs["Detail"].default_value = 8.0
        nz2 = nt.nodes.new("ShaderNodeTexNoise")  # larger micro-wrinkle (forehead/knuckle) field
        nz2.inputs["Scale"].default_value = 150.0
        nz2.inputs["Detail"].default_value = 4.0
        nt.links.new(mc, vor.inputs["Vector"])
        nt.links.new(mc, nz.inputs["Vector"])
        nt.links.new(mc, nz2.inputs["Vector"])
        h = _smath(nt, "ADD", _smath(nt, "MULTIPLY", vor.outputs["Distance"], 0.5), _smath(nt, "MULTIPLY", nz.outputs["Fac"], 0.3))
        h = _smath(nt, "ADD", h, _smath(nt, "MULTIPLY", nz2.outputs["Fac"], 0.35))
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.16
        bump.inputs["Distance"].default_value = 0.00028
        nt.links.new(h, bump.inputs["Height"])
        if b.inputs["Normal"].is_linked:
            nt.links.new(b.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        nt.links.new(bump.outputs[0], b.inputs["Normal"])
        # 50s-researcher age lines: analytic grooves in rest head-local coordinates (attribute face_lc, metres)
        groove, bulge = _face_wrinkle_field(nt)
        hgt = _smath(nt, "SUBTRACT", _smath(nt, "MULTIPLY", bulge, 0.35), groove)
        bump2 = nt.nodes.new("ShaderNodeBump")
        bump2.inputs["Strength"].default_value = 1.0
        bump2.inputs["Distance"].default_value = 0.0009
        nt.links.new(hgt, bump2.inputs["Height"])
        nt.links.new(bump.outputs[0], bump2.inputs["Normal"])
        nt.links.new(bump2.outputs[0], b.inputs["Normal"])
        # mature, slightly weathered albedo (less pink/white, warmer) + cavity darkening inside the grooves
        _tint_rgb(nt, b, (0.84, 0.74, 0.66))
        cav = nt.nodes.new("ShaderNodeMix")
        cav.data_type = "RGBA"
        cav.blend_type = "MULTIPLY"
        nt.links.new(_smath(nt, "MINIMUM", _smath(nt, "MULTIPLY", groove, 0.55), 0.55), cav.inputs[0])
        nt.links.new(b.inputs["Base Color"].links[0].from_socket, cav.inputs[6])
        cav.inputs[7].default_value = (0.55, 0.40, 0.34, 1.0)
        nt.links.new(cav.outputs[2], b.inputs["Base Color"])
        # scalp under hair darker, jaw shaving shadow (cool, faint), ear/nail tints
        _tint_by_attr(nt, b, "hair_scalp_w", (0.40, 0.33, 0.30), 0.55)
        _tint_by_attr(nt, b, "stubble_w", (0.78, 0.80, 0.86), 0.42)
        _tint_by_attr(nt, b, "ear_w", (1.0, 0.72, 0.66), 0.9)
        _tint_by_attr(nt, b, "nail_w", (1.06, 0.90, 0.88), 1.0)
        # nails glossier
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_type = "GEOMETRY"
        a.attribute_name = "nail_w"
        rmix = nt.nodes.new("ShaderNodeMix")
        rmix.data_type = "FLOAT"
        base_r = b.inputs["Roughness"].links[0].from_socket if b.inputs["Roughness"].is_linked else None
        if base_r is not None:
            nt.links.new(base_r, rmix.inputs[2])
        else:
            rmix.inputs[2].default_value = b.inputs["Roughness"].default_value
        rmix.inputs[3].default_value = 0.22
        nt.links.new(a.outputs["Fac"], rmix.inputs[0])
        nt.links.new(rmix.outputs[0], b.inputs["Roughness"])
        cmix = nt.nodes.new("ShaderNodeMath")
        cmix.operation = "MULTIPLY_ADD"
        nt.links.new(a.outputs["Fac"], cmix.inputs[0])
        cmix.inputs[1].default_value = 0.55
        cmix.inputs[2].default_value = 0.08
        nt.links.new(cmix.outputs[0], b.inputs["Coat Weight"])


# ====================================================================== geometry-nodes hair
def _sock(sockets: Any, name: str, kind: str | None = None) -> Any:
    for s in sockets:
        if s.name == name and s.enabled and (kind is None or s.type == kind):
            return s
    raise KeyError(name)


class _G:
    def __init__(self, name: str) -> None:
        self.ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        self.ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        self.ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        self.N, self.L = self.ng.nodes, self.ng.links
        self.gin = self.N.new("NodeGroupInput")
        self.gout = self.N.new("NodeGroupOutput")

    def node(self, idname: str, **props: Any) -> Any:
        n = self.N.new(idname)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a: Any, b: Any) -> None:
        self.L.new(a, b)

    def vm(self, op: str, a: Any, b: Any = None, scale: Any = None) -> Any:
        n = self.node("ShaderNodeVectorMath", operation=op)
        for i, x in ((0, a), (1, b)):
            if x is None:
                continue
            if isinstance(x, (tuple, list, Vector)):
                n.inputs[i].default_value = tuple(x)
            else:
                self.link(x, n.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs[3].default_value = scale
            else:
                self.link(scale, n.inputs[3])
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def m(self, op: str, a: Any, b: Any = None, c: Any = None) -> Any:
        n = self.node("ShaderNodeMath", operation=op)
        for i, x in ((0, a), (1, b), (2, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                self.link(x, n.inputs[i])
        return n.outputs[0]

    def clamp01(self, x: Any) -> Any:
        return self.m("MINIMUM", self.m("MAXIMUM", x, 0.0), 1.0)

    def ramp(self, x: Any, a: float, b: float) -> Any:
        """0 at a, 1 at b (works for a>b too), clamped."""
        return self.clamp01(self.m("DIVIDE", self.m("SUBTRACT", x, a), b - a))

    def named(self, name: str, dtype: str = "FLOAT") -> Any:
        n = self.node("GeometryNodeInputNamedAttribute", data_type=dtype)
        n.inputs["Name"].default_value = name
        return n.outputs["Attribute"]

    def comb(self, x: Any, y: Any, z: Any) -> Any:
        n = self.node("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.link(v, n.inputs[i])
        return n.outputs[0]


def _build_strands(name: str, body: Any, space: Any, mat: Any, *, sel: str, density: float, n_pts: int, shaper: Any,
                   guide_ratio: float = 0.0, seed: int = 7, parent: Any = None) -> Any:
    """Distribute hairs on ``body`` where attribute ``sel`` > 0; ``shaper(g, c)`` returns (position, radius, gray) sockets."""
    g = _G(name)
    oi = g.node("GeometryNodeObjectInfo", transform_space="RELATIVE")
    oi.inputs["Object"].default_value = body
    so = g.node("GeometryNodeObjectInfo", transform_space="RELATIVE")
    so.inputs["Object"].default_value = space
    dist = g.node("GeometryNodeDistributePointsOnFaces", distribute_method="RANDOM")
    g.link(oi.outputs["Geometry"], dist.inputs["Mesh"])
    g.link(g.m("MULTIPLY", g.named(sel), density), _sock(dist.inputs, "Density"))
    dist.inputs["Seed"].default_value = seed
    s1 = g.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
    s1.inputs["Name"].default_value = "root_n"
    g.link(dist.outputs["Points"], s1.inputs["Geometry"])
    g.link(dist.outputs["Normal"], _sock(s1.inputs, "Value"))
    pos = g.node("GeometryNodeInputPosition")
    s2 = g.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
    s2.inputs["Name"].default_value = "root_p"
    g.link(s1.outputs[0], s2.inputs["Geometry"])
    g.link(pos.outputs[0], _sock(s2.inputs, "Value"))
    rnd = g.node("FunctionNodeRandomValue", data_type="FLOAT")
    _sock(rnd.inputs, "Seed").default_value = seed + 3
    s3 = g.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    s3.inputs["Name"].default_value = "rnd"
    g.link(s2.outputs[0], s3.inputs["Geometry"])
    g.link(_sock(rnd.outputs, "Value", "VALUE"), _sock(s3.inputs, "Value"))
    line = g.node("GeometryNodeCurvePrimitiveLine")
    line.inputs["End"].default_value = (0, 0, 1)
    res = g.node("GeometryNodeResampleCurve")
    g.link(line.outputs[0], res.inputs["Curve"])
    _sock(res.inputs, "Count").default_value = n_pts
    iop = g.node("GeometryNodeInstanceOnPoints")
    g.link(s3.outputs[0], iop.inputs["Points"])
    g.link(res.outputs[0], iop.inputs["Instance"])
    real = g.node("GeometryNodeRealizeInstances")
    g.link(iop.outputs[0], real.inputs[0])
    # ---- per-point context
    c: dict[str, Any] = {}
    c["t"] = g.node("GeometryNodeSplineParameter").outputs["Factor"]
    c["rp"], c["rn"], c["rnd"] = g.named("root_p", "FLOAT_VECTOR"), g.named("root_n", "FLOAT_VECTOR"), g.named("rnd")
    inv = g.node("FunctionNodeInvertMatrix")
    g.link(so.outputs["Transform"], inv.inputs[0])
    tp = g.node("FunctionNodeTransformPoint")
    g.link(c["rp"], tp.inputs[0])
    g.link(inv.outputs[0], tp.inputs[1])
    loc = g.node("ShaderNodeSeparateXYZ")
    g.link(tp.outputs[0], loc.inputs[0])
    c["lx"], c["ly"], c["lz"] = loc.outputs[0], loc.outputs[1], loc.outputs[2]
    c["space_xf"] = so.outputs["Transform"]
    c["gpos"], c["grnd"] = c["rp"], c["rnd"]
    if guide_ratio > 0:
        gd = g.node("GeometryNodeDistributePointsOnFaces", distribute_method="RANDOM")
        g.link(oi.outputs["Geometry"], gd.inputs["Mesh"])
        g.link(g.m("MULTIPLY", g.named(sel), density * guide_ratio), _sock(gd.inputs, "Density"))
        gd.inputs["Seed"].default_value = seed + 101
        sn = g.node("GeometryNodeSampleNearest", domain="POINT")
        g.link(gd.outputs["Points"], sn.inputs["Geometry"])
        g.link(c["rp"], _sock(sn.inputs, "Sample Position"))
        gp = g.node("GeometryNodeInputPosition")
        si = g.node("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT")
        g.link(gd.outputs["Points"], si.inputs["Geometry"])
        g.link(gp.outputs[0], _sock(si.inputs, "Value", "VECTOR"))
        g.link(sn.outputs["Index"], si.inputs["Index"])
        c["gpos"] = si.outputs[0]
        grn = g.node("FunctionNodeRandomValue", data_type="FLOAT")
        _sock(grn.inputs, "Seed").default_value = seed + 17
        si2 = g.node("GeometryNodeSampleIndex", data_type="FLOAT", domain="POINT")
        g.link(gd.outputs["Points"], si2.inputs["Geometry"])
        g.link(_sock(grn.outputs, "Value", "VALUE"), _sock(si2.inputs, "Value", "VALUE"))
        g.link(sn.outputs["Index"], si2.inputs["Index"])
        c["grnd"] = si2.outputs[0]
    p, radius, gray = shaper(g, c)
    sp = g.node("GeometryNodeSetPosition")
    g.link(real.outputs[0], sp.inputs["Geometry"])
    g.link(p, sp.inputs["Position"])
    rad = g.node("GeometryNodeSetCurveRadius")
    g.link(sp.outputs[0], rad.inputs["Curve"])
    g.link(radius, rad.inputs["Radius"])
    last = rad
    if gray is not None:
        sg = g.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
        sg.inputs["Name"].default_value = "gray"
        g.link(rad.outputs[0], sg.inputs["Geometry"])
        g.link(gray, _sock(sg.inputs, "Value"))
        last = sg
    sm = g.node("GeometryNodeSetMaterial")
    g.link(last.outputs[0], sm.inputs["Geometry"])
    sm.inputs["Material"].default_value = mat
    g.link(sm.outputs[0], g.gout.inputs[0])
    host_cd = bpy.data.hair_curves.new(name + "_host")
    host = bpy.data.objects.new(name, host_cd)
    bpy.context.scene.collection.objects.link(host)
    if parent is not None:
        host.parent = parent
    mod = host.modifiers.new("Strands", "NODES")
    mod.node_group = g.ng
    mod.show_viewport = False
    host.data.materials.append(mat)
    return host


def _scalp_shaper(g: _G, c: dict[str, Any], *, cfg: dict[str, float]) -> tuple[Any, Any, Any]:
    """1950s side-part, combed-back wavy cut: long swept-back top, full (not clipped) sides/back, tapered nape + sideburn.

    Flow field in head space (-Y front, +Z up): front lifts then sweeps back over the crown, the back of the head
    falls downward to the nape, the sides comb back over the ear tops, the sideburn combs straight down.
    """
    t, rnd = c["t"], c["rnd"]
    lx, ly, lz = c["lx"], c["ly"], c["lz"]
    absx = g.m("ABSOLUTE", lx)
    w_root = g.clamp01(g.named(cfg["sel"]))
    front_w = g.ramp(ly, -0.030, -0.085)                               # 1 at the forehead hairline
    top_w = g.ramp(lz, cfg["top_a"], cfg["top_b"])                    # 1 on the crown/top
    back_w = g.m("MULTIPLY", g.ramp(ly, 0.015, 0.070), g.ramp(lz, 0.135, 0.095))   # occiput -> flows down
    side_w = g.m("MULTIPLY", g.ramp(absx, 0.050, 0.072), g.m("SUBTRACT", 1.0, top_w))
    sb_w = g.m("MULTIPLY", g.m("MULTIPLY", g.ramp(lz, 0.052, 0.034), g.ramp(ly, -0.006, -0.022)), g.ramp(absx, 0.050, 0.064))
    nape_w = g.ramp(lz, 0.030, -0.030)
    # ---- length
    l_back = g.m("ADD", cfg["nape_len"], g.m("MULTIPLY", g.m("SUBTRACT", 1.0, nape_w), cfg["back_len"] - cfg["nape_len"]))
    l_low = g.m("ADD", cfg["side_len"], g.m("MULTIPLY", back_w, g.m("SUBTRACT", l_back, cfg["side_len"])))
    L = g.m("ADD", l_low, g.m("MULTIPLY", top_w, g.m("SUBTRACT", cfg["top_len"], l_low)))
    L = g.m("ADD", L, g.m("MULTIPLY", sb_w, g.m("SUBTRACT", cfg["sb_len"], L)))
    L = g.m("MULTIPLY", L, g.m("ADD", 0.40, g.m("MULTIPLY", g.m("POWER", w_root, 0.7), 0.60)))   # finer/shorter at every hairline
    L = g.m("ADD", L, g.m("MULTIPLY", g.m("MULTIPLY", c["grnd"], cfg["len_rand"]), g.m("ADD", 0.3, top_w)))
    L = g.m("MULTIPLY", L, g.m("ADD", 0.92, g.m("MULTIPLY", rnd, 0.16)))
    # ---- comb direction (head space)
    part = g.m("MULTIPLY", g.m("MULTIPLY", g.m("SUBTRACT", lx, cfg["part_x"]), cfg["side_k"]),
               g.m("MULTIPLY", top_w, g.m("SUBTRACT", 1.0, back_w)))
    part = g.m("MINIMUM", g.m("MAXIMUM", part, -0.45), 0.45)
    fy = g.m("SUBTRACT", 1.0, g.m("MULTIPLY", back_w, 0.80))
    fz = g.m("SUBTRACT", g.m("ADD", g.m("MULTIPLY", front_w, cfg["front_lift"]), cfg["comb_z"]),
             g.m("ADD", g.m("MULTIPLY", back_w, 1.25), g.m("MULTIPLY", side_w, cfg["side_drop"])))
    comb_v = g.comb(part, fy, fz)
    # sideburn: straight down, a touch back
    comb_v = g.vm("ADD", g.vm("SCALE", comb_v, scale=g.m("SUBTRACT", 1.0, sb_w)), g.vm("SCALE", g.comb(0.0, 0.18, -1.0), scale=sb_w))
    td = g.node("FunctionNodeTransformDirection")
    g.link(comb_v, td.inputs[0])
    g.link(c["space_xf"], td.inputs[1])
    comb_w = td.outputs[0]
    rn = c["rn"]
    dn = g.vm("DOT_PRODUCT", comb_w, rn)
    tang = g.vm("NORMALIZE", g.vm("SUBTRACT", comb_w, g.vm("SCALE", rn, scale=dn)))
    lift = g.m("ADD", cfg["lift"], g.m("SUBTRACT", g.m("MULTIPLY", front_w, cfg["front_lift2"]),
                                         g.m("ADD", g.m("MULTIPLY", back_w, 0.05), g.m("MULTIPLY", sb_w, 0.08))))
    d = g.vm("NORMALIZE", g.vm("ADD", tang, g.vm("SCALE", rn, scale=lift)))
    s = g.m("MULTIPLY", L, t)
    p = g.vm("ADD", c["rp"], g.vm("SCALE", d, scale=s))
    hug = g.m("DIVIDE", g.m("MULTIPLY", s, s), 2.0 * cfg["hug_r"])
    hug = g.m("MULTIPLY", hug, g.m("SUBTRACT", 1.0, g.m("MULTIPLY", front_w, 0.55)))
    p = g.vm("SUBTRACT", p, g.vm("SCALE", rn, scale=hug))
    # lock-coherent waves (phase from guide random) + fine per-hair jitter; waves strongest on the long top
    side_dir = g.vm("NORMALIZE", g.vm("CROSS_PRODUCT", d, rn))
    ph = g.m("ADD", g.m("MULTIPLY", t, cfg["wave_freq"] * 2 * math.pi), g.m("MULTIPLY", c["grnd"], 6.28))
    wamp = g.m("MULTIPLY", cfg["wave_amp"], g.m("ADD", 0.35, g.m("MULTIPLY", top_w, 0.65)))
    wv = g.m("MULTIPLY", g.m("SINE", ph), g.m("MULTIPLY", g.m("MULTIPLY", t, g.m("ADD", 0.4, t)), wamp))
    p = g.vm("ADD", p, g.vm("SCALE", side_dir, scale=wv))
    # wave also undulates off the scalp a little (light catches crest/trough -> visible lock relief)
    wv2 = g.m("MULTIPLY", g.m("COSINE", ph), g.m("MULTIPLY", g.m("MULTIPLY", t, top_w), cfg["wave_amp"] * 0.45))
    p = g.vm("ADD", p, g.vm("SCALE", rn, scale=g.m("ABSOLUTE", wv2)))
    cl = g.m("MULTIPLY", g.m("MULTIPLY", t, g.m("ADD", 0.25, g.m("MULTIPLY", t, 0.75))), cfg["clump"])
    p = g.vm("ADD", p, g.vm("SCALE", g.vm("SUBTRACT", c["gpos"], c["rp"]), scale=cl))
    nz = g.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 140.0
    g.link(c["rp"], nz.inputs["Vector"])
    jit = g.vm("SUBTRACT", nz.outputs["Color"], (0.5, 0.5, 0.5))
    p = g.vm("ADD", p, g.vm("SCALE", jit, scale=g.m("MULTIPLY", g.m("MULTIPLY", t, t), cfg["jitter"])))
    radius = g.m("ADD", cfg["r_root"], g.m("MULTIPLY", t, cfg["r_tip"] - cfg["r_root"]))
    # salt-and-pepper silver: per-hair choice (not a uniform mid-grey). Probability: temples/sides ~45-50%,
    # sideburn ~55%, nape ~40%, top 12-18%.
    p_side = g.m("MULTIPLY", g.ramp(absx, 0.040, 0.066), g.ramp(lz, 0.128, 0.100))
    p_gray = g.m("ADD", cfg["gray_top"], g.m("MULTIPLY", p_side, cfg["gray_side"] - cfg["gray_top"]))
    p_gray = g.m("MAXIMUM", p_gray, g.m("MULTIPLY", sb_w, 0.55))
    p_gray = g.m("MAXIMUM", p_gray, g.m("MULTIPLY", g.m("MULTIPLY", back_w, nape_w), 0.40))
    h2 = g.m("FRACT", g.m("ADD", g.m("MULTIPLY", rnd, 7.31), 0.37))
    gray = g.clamp01(g.m("MULTIPLY", g.m("SUBTRACT", p_gray, h2), 30.0))
    return p, radius, gray


def _baby_shaper(g: _G, c: dict[str, Any]) -> tuple[Any, Any, Any]:
    t, rn = c["t"], c["rn"]
    L = g.m("ADD", 0.0045, g.m("MULTIPLY", c["rnd"], 0.007))
    comb_v = g.comb(g.m("MULTIPLY", c["lx"], 2.0), 0.35, 0.8)
    td = g.node("FunctionNodeTransformDirection")
    g.link(comb_v, td.inputs[0])
    g.link(c["space_xf"], td.inputs[1])
    dn = g.vm("DOT_PRODUCT", td.outputs[0], rn)
    tang = g.vm("NORMALIZE", g.vm("SUBTRACT", td.outputs[0], g.vm("SCALE", rn, scale=dn)))
    d = g.vm("NORMALIZE", g.vm("ADD", tang, g.vm("SCALE", rn, scale=0.55)))
    p = g.vm("ADD", c["rp"], g.vm("SCALE", d, scale=g.m("MULTIPLY", L, t)))
    radius = g.m("ADD", 0.000022, g.m("MULTIPLY", t, -0.000014))
    return p, radius, g.m("MULTIPLY", g.ramp(c["rnd"], 0.7, 0.95), 0.3)


def _brow_shaper(g: _G, c: dict[str, Any]) -> tuple[Any, Any, Any]:
    t, rn, lx = c["t"], c["rn"], c["lx"]
    absx = g.m("ABSOLUTE", lx)
    outer = g.ramp(absx, 0.020, 0.052)
    L = g.m("ADD", 0.0065, g.m("MULTIPLY", c["rnd"], 0.004))
    sgn = g.m("SIGN", lx)
    # inner hairs grow up/outward, mid arch lateral, tail down/outward
    comb_v = g.comb(g.m("MULTIPLY", sgn, g.m("ADD", 0.55, g.m("MULTIPLY", outer, 0.9))), -0.05, g.m("SUBTRACT", 0.85, g.m("MULTIPLY", outer, 1.15)))
    td = g.node("FunctionNodeTransformDirection")
    g.link(comb_v, td.inputs[0])
    g.link(c["space_xf"], td.inputs[1])
    dn = g.vm("DOT_PRODUCT", td.outputs[0], rn)
    tang = g.vm("NORMALIZE", g.vm("SUBTRACT", td.outputs[0], g.vm("SCALE", rn, scale=dn)))
    d = g.vm("NORMALIZE", g.vm("ADD", tang, g.vm("SCALE", rn, scale=0.22)))
    s = g.m("MULTIPLY", L, t)
    p = g.vm("ADD", c["rp"], g.vm("SCALE", d, scale=s))
    radius = g.m("ADD", 0.000034, g.m("MULTIPLY", t, -0.000024))
    gray = g.m("MULTIPLY", g.ramp(c["rnd"], 0.78, 0.95), 0.6)
    return p, radius, gray


def _vellus_shaper(g: _G, c: dict[str, Any]) -> tuple[Any, Any, Any]:
    t, rn = c["t"], c["rn"]
    L = g.m("ADD", 0.0035, g.m("MULTIPLY", c["rnd"], 0.0035))
    nz = g.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    g.link(c["rp"], nz.inputs["Vector"])
    cw = g.vm("SUBTRACT", nz.outputs["Color"], (0.5, 0.5, 0.5))
    dn = g.vm("DOT_PRODUCT", cw, rn)
    tang = g.vm("NORMALIZE", g.vm("SUBTRACT", cw, g.vm("SCALE", rn, scale=dn)))
    d = g.vm("NORMALIZE", g.vm("ADD", tang, g.vm("SCALE", rn, scale=0.35)))
    p = g.vm("ADD", c["rp"], g.vm("SCALE", d, scale=g.m("MULTIPLY", L, t)))
    radius = g.m("ADD", 0.000009, g.m("MULTIPLY", t, -0.000006))
    return p, radius, g.m("MULTIPLY", g.ramp(c["rnd"], 0.75, 0.95), 0.35)


def _hair_material(name: str, melanin: float, redness: float, gray_melanin: float, rough: float, radial: float,
                   gray_redness: float = 0.04, tint: tuple[float, float, float] = (0.95, 0.93, 0.92)) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "MELANIN"
    try:
        h.model = "HUANG"
    except Exception:  # noqa: BLE001
        pass
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type = "GEOMETRY"
    a.attribute_name = "gray"
    gr = nt.nodes.new("ShaderNodeMath")
    gr.operation = "MULTIPLY"
    gr.use_clamp = True
    nt.links.new(a.outputs["Fac"], gr.inputs[0])
    gr.inputs[1].default_value = 1.0
    # melanin = lerp(base, gray_melanin, gray)
    mel = _smath(nt, "ADD", _smath(nt, "MULTIPLY", gr.outputs[0], gray_melanin - melanin), melanin)
    nt.links.new(mel, h.inputs["Melanin"])
    red = _smath(nt, "ADD", _smath(nt, "MULTIPLY", gr.outputs[0], gray_redness - redness), redness)
    nt.links.new(red, h.inputs["Melanin Redness"])
    h.inputs["Roughness"].default_value = rough
    if "Radial Roughness" in h.inputs:
        h.inputs["Radial Roughness"].default_value = radial
    if "Tint" in h.inputs:
        h.inputs["Tint"].default_value = (*tint, 1.0)
    for k, v in (("Coat", 0.0), ("Random Roughness", 0.15), ("Random Color", 0.10)):
        if k in h.inputs:
            h.inputs[k].default_value = v
    nt.links.new(h.outputs[0], out.inputs["Surface"])
    return m


# ====================================================================== build
def build_engineer(*, name: str = "WS_Engineer_MPFB", parent: Any = None, cache: Any = None, hair_count_scale: float = 1.0) -> EngineerRig:
    ensure_mpfb()
    from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: PLC0415
    from bl_ext.user_default.mpfb.services.locationservice import LocationService  # noqa: PLC0415
    from bl_ext.user_default.mpfb.services.targetservice import TargetService  # noqa: PLC0415

    T0 = time.time()
    for o in list(bpy.data.objects):
        if o.type in ("MESH", "LIGHT", "CAMERA") and o.name in ("Cube", "Light", "Camera"):
            bpy.data.objects.remove(o)
    info = {
        "name": "VonBraun",
        "phenotype": {"gender": 1.0, "age": 0.78, "muscle": 0.55, "weight": 0.58, "proportions": 0.70, "height": 0.58,
                      "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}},
        "rig": "default",
        "eyes": "high-poly.mhclo", "eyebrows": "eyebrow010.mhclo", "eyelashes": "eyelashes02.mhclo",
        "teeth": "teeth_base.mhclo", "tongue": "tongue01.mhclo", "hair": "short02.mhclo", "proxy": "",
        "targets": [{"target": n, "value": v} for n, v in FACE_TARGETS],
        "clothes": ["male_casualsuit01.mhclo"],
        "skin_mhmat": os.environ.get("S04_SKIN", "old_caucasian_male.mhmat"),
        "skin_material_type": "ENHANCED_SSS", "eyes_material_type": "PROCEDURAL_EYES",
        "skin_material_settings": {}, "eyes_material_settings": {}, "expressions": [],
    }
    st = HumanService.get_default_deserialization_settings()
    st["subdiv_levels"] = 1
    body = HumanService.deserialize_from_dict(info, st)
    rig = body.parent
    log(f"human built {time.time() - T0:.1f}s")

    def child(suffix: str) -> Any:
        for o in rig.children:
            if o.name.endswith(suffix):
                return o
        raise KeyError(suffix)

    shirt, cap, brows, lashes, eyes = child("male_casualsuit01"), child("short02"), child("eyebrow010"), child("eyelashes02"), child("high-poly")
    teeth_objs = [o for o in rig.children if o.name.endswith(("teeth_base", "tongue01"))]
    body["_dims"] = tuple(max(1e-3, d) for d in body.dimensions)

    # ---- expression units -> shape keys
    expr: dict[str, Any] = {}
    edir = LocationService.get_mpfb_data("targets/expression/units/caucasian")
    for unit in ("eyebrows-left-down", "eyebrows-right-down", "eyebrows-left-inner-up", "eyebrows-right-inner-up",
                 "eyebrows-left-extern-up", "eyebrows-right-extern-up", "eye-left-slit", "eye-right-slit",
                 "mouth-compression", "mouth-elevation", "mouth-corner-puller"):
        p = os.path.join(edir, unit + ".target.gz")
        if os.path.exists(p):
            TargetService.load_target(body, p, weight=0.0, name="expr_" + unit)
            expr[unit] = body.data.shape_keys.key_blocks["expr_" + unit]

    rest = {b.name: (rig.matrix_world @ b.head_local) for b in rig.data.bones}
    rest_tail = {b.name: (rig.matrix_world @ b.tail_local) for b in rig.data.bones}

    # ---- shirt: remove jeans + distal sleeve, roll cuffs
    w_leg_s = _vg_weights(shirt, LEG)
    w_dist = _vg_weights(shirt, ("lowerarm02", "wrist", "finger", "metacarpal"))
    n_del = _delete_faces(shirt, lambda f: np.mean(w_leg_s[[v.index for v in f.verts]]) > 0.45
                          or np.mean(w_dist[[v.index for v in f.verts]]) > 0.30)
    log("shirt faces deleted", n_del)
    # vest source copy BEFORE cuff rolling
    vest = _build_vest(rig, shirt, rest)
    tie_objs = _build_tie(rig, shirt, rest)
    tie_objs["buttons"] = _add_vest_buttons(rig, vest, tie_objs)

    def roll_cuffs(obj: Any) -> int:
        w_fore = _vg_weights(obj, ("lowerarm",))
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        added = 0
        rings = {side: [e for e in bm.edges if e.is_boundary and all(w_fore[v.index] > 0.3 and v.co.x * sgn > 0.1 for v in e.verts)]
                 for side, sgn in (("L", 1.0), ("R", -1.0))}
        for side in ("L", "R"):
            ring = rings[side]
            if not ring:
                continue
            axis = (rest[f"wrist.{side}"] - rest[f"lowerarm01.{side}"]).normalized()
            for rad, ax in ((0.0070, 0.004), (0.0020, -0.042), (-0.0055, -0.004)):
                ring_verts = {v for e in ring for v in e.verts}
                center = sum((v.co for v in ring_verts), Vector()) / len(ring_verts)
                res = bmesh.ops.extrude_edge_only(bm, edges=ring)
                new_verts = [x for x in res["geom"] if isinstance(x, bmesh.types.BMVert)]
                for nv in new_verts:
                    src = next((e.other_vert(nv) for e in nv.link_edges if e.other_vert(nv) in ring_verts), None)
                    if src is None:
                        continue
                    r = src.co - center
                    r -= axis * r.dot(axis)
                    r = r.normalized() if r.length > 1e-6 else Vector((0, 0, 1))
                    nv.co = src.co + r * rad + axis * ax
                ring = [x for x in res["geom"] if isinstance(x, bmesh.types.BMEdge) and all(v in new_verts for v in x.verts)]
                added += len(new_verts)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        return added

    log("cuff roll verts", roll_cuffs(shirt))
    n_hid, n_sunk = _hide_shirt_under_vest(shirt, vest, rest)
    log("shirt-under-vest faces removed", n_hid, "margin verts sunk", n_sunk)
    cage = _build_vest_cage(rig, vest)
    sw = shirt.modifiers.new("UnderVest", "SHRINKWRAP")
    sw.target = cage
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.wrap_mode = "INSIDE"
    sw.offset = 0.0
    sw.vertex_group = "VB_UnderVest"
    arm_i = next((i for i, m in enumerate(shirt.modifiers) if m.type == "ARMATURE"), 0)
    shirt.modifiers.move(len(shirt.modifiers) - 1, arm_i + 1)
    sol = shirt.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.0012
    sol.offset = -1.0

    # body: keep forearm/hand skin visible under the clothes delete-mask
    for m in body.modifiers:
        if m.type == "MASK" and m.vertex_group and m.vertex_group != "body":
            vg = body.vertex_groups.get(m.vertex_group)
            w_fa = _vg_weights(body, ("lowerarm", "wrist", "finger", "metacarpal"))
            ids = [i for i in range(len(w_fa)) if w_fa[i] > 0.02]
            if m.invert_vertex_group:
                vg.remove(ids)
            else:
                vg.add(ids, 1.0, "REPLACE")

    # ---- materials
    mats = {
        "shirt": _white_cotton(USER_DATA / "clothes/male_casualsuit01"),
        "vest": _herringbone_vest(), "vest_edge": _vest_edge_mat(), "button": _button_mat(), "tie": _tie_mat(),
    }
    shirt.data.materials.clear()
    shirt.data.materials.append(mats["shirt"])
    vest.data.materials.clear()
    vest.data.materials.append(mats["vest"])
    vest.data.materials.append(mats["vest_edge"])
    for to in tie_objs["tie"]:
        to.data.materials.clear()
        to.data.materials.append(mats["tie"])
    for bo in tie_objs["buttons"]:
        bo.data.materials.clear()
        bo.data.materials.append(mats["button"])
    piping = _build_piping(rig, vest, mats["vest_edge"])

    # ---- hair-mask attributes (rest pose, shape keys applied)
    bco, bno = _eval_rest_coords(body)
    head0 = rest["head"]
    w_head = _vg_weights(body, ("head",))
    n = len(bco)
    scalp_w, edge_w, brow_w, vel_w = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    stub_w, ear_w, nail_w, wr_w = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    # MPFB ships exact anatomical "scalp"/"ears" groups: use them (the old cap-distance mask left an undercut below z+0.05)
    w_scalp_vg = _vg_weights(body, ("scalp",))
    w_ears_vg = _vg_weights(body, ("ears",))
    w_bodyvg = _vg_weights(body, ("body",))
    ear_ids = [i for i in range(n) if w_ears_vg[i] > 0.3]
    kd_ear = KDTree(max(1, len(ear_ids)))
    for i in ear_ids:
        kd_ear.insert(bco[i], i)
    kd_ear.balance()

    def _r(v: float, a_: float, b_: float) -> float:
        return max(0.0, min(1.0, (v - a_) / (b_ - a_)))

    for i, p in enumerate(bco):
        if w_bodyvg[i] < 0.5:
            continue  # helper geometry
        lx, ly, lz = p.x - head0.x, p.y - head0.y, p.z - head0.z
        if lz < -0.06 or abs(lx) > 0.11:
            continue
        d_ear = kd_ear.find(p)[2] if ear_ids else 1.0
        clear = _r(d_ear, 0.0035, 0.0085)            # >= ~5 mm clearance to the ear rim
        w = min(1.0, w_scalp_vg[i])
        # nape: one soft extra ring below the anatomical hairline, centred, tapering
        if ly > 0.025 and -0.058 < lz < -0.010 and abs(lx) < 0.064:
            w = max(w, 0.85 * _r(lz, -0.058, -0.026) * _r(abs(lx), 0.064, 0.044))
        # sideburn: short tapered strip continuing the temple hair down in front of the ear (to ~mid-ear)
        if abs(lx) > 0.055 and -0.050 < ly < -0.012 and 0.010 < lz < 0.060:
            zt = _r(lz, 0.014, 0.052)
            y_front = -0.031 - 0.011 * zt                  # front edge tapers: 6 mm wide at bottom -> 17 mm at the temple
            sb = _r(ly, y_front - 0.0035, y_front + 0.0025) * _r(lz, 0.010, 0.020) * _r(abs(lx), 0.055, 0.064)
            w = max(w, sb)
        scalp_w[i] = w * clear
        if w_ears_vg[i] > 0.3:
            ear_w[i] = 1.0
    # baby hairs along the front hairline only: first non-scalp ring in front of the scalp
    for e in body.data.edges:
        i0, i1 = e.vertices
        for a_, b_ in ((i0, i1), (i1, i0)):
            if scalp_w[a_] > 0.6 and scalp_w[b_] < 0.3 and w_bodyvg[b_] > 0.5:
                q = bco[b_]
                if q.y - head0.y < -0.055 and q.z - head0.z > 0.075:
                    edge_w[b_] = max(edge_w[b_], 0.8)
    # rest head-local coordinates for the analytic wrinkle shader (rest-stable under posing)
    face_lc = np.array([(p.x - head0.x, p.y - head0.y, p.z - head0.z) for p in bco], dtype=np.float64)
    fa = body.data.attributes.get("face_lc") or body.data.attributes.new("face_lc", "FLOAT_VECTOR", "POINT")
    fa.data.foreach_set("vector", face_lc.ravel().tolist())
    # brow strip (eyebrow card proximity)
    bco_brow = _eval_rest_coords(brows)[0]
    kd_b = KDTree(len(bco_brow))
    for i, p in enumerate(bco_brow):
        kd_b.insert(p, i)
    kd_b.balance()
    for i, p in enumerate(bco):
        if w_head[i] > 0.5:
            _, _, dd = kd_b.find(p)
            brow_w[i] = max(0.0, min(1.0, (0.0045 - dd) / 0.0025))
    eye_z = (rest["eye.L"].z + rest["eye.R"].z) * 0.5
    for i, p in enumerate(bco):
        if w_head[i] < 0.5:
            continue
        # jaw/cheek stubble band: below the nose line, in front of the ears
        if p.z < eye_z - 0.060 and p.y < head0.y - 0.02 and p.z > rest["head"].z - 0.17:
            stub_w[i] = max(0.0, min(1.0, (eye_z - 0.060 - p.z) / 0.03)) * 0.8
        lx, ly, lz = p.x - head0.x, p.y - head0.y, p.z - head0.z
        if ly < -0.06 and abs(lx) < 0.06 and 0.050 < lz < 0.098:
            wr_w[i] = min(1.0, (lz - 0.050) / 0.015, (0.098 - lz) / 0.015) * min(1.0, (0.062 - abs(lx)) / 0.02)
        elif ly < -0.045 and 0.040 < abs(lx) < 0.078 and -0.012 < lz < 0.050:
            wr_w[i] = 0.6
        elif ly < -0.07 and 0.018 < abs(lx) < 0.042 and -0.065 < lz < -0.010:
            wr_w[i] = 0.8
    for side in ("L", "R"):
        f = (rest[f"finger3-1.{side}"] - rest[f"wrist.{side}"]).normalized()
        r = (rest[f"finger2-1.{side}"] - rest[f"finger5-1.{side}"]).normalized()
        dorsal = f.cross(r) if side == "R" else -f.cross(r)
        w_hand = _vg_weights(body, (f"wrist.{side}", "metacarpal", f"lowerarm01.{side}", f"lowerarm02.{side}"))
        for i, p in enumerate(bco):
            if w_hand[i] < 0.4 or (p.x > 0) != (side == "L"):
                continue
            dd = bno[i].dot(dorsal)
            if dd > 0.15:
                vel_w[i] = min(1.0, dd * 1.5)
        for fi in (1, 2, 3, 4, 5):
            bn = f"finger{fi}-3.{side}"
            if bn not in rest:
                continue
            h, tl = rest[bn], rest_tail[bn]
            ax = tl - h
            ln = ax.length
            wf = _vg_weights(body, (bn,))
            for i, p in enumerate(bco):
                if wf[i] < 0.6:
                    continue
                tpar = (p - h).dot(ax) / (ln * ln)
                if tpar > 0.30 and bno[i].dot(dorsal) > 0.35:
                    nail_w[i] = min(1.0, (tpar - 0.30) / 0.15)
    for nm_, arr in (("hair_scalp_w", scalp_w), ("hair_edge_w", edge_w), ("hair_brow_w", brow_w), ("hair_vellus_w", vel_w),
                     ("stubble_w", stub_w), ("ear_w", ear_w), ("nail_w", nail_w), ("wrinkle_w", wr_w)):
        a = body.data.attributes.get(nm_) or body.data.attributes.new(nm_, "FLOAT", "POINT")
        a.data.foreach_set("value", arr.tolist())
    log("masks: scalp", int((scalp_w > 0.01).sum()), "edge", int((edge_w > 0.01).sum()), "brow", int((brow_w > 0.01).sum()),
        "vellus", int((vel_w > 0.01).sum()), "nail", int((nail_w > 0.01).sum()))

    _upgrade_skin(body)
    for o in (cap, brows):
        o.hide_render = True  # masks only: never render the hair cap / card eyebrows
        o.hide_viewport = False
    cap.hide_render = True

    # ---- head space + hair
    space = bpy.data.objects.new("VB_HeadSpace", None)
    bpy.context.scene.collection.objects.link(space)
    space.parent = rig
    space.parent_type = "BONE"
    space.parent_bone = "head"
    bpy.context.view_layer.update()
    space.matrix_world = Matrix.Translation(head0)
    bpy.context.view_layer.update()
    if parent is not None:
        pass  # rig itself gets parented below; space follows the bone

    # deep dark-brown (Melanin 0.75) + silver (Melanin 0.14) salt-and-pepper; slight pomade sheen
    mat_hair = _hair_material("VB_Hair_DarkBrownSilver", 0.78, 0.20, 0.13, 0.27, 0.32, gray_redness=0.0, tint=(0.60, 0.585, 0.58))
    mat_brow = _hair_material("VB_Hair_Brow", 0.82, 0.24, 0.15, 0.34, 0.4)
    mat_vel = _hair_material("VB_Hair_Vellus", 0.40, 0.25, 0.08, 0.38, 0.4)
    cfg = dict(sel="hair_scalp_w", top_a=0.070, top_b=0.120, side_len=0.032, back_len=0.032, nape_len=0.018, sb_len=0.009,
               top_len=0.064, len_rand=0.009, part_x=0.025, side_k=4.0, comb_z=0.04, front_lift=0.22,
               front_lift2=0.06, side_drop=0.34, lift=0.07, hug_r=0.062, wave_amp=0.0060, wave_freq=1.35, clump=0.72,
               jitter=0.0010, r_root=0.000060, r_tip=0.000022, gray_top=0.15, gray_side=0.48)
    hs = hair_count_scale
    hair = [
        _build_strands("VB_Hair_Scalp", body, space, mat_hair, sel="hair_scalp_w", density=1.25e6 * hs, n_pts=16,
                       shaper=lambda g, c: _scalp_shaper(g, c, cfg=cfg), guide_ratio=0.05, seed=7, parent=parent),
        _build_strands("VB_Hair_Baby", body, space, mat_hair, sel="hair_edge_w", density=1.4e6 * hs, n_pts=5,
                       shaper=_baby_shaper, seed=23, parent=parent),
        _build_strands("VB_Hair_Brow", body, space, mat_brow, sel="hair_brow_w", density=3.0e6 * hs, n_pts=5,
                       shaper=_brow_shaper, seed=41, parent=parent),
        _build_strands("VB_Hair_Vellus", body, space, mat_vel, sel="hair_vellus_w", density=2.0e6 * hs, n_pts=4,
                       shaper=_vellus_shaper, seed=61, parent=parent),
    ]
    for h in hair:
        h.modifiers[0].show_viewport = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for h in hair:
        try:
            log(h.name, "curves", len(h.evaluated_get(dg).data.curves))
        except Exception as e:  # noqa: BLE001
            log(h.name, "count n/a", e)
        h.modifiers[0].show_viewport = False

    # ---- tearline (wet lower-lid meniscus, glass tube riding on each eyeball just under the iris)
    tear = _build_tearline(rig, rest, eyes)

    # ---- parenting / bookkeeping
    if parent is not None:
        rig.parent = parent
        rig.matrix_parent_inverse = Matrix.Identity(4)
    meshes = [body, eyes, lashes, shirt, vest, *tear, *teeth_objs, *tie_objs["tie"], *tie_objs["buttons"]]
    if piping is not None:
        meshes.append(piping)
    # render-only modifiers on clothing (subsurf/solidify) are too slow for the posing loop's depsgraph updates
    for o in (shirt, vest, cage, *tie_objs["tie"], *tie_objs["buttons"], *tear):
        for m in o.modifiers:
            if m.type != "ARMATURE":
                m.show_viewport = False
    ik = _setup_ik(rig, parent)
    hand_ids = {"R": [], "L": []}
    for v in body.data.vertices:
        s_ = None
        for g_ in v.groups:
            gn = body.vertex_groups[g_.group].name
            if g_.weight > 0.3 and gn.startswith(HAND_PREFIX):
                s_ = gn[-1]
        if s_ in ("L", "R"):
            hand_ids[s_].append(v.index)
    log(f"build_engineer done {time.time() - T0:.1f}s")
    er = EngineerRig(rig=rig, body=body, meshes=meshes, eyes=eyes, hair=hair, head_space=space, expr=expr,
                     hand_ids=hand_ids, materials=mats, ik=ik, parent=parent,
                     extra={"cap": cap, "brows": brows, "shirt": shirt, "vest": vest})
    return er


def _eval_rest_coords(obj: Any) -> tuple[list[Vector], list[Vector]]:
    saved = [(m, m.show_viewport) for m in obj.modifiers if m.type != "ARMATURE"]
    for m, _ in saved:
        m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    co = [obj.matrix_world @ v.co for v in me.vertices]
    no = [(obj.matrix_world.to_3x3() @ v.normal).normalized() for v in me.vertices]
    ev.to_mesh_clear()
    for m, s in saved:
        m.show_viewport = s
    return co, no


# ---------------------------------------------------------------------- vest / tie / buttons
def _neck_landmarks(shirt: Any, rest: dict[str, Vector]) -> dict[str, float]:
    n = rest["neck01"]
    co = [v.co for v in shirt.data.vertices]
    mid = [c for c in co if abs(c.x) < 0.02 and n.z - 0.22 < c.z < n.z + 0.02]
    y_front = min(c.y for c in mid) if mid else n.y - 0.08
    return {"nz": n.z, "ny": n.y, "y_front": y_front}


_PIPING: dict[str, list] = {}


def _iso_cut(bm: Any, fn: Any) -> int:
    """Cut the mesh exactly along the zero-isocontour of ``fn(co)`` and delete the negative side (smooth edges, no stair-steps).

    Vertices lying within 22% of an edge from the contour are SNAPPED onto it instead of splitting that edge, so no sliver
    faces / zero-length edges are produced (those blew up Solidify/Displace normals into metre-long spikes)."""
    dl = bm.verts.layers.deform.active
    vals: dict[Any, float] = {}
    for v in bm.verts:
        x = fn(v.co)
        vals[v] = x if abs(x) > 1e-9 else 1e-9

    def lerp_w(a: Any, b: Any, t: float) -> dict[int, float]:
        if dl is None:
            return {}
        wa, wb = dict(a[dl].items()), dict(b[dl].items())
        return {gi: (1.0 - t) * wa.get(gi, 0.0) + t * wb.get(gi, 0.0) for gi in set(wa) | set(wb)}

    def set_w(v: Any, w: dict[int, float]) -> None:
        if dl is None:
            return
        dv = v[dl]
        dv.clear()
        for gi, x in w.items():
            if x > 1e-5:
                dv[gi] = x

    # 1) snap near-contour vertices
    for e in list(bm.edges):
        a, b = e.verts
        fa, fb = vals[a], vals[b]
        if fa == 0.0 or fb == 0.0 or (fa > 0.0) == (fb > 0.0):
            continue
        t = fa / (fa - fb)
        if t < 0.22:
            w = lerp_w(a, b, t)
            a.co = a.co.lerp(b.co, t)
            set_w(a, w)
            vals[a] = 0.0
        elif t > 0.78:
            w = lerp_w(a, b, t)
            b.co = a.co.lerp(b.co, t)
            set_w(b, w)
            vals[b] = 0.0
    # 2) split the remaining crossing edges
    cut = [e for e in bm.edges if vals[e.verts[0]] * vals[e.verts[1]] < 0.0]
    for e in cut:
        a, b = e.verts
        fa, fb = vals[a], vals[b]
        t = fa / (fa - fb)
        pa, pb = a.co.copy(), b.co.copy()
        w = lerp_w(a, b, t)
        _, nv = bmesh.utils.edge_split(e, a, t)
        nv.co = pa.lerp(pb, t)
        set_w(nv, w)
        vals[nv] = 0.0
    # 3) split faces between their two on-contour vertices
    for f in list(bm.faces):
        vs = [v for v in f.verts if vals.get(v, 1.0) == 0.0]
        if len(vs) == 2:
            if any(vs[1] in e.verts for e in vs[0].link_edges if f in e.link_faces):
                continue
            try:
                bmesh.utils.face_split(f, vs[0], vs[1])
            except Exception:  # noqa: BLE001
                pass
    kill = [f for f in bm.faces if sum(vals.get(v, 0.0) for v in f.verts) < 0.0]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges[:])
    return len(kill)


def _smax(a: float, b: float, k: float) -> float:
    return 0.5 * (a + b + math.sqrt((a - b) * (a - b) + k * k))


def _vest_fields(rest: dict[str, Vector], nz: float, ny: float) -> dict[str, Any]:
    """Implicit vest outline (positive = vest cloth).  Shared by the vest cut and the shirt-under-vest cleanup."""
    hip_z = rest["upperleg01.L"].z + 0.02
    zB = nz - 0.175                  # V-neck bottom (deep, classic 1950s waistcoat)
    zA = nz - 0.005                  # V top at the neck side (flows seamlessly into shoulder straps)
    xA = 0.076                       # V top half-width (shoulder straps begin right beside collar)
    x_strap = 0.144                  # outer edge of the shoulder strap (well inside the shoulder joint ~0.20)
    sh = rest["upperarm01.L"]
    # armhole oval (side view): generous classic waistcoat armhole, bottom ~6 cm below the armpit, front edge well away
    # from the armpit crease (LBS folds there when the arm reaches forward)
    yc, zc, ry, rz = sh.y + 0.012, sh.z - 0.018, 0.102, 0.180

    def f_hem(co: Vector) -> float:
        return co.z - hip_z

    def f_top(co: Vector) -> float:
        # Carve ONLY the central neck/collar opening so both shoulder straps stay 100% continuous
        # over the top of the shoulders from chest to back (fixes detached apron-like chest top!).
        r_neck = math.hypot(co.x / 0.074, (co.y - (ny + 0.010)) / 0.084) - 1.0
        return min(r_neck * 0.08, (nz + 0.040) - co.z)

    def f_v(co: Vector) -> float:
        front = max(0.0, min(1.0, (ny + 0.022 - co.y) / 0.030))
        zv = zB + (abs(co.x) / xA) ** 0.92 * (zA - zB)
        return (zv - co.z) + (1.0 - front) * 0.25

    def f_arm(co: Vector) -> float:
        sgn = 1.0 if co.x >= 0.0 else -1.0
        u = (co.y - yc) / ry
        w = (co.z - zc) / rz
        oval = math.sqrt(u * u + w * w) - 1.0
        lat = (x_strap - sgn * co.x) / 0.035
        return _smax(oval, lat, 0.30)

    return {"hem": f_hem, "top": f_top, "v": f_v, "arm": f_arm, "zB": zB, "zA": zA, "xA": xA, "hip_z": hip_z,
            "x_strap": x_strap}


def _build_vest(rig: Any, shirt: Any, rest: dict[str, Vector]) -> Any:
    lm = _neck_landmarks(shirt, rest)
    nz, ny = lm["nz"], lm["ny"]
    fld = _vest_fields(rest, nz, ny)
    me = shirt.data.copy()
    me.name = "VB_Vest_mesh"
    vest = bpy.data.objects.new("VB_Vest", me)
    for c in shirt.users_collection:
        c.objects.link(vest)
    vest.parent = shirt.parent
    vest.matrix_parent_inverse = shirt.matrix_parent_inverse.copy()
    vest.matrix_world = shirt.matrix_world.copy()
    for vg in shirt.vertex_groups:
        vest.vertex_groups.new(name=vg.name)
    names = [g.name for g in vest.vertex_groups]
    arm_idx = {i for i, nm in enumerate(names) if nm.startswith(ARM)}
    bm = bmesh.new()
    bm.from_mesh(me)
    dl = bm.verts.layers.deform.verify()
    for _ in range(2):
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    # exact implicit cuts: hem, back-neck, V-neck, both U armholes
    for key in ("hem", "top", "v", "arm"):
        _iso_cut(bm, fld[key])
    # drop the (now disconnected) sleeves: anything arm-weighted or lateral of the strap/armhole
    def arm_w(v: Any) -> float:
        return sum(w for g, w in v[dl].items() if g in arm_idx)

    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        aw = sum(arm_w(v) for v in f.verts) / len(f.verts)
        if aw > 0.72 or abs(c.x) > rest["upperarm01.L"].x - 0.005:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # keep only the largest connected piece (no floating slivers)
    bm.verts.ensure_lookup_table()
    seen: set = set()
    islands = []
    for v0 in bm.verts:
        if v0 in seen:
            continue
        stack, isl = [v0], []
        seen.add(v0)
        while stack:
            v = stack.pop()
            isl.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o not in seen:
                    seen.add(o)
                    stack.append(o)
        islands.append(isl)
    islands.sort(key=len, reverse=True)
    for isl in islands[1:]:
        bmesh.ops.delete(bm, geom=isl, context="VERTS")
    # remove the shirt's sculpted folds from the vest (tailored, pressed cloth): volume-preserving Laplacian on the interior
    inner = [v for v in bm.verts if not v.is_boundary]
    for _ in range(6):
        bmesh.ops.smooth_laplacian_vert(bm, verts=inner, lambda_factor=0.6, lambda_border=0.0,
                                        use_x=True, use_y=True, use_z=True, preserve_volume=True)
    # gentle tangential relax of the cut boundaries (removes the last facet kinks, keeps the outline)
    for _ in range(4):
        newp = {}
        for v in bm.verts:
            if not v.is_boundary:
                continue
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2:
                newp[v] = (nb[0].co + nb[1].co) * 0.5 * 0.5 + v.co * 0.5
        for v, p_ in newp.items():
            v.co = p_
    piping = _boundary_loops(bm)
    bm.to_mesh(me)
    bm.free()
    me.update()
    # new materials: slot 0 body, slot 1 piping (solidify rim)
    vest.modifiers.clear()
    _add_armature_mod(vest, rig)
    ss = vest.modifiers.new("Smooth", "SUBSURF")
    ss.levels = 1
    ss.render_levels = 1
    ss.boundary_smooth = "PRESERVE_CORNERS"
    dp = vest.modifiers.new("Outset", "DISPLACE")
    dp.strength = 0.0050
    dp.mid_level = 0.0
    so = vest.modifiers.new("Thick", "SOLIDIFY")
    so.thickness = 0.0033
    so.offset = 1.0
    so.use_rim = True
    so.material_offset_rim = 1
    vest["_zB"] = float(fld["zB"])
    vest["_nz"] = float(nz)
    vest["_ny"] = float(ny)
    for p in me.polygons:
        p.use_smooth = True
    _PIPING[vest.name] = piping
    log("vest polys", len(me.polygons), "zB", round(fld["zB"], 3), "hip_z", round(fld["hip_z"], 3), "piping loops", [len(lp) for lp in piping])
    return vest


def _boundary_loops(bm: Any) -> list[list[tuple[Vector, Vector]]]:
    """Ordered boundary loops as (co, normal) pairs (for the piping tube)."""
    bm.normal_update()
    bedges = [e for e in bm.edges if e.is_boundary]
    adj: dict[Any, list[Any]] = {}
    for e in bedges:
        a, b = e.verts
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen: set = set()
    loops = []
    for v0 in adj:
        if v0 in seen or len(adj[v0]) != 2:
            continue
        lp, prev, cur = [v0], None, v0
        seen.add(v0)
        while True:
            nxt = [o for o in adj[cur] if o is not prev]
            if not nxt or len(adj[cur]) != 2:
                break
            prev, cur = cur, nxt[0]
            if cur is v0 or cur in seen:
                break
            seen.add(cur)
            lp.append(cur)
        if len(lp) >= 12:
            loops.append([(v.co.copy(), v.normal.copy()) for v in lp])
    return loops


def _build_piping(rig: Any, vest: Any, mat: Any) -> Any | None:
    """Thin rounded edge binding along every vest boundary (rides on the outset+solidified cloth)."""
    loops = _PIPING.get(vest.name) or []
    if not loops:
        return None
    off = 0.0050 + 0.0033 * 0.5
    rad = 0.0021
    seg = 8
    verts: list[Vector] = []
    faces: list[tuple[int, ...]] = []
    for lp in loops:
        pts = [(Vector(p[0]) if not isinstance(p[0], Vector) else p[0]) for p in lp]
        nrm = [(Vector(p[1]) if not isinstance(p[1], Vector) else p[1]) for p in lp]
        npt = len(pts)
        # light Laplacian smoothing of the path
        for _ in range(3):
            pts = [pts[i] * 0.5 + (pts[i - 1] + pts[(i + 1) % npt]) * 0.25 for i in range(npt)]
        base = len(verts)
        for i in range(npt):
            tng = (pts[(i + 1) % npt] - pts[i - 1]).normalized()
            n_ = (nrm[i] - tng * nrm[i].dot(tng)).normalized()
            bnm = tng.cross(n_).normalized()
            ctr = pts[i] + n_ * off
            for k in range(seg):
                a_ = 2 * math.pi * k / seg
                verts.append(ctr + n_ * (math.cos(a_) * rad * 0.85) + bnm * (math.sin(a_) * rad))
        for i in range(npt):
            j = (i + 1) % npt
            for k in range(seg):
                k2 = (k + 1) % seg
                faces.append((base + i * seg + k, base + i * seg + k2, base + j * seg + k2, base + j * seg + k))
    me = bpy.data.meshes.new("VB_Vest_Piping_mesh")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("VB_Vest_Piping", me)
    for c in vest.users_collection:
        c.objects.link(ob)
    ob.parent = vest.parent
    ob.matrix_parent_inverse = vest.matrix_parent_inverse.copy()
    _copy_weights_nearest(vest, ob, verts)
    _add_armature_mod(ob, rig)
    ob.data.materials.append(mat)
    return ob


def _hide_shirt_under_vest(shirt: Any, vest: Any, rest: dict[str, Vector]) -> tuple[int, int]:
    """Physically remove shirt torso faces hidden by the vest (no poke-through possible) and sink the
    remaining hidden margin band 3 mm inward.  Visible parts (sleeves, collar, V-neck opening, armhole gap) stay."""
    nz, ny = float(vest["_nz"]), float(vest["_ny"])
    fld = _vest_fields(rest, nz, ny)

    def inside(co: Vector) -> bool:
        return fld["hem"](co) > 0.0 and fld["top"](co) > 0.0 and fld["v"](co) > 0.0 and fld["arm"](co) > 0.0

    bnd = []
    for lp in _PIPING.get(vest.name) or []:
        bnd.extend(Vector(p[0]) for p in lp)
    kd = KDTree(max(1, len(bnd)))
    for i, p in enumerate(bnd):
        kd.insert(p, i)
    kd.balance()
    names = [g.name for g in shirt.vertex_groups]
    arm_idx = {i for i, nm in enumerate(names) if nm.startswith(ARM)}
    bm = bmesh.new()
    bm.from_mesh(shirt.data)
    dl = bm.verts.layers.deform.verify()
    bm.normal_update()
    depth: dict[Any, float] = {}
    for v in bm.verts:
        aw = sum(w for g, w in v[dl].items() if g in arm_idx)
        if aw > 0.3 or not inside(v.co):
            depth[v] = -1.0
        else:
            depth[v] = kd.find(v.co)[2] if bnd else 0.0
    kill = [f for f in bm.faces if all(depth[v] > 0.012 for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    sunk = 0
    for v in bm.verts:
        d = depth.get(v, -1.0)
        if d > 0.0:
            k = max(0.0, min(1.0, d / 0.012))
            v.co -= v.normal * (0.0030 * k * k * (3 - 2 * k))
            sunk += 1
    bm.to_mesh(shirt.data)
    bm.free()
    shirt.data.update()
    # vertex group for the Shrinkwrap(INSIDE) constraint against the vest cage: every remaining under-vest vertex
    vg = shirt.vertex_groups.get("VB_UnderVest") or shirt.vertex_groups.new(name="VB_UnderVest")
    ids = []
    for v in shirt.data.vertices:
        aw = sum(g.weight for g in v.groups if g.group < len(names) and names[g.group] in names and g.group in arm_idx)
        if aw <= 0.3 and inside(v.co):
            ids.append(v.index)
    if ids:
        vg.add(ids, 1.0, "REPLACE")
    return len(kill), sunk


def _build_vest_cage(rig: Any, vest: Any) -> Any:
    """Invisible twin of the vest (armature + subsurf + 2.2 mm outset, no thickness): the shirt is shrink-wrapped INSIDE it,
    so no shirt vertex under the vest can ever end up in front of the vest cloth, whatever the pose does (LBS folds)."""
    cage = bpy.data.objects.new("VB_Vest_Cage", vest.data)
    for c in vest.users_collection:
        c.objects.link(cage)
    cage.parent = vest.parent
    cage.matrix_parent_inverse = vest.matrix_parent_inverse.copy()
    # vertex-group names live on the (shared) mesh in Blender 4.x -> nothing to copy (copying here looped forever)
    _add_armature_mod(cage, rig)
    ss = cage.modifiers.new("Smooth", "SUBSURF")
    ss.levels = 1
    ss.render_levels = 1
    dp = cage.modifiers.new("Outset", "DISPLACE")
    dp.strength = 0.0022
    dp.mid_level = 0.0
    for attr in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter",
                 "visible_shadow"):
        setattr(cage, attr, False)
    cage.display_type = "WIRE"
    return cage


def _surface_bvh(obj: Any) -> BVHTree:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def _front_hit(bvh: BVHTree, y_front: float, x: float, z: float) -> tuple[Vector, Vector]:
    """Front surface point at (x,z); where the shirt neck opening has no front surface, borrow the nearest lower row."""
    for k in range(14):
        zz = z - 0.01 * k
        hit = bvh.ray_cast(Vector((x, y_front - 0.2, zz)), Vector((0, 1, 0)), 0.26)
        if hit[0] is not None:
            loc, nor = hit[0], hit[1]
            return Vector((loc.x, loc.y, z)), nor
    n = bvh.find_nearest(Vector((x, y_front, z)))
    return n[0], n[1]


def _loft_mesh(name: str, rings: list[list[Vector]], cap: bool = True) -> Any:
    n = len(rings[0])
    verts = [v for r in rings for v in r]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
             for i in range(len(rings) - 1) for k in range(n)]
    if cap:
        faces.append(tuple(reversed(range(n))))
        last = (len(rings) - 1) * n
        faces.append(tuple(last + k for k in range(n)))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _build_tie(rig: Any, shirt: Any, rest: dict[str, Vector]) -> dict[str, list]:
    """Flat Windsor tie: inverted-trapezoid knot (24->13 mm wide, 22 mm tall, 7-9 mm thick), thin neck band and a
    flat blade lying on the shirt inside the vest V (offset 2.0 mm, thickness 1.3 mm -> always under the vest at 5 mm)."""
    lm = _neck_landmarks(shirt, rest)
    nz = lm["nz"]
    zB = nz - 0.175
    bvh = _surface_bvh(shirt)
    k_top, k_h = nz - 0.012, 0.022
    k_bot = k_top - k_h
    # ---- blade (starts hidden under the knot)
    z_top, z_end = k_bot + 0.006, zB - 0.065
    rows, cols = 18, 7
    verts: list[Vector] = []
    for r in range(rows + 1):
        tt = r / rows
        z = z_top + (z_end - z_top) * tt
        w = 0.030 + 0.018 * min(1.0, tt * 1.4) + 0.016 * max(0.0, (tt - 0.75) / 0.25) ** 1.3
        if tt > 0.965:
            w *= 0.45
        for cidx in range(cols + 1):
            x = (cidx / cols - 0.5) * w
            loc, nor = _front_hit(bvh, lm["y_front"], x, z)
            verts.append(loc + nor.normalized() * 0.0020)
    me = bpy.data.meshes.new("VB_Tie_mesh")
    faces = [(r * (cols + 1) + c_, r * (cols + 1) + c_ + 1, (r + 1) * (cols + 1) + c_ + 1, (r + 1) * (cols + 1) + c_)
             for r in range(rows) for c_ in range(cols)]
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    tie = bpy.data.objects.new("VB_Tie", me)
    bpy.context.scene.collection.objects.link(tie)
    tie.parent = shirt.parent
    tie.matrix_parent_inverse = shirt.matrix_parent_inverse.copy()
    _copy_weights_nearest(shirt, tie, verts)
    _add_armature_mod(tie, rig)
    so = tie.modifiers.new("Thick", "SOLIDIFY")
    so.thickness = 0.0013
    so.offset = 1.0
    # ---- knot: flat inverted trapezoid, crowned front, sitting on the shirt surface under the collar
    kloc, knor = _front_hit(bvh, lm["y_front"], 0.0, k_top - k_h * 0.5)
    fwd = knor.normalized()
    up = (Vector((0, 0, 1)) - fwd * fwd.z).normalized()
    side = up.cross(fwd).normalized()
    base = kloc + fwd * 0.0012
    rings: list[list[Vector]] = []
    nring, nseg = 7, 20
    for i in range(nring):
        tt = i / (nring - 1)                       # 0 top -> 1 bottom
        hw = (0.024 + (0.013 - 0.024) * tt) * 0.5  # half width
        th = 0.0088 + (0.0070 - 0.0088) * tt       # thickness
        zz = (0.5 - tt) * k_h
        if i in (0, nring - 1):
            hw *= 0.86
            th *= 0.80
        ring = []
        for k in range(nseg):
            a_ = 2 * math.pi * k / nseg
            cx, cy = math.cos(a_), math.sin(a_)
            # superellipse cross-section (flat back, crowned front)
            ex = math.copysign(abs(cx) ** 0.55, cx) * hw
            ey = math.copysign(abs(cy) ** 0.70, cy) * th * 0.5
            depth = th * 0.5 + ey
            if cy < 0:
                depth = th * 0.5 + ey * 0.35          # flatter back so it hugs the shirt
            # slight diagonal fold relief across the knot face (Windsor wrap)
            depth += 0.0007 * math.sin(6.0 * (ex / max(hw, 1e-4)) + 4.0 * tt) * max(0.0, cy)
            ring.append(base + side * ex + up * zz + fwd * depth)
        rings.append(ring)
    mk = _loft_mesh("VB_Knot_mesh", rings)
    knot = bpy.data.objects.new("VB_Tie_Knot", mk)
    bpy.context.scene.collection.objects.link(knot)
    knot.parent = shirt.parent
    knot.matrix_parent_inverse = shirt.matrix_parent_inverse.copy()
    kverts = [v for r in rings for v in r]
    _copy_weights_nearest(shirt, knot, kverts)
    _add_armature_mod(knot, rig)
    # ---- neck band: 9 mm ribbon from the knot sides running back under the collar
    bverts: list[Vector] = []
    nb = 9
    for sgn in (-1.0, 1.0):
        strip = []
        for j in range(nb + 1):
            x = sgn * (0.009 + 0.016 * j / nb)
            zc = k_top - 0.003 + 0.003 * (j / nb) ** 1.6
            for dz in (-0.0045, 0.0045):
                loc, nor = _front_hit(bvh, lm["y_front"], x, zc + dz)
                strip.append(loc + nor.normalized() * 0.0016)
        bverts.extend(strip)
    bfaces = []
    for sidx in range(2):
        o = sidx * (nb + 1) * 2
        for j in range(nb):
            bfaces.append((o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2))
    mb = bpy.data.meshes.new("VB_TieBand_mesh")
    mb.from_pydata([tuple(v) for v in bverts], [], bfaces)
    mb.update()
    for p in mb.polygons:
        p.use_smooth = True
    band = bpy.data.objects.new("VB_Tie_Band", mb)
    bpy.context.scene.collection.objects.link(band)
    band.parent = shirt.parent
    band.matrix_parent_inverse = shirt.matrix_parent_inverse.copy()
    _copy_weights_nearest(shirt, band, bverts)
    _add_armature_mod(band, rig)
    sob = band.modifiers.new("Thick", "SOLIDIFY")
    sob.thickness = 0.0012
    sob.offset = 1.0
    return {"tie": [tie, knot, band], "buttons": [], "zB": zB, "y_front": lm["y_front"]}


def _add_vest_buttons(er_rig: Any, vest: Any, tie_info: dict[str, Any]) -> list[Any]:
    bvh = _surface_bvh(vest)
    zB = float(vest["_zB"])
    out: list[Any] = []
    bm = bmesh.new()
    coords: list[Vector] = []
    for k in range(5):
        z = zB - 0.045 - 0.062 * k
        hit = bvh.ray_cast(Vector((0.0, tie_info["y_front"] - 0.3, z)), Vector((0, 1, 0)), 0.8)
        if hit[0] is None:
            continue
        n = hit[1].normalized()
        c0 = hit[0] + n * 0.0098
        rot = n.to_track_quat("Z", "Y").to_matrix().to_4x4()
        res = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1.0)
        for v in res["verts"]:
            v.co = Matrix.Translation(c0) @ rot @ Vector((v.co.x * 0.0078, v.co.y * 0.0078, v.co.z * 0.0032))
    me = bpy.data.meshes.new("VB_Buttons_mesh")
    bm.to_mesh(me)
    coords = [v.co.copy() for v in bm.verts]
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("VB_Vest_Buttons", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = vest.parent
    ob.matrix_parent_inverse = vest.matrix_parent_inverse.copy()
    _copy_weights_nearest(vest, ob, coords)
    _add_armature_mod(ob, er_rig)
    out.append(ob)
    return out


def _build_tearline(rig: Any, rest: dict[str, Vector], eyes: Any) -> list[Any]:
    """Thin glass meniscus arc just under each iris (rides with the head)."""
    objs: list[Any] = []
    mat = bpy.data.materials.new("VB_Tearline")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Roughness"].default_value = 0.04
    gl.inputs["IOR"].default_value = 1.336
    nt.links.new(gl.outputs[0], out.inputs["Surface"])
    for side in ("L", "R"):
        e = (rest[f"eye.{side}"])
        R = 0.0120
        pts = []
        for k in range(15):
            yaw = math.radians(-38 + 76 * k / 14)
            pitch = math.radians(-27)
            d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
            pts.append(e + d * (R + 0.0004))
        cu = bpy.data.curves.new(f"VB_Tear_{side}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.00032
        cu.bevel_resolution = 2
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p_, co in zip(sp.points, pts):
            p_.co = (*co, 1.0)
        ob = bpy.data.objects.new(f"VB_Tear_{side}", cu)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mat)
        ob.parent = rig
        ob.parent_type = "BONE"
        ob.parent_bone = "head"
        bpy.context.view_layer.update()
        ob.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        objs.append(ob)
    return objs


def _setup_ik(rig: Any, parent: Any) -> dict[str, Any]:
    ik: dict[str, Any] = {}
    for side in ("L", "R"):
        for nm in (f"IK_{side}", f"Pole_{side}"):
            e = bpy.data.objects.new(nm, None)
            e.empty_display_size = 0.02
            bpy.context.scene.collection.objects.link(e)
            e.parent = rig  # follows the chair slide of the rig (hands keep their rig-local contact solution)
            e.matrix_parent_inverse = Matrix.Identity(4)
            ik[nm] = e
        for tw in (f"upperarm02.{side}", f"lowerarm02.{side}"):
            rig.pose.bones[tw].lock_ik_x = True
            rig.pose.bones[tw].lock_ik_z = True
        c = rig.pose.bones[f"lowerarm02.{side}"].constraints.new("IK")
        c.target = ik[f"IK_{side}"]
        c.pole_target = ik[f"Pole_{side}"]
        c.chain_count = 4
        c.use_tail = True
        c.pole_angle = math.radians(-90.0)
    return ik


def place_engineer(er: EngineerRig, *, location: tuple[float, float, float], yaw_deg: float, hip_height: float = 0.58) -> None:
    rig = er.rig
    rig.rotation_mode = "XYZ"
    rig.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    rig.location = (location[0], location[1], 0.0)
    bpy.context.view_layer.update()
    hip = rig.matrix_world @ rig.pose.bones["upperleg01.L"].head
    rig.location.z += hip_height - hip.z
    bpy.context.view_layer.update()
    fwd = rig.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))
    log("eng_fwd", tuple(round(c, 3) for c in fwd), "yaw", yaw_deg)


def set_hair_render(er: EngineerRig, enabled: bool) -> None:
    for h in er.hair:
        h.modifiers[0].show_render = enabled
        h.hide_render = not enabled


# ====================================================================== pose solver
@dataclass
class PoseContext:
    desk_z: float = 0.78
    bp_top_z: float = 0.7835
    moon_dir: Vector = field(default_factory=lambda: Vector((-0.78, 0.56, 0.25)))
    look15: Vector = field(default_factory=lambda: Vector((0.12, 0.46, 0.7835)))
    look16: Vector = field(default_factory=lambda: Vector((0.12, 0.44, 0.7835)))


FINGER_ID = {"Thumb": 1, "Index": 2, "Mid": 3, "Ring": 4, "Pinky": 5}
SPINE = ("spine01", "spine02", "spine03", "spine04")


def _upd() -> None:
    bpy.context.view_layer.update()


class _Solver:
    def __init__(self, er: EngineerRig, ctx: PoseContext) -> None:
        self.er, self.rig, self.body, self.ctx = er, er.rig, er.body, ctx
        self.left = (self.rig.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
        self.fwd0 = (self.rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        if "head_rest_inv" not in er.extra:
            self.reset()
            _upd()
            er.extra["head_rest_inv"] = (self.rig.matrix_world @ self.rig.pose.bones["head"].matrix).to_3x3().normalized().inverted()
        self.hri = er.extra["head_rest_inv"]

    # ---- primitives
    def reset(self) -> None:
        for pb in self.rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        _upd()

    def reset_hand(self, side: str) -> None:
        for pb in self.rig.pose.bones:
            if pb.name.endswith("." + side) and pb.name.startswith(HAND_PREFIX):
                pb.rotation_quaternion = (1, 0, 0, 0)
                pb.scale = (1, 1, 1)

    def hw(self, bn: str) -> Vector:
        return self.rig.matrix_world @ self.rig.pose.bones[bn].head

    def tw(self, bn: str) -> Vector:
        return self.rig.matrix_world @ self.rig.pose.bones[bn].tail

    def rotate_world(self, bn: str, q: Quaternion) -> None:
        pb = self.rig.pose.bones.get(bn)
        if pb is None:
            return
        _upd()
        cur = (self.rig.matrix_world @ pb.matrix).to_3x3().normalized().to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = pb.rotation_quaternion @ (cur.inverted() @ q @ cur)
        _upd()

    def aim(self, bn: str, target: Vector, tip_bone: str | None = None) -> None:
        _upd()
        h = self.hw(bn)
        tip = self.hw(tip_bone) if tip_bone else self.tw(bn)
        self.rotate_world(bn, (tip - h).normalized().rotation_difference((target - h).normalized()))

    def hand_frame(self, side: str) -> tuple[Vector, Vector, Vector]:
        _upd()
        f = (self.hw(f"finger3-1.{side}") - self.hw(f"wrist.{side}")).normalized()
        r = self.hw(f"finger2-1.{side}") - self.hw(f"finger5-1.{side}")
        r = (r - f * r.dot(f)).normalized()
        palm = -f.cross(r) if side == "R" else f.cross(r)
        return f, r, palm

    def orient_hand(self, side: str, f_want: Vector, palm_want: Vector, max_bend: float) -> None:
        fore = (self.hw(f"wrist.{side}") - self.hw(f"lowerarm01.{side}")).normalized()
        f_want = f_want.normalized()
        if math.degrees(fore.angle(f_want)) > max_bend:
            f_want = (Quaternion(fore.cross(f_want).normalized(), math.radians(max_bend)) @ fore).normalized()
        palm_want = (palm_want - f_want * palm_want.dot(f_want)).normalized()
        r_want = f_want.cross(palm_want) if side == "R" else palm_want.cross(f_want)
        f, r, _ = self.hand_frame(side)
        cur = Matrix((f, r, f.cross(r))).transposed()
        want = Matrix((f_want, r_want, f_want.cross(r_want))).transposed()
        self.rotate_world(f"wrist.{side}", (want @ cur.transposed()).to_quaternion())

    def curl(self, side: str, finger: str, degs: tuple[float, float, float], splay: float = 0.0) -> None:
        fid = FINGER_ID[finger]
        _, _, palm = self.hand_frame(side)
        for k, dg in enumerate(degs, start=1):
            bn = f"finger{fid}-{k}.{side}"
            pb = self.rig.pose.bones[bn]
            _upd()
            d = (self.tw(bn) - self.hw(bn)).normalized()
            axis = d.cross(palm).normalized()
            self.rotate_world(bn, Quaternion(axis, math.radians(dg)))
            if k == 1 and splay:
                self.rotate_world(bn, Quaternion(palm, math.radians(splay)))

    def oppose_thumb(self, side: str, target: Vector) -> None:
        s = side
        for bn, ch in ((f"finger1-1.{s}", f"finger1-2.{s}"), (f"finger1-2.{s}", f"finger1-3.{s}")):
            self.aim(bn, target, tip_bone=ch)
        self.aim(f"finger1-3.{s}", target)
        _upd()

    # ---- body
    def legs(self) -> None:
        for s in ("L", "R"):
            sgn = 1.0 if s == "L" else -1.0
            hp = self.hw(f"upperleg01.{s}")
            self.aim(f"upperleg01.{s}", hp + self.fwd0 * 0.44 + self.left * sgn * 0.04 + Vector((0, 0, -0.03)), tip_bone=f"lowerleg01.{s}")
            kn = self.hw(f"lowerleg01.{s}")
            self.aim(f"lowerleg01.{s}", kn + self.fwd0 * 0.06 + Vector((0, 0, -0.47)), tip_bone=f"foot.{s}")

    def lean(self, total: float, yaw: float = 0.0) -> None:
        names = [n for n in SPINE if n in self.rig.pose.bones]
        for n in names:
            q = Quaternion(self.left, math.radians(total / len(names)))
            if yaw:
                q = Quaternion((0, 0, 1), math.radians(yaw / len(names))) @ q
            self.rotate_world(n, q)

    def face_basis(self) -> tuple[Vector, Vector, Vector]:
        _upd()
        R = (self.rig.matrix_world @ self.rig.pose.bones["head"].matrix).to_3x3().normalized() @ self.hri
        fwd = (R @ self.fwd0).normalized()
        up = (R @ Vector((0, 0, 1))).normalized()
        return fwd, up, up.cross(fwd).normalized()

    def aim_head(self, gaze: Vector, share: float = 0.4, roll_deg: float = 0.0) -> None:
        gaze = gaze.normalized()
        fwd, _, _ = self.face_basis()
        q_tot = fwd.rotation_difference(gaze)
        self.rotate_world("neck01", Quaternion((1, 0, 0, 0)).slerp(q_tot, share))
        fwd, _, _ = self.face_basis()
        self.rotate_world("head", fwd.rotation_difference(gaze))
        # remove roll: align face up with world up (about the gaze axis), plus optional deliberate tilt
        fwd, up, _ = self.face_basis()
        want = Vector((0, 0, 1)) - fwd * fwd.z
        if want.length > 1e-4:
            want.normalize()
            ang = math.atan2(fwd.dot(up.cross(want)), up.dot(want))
            self.rotate_world("head", Quaternion(fwd, ang + math.radians(roll_deg)))

    def eyes(self, pitch_down: float, yaw_left: float = 0.0, lid_follow: bool = True) -> None:
        fwd, up, left = self.face_basis()
        for s in ("L", "R"):
            if f"eye.{s}" not in self.rig.pose.bones:
                continue
            q = Quaternion(left, math.radians(pitch_down)) @ Quaternion(up, math.radians(yaw_left))
            self.rotate_world(f"eye.{s}", q)
            if lid_follow:
                for bn, k in ((f"orbicularis03.{s}", 0.6), (f"orbicularis04.{s}", 0.3)):
                    self.rotate_world(bn, Quaternion(left, math.radians(pitch_down * k)))

    # ---- contact solver
    def hand_min_z(self, side: str) -> float:
        saved = [(m, m.show_viewport) for m in self.body.modifiers if m.type != "ARMATURE"]
        for m, _ in saved:
            m.show_viewport = False
        _upd()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        z = min((ev.matrix_world @ me.vertices[i].co).z for i in self.er.hand_ids[side])
        ev.to_mesh_clear()
        for m, s_ in saved:
            m.show_viewport = s_
        return z

    def wrist_bend(self, side: str) -> float:
        _upd()
        fo = (self.hw(f"wrist.{side}") - self.hw(f"lowerarm01.{side}")).normalized()
        ha = (self.hw(f"finger3-1.{side}") - self.hw(f"wrist.{side}")).normalized()
        return math.degrees(fo.angle(ha))

    def solve_arm(self, side: str, target: Vector, pole: Vector, f_dir: Vector, palm_dir: Vector, finger_fn: Any,
                  min_z: float | None, settle: bool = True, max_bend: float = 16.0, track_pole_to_elbow: bool = True) -> Vector:
        ikt, ikp = self.er.ik[f"IK_{side}"], self.er.ik[f"Pole_{side}"]
        _upd()
        ikp.matrix_world = Matrix.Translation(pole)
        t = target.copy()
        for _ in range(8):
            ikt.matrix_world = Matrix.Translation(t)
            _upd()
            self.reset_hand(side)
            self.orient_hand(side, f_dir, palm_dir, max_bend)
            finger_fn()
            _upd()
            if min_z is None:
                break
            mz = self.hand_min_z(side)
            if mz < min_z:
                t.z += (min_z - mz) + 0.0007
            elif settle and mz > min_z + 0.0018:
                t.z -= min(0.015, (mz - (min_z + 0.0006)) * 0.85)
            else:
                break
        return t


def pose_engineer_frame(er: EngineerRig, *, mode: str, frame: Any, ctx: PoseContext | None = None) -> dict[str, Any]:
    """Pose, solve contacts, then keyframe bones/IK/shape keys at ``frame`` (int or list of ints)."""
    ctx = ctx or PoseContext()
    S = _Solver(er, ctx)
    frames = [frame] if isinstance(frame, int) else list(frame)
    rig = er.rig
    S.reset()
    S.legs()
    bp = ctx.bp_top_z
    dz = ctx.desk_z
    info: dict[str, Any] = {}
    pencil: tuple[Vector, Euler, float] | None = None
    expr_w: dict[str, float] = {}

    def flat_left(curls: tuple, sp: tuple) -> Any:
        def fn() -> None:
            for f, c, s in zip(("Index", "Mid", "Ring", "Pinky"), curls, sp):
                S.curl("L", f, c, s)
        return fn

    if mode == "contemplating":
        S.lean(17.0)
        S.aim_head(ctx.moon_dir, share=0.40)
        S.eyes(-4.0, 6.0)
        fwd, up, left = S.face_basis()
        head = S.hw("head")
        chin_under = head + fwd * 0.090 - up * 0.070
        l_wrist = chin_under - Vector((0, 0, 0.068)) + left * 0.024 - fwd * 0.006

        def fist() -> None:
            for f, c, sp in (("Index", (88, 104, 86), 3.0), ("Mid", (96, 108, 90), 0.0), ("Ring", (102, 110, 92), -3.0),
                             ("Pinky", (108, 112, 94), -6.0)):
                S.curl("L", f, c, sp)
            S.oppose_thumb("L", (S.hw("finger2-2.L") + S.tw("finger2-2.L")) * 0.5 + Vector((0, 0, 0.0)))

        S.solve_arm("L", l_wrist, Vector((0.39, 0.41, dz - 0.10)), (up * 0.80 + left * 0.34 - fwd * 0.24).normalized(),
                    (-fwd * 0.78 - left * 0.56).normalized(), fist, None, settle=False, max_bend=15.0)

        def rrest() -> None:
            # relaxed resting hand: soft natural cascade (index straightest -> pinky most curled), thumb alongside
            for f, c, sp in (("Index", (6, 9, 5), 3.0), ("Mid", (8, 11, 6), 0.5), ("Ring", (10, 13, 7), -2.5),
                             ("Pinky", (13, 15, 8), -5.5)):
                S.curl("R", f, c, sp)
            S.curl("R", "Thumb", (4, 8, 6), 0.0)

        # palm settles flat on the paper (fingertips + palm heel touch), slight pinky-side roll as a resting hand does
        S.solve_arm("R", Vector((0.25, 0.47, dz + 0.012)), Vector((0.54, 0.70, dz + 0.010)), Vector((-0.92, 0.30, -0.24)),
                    Vector((0.0, 0.10, -1.0)).normalized(), rrest, bp + 0.0008, settle=True, max_bend=18.0)
        expr_w = {"eyebrows-left-inner-up": 0.25, "eyebrows-right-inner-up": 0.25, "eyebrows-left-extern-up": 0.10,
                  "eyebrows-right-extern-up": 0.10}
    elif mode in ("drafting_f15", "drafting_f16"):
        f15 = mode == "drafting_f15"
        S.lean(28.0 if f15 else 29.0, yaw=0.0 if f15 else 5.0)
        look = ctx.look15 if f15 else ctx.look16
        S.aim_head((look - S.hw("head")).normalized(), share=0.40, roll_deg=1.5)
        S.eyes(7.0, 0.0)
        lc = ((5, 7, 3), (6, 8, 4), (8, 10, 5), (10, 11, 6)) if f15 else ((6, 8, 4), (7, 9, 4), (9, 11, 5), (11, 12, 6))
        lsp = (4.5, 1.5, -2.0, -4.5) if f15 else (2.0, 0.5, -1.0, -2.5)
        if f15:
            S.solve_arm("L", Vector((0.43, 0.30, bp + 0.016)), Vector((0.64, 0.14, dz + 0.045)), Vector((-0.82, 0.57, -0.04)),
                        Vector((0, 0, -1)), flat_left(lc, lsp), bp + 0.0005, True, 15.0)
            wrist_init, pole = Vector((0.18, 0.54, bp + 0.032)), Vector((0.52, 0.76, dz + 0.055))
            fdir, pdir = Vector((-0.84, -0.50, -0.20)), Vector((-0.26, -0.60, -0.76))
            pref = Vector((0.64, 0.16, 0.75))
        else:
            # storyboard F16: left hand flat just inside the blueprint's lower-left edge (paper y-min = 0.2575)
            S.solve_arm("L", Vector((0.17, 0.31, bp + 0.016)), Vector((0.50, 0.08, dz + 0.045)), Vector((-0.90, 0.42, -0.04)),
                        Vector((0, 0, -1)), flat_left(lc, lsp), bp + 0.0005, True, 15.0)
            wrist_init, pole = Vector((0.32, 0.44, bp + 0.032)), Vector((0.60, 0.70, dz + 0.055))
            fdir, pdir = Vector((-0.83, -0.52, -0.20)), Vector((-0.26, -0.62, -0.74))
            pref = Vector((0.60, 0.22, 0.77))

        def tripod() -> None:
            S.curl("R", "Index", (20, 32, 18), 5.0)
            S.curl("R", "Mid", (36, 48, 26), -1.0)
            S.curl("R", "Ring", (58, 74, 44), -5.0)
            S.curl("R", "Pinky", (68, 82, 50), -8.0)
            _upd()
            f_, r_, palm_ = S.hand_frame("R")
            idx_tip = S.tw("finger2-3.R")
            mid_side = S.hw("finger3-3.R") * 0.4 + S.tw("finger3-3.R") * 0.6
            barrel = idx_tip * 0.68 + mid_side * 0.32 + palm_ * 0.004
            S.oppose_thumb("R", barrel + r_ * 0.008 + palm_ * 0.003)

        S.solve_arm("R", wrist_init, pole, fdir.normalized(), pdir.normalized(), tripod, bp + 0.001, True, 16.0)
        _upd()
        f_, r_, palm_ = S.hand_frame("R")
        idx_tip, thb_tip = S.tw("finger2-3.R"), S.tw("finger1-3.R")
        mid_side = S.hw("finger3-3.R") * 0.4 + S.tw("finger3-3.R") * 0.6
        pinch = idx_tip * 0.44 + mid_side * 0.24 + thb_tip * 0.32 + palm_ * 0.003
        pinch.z = max(pinch.z, bp + 0.036)
        web = S.hw("finger2-1.R") * 0.52 + S.hw("finger1-2.R") * 0.48 + r_ * 0.026 - palm_ * 0.010
        shaft = (web - pinch).normalized()
        shaft = (shaft * 0.14 + pref.normalized() * 0.86).normalized()
        tp = max(0.040, min(0.062, (pinch.z - (bp + 0.0002)) / max(0.35, shaft.z)))
        tip = pinch - shaft * tp
        tip.z = bp + 0.0002
        elev = math.degrees(math.asin(max(-1, min(1, shaft.z))))
        pencil = (tip, shaft.to_track_quat("Z", "Y").to_euler("XYZ"), elev)
        # report grip clearance: distance from shaft axis to the fingertip points
        for nm_, pt in (("index", idx_tip), ("thumb", thb_tip), ("mid", mid_side)):
            v = pt - tip
            dist = (v - shaft * v.dot(shaft)).length
            log(f"grip {mode} {nm_} tip->axis {dist * 1000:.1f}mm")
        expr_w = {"eyebrows-left-down": 0.45, "eyebrows-right-down": 0.45, "eye-left-slit": 0.10, "eye-right-slit": 0.10,
                  "mouth-compression": 0.30}
    elif mode == "retract_f17":
        S.lean(-20.0)
        S.rotate_world("neck01", Quaternion(S.left, math.radians(6)))
        S.rotate_world("head", Quaternion(S.left, math.radians(8)))

        def rel(side: str) -> Any:
            def fn() -> None:
                for f in ("Index", "Mid", "Ring", "Pinky"):
                    S.curl(side, f, (14, 16, 8))
            return fn

        S.solve_arm("L", Vector((0.78, 0.10, dz + 0.03)), Vector((0.98, -0.02, dz + 0.12)), Vector((-0.8, 0.5, 0)), Vector((0, 0, -1)),
                    rel("L"), dz + 0.004, False, 17.0)
        S.solve_arm("R", Vector((0.82, 0.68, dz + 0.03)), Vector((1.02, 0.86, dz + 0.12)), Vector((-0.8, 0.4, 0)), Vector((0, 0, -1)),
                    rel("R"), dz + 0.004, False, 17.0)
        S.eyes(4.0, 0.0)
        expr_w = {"eyebrows-left-down": 0.35, "eyebrows-right-down": 0.35, "eye-left-slit": 0.04, "eye-right-slit": 0.04}
    else:
        raise ValueError(mode)

    _upd()
    # ---- keyframes
    for k, kb in er.expr.items():
        kb.value = expr_w.get(k, 0.0)
    for fr in frames:
        for pb in rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=fr)
            pb.keyframe_insert("location", frame=fr)
            pb.keyframe_insert("scale", frame=fr)
        for e in er.ik.values():
            e.keyframe_insert("location", frame=fr)
        for kb in er.expr.values():
            kb.keyframe_insert("value", frame=fr)
    mzl, mzr = S.hand_min_z("L"), S.hand_min_z("R")
    wbl, wbr = S.wrist_bend("L"), S.wrist_bend("R")
    log(f"POSE {mode:14s} f={frames} minZ_L={mzl:.4f} minZ_R={mzr:.4f} wrist_bend_L={wbl:.1f} wrist_bend_R={wbr:.1f}"
        + (f" pencil elev={pencil[2]:.1f}" if pencil else ""))
    info = {"head": S.hw("head").copy(), "lhand": S.hw("wrist.L").copy(), "rhand": S.hw("wrist.R").copy(),
            "minZ_L": mzl, "minZ_R": mzr, "wrist_bend_L": wbl, "wrist_bend_R": wbr}
    if pencil:
        info["pencil_tip"], info["pencil_rot"], info["pencil_elev"] = pencil
    return info
