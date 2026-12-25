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

from .s02_skies import mix_colors, set_keys, vector_node
from .s02_terrain import map_texture, math_node, noise_texture
from .spec import TRIPO_ASSET_DIRS

V40_DIRNAME = TRIPO_ASSET_DIRS["von_braun_v40"]
V40_TARGET_HEIGHT = 1.78
V40_FORWARD_LOCAL = (0.0, -1.0, 0.0)  # measured: foot -> toe = -Y
V40_LEFT_LOCAL = (1.0, 0.0, 0.0)      # measured: character left = +X
V40_REGION_ATTR = "S04_Region"        # face-corner colour: R = skin, G = hair, B = skin-if-albedo-looks-like-skin
V40_TZONE_ATTR = "S04_Tzone"          # point float: forehead / nose / cheekbone sebum gloss weight
V40_HAIRZONE_ATTR = "S04_HairZone"    # point float: 1 on hair polygons, fading to 0 over V40_HAIR_ZONE_RINGS rings across the skin (hairline / sideburn blend)
V40_UVHAND_ATTR = "S04_UVHand"        # face-corner float: +1 / -1 UV winding per polygon (mirrored islands), builds the hair strand tangent frame
V40_HAIRDEPTH_ATTR = "S04_HairDepth"  # point float: 0 on the hair / skin boundary vertices, 1 three rings inside the hair (sideburn / hairline fade)
V40_HAIR_EDGE_RINGS = 3
V40_HAIR_ZONE_RINGS = 4
# F14 chin-rest "slouch": the engineer sits this much lower (metres, applied to the armature root) while he rests his chin on the fist
# and rises back to the drafting height before F15. Measured (qa_v40_2, s04_workshop.F14_POSE): with the left fist under the chin the
# elbow joint can never get lower than shoulder-wrist axis - 0.19 m, i.e. 11.9 cm above the desk top at the upright seat height; even a
# 58 deg forward lean left 2.9 cm. A lowered pelvis + moderate lean puts the elbow on the desk like the storyboard.
V40_F14_SLOUCH_DZ = -0.085
# frame offsets (after f_14) between which the armhole rim polys fade from hidden to visible while the left arm lowers
RIM_FADE_START = 8
RIM_FADE_END = 28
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

    # Pale grey head polygons next to the hair ARE hair. The painted sideburn lobe in front of each ear sits on UV texels ~2x lighter than the rest
    # of the hair, so its island mean colour fails the hair test above (r < 0.60) and the lobe was shaded as raw un-graded albedo: a pale slab.
    # Rule: Head-weighted corners only (z > 0.86: ear level included), non-skin texel colour (r - b < 0.17), light (luma > 0.45), at most 3 mesh
    # rings from a hair polygon, not yet hair. (Skin has r - b >= 0.27, hair luma ~0.33, the painted eyes are > 10 rings from the hair, the shirt
    # collar and neck are not Head-weighted.)
    if os.environ.get("S04_V40_PROMOTE_PALE", "1") != "0":
        n_v0 = len(me.vertices)
        e0 = np.empty(len(me.edges) * 2, dtype=np.int32)
        me.edges.foreach_get("vertices", e0)
        e0 = e0.reshape(-1, 2)
        d_h = np.full(n_v0, 99, dtype=np.int32)
        d_h[loop_vert[np.repeat(poly_class == 2, loop_total)]] = 0
        for ring in range(1, 4):
            a_i, b_i = e0[:, 0], e0[:, 1]
            nxt = np.zeros(n_v0, dtype=bool)
            nxt[b_i[(d_h[a_i] == ring - 1) & (d_h[b_i] == 99)]] = True
            nxt[a_i[(d_h[b_i] == ring - 1) & (d_h[a_i] == 99)]] = True
            d_h[nxt] = ring
        cz_poly = np.add.reduceat(verts[loop_vert, 2], loop_start) / loop_total
        near_hair = np.minimum.reduceat(d_h[loop_vert], loop_start) <= 3
        head_gi = body.vertex_groups["Head"].index
        v_head0 = np.zeros(n_v0, dtype=bool)
        for v in me.vertices:
            for g in v.groups:
                if g.group == head_gi and g.weight > 0.5:
                    v_head0[v.index] = True
                    break
        all_head = np.minimum.reduceat(v_head0[loop_vert].astype(np.int8), loop_start) > 0   # every corner on a Head-weighted vertex (excludes the shirt collar / neck)
        nonskin_head = (poly_class != 2) & (cz_poly > 0.86) & ((poly_rgb[:, 0] - poly_rgb[:, 2]) < 0.17) & near_hair & all_head
        bins = [(0.0, 0.30), (0.30, 0.40), (0.40, 0.45), (0.45, 0.55), (0.55, 2.0)]
        print("[S04 V40] non-skin head polygons within 3 rings of the hair, by centroid luma: "
              + ", ".join(f"{lo:.2f}-{hi:.2f}: {int((nonskin_head & (poly_lum >= lo) & (poly_lum < hi)).sum())}" for lo, hi in bins), flush=True)
        cand = nonskin_head & (poly_lum > 0.45)
        n_cand = int(cand.sum())
        if n_cand:
            prev = {cname[k]: int((poly_class[cand] == k).sum()) for k in (0, 1, 3)}
            cv = verts[loop_vert[np.repeat(cand, loop_total)]]
            print(f"[S04 V40] pale head polygons promoted to hair: {n_cand} (were {prev}); mean luma {float(poly_lum[cand].mean()):.2f}; "
                  f"xyz box x {cv[:, 0].min():+.3f}..{cv[:, 0].max():+.3f} y {cv[:, 1].min():+.3f}..{cv[:, 1].max():+.3f} z {cv[:, 2].min():.3f}..{cv[:, 2].max():.3f}; "
                  f"UV box u {cen[cand, 0].min():.3f}..{cen[cand, 0].max():.3f} v {cen[cand, 1].min():.3f}..{cen[cand, 1].max():.3f}", flush=True)
            poly_class[cand] = 2
            for k, cid in (("fabric", 0), ("skin", 1), ("hair", 2), ("possible", 3)):
                summary[k] = int((poly_class == cid).sum())
        else:
            print("[S04 V40] pale head polygons promoted to hair: none", flush=True)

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

    # Hair zone: a smooth per-vertex envelope (1 on hair polygons, linear fall-off over V40_HAIR_ZONE_RINGS rings through skin /
    # possible-skin polygons only, never through fabric). The shader multiplies it with the *texel colour* (grey-brown strands vs
    # peach skin), so the hairline and the sideburn follow the painted gradient instead of the flat per-polygon class steps.
    n_v = len(me.vertices)
    e_idx = np.empty(len(me.edges) * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", e_idx)
    e_idx = e_idx.reshape(-1, 2)
    v_hair = np.zeros(n_v, dtype=bool)
    v_hair[loop_vert[np.repeat(poly_class == 2, loop_total)]] = True
    v_nonfab = np.zeros(n_v, dtype=bool)
    v_nonfab[loop_vert[np.repeat(poly_class != 0, loop_total)]] = True
    far = 99
    dist = np.where(v_hair, 0, far).astype(np.int32)
    for ring in range(1, V40_HAIR_ZONE_RINGS + 1):
        a_i, b_i = e_idx[:, 0], e_idx[:, 1]
        nxt = np.zeros(n_v, dtype=bool)
        nxt[b_i[(dist[a_i] == ring - 1) & (dist[b_i] == far) & v_nonfab[b_i]]] = True
        nxt[a_i[(dist[b_i] == ring - 1) & (dist[a_i] == far) & v_nonfab[a_i]]] = True
        dist[nxt] = ring
    zone = np.where(dist == far, 0.0, 1.0 - dist / (V40_HAIR_ZONE_RINGS + 1.0)).astype(np.float32)
    deg = np.bincount(e_idx.ravel(), minlength=n_v).astype(np.float32)
    for _ in range(2):
        acc = np.zeros(n_v, dtype=np.float32)
        np.add.at(acc, e_idx[:, 0], zone[e_idx[:, 1]])
        np.add.at(acc, e_idx[:, 1], zone[e_idx[:, 0]])
        zone = (zone + acc) / (1.0 + deg)
    zone = np.clip(zone * 1.5, 0.0, 1.0).astype(np.float32)
    if V40_HAIRZONE_ATTR in me.attributes:
        me.attributes.remove(me.attributes[V40_HAIRZONE_ATTR])
    zattr = me.attributes.new(name=V40_HAIRZONE_ATTR, type="FLOAT", domain="POINT")
    zattr.data.foreach_set("value", zone)

    # Hair depth: ring distance INSIDE the hair from the hair / skin boundary (vertices shared by hair polygons and skin / possible-skin
    # polygons). The UV islands of the sideburn lobe and the hairline end in crisp painted edges that no texture blur can soften (the
    # neighbouring skin texels are in another island), so the fade has to live on the mesh: the shader blends the strand colour toward the
    # local skin tone over the outer V40_HAIR_EDGE_RINGS rings of the hair, and the hair shading follows the colour smoothly.
    poly_skinish = (poly_class == 1) | (poly_class == 3)
    v_hair_any = np.zeros(n_v, dtype=bool)
    v_hair_any[loop_vert[np.repeat(poly_class == 2, loop_total)]] = True
    v_skin_any = np.zeros(n_v, dtype=bool)
    v_skin_any[loop_vert[np.repeat(poly_skinish, loop_total)]] = True
    d_in = np.where(v_hair_any & v_skin_any, 0, far).astype(np.int32)
    for ring in range(1, V40_HAIR_EDGE_RINGS + 2):
        a_i, b_i = e_idx[:, 0], e_idx[:, 1]
        nxt = np.zeros(n_v, dtype=bool)
        nxt[b_i[(d_in[a_i] == ring - 1) & (d_in[b_i] == far) & v_hair_any[b_i]]] = True
        nxt[a_i[(d_in[b_i] == ring - 1) & (d_in[a_i] == far) & v_hair_any[a_i]]] = True
        d_in[nxt] = ring
    depth_n = np.where(v_hair_any, np.clip(d_in / float(V40_HAIR_EDGE_RINGS), 0.0, 1.0), 1.0).astype(np.float32)
    for _ in range(1):
        acc = np.zeros(n_v, dtype=np.float32)
        np.add.at(acc, e_idx[:, 0], depth_n[e_idx[:, 1]])
        np.add.at(acc, e_idx[:, 1], depth_n[e_idx[:, 0]])
        sm = (depth_n + acc) / (1.0 + deg)
        depth_n = np.where(v_hair_any, sm, 1.0).astype(np.float32)
    if V40_HAIRDEPTH_ATTR in me.attributes:
        me.attributes.remove(me.attributes[V40_HAIRDEPTH_ATTR])
    dattr = me.attributes.new(name=V40_HAIRDEPTH_ATTR, type="FLOAT", domain="POINT")
    dattr.data.foreach_set("value", depth_n)
    # local skin tone (linear RGB) = mean centroid colour of the face-skin polygons above the neck
    face_skin = (poly_class == 1) & (np.array([float(verts[loop_vert[loop_start[i]]][2]) for i in range(n_poly)]) > 0.93)
    if int(face_skin.sum()) > 20:
        srgb = poly_rgb[face_skin].mean(axis=0)
        skin_ref = tuple(float(((c + 0.055) / 1.055) ** 2.4) if c > 0.04045 else float(c / 12.92) for c in srgb)
    else:
        skin_ref = (0.50, 0.26, 0.17)
    print(f"[S04 V40] hair edge depth: {int((v_hair_any & v_skin_any).sum())} boundary verts, {int(((depth_n < 0.999) & v_hair_any).sum())} verts in the fade band; "
          f"local skin tone (linear) {tuple(round(c, 3) for c in skin_ref)}", flush=True)

    # UV winding per polygon (first triangle): +1 normal, -1 mirrored island
    l0, l1, l2 = loop_start, loop_start + 1, loop_start + 2
    du1, dv1 = uv_all[l1, 0] - uv_all[l0, 0], uv_all[l1, 1] - uv_all[l0, 1]
    du2, dv2 = uv_all[l2, 0] - uv_all[l0, 0], uv_all[l2, 1] - uv_all[l0, 1]
    det = du1 * dv2 - du2 * dv1
    hand_poly = np.where(det >= 0.0, 1.0, -1.0).astype(np.float32)
    if V40_UVHAND_ATTR in me.attributes:
        me.attributes.remove(me.attributes[V40_UVHAND_ATTR])
    hattr = me.attributes.new(name=V40_UVHAND_ATTR, type="FLOAT", domain="CORNER")
    hattr.data.foreach_set("value", hand_poly[loop_poly_idx])
    hair_loops = np.repeat(poly_class == 2, loop_total)
    hair_uv = uv_all[hair_loops]
    hair_uv_bounds = (float(hair_uv[:, 0].min()), float(hair_uv[:, 0].max()), float(hair_uv[:, 1].min()), float(hair_uv[:, 1].max())) if len(hair_uv) else None
    print(
        f"[S04 V40] hair zone: {int((zone > 0.5).sum())} verts > 0.5 / {int((zone > 0.0).sum())} > 0; UV winding mirrored polys among hair: "
        f"{int((hand_poly[poly_class == 2] < 0).sum())}/{int((poly_class == 2).sum())}; hair UV bounds {hair_uv_bounds}", flush=True)
    me.update()
    print(f"[S04 V40] regions (polys): {summary}; islands={len(groups)}", flush=True)
    return {
        "summary": summary, "islands": len(groups), "poly_class": poly_class, "poly_lum": poly_lum, "isl_size": isl_size, "poly_tweed": poly_tweed,
        "loop_start": loop_start, "loop_total": loop_total, "loop_vert": loop_vert, "verts": verts, "names": names,
        "hair_uv_bounds": hair_uv_bounds, "hair_zone": zone, "hair_depth": depth_n, "skin_ref": skin_ref, "uv_all": uv_all,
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
# Hair strand maps: derived from the supplied albedo in memory (the JPG is never edited, no geometry is added)
# ---------------------------------------------------------------------------------------------------------------------

def v40_hair_uv_triangles(cls_info: dict[str, Any]) -> np.ndarray | None:
    """UV triangles (N, 3, 2) of every polygon classed as hair (fan triangulation)."""
    pc, ls, lt, uv = cls_info["poly_class"], cls_info["loop_start"], cls_info["loop_total"], cls_info["uv_all"]
    tris: list[tuple[Any, Any, Any]] = []
    for pi in np.nonzero(pc == 2)[0]:
        s0, n = int(ls[pi]), int(lt[pi])
        for k in range(1, n - 1):
            tris.append((uv[s0], uv[s0 + k], uv[s0 + k + 1]))
    return np.asarray(tris, dtype=np.float32) if tris else None


def _raster_uv_triangles(tris: np.ndarray, size_w: int, size_h: int, x0: int, y0: int, w: int, h: int, step: int = 4) -> np.ndarray:
    """Boolean (h, w) coverage of UV triangles over a texture crop, rasterised at 1 / step resolution and expanded (row index = v * size_h)."""
    hs, ws = (h + step - 1) // step, (w + step - 1) // step
    mask = np.zeros((hs, ws), dtype=bool)
    px = (tris[..., 0].astype(np.float64) * size_w - x0) / step
    py = (tris[..., 1].astype(np.float64) * size_h - y0) / step
    for i in range(len(tris)):
        xs, ys = px[i], py[i]
        xa, xb = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())) + 1, ws)
        ya, yb = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())) + 1, hs)
        if xb <= xa or yb <= ya:
            continue
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
        a = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        b = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        c = 1.0 - a - b
        mask[ya:yb, xa:xb] |= (a >= -0.03) & (b >= -0.03) & (c >= -0.03)
    return np.repeat(np.repeat(mask, step, axis=0), step, axis=1)[:h, :w]


