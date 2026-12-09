#!/usr/bin/env python3
"""Scene 04 hero engineer: user-supplied Tripo Studio FBX `char_von_braun_v40`.

Measured facts (see s04_v40_probe.py / docs/opening-previs/v4-qa/s04_workshop_to_pad/review.md):
  * 1 mesh, 27,297 verts / 28,220 faces (89.4 % quads, 2,990 tris, 0 n-gons), one UV set inside [0, 1].
  * Mixamo 65-bone skeleton (`mixamorig:*`, 52 weighted), rest pose = A-pose, faces -Y, left = +X, 0.9995 m tall.
  * The FBX auto-links only the 8K RGB + 4K Normal. Roughness / Metallic JPGs sit unreferenced in the .fbm folder and the
    stock material falls back to Metallic = 1.0 / Roughness = 1.0, so this module wires all four maps explicitly.

Design rule (user, 2026-12-09): the 8K albedo / 4K normal / roughness / metallic and the sculpt are NOT repainted or
overwritten. Skin gets Random Walk (Skin) SSS, a very faint pore micro bump, T-zone sebum gloss and cavity AO; hair keeps
its sculpted waves and only gains sheen + detail relief; fabric keeps the baked herringbone / shirt PBR untouched.
No Geometry-Nodes strands, no replacement eyeballs: the painted eyes stay, a transparent corneal film adds the wet
catch-light.

The shared seated-pose solvers in s04_workshop.py use the validated Tripo logical bone names (`L_Hand`, `Spine01` ...).
They are reused unchanged by renaming the Mixamo bones (vertex groups follow) and by publishing the model's local
forward / left axes as armature custom properties.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Callable

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .s02_skies import mix_colors, set_keys
from .s02_terrain import map_texture, math_node, noise_texture
from .spec import TRIPO_ASSET_DIRS

V40_DIRNAME = TRIPO_ASSET_DIRS["von_braun_v40"]
V40_TARGET_HEIGHT = 1.78
V40_FORWARD_LOCAL = (0.0, -1.0, 0.0)  # measured: foot -> toe = -Y
V40_LEFT_LOCAL = (1.0, 0.0, 0.0)      # measured: character left = +X
V40_REGION_ATTR = "S04_Region"        # face-corner colour: R = skin, G = hair, B = skin-if-albedo-looks-like-skin
V40_TZONE_ATTR = "S04_Tzone"          # point float: forehead / nose / cheekbone sebum gloss weight
# frame offsets (after f_14) between which the armhole rim polys fade from hidden to visible while the left arm lowers
RIM_FADE_START = 36
RIM_FADE_END = 60
V40_RIM_ATTR = "S04_Rim"              # face-corner colour (R = 1): vest armhole rim polys that poke through the sleeve while the arm is raised

# Painted iris centres in the 8K atlas (measured by UV -> 3D lookup: IPD 6.4 cm, eye height 1.651 m at 1.78 m stature).
V40_EYE_UV = {"L": (0.5640, 0.8370), "R": (0.6091, 0.8370)}
V40_EYE_RADII_UV = (0.0072, 0.0036)   # half-width / half-height of the almond-shaped eye opening in UV units
V40_EYE_TILT_DEG = {"L": 18.0, "R": -20.0}

# Stray dark triangle baked into the left-sleeve albedo (UV centre, radius in UV units); replaced in the shader by a clean neighbour
# sample (UV offset). The source JPG is never edited.
V40_ALBEDO_SPOTS = (((0.4642, 0.7611), 0.0036, (0.0050, 0.0028)),)

# Rest-pose (native model units, left = +X) box around the vest's left front armhole rim that pokes through the sleeve in F14.
V40_STRAY_VEST_BOX = ((0.080, 0.097), (-0.044, -0.026), (0.741, 0.778))

# Mixamo -> validated logical names used by the seated pose solvers.
_MIXAMO_TO_LOGICAL: dict[str, str] = {
    "mixamorig:Hips": "Pelvis",
    "mixamorig:Spine": "Spine00",
    "mixamorig:Spine1": "Spine01",
    "mixamorig:Spine2": "Spine02",
    "mixamorig:Neck": "Neck",
    "mixamorig:Head": "Head",
    "mixamorig:HeadTop_End": "HeadTop_End",
}
for _side, _mx in (("L", "Left"), ("R", "Right")):
    _MIXAMO_TO_LOGICAL.update({
        f"mixamorig:{_mx}Shoulder": f"{_side}_Clavicle",
        f"mixamorig:{_mx}Arm": f"{_side}_Upperarm",
        f"mixamorig:{_mx}ForeArm": f"{_side}_Forearm",
        f"mixamorig:{_mx}Hand": f"{_side}_Hand",
        f"mixamorig:{_mx}UpLeg": f"{_side}_Thigh",
        f"mixamorig:{_mx}Leg": f"{_side}_Calf",
        f"mixamorig:{_mx}Foot": f"{_side}_Foot",
        f"mixamorig:{_mx}ToeBase": f"{_side}_Toe",
        f"mixamorig:{_mx}Toe_End": f"{_side}_ToeEnd",
    })
    for _fm, _fn in (("Index", "Index"), ("Middle", "Mid"), ("Ring", "Ring"), ("Pinky", "Pinky"), ("Thumb", "Thumb")):
        for _seg in (1, 2, 3, 4):
            _MIXAMO_TO_LOGICAL[f"mixamorig:{_mx}Hand{_fm}{_seg}"] = f"{_side}_{_fn}{_seg}"

_SKIN_GROUPS = {"Head", "Neck", "L_Hand", "R_Hand", "L_Forearm", "R_Forearm"} | {
    f"{s}_{f}{i}" for s in ("L", "R") for f in ("Index", "Mid", "Ring", "Pinky", "Thumb") for i in (1, 2, 3)
}


# ---------------------------------------------------------------------------------------------------------------------
# Asset discovery + loading
# ---------------------------------------------------------------------------------------------------------------------

def v40_asset_paths(tripo_dir: Path | str) -> dict[str, Path]:
    """Locate the FBX and its four .fbm textures (RGB 8K, Normal 4K, Roughness 4K, Metallic 4K)."""
    base = Path(tripo_dir) / V40_DIRNAME
    fbx_list = sorted(base.glob("*.fbx"))
    if not fbx_list:
        raise FileNotFoundError(f"char_von_braun_v40 FBX not found under {base}")
    fbx = fbx_list[0]
    fbm = fbx.with_suffix(".fbm")

    def pick(pattern: str) -> Path:
        hits = sorted(fbm.glob(pattern))
        if not hits:
            raise FileNotFoundError(f"v40 texture {pattern} missing in {fbm}")
        return hits[0]

    return {
        "fbx": fbx,
        "rgb": pick("tripo_rgb_*.jpg"),
        "normal": pick("tripo_normal_*.jpg"),
        "rough": pick("*_roughness.jpg"),
        "metal": pick("*_metallic.jpg"),
    }


def _body_height(body: Any) -> tuple[float, float]:
    deps = bpy.context.evaluated_depsgraph_get()
    eo = body.evaluated_get(deps)
    me = eo.to_mesh()
    try:
        mw = eo.matrix_world
        zs = [(mw @ v.co).z for v in me.vertices]
    finally:
        eo.to_mesh_clear()
    return min(zs), max(zs)


def load_von_braun_v40_fbx(
    tripo_dir: Path | str,
    *,
    name: str = "WS_Engineer_VonBraunV40",
    target_height: float = V40_TARGET_HEIGHT,
) -> dict[str, Any]:
    """Import the FBX, adopt the validated logical bone names, publish the facing axes and normalise to `target_height`."""
    paths = v40_asset_paths(tripo_dir)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(paths["fbx"]), use_anim=False)
    new_objs = [o for o in bpy.data.objects if o not in before]
    arm = next((o for o in new_objs if o.type == "ARMATURE"), None)
    meshes = [o for o in new_objs if o.type == "MESH"]
    if arm is None or not meshes:
        raise RuntimeError("v40 FBX import produced no armature / mesh")
    body = max(meshes, key=lambda m: len(m.data.vertices))
    arm.name = f"{name}_Rig"
    body.name = f"{name}_Body"
    for extra in (m for m in meshes if m is not body):
        extra.hide_render = True
        extra.hide_viewport = True

    renamed = 0
    for bone in list(arm.data.bones):
        logical = _MIXAMO_TO_LOGICAL.get(bone.name)
        if logical:
            bone.name = logical
            renamed += 1
    vg_names = {g.name for g in body.vertex_groups}
    assert "L_Hand" in vg_names and "Head" in vg_names, f"vertex groups did not follow the bone rename: {sorted(vg_names)[:8]}"

    # The model's own anatomical axes (the solvers read these instead of assuming the old Tripo +X forward).
    arm["s04_forward_local"] = V40_FORWARD_LOCAL
    arm["s04_left_local"] = V40_LEFT_LOCAL

    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    arm.parent = root
    arm.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    z0, z1 = _body_height(body)
    scale = target_height / max(1e-4, z1 - z0)
    root.scale = (scale, scale, scale)
    root.location = (0.0, 0.0, -z0 * scale)
    bpy.context.view_layer.update()
    print(
        f"[S04 V40] FBX loaded: {len(body.data.vertices)} verts / {len(body.data.polygons)} faces, "
        f"{len(arm.data.bones)} bones ({renamed} renamed to logical names), native height {z1 - z0:.4f} m -> x{scale:.4f} = {target_height:.2f} m",
        flush=True,
    )
    return {
        "root": root, "armature": arm, "meshes": [body], "body": body, "paths": paths, "scale": scale,
        "native_height": z1 - z0,
    }


# ---------------------------------------------------------------------------------------------------------------------
# Region classification (UV islands -> face-corner colour attribute) + T-zone weights
# ---------------------------------------------------------------------------------------------------------------------

def _sample_albedo_1k(img: Any) -> np.ndarray:
    tmp = img.copy()
    tmp.scale(1024, 1024)
    arr = np.empty(1024 * 1024 * 4, dtype=np.float32)
    tmp.pixels.foreach_get(arr)
    bpy.data.images.remove(tmp)
    return arr.reshape(1024, 1024, 4)[..., :3]


def classify_v40_regions(eng: dict[str, Any], albedo_img: Any) -> dict[str, Any]:
    """Group polygons into UV islands and tag them skin / hair / skin-if-colour / fabric from the *measured* island table
    (dominant vertex group + mean albedo + height). Writes the face-corner colour attribute `S04_Region`."""
    body = eng["body"]
    me = body.data
    uvd = me.uv_layers.active.data
    n_poly = len(me.polygons)
    parent = list(range(n_poly))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    keymap: dict[tuple[int, int, int], int] = {}
    for p in me.polygons:
        for li in p.loop_indices:
            uv = uvd[li].uv
            key = (me.loops[li].vertex_index, int(round(uv.x * 10000)), int(round(uv.y * 10000)))
            if key in keymap:
                ra, rb = find(p.index), find(keymap[key])
                if ra != rb:
                    parent[ra] = rb
            else:
                keymap[key] = p.index
    groups: dict[int, list[int]] = {}
    for p in me.polygons:
        groups.setdefault(find(p.index), []).append(p.index)

    names = {g.index: g.name for g in body.vertex_groups}
    px = _sample_albedo_1k(albedo_img)
    verts = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", verts)
    verts = verts.reshape(-1, 3)

    poly_class = np.zeros(n_poly, dtype=np.int8)  # 0 fabric, 1 skin, 2 hair, 3 possible-skin
    poly_tweed = np.zeros(n_poly, dtype=bool)     # dark wool islands (vest / trousers / jacket parts); the white shirt and the tie are not
    tweed_islands: list[tuple[int, float]] = []
    summary = {"fabric": 0, "skin": 0, "hair": 0, "possible": 0}
    cname = {0: "fabric", 1: "skin", 2: "hair", 3: "possible"}
    for polys in groups.values():
        wsum: dict[str, float] = {}
        us, vs, zs = [], [], []
        for pi in polys:
            poly = me.polygons[pi]
            for li in poly.loop_indices:
                uv = uvd[li].uv
                us.append(uv.x)
                vs.append(uv.y)
                vi = me.loops[li].vertex_index
                zs.append(float(verts[vi][2]))
                for g in me.vertices[vi].groups:
                    wsum[names[g.group]] = wsum.get(names[g.group], 0.0) + g.weight
        dom = max(wsum.items(), key=lambda kv: kv[1])[0] if wsum else ""
        ui = np.clip((np.array(us) * 1024).astype(int), 0, 1023)
        vi_ = np.clip((np.array(vs) * 1024).astype(int), 0, 1023)
        r, g_, b = px[vi_, ui].mean(axis=0)
        rb = float(r - b)
        cz = float(np.mean(zs))
        cls = 0
        if dom == "Head" and rb < 0.21 and r < 0.60 and cz > 0.93:
            cls = 2
        elif dom in _SKIN_GROUPS and rb >= 0.27 and r >= 0.62:
            cls = 1
        elif (dom in ("Head", "Neck") or cz > 0.835) and 0.12 <= rb < 0.27 and cz > 0.72:
            cls = 3
        for pi in polys:
            poly_class[pi] = cls
        summary[cname[cls]] += len(polys)
        lum_i = float(0.2126 * r + 0.7152 * g_ + 0.0722 * b)
        if cls == 0 and lum_i < 0.42 and len(polys) >= 150:
            for pi in polys:
                poly_tweed[pi] = True
            tweed_islands.append((len(polys), lum_i))

    # per-polygon loop tables, centroid UV albedo luminance (used by the region classes and the vest armhole repair)
    n_loops = len(me.loops)
    loop_start = np.empty(n_poly, dtype=np.int32)
    loop_total = np.empty(n_poly, dtype=np.int32)
    me.polygons.foreach_get("loop_start", loop_start)
    me.polygons.foreach_get("loop_total", loop_total)
    loop_vert = np.empty(n_loops, dtype=np.int32)
    me.loops.foreach_get("vertex_index", loop_vert)
    uv_all = np.empty(n_loops * 2, dtype=np.float32)
    uvd.foreach_get("uv", uv_all)
    uv_all = uv_all.reshape(-1, 2)
    cen = np.stack([uv_all[loop_start[i]:loop_start[i] + loop_total[i]].mean(axis=0) for i in range(n_poly)])
    ci = np.clip((cen[:, 0] * 1024).astype(int), 0, 1023)
    cj = np.clip((cen[:, 1] * 1024).astype(int), 0, 1023)
    poly_rgb = px[cj, ci]
    poly_lum = poly_rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    isl_size = np.zeros(n_poly, dtype=np.int32)
    for polys in groups.values():
        for pi in polys:
            isl_size[pi] = len(polys)
    loop_poly_idx = np.repeat(np.arange(n_poly, dtype=np.int32), loop_total)

    # face-corner colour attribute: one flat class per polygon -> crisp boundaries along the mesh edges
    if V40_REGION_ATTR in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[V40_REGION_ATTR])
    attr = me.color_attributes.new(name=V40_REGION_ATTR, type="FLOAT_COLOR", domain="CORNER")
    lut = np.array([(0, 0, 0, 1), (1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1)], dtype=np.float32)
    colors = lut[poly_class[loop_poly_idx]].copy()
    colors[:, 3] = np.where(poly_tweed[loop_poly_idx], 0.0, 1.0)  # alpha 0 = dark wool island (graded darker / warmer in the shader)
    attr.data.foreach_set("color", colors.reshape(-1))
    print(f"[S04 V40] tweed islands: {len(tweed_islands)} (poly counts / mean lum: {[(n, round(l, 2)) for n, l in sorted(tweed_islands, reverse=True)[:8]]})", flush=True)

    # T-zone sebum weight (forehead centre, nose bridge/tip strip, cheekbones, chin) as a point attribute, rest pose.
    eye_z = 0.9277
    head_idx = body.vertex_groups["Head"].index
    in_head = np.zeros(len(me.vertices), dtype=bool)
    for v in me.vertices:
        for g in v.groups:
            if g.group == head_idx and g.weight > 0.5:
                in_head[v.index] = True
                break
    x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
    front = in_head & (y < 0.0)

    def gauss(cx: float, cz: float, rx: float, rz: float) -> np.ndarray:
        return np.exp(-(((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2))

    tz = np.maximum.reduce([
        gauss(0.0, eye_z + 0.026, 0.020, 0.013),
        gauss(0.0, eye_z - 0.016, 0.007, 0.022),
        0.65 * gauss(0.030, eye_z - 0.012, 0.011, 0.010),
        0.65 * gauss(-0.030, eye_z - 0.012, 0.011, 0.010),
        0.45 * gauss(0.0, eye_z - 0.062, 0.012, 0.010),
    ])
    tz = np.where(front, tz, 0.0).astype(np.float32)
    if V40_TZONE_ATTR in me.attributes:
        me.attributes.remove(me.attributes[V40_TZONE_ATTR])
    tattr = me.attributes.new(name=V40_TZONE_ATTR, type="FLOAT", domain="POINT")
    tattr.data.foreach_set("value", tz)
    me.update()
    print(f"[S04 V40] regions (polys): {summary}; islands={len(groups)}", flush=True)
    return {
        "summary": summary, "islands": len(groups), "poly_class": poly_class, "poly_lum": poly_lum, "isl_size": isl_size, "poly_tweed": poly_tweed,
        "loop_start": loop_start, "loop_total": loop_total, "loop_vert": loop_vert, "verts": verts, "names": names,
    }


def prune_v40_stray_vest_rim(eng: dict[str, Any], cls: dict[str, Any], mode: str = "fade") -> int:
    """Handle the few tweed polygons of the vest's left front armhole rim that sit within millimetres of the sleeve skin.
    With the arm raised (F14, fist under the chin) their different skin weights (clavicle 0.5 / upper arm 0.2) push them through the
    sleeve as a dark leaf-shaped flap. They are a sliver of the authored vest edge and belong there once the arm is down (F15 / F16),
    so by default they are only *tagged* (face-corner attribute S04_Rim) and the material fades them out while the arm is raised;
    mode="delete" removes them for good (leaves a see-through gap in the armhole when the arm is down)."""
    body = eng["body"]
    me = body.data
    n_poly = len(me.polygons)
    loop_start, loop_total, loop_vert, verts = cls["loop_start"], cls["loop_total"], cls["loop_vert"], cls["verts"]
    (x0, x1), (y0, y1), (z0, z1) = V40_STRAY_VEST_BOX
    kill: list[int] = []
    for pi in range(n_poly):
        if not cls["poly_tweed"][pi]:  # vest / wool islands only: the white sleeve cap underneath is never touched
            continue
        c = verts[loop_vert[loop_start[pi]:loop_start[pi] + loop_total[pi]]].mean(axis=0)
        if x0 <= c[0] <= x1 and y0 <= c[1] <= y1 and z0 <= c[2] <= z1:
            kill.append(pi)
    if not kill:
        print("[S04 V40] stray vest rim: nothing to prune", flush=True)
        return 0
    if mode == "delete":
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context="FACES")
        bm.to_mesh(me)
        bm.free()
        me.update()
        print(f"[S04 V40] stray vest rim: pruned {len(kill)} polygons {kill[:16]}", flush=True)
        return len(kill)
    n_loops = len(me.loops)
    if V40_RIM_ATTR in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[V40_RIM_ATTR])
    attr = me.color_attributes.new(name=V40_RIM_ATTR, type="FLOAT_COLOR", domain="CORNER")
    colors = np.zeros((n_loops, 4), dtype=np.float32)
    colors[:, 3] = 1.0
    for pi in kill:
        colors[loop_start[pi]:loop_start[pi] + loop_total[pi], 0] = 1.0
    attr.data.foreach_set("color", colors.reshape(-1))
    me.update()
    print(f"[S04 V40] stray vest rim: tagged {len(kill)} polygons for the arm-raised fade {kill[:16]}", flush=True)
    return len(kill)


# ---------------------------------------------------------------------------------------------------------------------
# Cinematic material (single material, masks mix Principled inputs: no hard BSDF seams)
# ---------------------------------------------------------------------------------------------------------------------

def _clamp01(nt: Any, x: Any) -> Any:
    return math_node(nt, "MINIMUM", math_node(nt, "MAXIMUM", x, 0.0), 1.0)


def _lerp(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    """a*(1-fac) + b*fac for scalar sockets / floats."""
    return math_node(nt, "ADD", math_node(nt, "MULTIPLY", a, math_node(nt, "SUBTRACT", 1.0, fac)), math_node(nt, "MULTIPLY", b, fac))


def _eye_mask(nt: Any, uv_x: Any, uv_y: Any, side: str, radius_scale: float = 1.0) -> Any:
    cu, cv = V40_EYE_UV[side]
    rx, ry = V40_EYE_RADII_UV
    ang = math.radians(V40_EYE_TILT_DEG[side])
    ca, sa = math.cos(ang), math.sin(ang)
    dx = math_node(nt, "SUBTRACT", uv_x, cu)
    dy = math_node(nt, "SUBTRACT", uv_y, cv)
    xr = math_node(nt, "ADD", math_node(nt, "MULTIPLY", dx, ca), math_node(nt, "MULTIPLY", dy, sa))
    yr = math_node(nt, "SUBTRACT", math_node(nt, "MULTIPLY", dy, ca), math_node(nt, "MULTIPLY", dx, sa))
    xn = math_node(nt, "DIVIDE", xr, rx * radius_scale)
    yn = math_node(nt, "DIVIDE", yr, ry * radius_scale)
    d = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", xn, xn), math_node(nt, "MULTIPLY", yn, yn)), 0.0)
    return math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d, 0.80, 1.15))


def _load_image(path: Path, colorspace: str) -> Any:
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def build_v40_material(eng: dict[str, Any], *, debug_masks: bool = False) -> dict[str, Any]:
    paths = eng["paths"]
    body = eng["body"]
    uv_name = body.data.uv_layers.active.name
    img_rgb = _load_image(paths["rgb"], "sRGB")
    img_nrm = _load_image(paths["normal"], "Non-Color")
    img_rgh = _load_image(paths["rough"], "Non-Color")
    img_met = _load_image(paths["metal"], "Non-Color")
    eng["images"] = {"rgb": img_rgb, "normal": img_nrm, "rough": img_rgh, "metal": img_met}

    mat = bpy.data.materials.new("Mat_S04_VonBraun_V40")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    try:
        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    except TypeError:
        bsdf.subsurface_method = "RANDOM_WALK"
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.20)
    bsdf.inputs["Subsurface Scale"].default_value = 0.005
    if "Subsurface IOR" in bsdf.inputs:
        bsdf.inputs["Subsurface IOR"].default_value = 1.40
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.50

    coord = nt.nodes.new("ShaderNodeTexCoord")
    uv = coord.outputs["UV"]
    obj_co = coord.outputs["Object"]
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep_uv.inputs["Vector"])
    uvx, uvy = sep_uv.outputs["X"], sep_uv.outputs["Y"]

    def tex(img: Any, interp: str = "Linear") -> Any:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        n.interpolation = interp
        n.extension = "REPEAT"
        nt.links.new(uv, n.inputs["Vector"])
        return n

    t_alb = tex(img_rgb, "Cubic")
    t_nrm = tex(img_nrm, "Linear")
    t_rgh = tex(img_rgh, "Linear")
    t_met = tex(img_met, "Linear")
    alb = t_alb.outputs["Color"]
    # non-destructive spot retouch of baked-in specks (shader only)
    for (spot_u, spot_v), spot_r, (off_u, off_v) in V40_ALBEDO_SPOTS:
        uv_off = nt.nodes.new("ShaderNodeVectorMath")
        uv_off.operation = "ADD"
        uv_off.inputs[1].default_value = (off_u, off_v, 0.0)
        nt.links.new(uv, uv_off.inputs[0])
        t_clean = nt.nodes.new("ShaderNodeTexImage")
        t_clean.image = img_rgb
        t_clean.interpolation = "Cubic"
        nt.links.new(uv_off.outputs["Vector"], t_clean.inputs["Vector"])
        d_spot = math_node(
            nt, "SQRT",
            math_node(nt, "ADD", math_node(nt, "POWER", math_node(nt, "SUBTRACT", uvx, spot_u), 2.0), math_node(nt, "POWER", math_node(nt, "SUBTRACT", uvy, spot_v), 2.0)),
            0.0,
        )
        spot_mask = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d_spot, spot_r * 0.65, spot_r * 1.35))
        alb = mix_colors(nt, "MIX", spot_mask, alb, t_clean.outputs["Color"])

    sep_alb = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(alb, sep_alb.inputs["Color"])
    sep_rgh = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_rgh.outputs["Color"], sep_rgh.inputs["Color"])
    sep_met = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_met.outputs["Color"], sep_met.inputs["Color"])
    r_map, m_map = sep_rgh.outputs["Red"], sep_met.outputs["Red"]

    # ---- region masks --------------------------------------------------------------------------------------------
    reg = nt.nodes.new("ShaderNodeVertexColor")
    reg.layer_name = V40_REGION_ATTR
    sep_reg = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(reg.outputs["Color"], sep_reg.inputs["Color"])
    reg_skin, reg_hair, reg_poss = sep_reg.outputs["Red"], sep_reg.outputs["Green"], sep_reg.outputs["Blue"]
    reg_alpha = reg.outputs["Alpha"]
    rb = math_node(nt, "SUBTRACT", sep_alb.outputs["Red"], sep_alb.outputs["Blue"])
    skin_like = math_node(nt, "MULTIPLY", map_texture(nt, rb, 0.17, 0.27), map_texture(nt, sep_alb.outputs["Red"], 0.35, 0.55))
    is_skin = _clamp01(nt, math_node(nt, "ADD", reg_skin, math_node(nt, "MULTIPLY", reg_poss, skin_like)))
    is_hair = _clamp01(nt, reg_hair)
    # is_fabric = 1 - min(1, is_skin + is_hair): every texel is claimed by exactly one region -> zero white / skin leak
    is_fab = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MINIMUM", math_node(nt, "ADD", is_skin, is_hair), 1.0))
    eye_mask = math_node(nt, "MAXIMUM", _eye_mask(nt, uvx, uvy, "L"), _eye_mask(nt, uvx, uvy, "R"))
    tz_attr = nt.nodes.new("ShaderNodeAttribute")
    tz_attr.attribute_type = "GEOMETRY"
    tz_attr.attribute_name = V40_TZONE_ATTR
    tz = tz_attr.outputs["Fac"]

    if debug_masks:
        emit = nt.nodes.new("ShaderNodeEmission")
        col = nt.nodes.new("ShaderNodeCombineColor")
        nt.links.new(is_skin, col.inputs["Red"])
        nt.links.new(is_hair, col.inputs["Green"])
        nt.links.new(math_node(nt, "MAXIMUM", eye_mask, math_node(nt, "MULTIPLY", tz, 0.0)), col.inputs["Blue"])
        nt.links.new(col.outputs["Color"], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        eng["body"].data.materials.clear()
        eng["body"].data.materials.append(mat)
        return {"material": mat, "bsdf": bsdf}

    # ---- base colour: gentle region grades only (hue/sat/value), never a repaint ---------------------------------
    def grade(col: Any, hue: float, sat: float, val: float) -> Any:
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Hue"].default_value = hue
        hs.inputs["Saturation"].default_value = sat
        hs.inputs["Value"].default_value = val
        nt.links.new(col, hs.inputs["Color"])
        return hs.outputs["Color"]

    # Gentle region grades (hue / saturation / value only; never a repaint). The supplied albedo is an authored, fairly bright
    # delit texture: the skin is deepened and re-saturated a touch so the warm lamp-lit chiaroscuro survives AgX, hair stays silver.
    skin_col = grade(alb, 0.50, 0.95, 0.66)    # storyboard skin: ruddy warm mid-tone (lum ~0.31, rgb 0.44/0.29/0.23), not the pale delit albedo
    hair_col = grade(alb, 0.50, 1.05, 0.40)     # storyboard hair is a dark grey-brown (lum ~0.15) with silver highlights
    base = mix_colors(nt, "MIX", is_skin, alb, skin_col)
    base = mix_colors(nt, "MIX", is_hair, base, hair_col)
    # vest / trousers tweed: darker, warmer wool (storyboard vest lum ~0.18-0.22); the white shirt (albedo lum > 0.46) is untouched
    lum_a = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(alb, lum_a.inputs["Color"])
    is_tweed_isl = math_node(nt, "SUBTRACT", 1.0, reg_alpha)  # classifier marks dark wool islands with region alpha 0
    tweed_w = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", is_fab, is_tweed_isl), math_node(nt, "SUBTRACT", 1.0, map_texture(nt, lum_a.outputs["Val"], 0.46, 0.66)))
    tweed_col = grade(alb, 0.495, 1.20, 0.52)
    base = mix_colors(nt, "MIX", tweed_w, base, tweed_col)
    # white shirt (non-tweed fabric with bright albedo): the storyboard shirt is a warm mid-tone (sleeve lum ~0.28) rather than paper white
    shirt_w = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", is_fab, reg_alpha), map_texture(nt, lum_a.outputs["Val"], 0.46, 0.66))
    shirt_col = grade(alb, 0.50, 1.0, 0.62)
    base = mix_colors(nt, "MIX", shirt_w, base, shirt_col)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6
    ao.inputs["Distance"].default_value = 0.014
    ao.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    ao_tint = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", is_skin, 0.55), (1.0, 1.0, 1.0, 1.0), ao.outputs["Color"])
    base = mix_colors(nt, "MULTIPLY", 1.0, base, ao_tint)
    nt.links.new(base, bsdf.inputs["Base Color"])

    # ---- roughness / metallic from the supplied 4K maps ----------------------------------------------------------
    r_skin = math_node(nt, "MAXIMUM", math_node(nt, "SUBTRACT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", r_map, 0.85), 0.04), math_node(nt, "MULTIPLY", tz, 0.11)), 0.20)
    r_hair = math_node(nt, "ADD", math_node(nt, "MULTIPLY", r_map, 0.55), 0.20)
    rough = math_node(nt, "ADD", math_node(nt, "MULTIPLY", r_map, is_fab), math_node(nt, "ADD", math_node(nt, "MULTIPLY", r_skin, is_skin), math_node(nt, "MULTIPLY", r_hair, is_hair)))
    rough = _lerp(nt, eye_mask, rough, 0.10)
    nt.links.new(_clamp01(nt, rough), bsdf.inputs["Roughness"])
    metal = math_node(nt, "MULTIPLY", map_texture(nt, m_map, 0.06, 0.20), is_fab)
    nt.links.new(metal, bsdf.inputs["Metallic"])

    # ---- normal: supplied 4K normal map first, then faint pore / hair-detail bump on top -------------------------
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.space = "TANGENT"
    nmap.uv_map = uv_name
    if os.environ.get("S04_V40_NORMAL_FLIP_G", "0") == "1":  # DirectX-style green channel (diagnostic A/B only)
        n_sep = nt.nodes.new("ShaderNodeSeparateColor")
        n_cmb = nt.nodes.new("ShaderNodeCombineColor")
        nt.links.new(t_nrm.outputs["Color"], n_sep.inputs["Color"])
        nt.links.new(n_sep.outputs["Red"], n_cmb.inputs["Red"])
        nt.links.new(math_node(nt, "SUBTRACT", 1.0, n_sep.outputs["Green"]), n_cmb.inputs["Green"])
        nt.links.new(n_sep.outputs["Blue"], n_cmb.inputs["Blue"])
        nt.links.new(n_cmb.outputs["Color"], nmap.inputs["Color"])
    else:
        nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    nmap.inputs["Strength"].default_value = 1.0  # supplied 4K normal map used as authored (no boost)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 2400.0
    nt.links.new(obj_co, vor.inputs["Vector"])
    n_micro = noise_texture(nt, obj_co, 900.0, 4.0, 0.55)
    pore_h = math_node(nt, "ADD", math_node(nt, "MULTIPLY", map_texture(nt, vor.outputs["Distance"], 0.0, 0.14), 0.62), math_node(nt, "MULTIPLY", n_micro.outputs["Fac"], 0.38))
    lum = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(alb, lum.inputs["Color"])
    height = math_node(nt, "ADD", math_node(nt, "MULTIPLY", pore_h, math_node(nt, "MULTIPLY", is_skin, math_node(nt, "SUBTRACT", 1.0, eye_mask))), math_node(nt, "MULTIPLY", lum.outputs["Val"], math_node(nt, "MULTIPLY", is_hair, 1.6)))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0007
    nt.links.new(height, bump.inputs["Height"])
    nt.links.new(nmap.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # ---- skin SSS (Random Walk Skin), hair / cloth sheen ---------------------------------------------------------
    sss_w = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", is_skin, math_node(nt, "SUBTRACT", 1.0, eye_mask)), 0.20)
    nt.links.new(sss_w, bsdf.inputs["Subsurface Weight"])
    if "Coat Weight" in bsdf.inputs:  # wet eye gloss: clear coat only on the painted eye aperture
        nt.links.new(eye_mask, bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.02
    sheen_w = math_node(nt, "ADD", math_node(nt, "MULTIPLY", is_skin, 0.10), math_node(nt, "ADD", math_node(nt, "MULTIPLY", is_hair, 0.18), math_node(nt, "MULTIPLY", is_fab, 0.16)))
    nt.links.new(sheen_w, bsdf.inputs["Sheen Weight"])
    # specular level: skin 0.36 (two-lobe look comes from the roughness map), hair 0.50, fabric 0.45
    spec_lvl = math_node(nt, "ADD", 0.45, math_node(nt, "ADD", math_node(nt, "MULTIPLY", is_skin, -0.09), math_node(nt, "MULTIPLY", is_hair, 0.05)))
    nt.links.new(spec_lvl, bsdf.inputs["Specular IOR Level"])

    # Back faces only show through the vest armhole gap left by prune_v40_stray_vest_rim (the Tripo shell has no shirt layer under the
    # vest): fill them with a soft shirt-cream so the opening reads as the shirt under the vest instead of a black hole.
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    back_col = (0.50, 0.42, 0.34, 1.0)
    back_diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    back_diff.inputs["Color"].default_value = back_col
    back_emit = nt.nodes.new("ShaderNodeEmission")
    back_emit.inputs["Color"].default_value = back_col
    back_emit.inputs["Strength"].default_value = 0.05
    back_sum = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(back_diff.outputs["BSDF"], back_sum.inputs[0])
    nt.links.new(back_emit.outputs["Emission"], back_sum.inputs[1])
    back_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], back_mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], back_mix.inputs[1])
    nt.links.new(back_sum.outputs["Shader"], back_mix.inputs[2])
    # vest armhole rim polys (tagged by prune_v40_stray_vest_rim): invisible while the arm is raised (rim_vis = 0), faded in as it lowers
    rim_attr = nt.nodes.new("ShaderNodeVertexColor")
    rim_attr.layer_name = V40_RIM_ATTR
    sep_rim = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(rim_attr.outputs["Color"], sep_rim.inputs["Color"])
    rim_vis = nt.nodes.new("ShaderNodeValue")
    rim_vis.outputs[0].default_value = 1.0
    transp_w = math_node(nt, "MULTIPLY", sep_rim.outputs["Red"], math_node(nt, "SUBTRACT", 1.0, rim_vis.outputs[0]))
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    rim_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(transp_w, rim_mix.inputs["Fac"])
    nt.links.new(back_mix.outputs["Shader"], rim_mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], rim_mix.inputs[2])
    nt.links.new(rim_mix.outputs["Shader"], out.inputs["Surface"])
    body.data.materials.clear()
    body.data.materials.append(mat)
    return {"material": mat, "bsdf": bsdf, "is_skin": is_skin, "eye_mask": eye_mask, "rim_vis": rim_vis.outputs[0]}


# ---------------------------------------------------------------------------------------------------------------------
# Corneal film: transparent glossy dome over the *painted* eyes (wet catch-light, no replacement eyeball)
# ---------------------------------------------------------------------------------------------------------------------

def build_v40_cornea_film(eng: dict[str, Any], *, dome_height: float = 0.0011) -> dict[str, Any]:
    body = eng["body"]
    film = body.copy()
    film.data = body.data.copy()
    film.name = "WS_Engineer_CorneaFilm"
    for c in list(film.users_collection):
        c.objects.unlink(film)
    bpy.context.scene.collection.objects.link(film)
    film.parent = body.parent
    film.matrix_parent_inverse = body.matrix_parent_inverse.copy()
    film.hide_select = False

    me = film.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active
    keep: list[Any] = []
    drop: list[Any] = []
    cell: dict[int, float] = {}
    rx, ry = V40_EYE_RADII_UV
    for f in bm.faces:
        cx = sum(l[uv_layer].uv.x for l in f.loops) / len(f.loops)
        cy = sum(l[uv_layer].uv.y for l in f.loops) / len(f.loops)
        best = 9.0
        for side in ("L", "R"):
            ucx, ucy = V40_EYE_UV[side]
            ang = math.radians(V40_EYE_TILT_DEG[side])
            dx, dy = cx - ucx, cy - ucy
            xr = dx * math.cos(ang) + dy * math.sin(ang)
            yr = dy * math.cos(ang) - dx * math.sin(ang)
            best = min(best, math.hypot(xr / rx, yr / ry))
        if best <= 1.55:
            keep.append(f)
            for v in f.verts:
                cell[v.index] = min(cell.get(v.index, 9.0), best)
        else:
            drop.append(f)
    # Displace along the *complete* head's vertex normals first (indices are still valid), then drop everything else.
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    for v in bm.verts:
        d = cell.get(v.index)
        if d is None:
            continue
        dome = 0.00025 + dome_height * (1.0 - min(1.0, max(0.0, (d - 0.15) / 1.35))) ** 1.6
        v.co += v.normal * dome
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()

    mat = bpy.data.materials.new("Mat_S04_CorneaFilm")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Roughness"].default_value = 0.018
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.376
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["UV"], sep_uv.inputs["Vector"])
    emask = math_node(nt, "MAXIMUM", _eye_mask(nt, sep_uv.outputs["X"], sep_uv.outputs["Y"], "L", 1.25), _eye_mask(nt, sep_uv.outputs["X"], sep_uv.outputs["Y"], "R", 1.25))
    fac = math_node(nt, "MULTIPLY", math_node(nt, "ADD", 0.10, math_node(nt, "MULTIPLY", fres.outputs["Fac"], 0.90)), emask)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mix.inputs[0])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    me.materials.clear()
    me.materials.append(mat)
    film.visible_shadow = False
    print(f"[S04 V40] cornea film: {len(me.polygons)} polys over the painted eyes", flush=True)
    return {"film": film, "material": mat}


# ---------------------------------------------------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------------------------------------------------

def build_v40_engineer(
    *,
    ws_root: Any,
    tripo_dir: Path | str,
    frames: dict[str, int],
    pose_fn: Callable[..., dict[str, Any]],
    moon_local_target: Vector,
    base_xy: tuple[float, float] = (0.64, 0.44),
    yaw_deg: float = 254.0,
    seat_hip_z: float = 0.58,
) -> dict[str, Any]:
    """Load + classify + shade + pose the v40 engineer. `pose_fn` is s04_workshop._pose_engineer_frame."""
    f_14, f_15, f_16, f_17, f_end = frames["f14"], frames["f15"], frames["f16"], frames["f17"], frames["f_end"]
    eng = load_von_braun_v40_fbx(tripo_dir)
    paths = eng["paths"]
    img_rgb = _load_image(paths["rgb"], "sRGB")
    cls_info = classify_v40_regions(eng, img_rgb)
    rim_mode = os.environ.get("S04_V40_PRUNE_RIM", "fade")  # fade (default) | delete | 0 (leave the rim polys alone)
    if rim_mode in ("1", "fade"):
        prune_v40_stray_vest_rim(eng, cls_info, "fade")
    elif rim_mode == "delete":
        prune_v40_stray_vest_rim(eng, cls_info, "delete")
    debug = os.environ.get("S04_V40_DEBUG_MASKS", "0") == "1"
    mat_info = build_v40_material(eng, debug_masks=debug)
    if mat_info.get("rim_vis") is not None:
        # the left arm lowers from the F14 pose (held until f_14 + 8) to the F15 drafting pose at f_15: fade the armhole rim in during the descent
        set_keys(mat_info["rim_vis"], "default_value", ((1, 0.0), (f_14 + RIM_FADE_START, 0.0), (f_14 + RIM_FADE_END, 1.0), (f_end, 1.0)))
    film = build_v40_cornea_film(eng)

    body, arm, root = eng["body"], eng["armature"], eng["root"]
    sub_levels = int(os.environ.get("S04_V40_SUBSURF", "1"))
    if sub_levels > 0:
        for obj in (body, film["film"]):
            mod = obj.modifiers.new("S04_Subsurf", "SUBSURF")
            mod.levels = 0
            mod.render_levels = sub_levels
            mod.boundary_smooth = "PRESERVE_CORNERS"
            mod.uv_smooth = "PRESERVE_BOUNDARIES"
    body.visible_glossy = False  # keep the window glass free of a ghost engineer
    film["film"].visible_glossy = False

    root.parent = ws_root
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    root.location = (base_xy[0], base_xy[1], 0.0)
    bpy.context.view_layer.update()
    hip_pb = arm.pose.bones.get("L_Thigh") or arm.pose.bones.get("Pelvis")
    hip_z0 = (arm.matrix_world @ hip_pb.head).z
    root.location.z += seat_hip_z - hip_z0
    bpy.context.view_layer.update()

    p15: dict[str, Any] = {}
    p16: dict[str, Any] = {}
    pose_fn(arm, body, mode="contemplating", frame=1, moon_target_local=moon_local_target)
    pose_fn(arm, body, mode="contemplating", frame=f_14 + 8, moon_target_local=moon_local_target)
    p15 = pose_fn(arm, body, mode="drafting_f15", frame=f_15, moon_target_local=moon_local_target)
    p16 = pose_fn(arm, body, mode="drafting_f16", frame=f_16, moon_target_local=moon_local_target)
    pose_fn(arm, body, mode="retract_f17", frame=f_17 - 12, moon_target_local=moon_local_target)
    pose_fn(arm, body, mode="retract_f17", frame=f_end, moon_target_local=moon_local_target)
    base_z = float(root.location.z)
    set_keys(root, "location", (
        (1, (base_xy[0], base_xy[1], base_z)),
        (f_16 + 8, (base_xy[0], base_xy[1], base_z)),
        (f_17 - 12, (base_xy[0] + 0.24, base_xy[1], base_z)),
        (f_end, (base_xy[0] + 0.24, base_xy[1], base_z)),
    ))
    return {
        "eng": eng,
        "body": body,
        "armature": arm,
        "film": film["film"],
        "material": mat_info["material"],
        "p15": p15,
        "p16": p16,
        "expr_info": {"mesh_obj": body, "corneas": [film["film"]], "eyes": []},
        "shader_info": {},
    }