def bake_v40_hair_detail(albedo_img: Any, bounds: tuple[float, float, float, float] | None, margin: float = 0.012, hair_tris: np.ndarray | None = None) -> dict[str, Any] | None:
    """Bake two float images over the hair UV islands only:
      * `S04_HairDetail`  R = strand high-pass, G = lock-scale tone, B = flow coherence   (0.5 = neutral for R / G)
      * `S04_HairFlow`    R,G = cos / sin of the DOUBLED strand angle (sign-free, so bilinear filtering never averages opposite tangents)
      * `S04_HairTone`    RGB = albedo with the broad pale outliers of the hair islands (the sideburn lobe in front of the ear is painted ~2x
                          lighter than the rest of the hair) pulled back toward the main hair colour, A = correction weight (needs `hair_tris`)
    The strand direction is the dominant iso-luminance direction of the painted waves (structure tensor), the strand / lock
    contrast is the albedo luminance high-pass at two scales. Everything is relief / colour / specular-direction information
    for the shader: the silhouette of the sculpted waves is untouched."""
    if bounds is None:
        return None
    u0, u1, v0, v1 = bounds
    u0, u1, v0, v1 = max(0.0, u0 - margin), min(1.0, u1 + margin), max(0.0, v0 - margin), min(1.0, v1 + margin)
    size_w, size_h = int(albedo_img.size[0]), int(albedo_img.size[1])
    x0, x1 = int(u0 * size_w), int(math.ceil(u1 * size_w))
    y0, y1 = int(v0 * size_h), int(math.ceil(v1 * size_h))
    cp = albedo_img.copy()
    buf = np.empty(size_w * size_h * 4, dtype=np.float32)
    cp.pixels.foreach_get(buf)
    bpy.data.images.remove(cp)
    crop = buf.reshape(size_h, size_w, 4)[y0:y1, x0:x1, :3].copy()  # image row 0 is v = 0
    del buf
    lum = (crop[..., 0] * 0.2126 + crop[..., 1] * 0.7152 + crop[..., 2] * 0.0722).astype(np.float32)
    rb = (crop[..., 0] - crop[..., 2]).astype(np.float32)
    h, w = lum.shape
    spec = np.fft.rfft2(lum)
    fy = np.fft.fftfreq(h).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(w).astype(np.float32)[None, :]
    k2 = ((2.0 * np.pi) ** 2 * (fx * fx + fy * fy)).astype(np.float32)

    def gauss_of(a_spec: np.ndarray, sigma: float) -> np.ndarray:
        return np.fft.irfft2(a_spec * np.exp(-0.5 * k2 * sigma * sigma), s=(h, w)).astype(np.float32)

    crop_src = crop
    pale = None
    pale_amount = float(os.environ.get("S04_V40_PALE_FIX", "1.0"))
    if hair_tris is not None and len(hair_tris) > 0 and pale_amount > 0.0:
        hm = _raster_uv_triangles(hair_tris, size_w, size_h, x0, y0, w, h)
        hm_f = hm.astype(np.float32)
        den = gauss_of(np.fft.rfft2(hm_f), 9.0)
        low_l = gauss_of(np.fft.rfft2(lum * hm_f), 9.0) / np.maximum(den, 1e-3)
        ref_l = float(np.median(lum[hm][::13]))
        ref_rgb = np.array([np.median(crop[..., ch][hm][::13]) for ch in range(3)], dtype=np.float32)
        k0, k1 = float(os.environ.get("S04_V40_PALE_K0", "1.30")), float(os.environ.get("S04_V40_PALE_K1", "1.75"))
        t = np.clip((low_l / max(ref_l, 1e-3) - k0) / (k1 - k0), 0.0, 1.0)
        pale = (t * t * (3.0 - 2.0 * t) * np.clip(den * 3.0, 0.0, 1.0) * pale_amount).astype(np.float32)
        n_pale = int((pale > 0.5).sum())
        if n_pale > 0:
            sc = np.minimum(1.0, (ref_l * 1.12) / np.maximum(low_l, 1e-3))
            fixed = crop * sc[..., None]
            fixed *= 0.5
            fixed += 0.5 * ref_rgb[None, None, :] * (lum * sc / max(ref_l, 1e-3))[..., None]
            crop_fixed = crop + (fixed - crop) * pale[..., None]
            del fixed, sc
            ys_p, xs_p = np.nonzero(pale > 0.5)
            print(f"[S04 V40] hair pale-outlier fix: hair mask {int(hm.sum())} texels (hair median luma {ref_l:.3f}, rgb {tuple(round(float(c), 3) for c in ref_rgb)}), "
                  f"{n_pale} texels weighted > 0.5; their UV box u {(x0 + xs_p.min()) / size_w:.3f}..{(x0 + xs_p.max()) / size_w:.3f}, "
                  f"v {(y0 + ys_p.min()) / size_h:.3f}..{(y0 + ys_p.max()) / size_h:.3f}; luma {float(lum[pale > 0.5].mean()):.3f} -> "
                  f"{float((crop_fixed[..., 0] * 0.2126 + crop_fixed[..., 1] * 0.7152 + crop_fixed[..., 2] * 0.0722)[pale > 0.5].mean()):.3f}", flush=True)
            crop_src = crop_fixed
        else:
            print(f"[S04 V40] hair pale-outlier fix: nothing above threshold (hair median luma {ref_l:.3f}, max low-pass ratio {float((low_l / max(ref_l, 1e-3))[hm].max()):.2f})", flush=True)
            pale = None
        del hm, hm_f, den, low_l
    l1, l2, l4, l14, l45 = (gauss_of(spec, sg) for sg in (1.3, 2.0, 4.0, 14.0, 45.0))
    hp, lock = l1 - l4, l14 - l45
    texel_is_hair = (rb < 0.17) & (lum > 0.05) & (lum < 0.80)
    n_hair = int(texel_is_hair.sum())
    if n_hair < 1000:
        return None
    hp_n = np.clip(hp / (3.0 * float(hp[texel_is_hair].std()) + 1e-6), -1.0, 1.0)
    lock_n = np.clip(lock / (3.0 * float(lock[texel_is_hair].std()) + 1e-6), -1.0, 1.0)
    if pale is not None:
        # the painted stripes of the sideburn lobe are dilation streaks, not hair: no strand relief / tone / anisotropy on them
        hp_n = hp_n * (1.0 - 0.80 * pale)
        lock_n = lock_n * (1.0 - 0.45 * pale)
    gy, gx = np.gradient(l2)
    jxx = gauss_of(np.fft.rfft2((gx * gx).astype(np.float32)), 6.0)
    jyy = gauss_of(np.fft.rfft2((gy * gy).astype(np.float32)), 6.0)
    jxy = gauss_of(np.fft.rfft2((gx * gy).astype(np.float32)), 6.0)
    theta = 0.5 * np.arctan2(2.0 * jxy, jxx - jyy)       # dominant gradient orientation (x = u, y = v)
    phi = theta + 0.5 * np.pi                            # strands run perpendicular to the gradient
    coh = np.clip(np.sqrt((jxx - jyy) ** 2 + 4.0 * jxy ** 2) / (jxx + jyy + 1e-9), 0.0, 1.0)
    if pale is not None:
        coh = coh * (1.0 - 0.60 * pale)
    # Soft albedo: the painted colours blurred at the scale of the hairline / sideburn transition (sigma ~ 5 mm of the figure). The shader
    # blends it in ONLY where the hair / skin texel classification changes within that radius, so the crisp painted edge of the sideburn
    # lobe and the hairline turns into a gradient while single strands inside the hair and the skin pores are untouched.
    soft = np.empty((h, w, 4), dtype=np.float32)
    soft_sigma = float(os.environ.get("S04_V40_SOFT_SIGMA", "22"))
    for ch in range(3):
        soft[..., ch] = np.clip(gauss_of(np.fft.rfft2(np.ascontiguousarray(crop_src[..., ch])), soft_sigma), 0.0, 1.0)
    soft[..., 3] = 1.0
    detail = np.empty((h, w, 4), dtype=np.float32)
    detail[..., 0] = hp_n * 0.5 + 0.5
    detail[..., 1] = lock_n * 0.5 + 0.5
    detail[..., 2] = coh
    detail[..., 3] = 1.0
    flow = np.empty((h, w, 4), dtype=np.float32)
    flow[..., 0] = np.cos(2.0 * phi) * 0.5 + 0.5
    flow[..., 1] = np.sin(2.0 * phi) * 0.5 + 0.5
    flow[..., 2] = 0.0
    flow[..., 3] = 1.0

    def make_image(name: str, arr: np.ndarray, *, srgb_bytes: bool = False) -> Any:
        old = bpy.data.images.get(name)
        if old is not None:
            bpy.data.images.remove(old)
        im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=not srgb_bytes)
        im.colorspace_settings.name = "sRGB" if srgb_bytes else "Non-Color"
        im.alpha_mode = "CHANNEL_PACKED"  # alpha is a data channel here (correction weight), never premultiplied into the colour
        im.pixels.foreach_set(np.ascontiguousarray(arr).reshape(-1))
        im.update()
        return im

    print(
        f"[S04 V40] hair maps baked: crop {w}x{h} px, {n_hair} hair texels, hp std {float(hp[texel_is_hair].std()):.4f}, "
        f"lock std {float(lock[texel_is_hair].std()):.4f}, mean coherence {float(coh[texel_is_hair].mean()):.2f}", flush=True)
    tone_img = None
    if pale is not None:
        tone = np.empty((h, w, 4), dtype=np.float32)
        tone[..., :3] = np.clip(crop_src + (soft[..., :3] - crop_src) * (0.85 * pale)[..., None], 0.0, 1.0)   # + flatten the painted streaks (soft = sigma-22 blur)
        tone[..., 3] = pale
        tone_img = make_image("S04_HairTone", tone, srgb_bytes=True)
        del tone
    return {
        "detail": make_image("S04_HairDetail", detail),
        "flow": make_image("S04_HairFlow", flow),
        "soft": make_image("S04_AlbSoft", soft, srgb_bytes=True),
        "tone": tone_img,
        "origin": (x0 / size_w, y0 / size_h),
        "span": ((x1 - x0) / size_w, (y1 - y0) / size_h),
    }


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


def _eye_local(nt: Any, uv_x: Any, uv_y: Any, side: str) -> tuple[Any, Any]:
    """Eye-local coordinates in units of the aperture radii: x along the (tilted) aperture axis, y = +1 at the upper lid edge.
    The face atlas is rotated by 180 degrees in UV space (left eye at the smaller u, face-up = decreasing v)."""
    cu, cv = V40_EYE_UV[side]
    rx, ry = V40_EYE_RADII_UV
    ang = math.radians(V40_EYE_TILT_DEG[side])
    ca, sa = math.cos(ang), math.sin(ang)
    dx = math_node(nt, "SUBTRACT", uv_x, cu)
    dy = math_node(nt, "SUBTRACT", uv_y, cv)
    xr = math_node(nt, "ADD", math_node(nt, "MULTIPLY", dx, ca), math_node(nt, "MULTIPLY", dy, sa))
    yr = math_node(nt, "SUBTRACT", math_node(nt, "MULTIPLY", dy, ca), math_node(nt, "MULTIPLY", dx, sa))
    return math_node(nt, "DIVIDE", xr, rx), math_node(nt, "MULTIPLY", math_node(nt, "DIVIDE", yr, ry), -1.0)


def _lid_cover(nt: Any, uv_x: Any, uv_y: Any, side: str, lid: Any) -> tuple[Any, Any]:
    """(cover, lash_line) of one eye for the lid amount `lid` (0 = open as painted, 1 = fully closed). The upper lid edge sweeps from
    above the aperture (edge = 1.6) down to below it (edge = -1.2); cover is the soft region above the edge inside a slightly enlarged
    aperture ellipse, lash_line the thin dark line along the moving edge (only once the lid is really down)."""
    xn, yu = _eye_local(nt, uv_x, uv_y, side)
    d = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", xn, xn), math_node(nt, "MULTIPLY", yu, yu)), 0.0)
    a_wide = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d, 1.10, 1.50))
    edge = math_node(nt, "SUBTRACT", 1.6, math_node(nt, "MULTIPLY", lid, 2.8))
    t = _clamp01(nt, math_node(nt, "ADD", math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", yu, edge), 2.8), 0.5))
    sm = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", t, t), math_node(nt, "SUBTRACT", 3.0, math_node(nt, "MULTIPLY", t, 2.0)))
    cover = math_node(nt, "MULTIPLY", a_wide, sm)
    d_line = math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", yu, edge), 0.0)
    line = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d_line, 0.05, 0.30)), a_wide), map_texture(nt, lid, 0.03, 0.40))
    return cover, line


def _eye_paint(nt: Any, uv: Any, uv_x: Any, uv_y: Any, img_rgb: Any, alb: Any, side: str, lid: Any, gaze_x: Any, gaze_y: Any) -> tuple[Any, Any]:
    """Shader-only eye animation on the PAINTED eyes (the 8K albedo is never edited): (1) a small gaze shift translates the painted
    iris / sclera inside the aperture, (2) the upper lid cover replaces the aperture by lid skin sampled from just above the eye
    and draws a lash line on the moving edge. Returns (new albedo colour, lid cover)."""
    rx, ry = V40_EYE_RADII_UV
    ang = math.radians(V40_EYE_TILT_DEG[side])
    ca, sa = math.cos(ang), math.sin(ang)
    shift = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_node(nt, "MULTIPLY", gaze_x, 0.30 * rx), shift.inputs["X"])
    nt.links.new(math_node(nt, "MULTIPLY", gaze_y, 0.45 * ry), shift.inputs["Y"])   # +y = look face-down (face-up is decreasing v)
    # The shift is a WARP that fades to zero at the aperture rim (w = 1 near the iris, 0 on the rim): the painted sclera wedges and the lid
    # skin stay glued to the mesh, so no white arc / seam can appear where a rigidly shifted painting met the unshifted one.
    xn_g, yu_g = _eye_local(nt, uv_x, uv_y, side)
    d_g = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", xn_g, xn_g), math_node(nt, "MULTIPLY", yu_g, yu_g)), 0.0)
    w_warp = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d_g, 0.25, 1.0))
    shift_w = vector_node(nt, "SCALE", shift.outputs["Vector"], w_warp)
    uv_g = nt.nodes.new("ShaderNodeVectorMath")
    uv_g.operation = "SUBTRACT"
    nt.links.new(uv, uv_g.inputs[0])
    nt.links.new(shift_w, uv_g.inputs[1])
    t_g = nt.nodes.new("ShaderNodeTexImage")
    t_g.image = img_rgb
    t_g.interpolation = "Cubic"
    nt.links.new(uv_g.outputs["Vector"], t_g.inputs["Vector"])
    inner = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d_g, 1.0, 1.25))
    alb = mix_colors(nt, "MIX", inner, alb, t_g.outputs["Color"])
    cover, line = _lid_cover(nt, uv_x, uv_y, side, lid)
    uv_up = nt.nodes.new("ShaderNodeVectorMath")
    uv_up.operation = "ADD"
    uv_up.inputs[1].default_value = (sa * 2.4 * ry, -ca * 2.4 * ry, 0.0)   # face-up direction of this eye in UV space
    nt.links.new(uv, uv_up.inputs[0])
    t_lid = nt.nodes.new("ShaderNodeTexImage")
    t_lid.image = img_rgb
    t_lid.interpolation = "Cubic"
    nt.links.new(uv_up.outputs["Vector"], t_lid.inputs["Vector"])
    alb = mix_colors(nt, "MIX", cover, alb, t_lid.outputs["Color"])
    alb = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", line, 0.85), alb, (0.075, 0.040, 0.030, 1.0))
    return alb, cover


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

    # ---- eyes: gaze shift + eyelid cover (all keyed per frame by build_v40_engineer) -------------------------------
    def value_node(label: str, default: float = 0.0) -> Any:
        n = nt.nodes.new("ShaderNodeValue")
        n.label = label
        n.outputs[0].default_value = default
        return n.outputs[0]

    lid_sock, gaze_x_sock, gaze_y_sock = value_node("S04_Lid"), value_node("S04_GazeX"), value_node("S04_GazeY")
    lid_cover_l = lid_cover_r = None
    if not debug_masks:
        alb, lid_cover_l = _eye_paint(nt, uv, uvx, uvy, img_rgb, alb, "L", lid_sock, gaze_x_sock, gaze_y_sock)
        alb, lid_cover_r = _eye_paint(nt, uv, uvx, uvy, img_rgb, alb, "R", lid_sock, gaze_x_sock, gaze_y_sock)

    # hair zone attribute + UV window of the baked hair maps (shared by the soft hairline blend and the strand shading below)
    zone_attr = nt.nodes.new("ShaderNodeAttribute")
    zone_attr.attribute_type = "GEOMETRY"
    zone_attr.attribute_name = V40_HAIRZONE_ATTR
    zone = zone_attr.outputs["Fac"]
    hair_maps = eng.get("hair_maps")
    hair_uv_map = None
    if hair_maps is not None:
        (o_u, o_v), (sp_u, sp_v) = hair_maps["origin"], hair_maps["span"]
        hair_uv_map = nt.nodes.new("ShaderNodeMapping")
        hair_uv_map.vector_type = "POINT"
        hair_uv_map.inputs["Location"].default_value = (-o_u / sp_u, -o_v / sp_v, 0.0)
        hair_uv_map.inputs["Scale"].default_value = (1.0 / sp_u, 1.0 / sp_v, 1.0)
        nt.links.new(uv, hair_uv_map.inputs["Vector"])
    debug_mode = os.environ.get("S04_V40_DEBUG_MASKS", "0")
    tone_alpha = None
    if hair_maps is not None and hair_maps.get("tone") is not None and (not debug_masks or debug_mode == "2"):
        t_tone = nt.nodes.new("ShaderNodeTexImage")
        t_tone.image = hair_maps["tone"]
        t_tone.interpolation = "Linear"
        t_tone.extension = "EXTEND"
        nt.links.new(hair_uv_map.outputs["Vector"], t_tone.inputs["Vector"])
        tone_alpha = _clamp01(nt, math_node(nt, "MULTIPLY", t_tone.outputs["Alpha"], _clamp01(nt, math_node(nt, "MULTIPLY", zone, 4.0))))
        if not debug_masks:
            alb = mix_colors(nt, "MIX", tone_alpha, alb, t_tone.outputs["Color"])
    soft_amount = float(os.environ.get("S04_V40_SOFT_EDGE", "1.0"))
    if hair_maps is not None and hair_maps.get("soft") is not None and soft_amount > 0.0 and not debug_masks:
        t_soft = nt.nodes.new("ShaderNodeTexImage")
        t_soft.image = hair_maps["soft"]
        t_soft.interpolation = "Linear"
        t_soft.extension = "EXTEND"
        nt.links.new(hair_uv_map.outputs["Vector"], t_soft.inputs["Vector"])

        def _skin_like_of(color: Any) -> Any:
            sp = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(color, sp.inputs["Color"])
            return math_node(nt, "MULTIPLY", map_texture(nt, math_node(nt, "SUBTRACT", sp.outputs["Red"], sp.outputs["Blue"]), 0.16, 0.30), map_texture(nt, sp.outputs["Red"], 0.28, 0.48))

        edge = math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", _skin_like_of(alb), _skin_like_of(t_soft.outputs["Color"])), 0.0)
        w_soft = _clamp01(nt, math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", edge, 3.0 * soft_amount), _clamp01(nt, math_node(nt, "MULTIPLY", zone, 6.0))))
        alb = mix_colors(nt, "MIX", w_soft, alb, t_soft.outputs["Color"])
    edge_fade = float(os.environ.get("S04_V40_EDGE_FADE", "0.80"))
    if eng.get("skin_ref") is not None and edge_fade > 0.0 and not debug_masks:
        depth_attr = nt.nodes.new("ShaderNodeAttribute")
        depth_attr.attribute_type = "GEOMETRY"
        depth_attr.attribute_name = V40_HAIRDEPTH_ATTR
        outer = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, depth_attr.outputs["Fac"], 0.0, 1.0))   # 1 on the boundary -> 0 three rings inside the hair
        w_edge = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", outer, edge_fade), _clamp01(nt, math_node(nt, "MULTIPLY", zone, 4.0)))
        sr, sg, sb = eng["skin_ref"]
        alb = mix_colors(nt, "MIX", w_edge, alb, (sr * 0.80, sg * 0.80, sb * 0.80, 1.0))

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
    # Hair / skin split. The flat per-polygon class (S04_Region) made hard steps along the mesh edges at the hairline and the sideburn.
    # Now a smooth per-vertex hair zone (S04_HairZone, 1 on hair polygons -> 0 a few rings into the skin) is multiplied with the
    # TEXEL colour (grey-brown strands vs peach skin): the transition follows the painted gradient and is continuous everywhere.
    skin_tex = math_node(nt, "MULTIPLY", map_texture(nt, rb, 0.16, 0.30), map_texture(nt, sep_alb.outputs["Red"], 0.28, 0.48))
    fab_cls = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MAXIMUM", math_node(nt, "MAXIMUM", reg_skin, reg_hair), reg_poss))
    not_fab = math_node(nt, "SUBTRACT", 1.0, fab_cls)
    is_hair = _clamp01(nt, math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", zone, math_node(nt, "SUBTRACT", 1.0, skin_tex)), not_fab))
    skin_old = _clamp01(nt, math_node(nt, "ADD", reg_skin, math_node(nt, "MULTIPLY", reg_poss, skin_like)))
    skin_zone = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", zone, skin_tex), not_fab)
    is_skin = _clamp01(nt, math_node(nt, "MAXIMUM", math_node(nt, "MULTIPLY", skin_old, math_node(nt, "SUBTRACT", 1.0, is_hair)), skin_zone))
    # is_fabric = 1 - min(1, is_skin + is_hair): every texel is claimed by exactly one region -> zero white / skin leak
    is_fab = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MINIMUM", math_node(nt, "ADD", is_skin, is_hair), 1.0))
    eye_mask = math_node(nt, "MAXIMUM", _eye_mask(nt, uvx, uvy, "L"), _eye_mask(nt, uvx, uvy, "R"))
    if lid_cover_l is not None:
        # the wet eye gloss (roughness / coat / no pores / no SSS) only exists where the painted eye is not covered by the lid
        eye_mask = math_node(nt, "MULTIPLY", eye_mask, math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MAXIMUM", lid_cover_l, lid_cover_r)))
    tz_attr = nt.nodes.new("ShaderNodeAttribute")
    tz_attr.attribute_type = "GEOMETRY"
    tz_attr.attribute_name = V40_TZONE_ATTR
    tz = tz_attr.outputs["Fac"]

    # ---- hair strand maps (baked from the albedo luminance by bake_v40_hair_detail; None disables everything below) -----------
    hair_amount = float(os.environ.get("S04_V40_HAIR_AMOUNT", "1.0"))
    hp_n = lock_n = flow_coh = hair_tangent = None
    if hair_maps is not None and hair_amount > 0.0 and not debug_masks:
        mapn = hair_uv_map

        def hair_tex(img: Any) -> Any:
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = img
            n.interpolation = "Linear"
            n.extension = "EXTEND"
            nt.links.new(mapn.outputs["Vector"], n.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(n.outputs["Color"], sep.inputs["Color"])
            return sep

        sep_hd, sep_hf = hair_tex(hair_maps["detail"]), hair_tex(hair_maps["flow"])
        hp_n = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", sep_hd.outputs["Red"], 0.5), 2.0)       # single-strand high-pass, -1..1
        lock_n = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", sep_hd.outputs["Green"], 0.5), 2.0)   # lock-scale tone, -1..1
        flow_coh = sep_hd.outputs["Blue"]
        # strand tangent in world space: T3 = cos(phi) * T_uv + sin(phi) * B_uv  with phi = 0.5 * atan2(sin2phi, cos2phi) from the flow map
        phi = math_node(nt, "MULTIPLY", math_node(nt, "ARCTAN2", math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", sep_hf.outputs["Green"], 0.5), 2.0),
                                                  math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", sep_hf.outputs["Red"], 0.5), 2.0)), 0.5)
        tan_n = nt.nodes.new("ShaderNodeTangent")
        tan_n.direction_type = "UV_MAP"
        tan_n.uv_map = uv_name
        geo_t = nt.nodes.new("ShaderNodeNewGeometry")
        hand_attr = nt.nodes.new("ShaderNodeAttribute")
        hand_attr.attribute_type = "GEOMETRY"
        hand_attr.attribute_name = V40_UVHAND_ATTR
        bit = vector_node(nt, "SCALE", vector_node(nt, "CROSS_PRODUCT", geo_t.outputs["Normal"], tan_n.outputs["Tangent"]), hand_attr.outputs["Fac"])
        t_sum = vector_node(nt, "ADD", vector_node(nt, "SCALE", tan_n.outputs["Tangent"], math_node(nt, "COSINE", phi, 0.0)),
                            vector_node(nt, "SCALE", bit, math_node(nt, "SINE", phi, 0.0)))
        hair_tangent = vector_node(nt, "NORMALIZE", t_sum, (0.0, 0.0, 0.0))

    if debug_masks:
        emit = nt.nodes.new("ShaderNodeEmission")
        col = nt.nodes.new("ShaderNodeCombineColor")
        if debug_mode == "2":
            depth_dbg = nt.nodes.new("ShaderNodeAttribute")
            depth_dbg.attribute_type = "GEOMETRY"
            depth_dbg.attribute_name = V40_HAIRDEPTH_ATTR
            nt.links.new(math_node(nt, "SUBTRACT", 1.0, depth_dbg.outputs["Fac"]), col.inputs["Red"])
            nt.links.new(zone, col.inputs["Green"])
            if tone_alpha is not None:
                nt.links.new(tone_alpha, col.inputs["Blue"])
        else:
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
    if hp_n is not None:
        # clump / strand tone: the painted single-strand high-pass and the lock-scale tone, amplified: grooves darker, ridges lighter ->
        # readable hair locks. Colour only: the silhouette of the sculpted waves is never touched.
        tone = math_node(nt, "ADD", 1.0, math_node(nt, "ADD", math_node(nt, "MULTIPLY", hp_n, 0.55 * hair_amount), math_node(nt, "MULTIPLY", lock_n, 0.30 * hair_amount)))
        tone = math_node(nt, "MINIMUM", math_node(nt, "MAXIMUM", tone, 0.35), 1.9)
        tone_rgb = nt.nodes.new("ShaderNodeCombineColor")
        for ch in ("Red", "Green", "Blue"):
            nt.links.new(tone, tone_rgb.inputs[ch])
        hair_col = mix_colors(nt, "MULTIPLY", 1.0, hair_col, tone_rgb.outputs["Color"])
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
    if hp_n is not None:
        r_hair = math_node(nt, "ADD", r_hair, math_node(nt, "ADD", math_node(nt, "MULTIPLY", hp_n, 0.07 * hair_amount), math_node(nt, "MULTIPLY", lock_n, 0.03 * hair_amount)))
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
    hair_h = math_node(nt, "MULTIPLY", lum.outputs["Val"], 1.6)
    if hp_n is not None:
        # strand ridges (+/-3.0 height units * bump distance 0.7 mm) and soft lock ridges (+/-1.3): readable locks without the carved-wood look at macro range
        hair_h = math_node(nt, "ADD", math_node(nt, "MULTIPLY", hair_h, 0.5), math_node(nt, "ADD", math_node(nt, "MULTIPLY", hp_n, 3.0 * hair_amount), math_node(nt, "MULTIPLY", lock_n, 1.3 * hair_amount)))
    height = math_node(nt, "ADD", math_node(nt, "MULTIPLY", pore_h, math_node(nt, "MULTIPLY", is_skin, math_node(nt, "SUBTRACT", 1.0, eye_mask))), math_node(nt, "MULTIPLY", hair_h, is_hair))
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
    if hair_tangent is not None and "Anisotropic" in bsdf.inputs and os.environ.get("S04_V40_HAIR_ANISO", "1") == "1":
        aniso = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", is_hair, map_texture(nt, flow_coh, 0.15, 0.75)), 0.75 * min(1.0, hair_amount))
        nt.links.new(aniso, bsdf.inputs["Anisotropic"])
        nt.links.new(hair_tangent, bsdf.inputs["Tangent"])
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
    return {"material": mat, "bsdf": bsdf, "is_skin": is_skin, "eye_mask": eye_mask, "rim_vis": rim_vis.outputs[0],
            "lid": lid_sock, "gaze_x": gaze_x_sock, "gaze_y": gaze_y_sock}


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
    # the wet film follows the eyelid: no catch-light on the part of the eye the lid covers (same lid value as the body material)
    lid_node = nt.nodes.new("ShaderNodeValue")
    lid_node.label = "S04_Lid"
    cover_l, _ = _lid_cover(nt, sep_uv.outputs["X"], sep_uv.outputs["Y"], "L", lid_node.outputs[0])
    cover_r, _ = _lid_cover(nt, sep_uv.outputs["X"], sep_uv.outputs["Y"], "R", lid_node.outputs[0])
    emask = math_node(nt, "MULTIPLY", emask, math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MAXIMUM", cover_l, cover_r)))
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
    return {"film": film, "material": mat, "lid": lid_node.outputs[0]}


# ---------------------------------------------------------------------------------------------------------------------
# Facial animation: blink / eyelid, gaze shift, brow / lid concentration (deterministic, keyed by frame number)
# ---------------------------------------------------------------------------------------------------------------------
# The FBX has no face rig (measured: 0 shape keys, 65 body bones, no eyeball / eyelid geometry; eyes are painted into the albedo).
# So the face moves in two layers that are keyed by exactly the same per-frame curves: (1) the shader (painted-eye gaze shift + eyelid
# cover, see _eye_paint) and (2) two procedural shape keys with Gaussian fields in UV space (upper lid + brow), amplitudes of 1-1.5 mm.

BLINK_PULSE = (0.0, 0.30, 0.72, 1.0, 1.0, 0.78, 0.50, 0.25, 0.07, 0.0)   # frames 0..9 after the blink start (closes in 3, opens in 5: ~0.4 s)
# Blink starts as (scene anchor, frame offset) so they follow the scene time definitions (spec.py / s04_workshop_to_pad.py, 24 fps):
# f14 - 22 = 70 (the camera is far enough back to see the face), f14 + 20 = 112 (after the gaze drops to the blueprint),
# f15 + 26 = 198, f16 + 6 = 262, f17 - 24 = 304 (while he leans back): roughly one blink every 2-4 s, never during a keyframe frame.
V40_BLINK_PLAN = (("f14", -22), ("f14", 20), ("f15", 26), ("f16", 6), ("f17", -24))
# F14 window gaze -> blueprint gaze leads the left-hand reach.
V40_GAZE_SHIFT_PLAN = (("f14", 8), ("f14", 18))
V40_EXPR_UV_SIGMA_X = 1.4


def v40_blink_starts(frames: dict[str, int]) -> tuple[int, ...]:
    return tuple(int(frames[k] + off) for k, off in V40_BLINK_PLAN)


def v40_gaze_shift(frames: dict[str, int]) -> tuple[int, int]:
    (ka, oa), (kb, ob) = V40_GAZE_SHIFT_PLAN
    return int(frames[ka] + oa), int(frames[kb] + ob)


def _smooth01(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def v40_face_curves(frames: dict[str, int]) -> dict[str, list[tuple[int, float]]]:
    """Per-frame values (1..f_end) of lid, gaze_x, gaze_y and the focus (concentration) amount. Pure function of the frame number."""
    f_14, f_15, f_16, f_17, f_end = frames["f14"], frames["f15"], frames["f16"], frames["f17"], frames["f_end"]
    g0, g1 = v40_gaze_shift(frames)
    blink_starts = v40_blink_starts(frames)
    out: dict[str, list[tuple[int, float]]] = {"lid": [], "gaze_x": [], "gaze_y": [], "focus": []}
    for f in range(1, f_end + 1):
        # resting lid droop: painted downcast look kept through F14, then a slight concentration droop from the blueprint gaze on
        droop = 0.18 * _smooth01((f - (f_14 + 8)) / float((f_15 - 8) - (f_14 + 8))) * (1.0 - 0.7 * _smooth01((f - (f_17 - 12)) / 12.0))
        pulse = 0.0
        for b0 in blink_starts:
            k = f - b0
            if 0 <= k < len(BLINK_PULSE):
                pulse = max(pulse, BLINK_PULSE[k])
        gz = _smooth01((f - g0) / float(g1 - g0))                  # 0 = window / moon gaze, 1 = blueprint gaze
        back = _smooth01((f - (f_17 - 12)) / 12.0)                  # eyes come up again while he leans back from the blueprint
        gaze_x = (1.0 - gz) * 0.35 + back * 0.0                    # F14: a touch toward the window; drafting: straight ahead
        gaze_y = (1.0 - gz) * (-0.15) + gz * (0.75 - 0.45 * back)  # F14: slightly up; drafting: down to the paper
        focus = _smooth01((f - (f_14 + 8)) / float((f_15 - 8) - (f_14 + 8))) * (1.0 - 0.6 * _smooth01((f - (f_17 - 12)) / 12.0))
        out["lid"].append((f, max(droop, pulse)))
        out["gaze_x"].append((f, gaze_x))
        out["gaze_y"].append((f, gaze_y))
        out["focus"].append((f, focus))
    return out


def _expression_deltas(me: Any, scale_native: float) -> tuple[np.ndarray, np.ndarray]:
    """Per-vertex object-space deltas (blink, focus) from Gaussian fields in the eye-local UV frame of this mesh.
    blink: upper lid band moves face-down (-Z) with a hint of 'into the face' ; focus: brows move down / toward the midline and the
    upper lid tightens a little. `scale_native` converts millimetres of the 1.78 m figure to the native model units."""
    n_v = len(me.vertices)
    uvd = me.uv_layers.active.data
    n_loops = len(me.loops)
    uv_all = np.empty(n_loops * 2, dtype=np.float32)
    uvd.foreach_get("uv", uv_all)
    uv_all = uv_all.reshape(-1, 2)
    loop_vert = np.empty(n_loops, dtype=np.int32)
    me.loops.foreach_get("vertex_index", loop_vert)
    first_loop = np.full(n_v, -1, dtype=np.int64)
    first_loop[loop_vert[::-1]] = np.arange(n_loops)[::-1]
    has = first_loop >= 0
    uv_v = np.zeros((n_v, 2), dtype=np.float32)
    uv_v[has] = uv_all[first_loop[has]]
    co = np.empty(n_v * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    rx, ry = V40_EYE_RADII_UV
    d_blink = np.zeros((n_v, 3), dtype=np.float32)
    d_focus = np.zeros((n_v, 3), dtype=np.float32)
    mm = scale_native / 1000.0                  # 1 mm of the 1.78 m figure in native mesh units (scale_native = native units per figure metre)
    for side in ("L", "R"):
        cu, cv = V40_EYE_UV[side]
        ang = math.radians(V40_EYE_TILT_DEG[side])
        ca, sa = math.cos(ang), math.sin(ang)
        dx, dy = uv_v[:, 0] - cu, uv_v[:, 1] - cv
        xn = (dx * ca + dy * sa) / rx
        yu = -((dy * ca - dx * sa) / ry)
        gx = np.exp(-(xn / V40_EXPR_UV_SIGMA_X) ** 2)
        rise = np.clip((yu + 0.2) / 0.9, 0.0, 1.0)
        fall = np.clip((yu - 1.4) / 1.6, 0.0, 1.0)
        lid_band = (rise * rise * (3 - 2 * rise)) * (1.0 - fall * fall * (3 - 2 * fall))
        w_lid = (gx * lid_band).astype(np.float32)
        brow_c = 2.9
        w_brow = (np.exp(-(((xn - (0.4 if side == "L" else 0.4)) / 2.6) ** 2)) * np.exp(-(((yu - brow_c) / 1.25) ** 2))).astype(np.float32)
        x_sign = np.sign(co[:, 0] + 1e-9)    # character left = +X: toward the midline is -sign(x)
        d_blink[:, 2] -= w_lid * 1.4 * mm
        d_blink[:, 1] += w_lid * 0.25 * mm    # a hint toward the face front (-Y is forward, so +Y = into the head): lid wraps the eyeball
        d_focus[:, 2] -= w_brow * 1.1 * mm
        d_focus[:, 0] -= x_sign * w_brow * 0.7 * mm
        d_focus[:, 2] -= w_lid * 0.35 * mm
    return d_blink, d_focus


def build_v40_expressions(eng: dict[str, Any], film: Any, frames: dict[str, int], mat_info: dict[str, Any], film_info: dict[str, Any]) -> dict[str, Any]:
    """Create `Expr_Blink` / `Expr_Focus` shape keys on the body and the cornea film (same fields) and key them, together with the
    shader sockets (lid / gaze), from `v40_face_curves`. Returns the curves for the QA log."""
    body = eng["body"]
    scale_native = float(eng["native_height"]) / V40_TARGET_HEIGHT   # native mesh units per metre of the 1.78 m figure
    curves = v40_face_curves(frames)
    blocks: dict[str, Any] = {}
    for obj in (body, film):
        me = obj.data
        if me.shape_keys is None:
            obj.shape_key_add(name="Basis", from_mix=False)
        d_blink, d_focus = _expression_deltas(me, scale_native)
        base_co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", base_co)
        base_co = base_co.reshape(-1, 3)
        for name, delta in (("Expr_Blink", d_blink), ("Expr_Focus", d_focus)):
            kb = obj.shape_key_add(name=name, from_mix=False)
            kb.data.foreach_set("co", (base_co + delta).reshape(-1))
            kb.value = 0.0
            blocks[(obj.name, name)] = kb
        mm_native = scale_native / 1000.0
        print(
            f"[S04 V40] expressions on {obj.name}: blink max {float(np.abs(d_blink).max()) / mm_native:.2f} mm ({int((np.abs(d_blink).sum(axis=1) > 0).sum())} verts), "
            f"focus max {float(np.abs(d_focus).max()) / mm_native:.2f} mm ({int((np.abs(d_focus).sum(axis=1) > 0).sum())} verts)",
            flush=True,
        )
    for (_, name), kb in blocks.items():
        key = "lid" if name == "Expr_Blink" else "focus"
        for f, v in curves[key]:
            kb.value = v
            kb.keyframe_insert("value", frame=f)
    for sock, key in ((mat_info["lid"], "lid"), (film_info["lid"], "lid"), (mat_info["gaze_x"], "gaze_x"), (mat_info["gaze_y"], "gaze_y")):
        for f, v in curves[key]:
            sock.default_value = v
            sock.keyframe_insert("default_value", frame=f)
    # keys exist on every frame: linear interpolation keeps the blink exactly as authored (no Bezier overshoot between keys)
    for owner in (body.data.shape_keys, film.data.shape_keys, mat_info["material"].node_tree, film_info["material"].node_tree):
        ad = getattr(owner, "animation_data", None)
        act = getattr(ad, "action", None)
        try:
            for fc in act.fcurves:
                if "rim_vis" in fc.data_path:
                    continue
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        except Exception as exc:  # slotted-action API differences: keys stay valid, interpolation is only cosmetic with per-frame keys
            print(f"[S04 V40] linear interpolation skipped for {owner}: {exc}", flush=True)
    return {"curves": curves}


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
    eng["skin_ref"] = cls_info.get("skin_ref")
    rim_mode = os.environ.get("S04_V40_PRUNE_RIM", "fade")  # fade (default) | delete | 0 (leave the rim polys alone)
    if rim_mode in ("1", "fade"):
        prune_v40_stray_vest_rim(eng, cls_info, "fade")
    elif rim_mode == "delete":
        prune_v40_stray_vest_rim(eng, cls_info, "delete")
    debug = os.environ.get("S04_V40_DEBUG_MASKS", "0") in ("1", "2")
    if os.environ.get("S04_V40_HAIR_STRANDS", "1") != "0":
        eng["hair_maps"] = bake_v40_hair_detail(img_rgb, cls_info.get("hair_uv_bounds"), hair_tris=v40_hair_uv_triangles(cls_info))
    mat_info = build_v40_material(eng, debug_masks=debug)
    if mat_info.get("rim_vis") is not None:
        # the left arm lowers from the F14 pose (held until f_14 + 8) to the F15 drafting pose at f_15: fade the armhole rim in during the descent
        set_keys(mat_info["rim_vis"], "default_value", ((1, 0.0), (f_14 + RIM_FADE_START, 0.0), (f_14 + RIM_FADE_END, 1.0), (f_end, 1.0)))
    film = build_v40_cornea_film(eng)
    expr = None
    if os.environ.get("S04_V40_FACE_ANIM", "1") != "0" and not debug:
        expr = build_v40_expressions(eng, film["film"], frames, mat_info, film)

    body, arm, root = eng["body"], eng["armature"], eng["root"]
    sub_levels = int(os.environ.get("S04_V40_SUBSURF", "1"))
    if sub_levels > 0:
        for obj in (body, film["film"]):
            mod = obj.modifiers.new("S04_Subsurf", "SUBSURF")
            mod.levels = 0
            mod.render_levels = sub_levels
            mod.boundary_smooth = "PRESERVE_CORNERS"
            mod.uv_smooth = "PRESERVE_BOUNDARIES"
    body.visible_glossy = True  # the real body is visible as a faint reflection in the window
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
    base_z = float(root.location.z)
    slouch_dz = float(os.environ.get("S04_V40_F14_DZ", V40_F14_SLOUCH_DZ))
    root.location.z = base_z + slouch_dz           # the chin-rest pose is SOLVED with the lowered pelvis (absolute hand targets stay valid)
    bpy.context.view_layer.update()
    pose_fn(arm, body, mode="contemplating", frame=1, moon_target_local=moon_local_target)
    pose_fn(arm, body, mode="contemplating", frame=f_14 + 8, moon_target_local=moon_local_target)
    root.location.z = base_z
    bpy.context.view_layer.update()
    p15 = pose_fn(arm, body, mode="drafting_f15", frame=f_15, moon_target_local=moon_local_target)
    p16 = pose_fn(arm, body, mode="drafting_f16", frame=f_16, moon_target_local=moon_local_target)
    pose_fn(arm, body, mode="retract_f17", frame=f_17 - 12, moon_target_local=moon_local_target)
    pose_fn(arm, body, mode="retract_f17", frame=f_end, moon_target_local=moon_local_target)
    set_keys(root, "location", (
        (1, (base_xy[0], base_xy[1], base_z + slouch_dz)),
        (f_14 + 8, (base_xy[0], base_xy[1], base_z + slouch_dz)),
        (112, (base_xy[0], base_xy[1], base_z)),
        (280, (base_xy[0], base_xy[1], base_z)),
        (300, (base_xy[0], base_xy[1], base_z)),
        (f_17 - 12, (base_xy[0] + 0.24, base_xy[1], base_z)),
        (f_end, (base_xy[0] + 0.24, base_xy[1], base_z)),
    ))
    # Stage the hands separately: left reaches/positions the ruler first, then right takes the pencil;
    # during the withdrawal the right hand leaves first and the left remains until the ruler moves.
    scene = bpy.context.scene
    def capture(predicate: Callable[[str], bool]) -> dict[str, tuple[Any, Any]]:
        return {pb.name: (pb.rotation_quaternion.copy(), pb.scale.copy()) for pb in arm.pose.bones if predicate(pb.name)}
    def restore(snapshot: dict[str, tuple[Any, Any]], frame: int) -> None:
        for name, (rot, scale) in snapshot.items():
            pb = arm.pose.bones[name]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion, pb.scale = rot, scale
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            pb.keyframe_insert("scale", frame=frame)

    scene.frame_set(f_14 + 8)
    right_rest = capture(lambda name: name.startswith("R_") and not name.startswith(("R_Thigh", "R_Calf", "R_Foot", "R_Toe")))
    scene.frame_set(f_16)
    held_body = capture(lambda name: not (name.startswith("R_") and not name.startswith(("R_Thigh", "R_Calf", "R_Foot", "R_Toe"))))
    for frame, mode in ((120, "ruler_start"), (140, "pencil_pickup")):
        scene.frame_set(frame)
        pose_fn(arm, body, mode=mode, frame=frame, moon_target_local=moon_local_target)
        if frame == 120:
            restore(right_rest, frame)
    scene.frame_set(160)
    pose_fn(arm, body, mode="drafting_f15", frame=160, moon_target_local=moon_local_target)
    scene.frame_set(280)
    pose_fn(arm, body, mode="retract_f17", frame=280, moon_target_local=moon_local_target)
    restore(held_body, 280)
    scene.frame_set(300)
    pose_fn(arm, body, mode="retract_f17", frame=300, moon_target_local=moon_local_target)
    return {
        "eng": eng,
        "body": body,
        "armature": arm,
        "film": film["film"],
        "material": mat_info["material"],
        "p15": p15,
        "p16": p16,
        "face_curves": (expr or {}).get("curves"),
        "expr_info": {"mesh_obj": body, "corneas": [film["film"]], "eyes": []},
        "shader_info": {},
    }
