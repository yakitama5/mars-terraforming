#!/usr/bin/env python3
"""Scene 04 Frame 18 sunrise coastal cape & Saturn V launchpad (Pass 2 cinematic overhaul).

Matches Storyboard Frame 18 (and shares Cape/VAB/coastline landmarks with Frame 21):
  - Full-scale 110.54m Saturn V (wooden display pedestal cleanly trimmed) standing on exact match-cut axis
  - Slender open red steel Launch Umbilical Tower (LUT): Tripo v2 "open" GLB (prop_saturn_v_lut_v2_open_4k.glb, ~120 m, 3 swing
    arms at 0.369 / 0.553 / 0.741 of the height as in the storyboard) with a glowing red beacon on the mast
    (S04_LUT=procedural switches back to the 17-level procedural truss of qa_v40_1)
  - Monumental 20m stepped concrete launchpad, deep recessed darkened trapezoidal flame trench with angled
    rust-streaked walls, industrial pipes, stairs, yellow safety handrails, 4 hold-down clamps & 6 light masts
  - Sculpted sandy coastal dunes populated with thousands of Geometry Nodes coastal grass tufts, curving
    2-lane asphalt access road with yellow dashed centerline & white edge stripes, sweeping left crescent
    beach with multi-band breaking white surf, deep cobalt-ultramarine morning ocean, distant right headland,
    and properly scaled distant white VAB + red-white telemetry tower on the far-left coastal peninsula
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .blender_common import add_light, load_tripo_asset, set_smooth_shading
from .s02_skies import mix_colors
from .s02_terrain import map_texture, math_node, noise_texture, ramp_texture

PAD_ORIGIN_X = 800.0
PAD_ORIGIN_Y = 0.0
PAD_GROUND_Z = 0.0
PAD_TOP_Z = 20.0
SATURN_V_HEIGHT = 110.54

# Frame 18 launch umbilical tower (Tripo v2 "open": the dark inner core of prop_saturn_v_lut_v2_4k.glb is removed so the sky shows through the lattice)
LUT_ASSET_KEY = "saturn_v_lut_v2_open_4k"
LUT_TARGET_HEIGHT_M = 120.0   # pad deck -> tip of the lightning mast (uniform scale: the model's own arm heights are already 0.369 / 0.553 / 0.741)
LUT_BODY_DX_M = -34.0         # tower body centre relative to the rocket axis (qa_v40_2 procedural tower: -32.5, storyboard F18: about -39)
LUT_BODY_DY_M = 1.5           # same plan-view offset as the procedural tower it replaces
LUT_METALLIC = 0.22           # Tripo's metallic-roughness map is a constant (metallic ~1.0, roughness 0.5): painted steel, not a mirror
LUT_VALUE_GAIN = 1.0          # brightness gain on the Tripo base colour (look-dev knob)
STORYBOARD_ARM_REL = (0.369, 0.553, 0.741)   # swing-arm heights / tower height measured on the storyboard F18


def _make_concrete_material() -> Any:
    mat = bpy.data.materials.new("Mat_S04_PadConcrete")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.24

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])

    n_macro = noise_texture(nt, pos, 0.055, 7.0, 0.68)
    n_micro = noise_texture(nt, pos, 0.62, 8.0, 0.65)
    streak_vec = nt.nodes.new("ShaderNodeVectorMath")
    streak_vec.operation = "MULTIPLY"
    streak_vec.inputs[1].default_value = (0.45, 0.45, 0.032)
    nt.links.new(pos, streak_vec.inputs[0])
    n_streak = noise_texture(nt, streak_vec.outputs["Vector"], 1.0, 6.0, 0.65)

    # Poured concrete panel seam lines (eliminates flat grey box look!)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.16
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    brick.inputs["Color2"].default_value = (0.86, 0.85, 0.82, 1.0)
    brick.inputs["Mortar"].default_value = (0.25, 0.23, 0.20, 1.0)
    nt.links.new(pos, brick.inputs["Vector"])

    base = ramp_texture(nt, n_macro.outputs["Fac"], (
        (0.18, (0.14, 0.135, 0.125)),
        (0.52, (0.28, 0.26, 0.235)),
        (0.84, (0.44, 0.40, 0.36)),
    ), "B_SPLINE")
    # Heavy industrial rust & soot drainage streaks down walls & around flame trench
    rust_mask = math_node(
        nt, "MULTIPLY",
        map_texture(nt, n_streak.outputs["Fac"], 0.42, 0.74),
        math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep.outputs["Z"], 1.0, 19.5)),
    )
    soot_mask = math_node(
        nt, "MULTIPLY",
        map_texture(nt, n_macro.outputs["Fac"], 0.50, 0.82),
        math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep.outputs["Z"], 0.0, 12.0)),
    )
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", rust_mask, 0.82), base, (0.26, 0.12, 0.045, 1.0))
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", soot_mask, 0.55), col, (0.045, 0.042, 0.040, 1.0))
    col = mix_colors(nt, "MULTIPLY", 0.45, col, brick.outputs["Color"])
    col = mix_colors(nt, "MULTIPLY", 0.30, col, n_micro.outputs["Color"])

    # Heavy architectural Ambient Occlusion darkening every buttress, ledge, & trench corner!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 5.5
    col = mix_colors(nt, "MULTIPLY", 0.72, col, ao.outputs["AO"])
    nt.links.new(col, bsdf.inputs["Base Color"])

    rough = math_node(nt, "ADD", 0.72, math_node(nt, "MULTIPLY", n_micro.outputs["Fac"], 0.24))
    nt.links.new(rough, bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.88
    bump.inputs["Distance"].default_value = 0.24
    nt.links.new(
        math_node(nt, "ADD",
                  math_node(nt, "MULTIPLY", n_macro.outputs["Fac"], 0.42),
                  math_node(nt, "ADD", math_node(nt, "MULTIPLY", n_micro.outputs["Fac"], 0.38),
                            math_node(nt, "MULTIPLY", brick.outputs["Fac"], 0.20))),
        bump.inputs["Height"],
    )
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_trench_scorch_material() -> Any:
    mat = bpy.data.materials.new("Mat_S04_FlameTrench")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.94
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n = noise_texture(nt, pos, 0.16, 6.0, 0.65)
    col = ramp_texture(nt, n.outputs["Fac"], (
        (0.20, (0.018, 0.015, 0.014)),
        (0.55, (0.065, 0.044, 0.028)),
        (0.85, (0.22, 0.12, 0.055)),
    ), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.12
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_lut_red_material() -> Any:
    mat = bpy.data.materials.new("Mat_S04_LUT_RedSteel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.38

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n = noise_texture(nt, pos, 0.25, 6.0, 0.6)
    col = ramp_texture(nt, n.outputs["Fac"], (
        (0.20, (0.42, 0.042, 0.016)),
        (0.55, (0.72, 0.088, 0.028)),
        (0.86, (0.90, 0.145, 0.042)),
    ), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(math_node(nt, "ADD", 0.44, math_node(nt, "MULTIPLY", n.outputs["Fac"], 0.16)), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_metal_material(name: str, color: tuple[float, float, float], roughness: float = 0.38, metallic: float = 0.78) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _bm_add_box(bm: Any, p0: Vector, p1: Vector, thickness: float) -> None:
    v = p1 - p0
    length = v.length
    if length < 1e-4:
        return
    mid = 0.5 * (p0 + p1)
    quat = v.normalized().to_track_quat("Z", "Y")
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((thickness, thickness, length, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _bm_add_plate(bm: Any, center: Vector, size_xyz: tuple[float, float, float]) -> None:
    mat = Matrix.Translation(center) @ Matrix.Diagonal((size_xyz[0], size_xyz[1], size_xyz[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _build_red_lut_tower(parent: Any, pad_x: float, pad_y: float, pad_z: float, saturn_x: float) -> list[Any]:
    mat_red = _make_lut_red_material()

    # Monumental Apollo LC-39A square-section red steel LUT matching Storyboard Frame 18 (broad 14.4m x 14.4m truss!)
    tx = saturn_x - 32.5
    ty = pad_y + 1.5
    half_w = 7.2
    half_d = 7.2
    num_levels = 17
    level_h = 5.8
    tower_h = num_levels * level_h

    bm = bmesh.new()

    def _corner(lvl_z: float, sx: int, sy: int) -> Vector:
        flare = 1.32 if lvl_z < 1.0 else (1.14 if lvl_z < level_h * 1.5 else 1.0)
        return Vector((tx + sx * half_w * flare, ty + sy * half_d * flare, pad_z + lvl_z))

    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for i in range(num_levels):
        z0 = i * level_h
        z1 = (i + 1) * level_h
        pts0 = [_corner(z0, sx, sy) for sx, sy in corners]
        pts1 = [_corner(z1, sx, sy) for sx, sy in corners]

        for k in range(4):
            _bm_add_box(bm, pts0[k], pts1[k], 1.24 if i < 2 else 0.98)

        for k in range(4):
            kn = (k + 1) % 4
            _bm_add_box(bm, pts1[k], pts1[kn], 0.68)
            _bm_add_box(bm, pts0[k], pts1[kn], 0.44)
            _bm_add_box(bm, pts0[kn], pts1[k], 0.44)

        _bm_add_plate(bm, Vector((tx, ty, pad_z + z1)), (half_w * 2.12, half_d * 2.12, 0.44))
        for k in range(4):
            kn = (k + 1) % 4
            _bm_add_box(bm, pts1[k] + Vector((0, 0, 1.15)), pts1[kn] + Vector((0, 0, 1.15)), 0.18)

    core_w = 2.8
    for sx, sy in corners:
        _bm_add_box(bm, Vector((tx + sx * core_w, ty + sy * core_w, pad_z)),
                    Vector((tx + sx * core_w, ty + sy * core_w, pad_z + tower_h)), 0.52)
    for i in range(0, num_levels, 2):
        zz = pad_z + (i + 1) * level_h
        _bm_add_plate(bm, Vector((tx, ty, zz)), (core_w * 2.3, core_w * 2.3, 0.34))

    top_z = pad_z + tower_h
    _bm_add_plate(bm, Vector((tx, ty, top_z + 0.5)), (half_w * 2.38, half_d * 2.38, 0.92))
    # Substantial LC-39A hammerhead crane machinery house on top deck!
    _bm_add_plate(bm, Vector((tx - 1.2, ty, top_z + 3.2)), (half_w * 1.45, half_d * 1.35, 4.4))
    _bm_add_plate(bm, Vector((tx + 2.5, ty, top_z + 5.8)), (half_w * 2.55, 2.8, 1.4))
    for k in range(4):
        kn = (k + 1) % 4
        p0 = Vector((tx + corners[k][0] * half_w * 1.16, ty + corners[k][1] * half_d * 1.16, top_z + 2.4))
        p1 = Vector((tx + corners[kn][0] * half_w * 1.16, ty + corners[kn][1] * half_d * 1.16, top_z + 2.4))
        _bm_add_box(bm, p0, p1, 0.26)
        _bm_add_box(bm, p0 - Vector((0, 0, 1.9)), p0, 0.26)

    mast_x = tx + 2.6
    _bm_add_box(bm, Vector((mast_x, ty, top_z)), Vector((mast_x, ty, top_z + 18.5)), 0.68)
    _bm_add_box(bm, Vector((mast_x, ty, top_z + 8.0)), Vector((mast_x, ty, top_z + 22.5)), 0.34)
    for sx in (-2.4, 2.4):
        _bm_add_box(bm, Vector((mast_x + sx, ty, top_z + 0.5)), Vector((mast_x, ty, top_z + 8.2)), 0.34)

    # 3 Heavy Boxed 3D Truss Swing Arms + Service Enclosures matching Frame 18 (lower, mid, upper!)
    for arm_z, rocket_r in ((36.5, 6.2), (62.5, 5.4), (87.5, 3.8)):
        z_abs = pad_z + arm_z
        x_start = tx + half_w
        x_end = saturn_x - rocket_r - 0.9
        arm_len = x_end - x_start
        bays = 5
        arm_h = 3.6
        arm_d = 2.6
        for dy in (-arm_d * 0.5, arm_d * 0.5):
            _bm_add_box(bm, Vector((x_start, ty + dy, z_abs)), Vector((x_end, ty + dy, z_abs)), 0.48)
            _bm_add_box(bm, Vector((x_start, ty + dy, z_abs + arm_h)), Vector((x_end, ty + dy, z_abs + arm_h)), 0.48)
            for b in range(bays):
                xa = x_start + arm_len * (b / bays)
                xb = x_start + arm_len * ((b + 1) / bays)
                _bm_add_box(bm, Vector((xa, ty + dy, z_abs)), Vector((xa, ty + dy, z_abs + arm_h)), 0.34)
                if b % 2 == 0:
                    _bm_add_box(bm, Vector((xa, ty + dy, z_abs)), Vector((xb, ty + dy, z_abs + arm_h)), 0.32)
                else:
                    _bm_add_box(bm, Vector((xa, ty + dy, z_abs + arm_h)), Vector((xb, ty + dy, z_abs)), 0.32)
            _bm_add_box(bm, Vector((x_end, ty + dy, z_abs)), Vector((x_end, ty + dy, z_abs + arm_h)), 0.38)
        # Top/bottom walkway floor + heavy umbilical hinge bracket & service head!
        _bm_add_plate(bm, Vector((0.5 * (x_start + x_end), ty, z_abs + 0.18)), (arm_len, arm_d * 1.05, 0.36))
        _bm_add_box(bm, Vector((x_start, ty - 1.1, z_abs - 5.2)), Vector((x_start + arm_len * 0.46, ty - 1.1, z_abs)), 0.42)
        _bm_add_box(bm, Vector((x_start, ty + 1.1, z_abs - 5.2)), Vector((x_start + arm_len * 0.46, ty + 1.1, z_abs)), 0.42)
        _bm_add_plate(bm, Vector((x_end + 0.6, ty, z_abs + arm_h * 0.5)), (1.6, arm_d * 1.35, arm_h * 1.25))

    mesh = bpy.data.meshes.new("S04_Red_LUT_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    lut_obj = bpy.data.objects.new("S04_Red_LUT_Tower", mesh)
    bpy.context.scene.collection.objects.link(lut_obj)
    lut_obj.data.materials.append(mat_red)
    lut_obj.parent = parent

    beacon = _make_lut_beacon(parent, (mast_x, ty, top_z + 22.8), 0.72)

    return [lut_obj, beacon]


def _make_lut_beacon(parent: Any, loc: tuple[float, float, float], radius: float) -> Any:
    """Small glowing red-orange beacon on the tip of the lightning mast (the storyboard F18 shows a bright point there)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=radius, location=loc)
    beacon = bpy.context.active_object
    beacon.name = "S04_LUT_Beacon"
    beacon.parent = parent
    mat_b = bpy.data.materials.new("Mat_S04_Beacon")
    mat_b.use_nodes = True
    bnt = mat_b.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bemit = bnt.nodes.new("ShaderNodeEmission")
    bemit.inputs["Color"].default_value = (1.0, 0.38, 0.14, 1.0)
    bemit.inputs["Strength"].default_value = 38.0
    bnt.links.new(bemit.outputs["Emission"], bout.inputs["Surface"])
    beacon.data.materials.append(mat_b)
    return beacon


def _world_points(meshes: list[Any]) -> np.ndarray:
    """World-space vertex positions (N x 3) of the given mesh objects."""
    chunks = []
    for m in meshes:
        n = len(m.data.vertices)
        if n == 0:
            continue
        co = np.empty(n * 3, dtype=np.float64)
        m.data.vertices.foreach_get("co", co)
        mw = np.array(m.matrix_world, dtype=np.float64)
        chunks.append(co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3])
    return np.vstack(chunks)


def _tune_lut_materials(meshes: list[Any]) -> None:
    """Painted steel: replace the constant metallic ~1.0 of the Tripo map by LUT_METALLIC (keeps the roughness map and the colour)."""
    seen: set[str] = set()
    for m in meshes:
        for slot in m.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.name in seen:
                continue
            seen.add(mat.name)
            nt = mat.node_tree
            for node in list(nt.nodes):
                if node.type != "BSDF_PRINCIPLED":
                    continue
                met = node.inputs["Metallic"]
                for lk in list(met.links):
                    nt.links.remove(lk)
                met.default_value = LUT_METALLIC
                if abs(LUT_VALUE_GAIN - 1.0) > 1e-4:
                    base = node.inputs["Base Color"]
                    if base.links:
                        src = base.links[0].from_socket
                        hsv = nt.nodes.new("ShaderNodeHueSaturation")
                        hsv.inputs["Value"].default_value = LUT_VALUE_GAIN
                        nt.links.new(src, hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], base)


def _lut_metrics(meshes: list[Any], saturn_x: float, tx: float, ty: float) -> dict[str, Any]:
    """Height and swing-arm heights of the placed tower (world space). Arms = vertices that stick out of the rocket-side face of the body."""
    pts = _world_points(meshes)
    z_base = float(pts[:, 2].min())
    z_top = float(pts[:, 2].max())
    height = z_top - z_base
    body = pts[(pts[:, 2] >= z_base + 0.10 * height) & (pts[:, 2] <= z_base + 0.30 * height)]
    face_x = float(np.percentile(body[:, 0], 99))
    arm = pts[(pts[:, 0] > face_x + 0.03 * height) & (pts[:, 2] > z_base + 0.20 * height)]
    arms: list[dict[str, float]] = []
    if len(arm):
        zs = np.sort(arm[:, 2])
        cuts = np.where(np.diff(zs) > 0.03 * height)[0]
        edges = [0] + [int(c) + 1 for c in cuts] + [len(zs)]
        for a, b in zip(edges[:-1], edges[1:]):
            lo, hi = float(zs[a]), float(zs[b - 1])
            sel = arm[(arm[:, 2] >= lo) & (arm[:, 2] <= hi)]
            tip_x = float(sel[:, 0].max())
            arms.append({
                "z_min_rel": round((lo - z_base) / height, 4),
                "z_mid_rel": round((0.5 * (lo + hi) - z_base) / height, 4),
                "z_max_rel": round((hi - z_base) / height, 4),
                "z_mid_above_pad_m": round(0.5 * (lo + hi) - z_base, 2),
                "tip_x": round(tip_x, 2),
                "tip_to_rocket_axis_m": round(saturn_x - tip_x, 2),
            })
    foot = pts[pts[:, 2] < z_base + 0.05 * height]
    return {
        "asset": "prop_saturn_v_lut_v2_open_4k.glb",
        "height_m": round(height, 2),
        "base_z": round(z_base, 3),
        "top_z": round(z_top, 3),
        "body_centre_xy": [round(tx, 2), round(ty, 2)],
        "body_face_x": round(face_x, 2),
        "body_width_x_m": round(float(np.percentile(body[:, 0], 99) - np.percentile(body[:, 0], 1)), 2),
        "base_footprint_x": [round(float(foot[:, 0].min()), 2), round(float(foot[:, 0].max()), 2)],
        "base_footprint_y": [round(float(foot[:, 1].min()), 2), round(float(foot[:, 1].max()), 2)],
        "arms": arms,
        "arms_storyboard_rel": list(STORYBOARD_ARM_REL),
        "triangles": int(sum(len(m.data.polygons) for m in meshes)),
    }


def _build_tripo_lut_tower(parent: Any, pad_x: float, pad_y: float, pad_z: float, saturn_x: float, tripo_dir: Path | None) -> tuple[list[Any], dict[str, Any]]:
    """Frame 18 red launch umbilical tower from the Tripo v2 "open" GLB.

    After the glTF import the tower stands on +Z with its three swing arms along +Y. The model is scaled uniformly to LUT_TARGET_HEIGHT_M
    (its arms already sit at 0.369 / 0.553 / 0.741 of the height, like the storyboard), turned -90 deg about Z so the arms point to +X
    (the rocket), and placed so that the centre of the tower body (not of the bounding box, which includes the arms) is at
    (saturn_x + LUT_BODY_DX_M, pad_y + LUT_BODY_DY_M) with the feet on the pad deck.
    """
    info = load_tripo_asset(
        LUT_ASSET_KEY, name="S04_Tripo_LUT", target_height=LUT_TARGET_HEIGHT_M,
        ground_z=True, center_xy=False, tripo_dir=tripo_dir,
    )
    root, meshes = info["root"], info["meshes"]
    bpy.context.view_layer.update()
    pts = _world_points(meshes)
    z0 = float(pts[:, 2].min())
    height = float(pts[:, 2].max()) - z0
    body = pts[(pts[:, 2] >= z0 + 0.10 * height) & (pts[:, 2] <= z0 + 0.30 * height)]
    bx = 0.5 * (float(np.percentile(body[:, 0], 1)) + float(np.percentile(body[:, 0], 99)))
    by = 0.5 * (float(np.percentile(body[:, 1], 1)) + float(np.percentile(body[:, 1], 99)))
    tx = saturn_x + LUT_BODY_DX_M
    ty = pad_y + LUT_BODY_DY_M
    root.rotation_euler = (0.0, 0.0, math.radians(-90.0))      # (x, y) -> (y, -x): arms +Y -> +X
    root.location = (tx - by, ty + bx, pad_z - z0)
    root.parent = parent
    bpy.context.view_layer.update()
    _tune_lut_materials(meshes)
    pts = _world_points(meshes)
    tip = pts[pts[:, 2] > float(pts[:, 2].max()) - 0.005 * height]
    beacon = _make_lut_beacon(parent, (float(tip[:, 0].mean()), float(tip[:, 1].mean()), float(pts[:, 2].max()) + 0.30), 0.55)
    lut_info = _lut_metrics(meshes, saturn_x, tx, ty)
    print(
        f"[S04 LUT] tripo open tower: height={lut_info['height_m']:.1f}m body_centre=({tx:.1f},{ty:.1f}) "
        f"arms_rel={[a['z_mid_rel'] for a in lut_info['arms']]} (storyboard {list(STORYBOARD_ARM_REL)}) tris={lut_info['triangles']}",
        flush=True,
    )
    return [root] + list(meshes) + [beacon], lut_info


def _build_concrete_pad_structure(parent: Any, ox: float, oy: float, pad_z: float, tripo_dir: Path | None) -> list[Any]:
    objs: list[Any] = []
    mat_conc = _make_concrete_material()
    mat_trench = _make_trench_scorch_material()
    mat_pipe = _make_metal_material("Mat_S04_PadPipe", (0.54, 0.55, 0.58), roughness=0.40, metallic=0.74)
    mat_rail = _make_metal_material("Mat_S04_HandrailYellow", (0.86, 0.68, 0.22), roughness=0.45, metallic=0.22)

    def _box(name: str, loc: tuple[float, float, float], size: tuple[float, float, float], mat: Any, rot_deg: tuple[float, float, float] = (0, 0, 0)) -> Any:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = size
        o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(mat)
        o.parent = parent
        objs.append(o)
        return o

    pad_cx = ox - 12.0
    trench_cx = ox - 1.5
    trench_half_w = 16.5

    # Thick stepped upper concrete deck
    _box("Pad_DeckTop", (pad_cx, oy, pad_z - 1.6), (118.0, 60.0, 3.2), mat_conc)
    _box("Pad_DeckLip", (pad_cx, oy - 30.2, pad_z - 1.0), (119.5, 1.8, 2.0), mat_conc)

    # Massive left & right retaining walls flanking the monumental central flame trench!
    pier_h = pad_z - 3.2
    _box("Pad_Pier_Left", (trench_cx - trench_half_w - 25.0, oy, pier_h * 0.5), (50.0, 56.0, pier_h), mat_conc)
    _box("Pad_Pier_Right", (trench_cx + trench_half_w + 20.0, oy, pier_h * 0.5), (40.0, 56.0, pier_h), mat_conc)

    # Deep darkened flame trench cavity + angled battered trapezoidal cheeks (matching Frame 18 silhouette!)
    _box("Pad_Trench_Back", (trench_cx, oy + 12.0, pier_h * 0.5), (trench_half_w * 2.4, 22.0, pier_h), mat_trench)
    _box("Pad_Trench_Floor", (trench_cx, oy - 8.0, 1.0), (trench_half_w * 2.4, 52.0, 2.0), mat_trench)
    _box("Pad_Trench_CheekL", (trench_cx - trench_half_w + 2.4, oy - 16.0, pier_h * 0.52), (5.5, 40.0, pier_h * 1.12), mat_conc, rot_deg=(0, 22.0, 0))
    _box("Pad_Trench_CheekR", (trench_cx + trench_half_w - 2.4, oy - 16.0, pier_h * 0.52), (5.5, 40.0, pier_h * 1.12), mat_conc, rot_deg=(0, -22.0, 0))

    # Sloped concrete side wings melting into grassy coastal dunes
    _box("Pad_Ramp_Left", (pad_cx - 67.0, oy, pad_z * 0.44), (26.0, 46.0, pad_z * 0.96), mat_conc, rot_deg=(0, -32.0, 0))
    _box("Pad_Ramp_Right", (pad_cx + 67.0, oy, pad_z * 0.44), (26.0, 46.0, pad_z * 0.96), mat_conc, rot_deg=(0, 32.0, 0))

    # Front concrete ribs, access stairway & thick cryogenic pipes (Frame 18 industrial richness!)
    front_y = oy - 28.4
    for bx in (-48.0, -36.0, -24.0, 24.0, 36.0, 48.0):
        _box(f"Pad_Buttress_{int(bx)}", (pad_cx + bx, front_y - 0.9, pier_h * 0.5), (1.8, 2.4, pier_h), mat_conc)

    # Cryogenic plumbing runs on left & right concrete faces
    _box("Pad_Pipe_L_H", (pad_cx - 38.0, front_y - 1.8, pad_z - 4.4), (30.0, 1.35, 1.35), mat_pipe)
    _box("Pad_Pipe_L_V", (pad_cx - 52.5, front_y - 1.8, pad_z * 0.42), (1.35, 1.35, pad_z * 0.72), mat_pipe)
    _box("Pad_Pipe_L_Lo", (pad_cx - 36.0, front_y - 1.8, pad_z * 0.34), (16.0, 1.1, 1.1), mat_pipe)
    _box("Pad_Pipe_R_H", (pad_cx + 34.0, front_y - 1.8, pad_z - 4.8), (22.0, 1.15, 1.15), mat_pipe)
    _box("Pad_Pipe_R_V", (pad_cx + 44.5, front_y - 1.8, pad_z * 0.42), (1.15, 1.15, pad_z * 0.70), mat_pipe)

    # Clean recessed industrial bulkhead alcove on left concrete face (deleted stray slanted board Pad_Stairs_L!)
    _box("Pad_Alcove_L", (pad_cx - 32.0, front_y - 0.8, pad_z * 0.36), (11.0, 1.8, 7.0), mat_trench)
    _box("Pad_Alcove_R", (pad_cx + 34.0, front_y - 0.8, pad_z * 0.36), (11.0, 1.8, 7.0), mat_trench)

    # Yellow safety handrail along upper pad edge
    _box("Pad_Rail_Top", (pad_cx, front_y - 0.5, pad_z + 1.5), (118.0, 0.24, 0.24), mat_rail)
    _box("Pad_Rail_Mid", (pad_cx, front_y - 0.5, pad_z + 0.78), (118.0, 0.18, 0.18), mat_rail)
    for rx in range(-58, 60, 6):
        _box(f"Pad_RailPost_{rx}", (pad_cx + float(rx), front_y - 0.5, pad_z + 0.76), (0.20, 0.20, 1.55), mat_rail)

    # Utility sheds on left deck
    _box("Pad_UtilityBox_L", (pad_cx - 46.0, oy - 16.0, pad_z + 2.2), (7.5, 5.2, 4.4), mat_pipe)

    # 4 Hold-Down Clamps tucked cleanly beside Saturn V skirt (4.2m height -> F-1 engine bells & 4 delta fins 100% VISIBLE!)
    for i in range(4):
        ang = i * (math.pi * 0.5) + math.pi * 0.25
        cl = load_tripo_asset("holddown_clamp", name=f"Pad_Clamp_{i}", target_height=4.2, tripo_dir=tripo_dir)
        cl["root"].parent = parent
        cl["root"].location = (ox + math.cos(ang) * 9.8, oy + math.sin(ang) * 9.8, pad_z)
        cl["root"].rotation_euler = (0.0, 0.0, ang + math.pi)
        objs.append(cl["root"])

    # 4 Outer Perimeter Floodlight Masts placed strictly on left & right outer flanks (NEVER blocking Saturn V F-1 bells or fins!)
    mat_lamp = bpy.data.materials.new("Mat_S04_MastLamp")
    mat_lamp.use_nodes = True
    lnt = mat_lamp.node_tree
    lnt.nodes.clear()
    lout = lnt.nodes.new("ShaderNodeOutputMaterial")
    lemit = lnt.nodes.new("ShaderNodeEmission")
    lemit.inputs["Color"].default_value = (1.0, 0.86, 0.56, 1.0)
    lemit.inputs["Strength"].default_value = 0.0
    lnt.links.new(lemit.outputs["Emission"], lout.inputs["Surface"])
    # Ramp floodlight glow up cleanly AFTER f=348 so ZERO stray white dots bleed through the f=344 paper dissolve!
    for kf_f, kf_v in ((1, 0.0), (348, 0.0), (364, 14.0), (432, 14.0)):
        lemit.inputs["Strength"].default_value = kf_v
        lemit.inputs["Strength"].keyframe_insert("default_value", frame=kf_f)

    mast_coords = (
        (pad_cx - 56.0, front_y + 1.0, 20.0),
        (pad_cx - 43.0, front_y + 1.0, 15.0),
        (pad_cx + 38.0, front_y + 1.0, 15.0),
        (pad_cx + 55.0, front_y + 1.0, 21.0),
    )
    for idx, (mx, my, mh) in enumerate(mast_coords):
        _box(f"Pad_Mast_{idx}", (mx, my, pad_z + mh * 0.5), (0.44, 0.44, mh), mat_pipe)
        _box(f"Pad_MastBar_{idx}", (mx, my, pad_z + mh), (2.4, 0.45, 0.45), mat_pipe)
        _box(f"Pad_MastGlow_{idx}", (mx, my - 0.35, pad_z + mh), (2.1, 0.35, 0.55), mat_lamp)

    return objs


def _make_saturn_aerospace_materials() -> dict[str, Any]:
    """Precision aerospace PBR materials for the 1:1 F17-matched 110.54m Saturn V."""
    # 1. Sunlit Aerospace White Aluminum Hull (panel seams + subtle rivet sheen + gentle AO!)
    mat_w = bpy.data.materials.new("Mat_S04_SaturnV_White")
    mat_w.use_nodes = True
    nt = mat_w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22
        bsdf.inputs["Coat Roughness"].default_value = 0.26
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n_p = noise_texture(nt, pos, 0.45, 7.0, 0.65)
    n_grime = noise_texture(nt, pos, 0.14, 6.0, 0.62)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.36
    brick.inputs["Mortar Size"].default_value = 0.020
    brick.inputs["Mortar Smooth"].default_value = 0.18
    brick.inputs["Color1"].default_value = (0.94, 0.93, 0.91, 1.0)
    brick.inputs["Color2"].default_value = (0.82, 0.815, 0.80, 1.0)
    brick.inputs["Mortar"].default_value = (0.28, 0.29, 0.31, 1.0)
    nt.links.new(pos, brick.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 4.6
    col_w = mix_colors(nt, "MULTIPLY", 0.56, brick.outputs["Color"], ao.outputs["AO"])
    col_w = mix_colors(nt, "MULTIPLY", 0.24, col_w, mix_colors(nt, "MIX", n_grime.outputs["Fac"], (0.80, 0.78, 0.76, 1.0), (1.0, 1.0, 1.0, 1.0)))
    nt.links.new(col_w, bsdf.inputs["Base Color"])
    nt.links.new(math_node(nt, "ADD", 0.26, math_node(nt, "MULTIPLY", n_p.outputs["Fac"], 0.24)), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(math_node(nt, "ADD", math_node(nt, "MULTIPLY", brick.outputs["Fac"], 0.65), math_node(nt, "MULTIPLY", n_p.outputs["Fac"], 0.35)), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. Iconic Deep Matte Carbon-Black NASA Roll Pattern Paint
    mat_b = bpy.data.materials.new("Mat_S04_SaturnV_Black")
    mat_b.use_nodes = True
    ntb = mat_b.node_tree
    ntb.nodes.clear()
    outb = ntb.nodes.new("ShaderNodeOutputMaterial")
    bsdfb = ntb.nodes.new("ShaderNodeBsdfPrincipled")
    bsdfb.inputs["Base Color"].default_value = (0.016, 0.018, 0.022, 1.0)
    bsdfb.inputs["Metallic"].default_value = 0.12
    bsdfb.inputs["Roughness"].default_value = 0.42
    bsdfb.inputs["Specular IOR Level"].default_value = 0.40
    ntb.links.new(bsdfb.outputs["BSDF"], outb.inputs["Surface"])

    # 3. Brushed Titanium / Silver Service Module & Interstage Metal
    mat_m = _make_metal_material("Mat_S04_SaturnV_Metal", (0.58, 0.60, 0.64), roughness=0.30, metallic=0.88)
    # 4. Dark Heat-Tempered F-1 Engine Nozzle Gunmetal
    mat_e = _make_metal_material("Mat_S04_SaturnV_Engine", (0.14, 0.135, 0.13), roughness=0.38, metallic=0.85)
    # 5. Subtle NASA Red Accent Band
    mat_r = _make_metal_material("Mat_S04_SaturnV_Red", (0.72, 0.08, 0.05), roughness=0.36, metallic=0.10)
    return {"white": mat_w, "black": mat_b, "metal": mat_m, "engine": mat_e, "red": mat_r}


def _load_trimmed_saturn_v(parent: Any, ox: float, oy: float, pad_z: float, tripo_dir: Path | None) -> dict[str, Any]:
    """Build a razor-sharp, precision-engineered 110.54m NASA Apollo Saturn V matching Frame 17 Blueprint
    station-by-station (STA 0.0 -> S-IC vertical black roll columns + 3D wedge fins + 5 F-1 bells ->
    S-IC/S-II black interstage -> S-II collar -> S-II/S-IVB black tapered frustum -> S-IVB + black IU ->
    SLA cone -> metallic Service Module -> Command Module -> 4-strut LES lattice tower & needle spire!).
    """
    mats = _make_saturn_aerospace_materials()
    H = SATURN_V_HEIGHT  # 110.54m

    root = bpy.data.objects.new("S04_SaturnV_Hero", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (ox, oy, pad_z)
    root.parent = parent

    bm = bmesh.new()
    # Material slot indices: 0=white, 1=black, 2=metal, 3=engine, 4=red

    def _add_frustum(
        z0: float,
        z1: float,
        r0: float,
        r1: float,
        mat_idx: int,
        segs: int = 48,
        pattern: str = "solid",
    ) -> None:
        ring0 = [bm.verts.new(Vector((r0 * math.cos(2 * math.pi * i / segs), r0 * math.sin(2 * math.pi * i / segs), z0))) for i in range(segs)]
        ring1 = [bm.verts.new(Vector((r1 * math.cos(2 * math.pi * i / segs), r1 * math.sin(2 * math.pi * i / segs), z1))) for i in range(segs)]
        for i in range(segs):
            inext = (i + 1) % segs
            f = bm.faces.new((ring0[i], ring0[inext], ring1[inext], ring1[i]))
            f.smooth = True
            ang = 2 * math.pi * (i + 0.5) / segs
            cx = math.cos(ang)
            if pattern == "sic_columns":
                # EXACT F17 Blueprint S-IC twin bold vertical black columns (z=10.2..27.6m):
                # White center column |cx| < 0.24, TWO BOLD BLACK COLUMNS 0.24 <= |cx| <= 0.78!
                f.material_index = 1 if (0.24 <= abs(cx) <= 0.78) else 0
            elif pattern == "sii_checker":
                # EXACT F17 Blueprint S-II vertical checkerboard roll band (z=52.0..61.5m):
                # Measured ASCII slice: | ###.   ######     ### # |
                # Center black column |cx| < 0.30 + outer black columns |cx| > 0.76, crisp white in between!
                f.material_index = 1 if (abs(cx) < 0.30 or abs(cx) > 0.76) else 0
            else:
                f.material_index = mat_idx

    def _add_ring_collar(z_mid: float, r_in: float, r_out: float, h_band: float, mat_idx: int, segs: int = 48) -> None:
        _add_frustum(z_mid - h_band * 0.5, z_mid + h_band * 0.5, r_out, r_out, mat_idx, segs=segs)
        for zc, flip in ((z_mid - h_band * 0.5, True), (z_mid + h_band * 0.5, False)):
            ri = [bm.verts.new(Vector((r_in * math.cos(2 * math.pi * i / segs), r_in * math.sin(2 * math.pi * i / segs), zc))) for i in range(segs)]
            ro = [bm.verts.new(Vector((r_out * math.cos(2 * math.pi * i / segs), r_out * math.sin(2 * math.pi * i / segs), zc))) for i in range(segs)]
            for i in range(segs):
                inext = (i + 1) % segs
                verts = (ro[i], ri[i], ri[inext], ro[inext]) if flip else (ri[i], ro[i], ro[inext], ri[inext])
                f = bm.faces.new(verts)
                f.material_index = mat_idx

    # --- 1. 5 Monumental Sculpted F-1 Engine Bells + Turbopump Exhaust Rings (Z = 0.0 .. 4.6m) ---
    bell_offsets = ((0.0, 0.0), (3.95, 0.0), (-3.95, 0.0), (0.0, 3.95), (0.0, -3.95))
    for bx, by in bell_offsets:
        segs_e = 28
        prof = ((0.0, 2.08), (0.7, 1.92), (1.6, 1.62), (2.7, 1.24), (3.7, 0.88), (4.6, 1.05))
        rings = []
        for zp, rp in prof:
            rings.append([bm.verts.new(Vector((bx + rp * math.cos(2 * math.pi * i / segs_e), by + rp * math.sin(2 * math.pi * i / segs_e), zp))) for i in range(segs_e)])
        for k in range(len(rings) - 1):
            for i in range(segs_e):
                inext = (i + 1) % segs_e
                f = bm.faces.new((rings[k][i], rings[k][inext], rings[k + 1][inext], rings[k + 1][i]))
                f.smooth = True
                f.material_index = 3
        # Distinct circumferential turbopump exhaust manifold band around each F-1 nozzle!
        _add_ring_collar(1.55, 1.55, 1.76, 0.32, 2, segs=24) if (bx == 0.0 and by == 0.0) else None

    # --- 2. S-IC Stage (Continuous bold twin black vertical columns straight down to fin roots — ZERO broken 'i' gap!) ---
    _add_frustum(4.2, 6.2, 5.14, 5.06, 1)                           # Dark black lower thrust skirt (z=0.04..0.056)
    _add_frustum(6.2, 27.6, 5.06, 5.03, 0, pattern="sic_columns")   # Continuous twin bold black S-IC columns (ZERO white break!)
    _add_frustum(27.6, 52.0, 5.03, 5.03, 0)                      # Pure crisp white upper S-IC + lower S-II (z=0.25..0.47!)
    _add_ring_collar(42.0, 5.03, 5.14, 0.42, 0)                  # Subtle white stage-separation structural ring
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        mat_t = Matrix.Translation((ca * 5.08, sa * 5.08, 28.0)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.52, 0.62, 42.0, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_t)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    # 4 Monumental 3D Aerodynamic Beveled Wedge Delta Fins + Engine Fairing Shrouds (matching real Apollo Saturn V!)
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(ang_deg)
        rot_m = Matrix.Rotation(a, 4, "Z")
        pod_m = rot_m @ Matrix.Translation((5.65, 0.0, 8.2)) @ Matrix.Diagonal((2.35, 2.05, 8.6, 1.0))
        ret_p = bmesh.ops.create_cube(bm, size=1.0, matrix=pod_m)
        for v in ret_p["verts"]:
            for f in v.link_faces:
                f.material_index = 0 if (v.co.z > 8.6) else 1
        pts_l = [
            Vector((5.10, -0.92, 4.1)), Vector((10.10, -0.16, 4.4)),
            Vector((10.10, -0.16, 6.8)), Vector((5.10, -0.76, 14.2)),
        ]
        pts_r = [
            Vector((5.10, +0.92, 4.1)), Vector((10.10, +0.16, 4.4)),
            Vector((10.10, +0.16, 6.8)), Vector((5.10, +0.76, 14.2)),
        ]
        vl = [bm.verts.new(rot_m @ p) for p in pts_l]
        vr = [bm.verts.new(rot_m @ p) for p in pts_r]
        for f in (
            bm.faces.new((vl[0], vl[1], vl[2], vl[3])),
            bm.faces.new((vr[3], vr[2], vr[1], vr[0])),
            bm.faces.new((vl[0], vr[0], vr[1], vl[1])),
            bm.faces.new((vl[1], vr[1], vr[2], vl[2])),
            bm.faces.new((vl[2], vr[2], vr[3], vl[3])),
        ):
            f.material_index = 1

    # --- 3. EXACT F17 S-II Vertical Checkerboard Roll Band (Z = 52.0 .. 61.5m, z=0.47..0.56!) ---
    _add_frustum(52.0, 61.5, 5.05, 5.05, 0, pattern="sii_checker")
    _add_ring_collar(52.1, 5.03, 5.16, 0.35, 1)
    _add_ring_collar(61.4, 5.03, 5.16, 0.35, 1)

    # --- 4. Pure White S-II Upper Tank (Z = 61.5 .. 76.0m, z=0.56..0.69) ---
    _add_frustum(61.5, 76.0, 5.03, 5.03, 0)
    _add_ring_collar(69.0, 5.03, 5.14, 0.30, 0)

    # --- 5. EXACT F17 Solid Matte-Black Tapered Interstage Frustum (Z = 76.0 .. 82.8m, z=0.69..0.75!) ---
    _add_frustum(76.0, 82.8, 5.03, 3.45, 1)
    _add_ring_collar(82.7, 3.42, 3.55, 0.35, 1)

    # --- 6. Pure White S-IVB + SLA Adapter (Z = 82.8 .. 92.2m, z=0.75..0.835) ---
    _add_frustum(82.8, 87.5, 3.45, 3.45, 0)
    _add_frustum(87.5, 92.2, 3.45, 2.40, 0)

    # --- 7. EXACT F17 Dark IU / Service Module Band (Z = 92.2 .. 96.6m, z=0.835..0.875!) ---
    _add_frustum(92.2, 96.6, 2.40, 1.98, 1)
    _add_ring_collar(96.5, 1.94, 2.04, 0.25, 2)

    # --- 8. Apollo Command Module White Cone (Z = 96.6 .. 104.2m) + LES Lattice Tower & Spire (Z = 104.2 .. 110.54m) ---
    _add_frustum(96.6, 100.5, 1.98, 1.96, 2)
    _add_frustum(100.5, 104.2, 1.96, 0.48, 0)
    for i in range(4):
        a = i * (math.pi * 0.5) + math.pi * 0.25
        p0 = Vector((math.cos(a) * 1.10, math.sin(a) * 1.10, 102.6))
        p1 = Vector((math.cos(a) * 0.38, math.sin(a) * 0.38, 106.2))
        v_s = p1 - p0
        q_s = v_s.normalized().to_track_quat("Z", "Y")
        ms = Matrix.Translation(0.5 * (p0 + p1)) @ q_s.to_matrix().to_4x4() @ Matrix.Diagonal((0.14, 0.14, v_s.length, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=ms)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 2
    _add_frustum(105.8, 109.2, 0.40, 0.32, 0)
    _add_frustum(109.2, H, 0.32, 0.04, 0)

    mesh = bpy.data.meshes.new("S04_SaturnV_Precision_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    sat_obj = bpy.data.objects.new("S04_SaturnV_Body", mesh)
    bpy.context.scene.collection.objects.link(sat_obj)
    for m_key in ("white", "black", "metal", "engine", "red"):
        sat_obj.data.materials.append(mats[m_key])
    # Heroic Storyboard F18 diameter (~5.8% screen width vs skinny 4%, keeping exact 110.54m Z height & 0.00px match-cut!)
    sat_obj.scale = (1.30, 1.30, 1.0)
    sat_obj.parent = root

    bpy.context.view_layer.update()
    zs3 = [(sat_obj.matrix_world @ v.co).z for v in sat_obj.data.vertices]
    print(f"[S04 SATURN V] Precision 1:1 Blueprint Rocket world Z=[{min(zs3):.2f}, {max(zs3):.2f}] (H={max(zs3)-min(zs3):.2f}m)", flush=True)
    return {"root": root, "meshes": [sat_obj]}


def _dune_height(lx: float, ly: float) -> float:
    """Analytical coastal cape terrain height function tuned for Storyboard Frame 18 (Pass 17 Overhaul):
    - Continuous rolling sunlit coastal dunes sweeping cleanly across foreground & left midground (ly < +165)
    - Graceful sandy coastal beach curving naturally into the morning ocean beyond ly > +145 (left) and ly > +80 (right)
    - Sculpted continuous horizon-connected Cape Canaveral VAB Peninsula on far-left (with graded concrete apron + undulating 14-26m ridges!)
    - Sculpted multi-tiered coastal bluff headland & distant barrier island spit on far-right (ZERO flat oval pancakes!)
    """
    z = -6.0
    # 1. Broad continuous foreground coastal cape & rolling golden-green dunes
    if ly < 220.0:
        shore_y = 148.0 - 0.16 * max(-280.0, min(280.0, lx)) + 32.0 * math.sin(lx * 0.008)
        u_shore = max(0.0, min(1.0, (shore_y - ly) / 95.0))
        u_s = u_shore * u_shore * (3.0 - 2.0 * u_shore)
        flank_l = math.exp(-((lx + 150.0) / 88.0) ** 2) * math.exp(-((ly + 82.0) / 92.0) ** 2) * 8.2
        flank_r = math.exp(-((lx - 128.0) / 76.0) ** 2) * math.exp(-((ly + 88.0) / 88.0) ** 2) * 8.6
        dune = (math.sin(lx * 0.044) * math.cos(ly * 0.050) + 0.65 * math.sin(lx * 0.088 - ly * 0.070)) * 2.5
        trench_dip = math.exp(-((lx + 4.0) / 62.0) ** 2) * math.exp(-((ly + 65.0) / 62.0) ** 2) * 4.8
        h_plain = -3.8 + u_s * (10.8 + flank_l + flank_r + dune - trench_dip)
        z = max(z, h_plain)

    # 2. Far-left continuous Florida Cape Canaveral low coastal dunes & VAB Peninsula (matches Storyboard F18!)
    if lx < -100.0 and ly > 360.0:
        coast_x_l = -255.0 + 62.0 * math.sin((ly - 600.0) * 0.0046) + 28.0 * math.cos(ly * 0.012)
        u_inland = max(0.0, min(1.0, (coast_x_l - lx) / 180.0))
        u_yband = max(0.0, min(1.0, (ly - 440.0) / 220.0)) * max(0.0, min(1.0, (1650.0 - ly) / 340.0))
        u_pen = u_inland * u_yband
        u_ps = u_pen * u_pen * (3.0 - 2.0 * u_pen)
        if u_ps > 0.001:
            # Sunlit sculpted Florida Cape Canaveral coastal dune ridges & sandy headlands (8-16m)
            ridge_l = (
                6.2
                + 5.0 * math.sin(lx * 0.011 + ly * 0.008) * math.cos(lx * 0.007 - ly * 0.011)
                + 3.0 * math.sin(lx * 0.024 - ly * 0.018)
            )
            h_pen = -3.4 + u_ps * (7.5 + max(0.0, ridge_l))
            # Level a crisp graded concrete industrial apron around VAB complex (-445, 820)
            d_vab = math.hypot((lx + 445.0) / 138.0, (ly - 820.0) / 115.0)
            if d_vab < 1.35:
                f_apron = max(0.0, min(1.0, (1.35 - d_vab) / 0.55))
                f_as = f_apron * f_apron * (3.0 - 2.0 * f_apron)
                h_pen = h_pen * (1.0 - f_as) + 4.8 * f_as
            z = max(z, h_pen)

    # 3. Far-right sweeping golden Florida coastal dune headland & sandy barrier spit (matches Storyboard F18!)
    if lx > 100.0 and ly > 260.0:
        coast_x_r = 210.0 - 48.0 * math.sin((ly - 420.0) * 0.0055) + 26.0 * math.sin(ly * 0.014)
        u_in_r = max(0.0, min(1.0, (lx - coast_x_r) / 180.0))
        u_yr = max(0.0, min(1.0, (ly - 340.0) / 170.0)) * max(0.0, min(1.0, (1280.0 - ly) / 280.0))
        u_hd = u_in_r * u_yr
        u_hs = u_hd * u_hd * (3.0 - 2.0 * u_hd)
        if u_hs > 0.001:
            ridge_r = (
                7.2
                + 6.4 * math.sin(lx * 0.012 - ly * 0.009) * math.cos(lx * 0.008 + ly * 0.012)
                + 3.2 * math.cos(lx * 0.026 + ly * 0.020)
            )
            h_hd = -3.4 + u_hs * (9.2 + max(0.0, ridge_r))
            z = max(z, h_hd)

    # 3b. Distant secondary outer Atlantic barrier island ridge (deep horizon coastal layering!)
    if lx > 220.0 and ly > 1180.0:
        d_bar = math.hypot((lx - 740.0) / 480.0, (ly - 1520.0) / 195.0)
        if d_bar < 1.25:
            u_b = max(0.0, 1.0 - d_bar / 1.25)
            u_bs = u_b * u_b * (3.0 - 2.0 * u_b)
            z = max(z, -3.5 + u_bs * (16.5 + 4.5 * math.sin(lx * 0.014 + ly * 0.012)))

    # 4. Concrete pad apron
    d_pad = math.hypot((lx + 12.0) / 82.0, ly / 46.0)
    if d_pad < 1.0:
        z = max(z, 0.8)
    return z


def _add_distant_coastal_forest(parent: Any, ox: float, oy: float) -> list[Any]:
    """Scatter low, wind-swept Florida Cape Canaveral palmetto scrub & coastal dune-bush hummocks across
    distant barrier spits & dune headlands (authentic Storyboard F18 Florida scrub — ZERO Nordic pine forest!).
    """
    bm = bmesh.new()
    # Low organic Florida saw-palmetto & sea-grape coastal scrub bush cluster (height ~2.4m, wide windswept fronds!)
    for bi in range(14):
        ang = bi * (2.0 * math.pi / 14.0) + (bi % 3) * 0.22
        rad = 2.6 + (bi % 4) * 0.85
        h = 1.6 + (bi % 3) * 0.65
        w = 0.65
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa * w, ca * w
        v0 = bm.verts.new(Vector((-px * 0.4, -py * 0.4, 0.0)))
        v1 = bm.verts.new(Vector((px * 0.4, py * 0.4, 0.0)))
        v2 = bm.verts.new(Vector((ca * rad * 0.55 - px, sa * rad * 0.55 - py, h * 0.82)))
        v3 = bm.verts.new(Vector((ca * rad * 0.55 + px, sa * rad * 0.55 + py, h * 0.82)))
        v4 = bm.verts.new(Vector((ca * rad, sa * rad, h * 0.35)))
        bm.faces.new((v0, v1, v3, v2))
        bm.faces.new((v2, v3, v4))
    m_tree = bpy.data.meshes.new("S04_CoastalTree_Mesh")
    bm.to_mesh(m_tree)
    bm.free()
    tree_proto = bpy.data.objects.new("S04_CoastalScrubTree", m_tree)
    bpy.context.scene.collection.objects.link(tree_proto)
    set_smooth_shading(tree_proto, True)
    tree_proto.location = (ox, oy, -120.0)
    tree_proto.parent = parent
    tree_proto.hide_render = True

    mat_t = bpy.data.materials.new("Mat_S04_CoastalForest")
    mat_t.use_nodes = True
    nt = mat_t.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n_var = noise_texture(nt, pos, 0.016, 6.0, 0.68)
    # Authentic warm golden-olive Florida coastal dune scrub & saw-palmetto palette matching Storyboard F18!
    leaf_col = ramp_texture(nt, n_var.outputs["Fac"], (
        (0.18, (0.048, 0.095, 0.028)),   # shaded palmetto olive
        (0.55, (0.135, 0.175, 0.048)),   # warm sea-oats & dune brush
        (0.86, (0.34, 0.27, 0.088)),     # sunrise-lit golden coastal scrub
    ), "B_SPLINE")
    cam_z = nt.nodes.new("ShaderNodeCameraData").outputs["View Z Depth"]
    haze_t = math_node(nt, "MULTIPLY", map_texture(nt, cam_z, 460.0, 1900.0), 0.52)
    col_hazed = mix_colors(nt, "MIX", haze_t, leaf_col, (0.44, 0.44, 0.56, 1.0))
    nt.links.new(col_hazed, bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tree_proto.data.materials.append(mat_t)

    # Emitter mesh strictly over the distant left VAB dunes & right headland ridges (Z > 2.6m, outside VAB apron!)
    bm_e = bmesh.new()
    for x0, x1, y0, y1, nx, ny in (
        (-1100.0, -210.0, 440.0, 1500.0, 44, 40),
        (160.0, 1180.0, 340.0, 1450.0, 48, 44),
    ):
        grid = []
        for iy in range(ny + 1):
            row = []
            ly = y0 + (iy / ny) * (y1 - y0)
            for ix in range(nx + 1):
                lx = x0 + (ix / nx) * (x1 - x0)
                row.append(bm_e.verts.new(Vector((lx, ly, _dune_height(lx, ly)))))
            grid.append(row)
        for iy in range(ny):
            for ix in range(nx):
                v00, v10, v11, v01 = grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]
                cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
                cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
                cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
                if cz < 3.4:
                    continue
                if math.hypot((cx + 445.0) / 145.0, (cy - 820.0) / 120.0) < 1.0:
                    continue
                if math.hypot(cx + 365.0, cy - 835.0) < 35.0:
                    continue
                # Natural patchy scrub leaving open sunlit golden sand dune patches (like real Cape Canaveral!)
                if math.sin(cx * 0.025 + cy * 0.019) * math.cos(cx * 0.018 - cy * 0.028) < -0.25:
                    continue
                bm_e.faces.new((v00, v10, v11, v01))
    m_em = bpy.data.meshes.new("S04_ForestEmitter_Mesh")
    bm_e.to_mesh(m_em)
    bm_e.free()
    em_obj = bpy.data.objects.new("Pad_CoastalForest", m_em)
    bpy.context.scene.collection.objects.link(em_obj)
    em_obj.location = (ox, oy, 0.0)
    em_obj.parent = parent

    mod = em_obj.modifiers.new("CoastalForestGN", "NODES")
    ng = bpy.data.node_groups.new("S04_CoastalForest_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    mod.node_group = ng

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    dist = ng.nodes.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "POISSON"
    dist.inputs["Distance Min"].default_value = 5.5
    dist.inputs["Density Max"].default_value = 0.036
    dist.inputs["Seed"].default_value = 77

    obj_info = ng.nodes.new("GeometryNodeObjectInfo")
    obj_info.inputs["Object"].default_value = tree_proto
    obj_info.transform_space = "ORIGINAL"

    r_rot = ng.nodes.new("FunctionNodeRandomValue")
    r_rot.data_type = "FLOAT_VECTOR"
    r_rot.inputs["Min"].default_value = (-0.08, -0.08, 0.0)
    r_rot.inputs["Max"].default_value = (0.08, 0.08, 6.283)

    r_scl = ng.nodes.new("FunctionNodeRandomValue")
    r_scl.data_type = "FLOAT"
    r_scl.inputs["Min"].default_value = 0.65
    r_scl.inputs["Max"].default_value = 1.45

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(n_in.outputs["Geometry"], dist.inputs["Mesh"])
    ng.links.new(dist.outputs["Points"], inst.inputs["Points"])
    ng.links.new(obj_info.outputs["Geometry"], inst.inputs["Instance"])
    ng.links.new(r_rot.outputs["Value"], inst.inputs["Rotation"])
    ng.links.new(r_scl.outputs["Value"], inst.inputs["Scale"])
    ng.links.new(inst.outputs["Instances"], n_out.inputs["Geometry"])
    return [tree_proto, em_obj]


def _add_foreground_coastal_grass(parent: Any, cape_obj: Any, ox: float, oy: float) -> Any:
    """Geometry Nodes coastal sea-oats & dune grass scattered across foreground dunes (zero flat plastic!)."""
    # Create a natural windswept coastal sea-oats & dune grass cluster (instanced in ORIGINAL space right on dunes!)
    bm = bmesh.new()
    for bi in range(9):
        ang = bi * (2.0 * math.pi / 9.0) + 0.18
        lean = 0.42 + (bi % 3) * 0.18
        h = 0.85 + (bi % 4) * 0.30
        w = 0.22
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa * w, ca * w
        v0 = bm.verts.new(Vector((-px, -py, 0.0)))
        v1 = bm.verts.new(Vector((px, py, 0.0)))
        v2 = bm.verts.new(Vector((ca * lean * 0.6 - px * 0.55, sa * lean * 0.6 - py * 0.55, h * 0.55)))
        v3 = bm.verts.new(Vector((ca * lean * 0.6 + px * 0.55, sa * lean * 0.6 + py * 0.55, h * 0.55)))
        v4 = bm.verts.new(Vector((ca * lean * 1.45, sa * lean * 1.45, h)))
        bm.faces.new((v0, v1, v3, v2))
        bm.faces.new((v2, v3, v4))
    mesh_t = bpy.data.meshes.new("S04_DuneGrassTuft_Mesh")
    bm.to_mesh(mesh_t)
    bm.free()
    tuft = bpy.data.objects.new("S04_DuneGrassTuft", mesh_t)
    bpy.context.scene.collection.objects.link(tuft)
    tuft.location = (ox, oy, -80.0)
    tuft.parent = parent
    tuft.hide_render = True

    mat_g = bpy.data.materials.new("Mat_S04_DuneGrass")
    mat_g.use_nodes = True
    nt = mat_g.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.28
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n = noise_texture(nt, pos, 0.032, 5.0, 0.65)
    # Rich coastal scrub color variety: deep shaded sea-grape green, warm olive sea-oats, & sunlit straw-gold tips!
    col = ramp_texture(nt, n.outputs["Fac"], (
        (0.22, (0.045, 0.095, 0.022)),
        (0.55, (0.165, 0.21, 0.044)),
        (0.84, (0.48, 0.36, 0.105)),
    ), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tuft.data.materials.append(mat_g)

    # Create lush rolling coastal dune grass strip covering BOTH foreground AND left/right coastal dunes (Y in [-240..+120]!)
    bm_s = bmesh.new()
    nx, ny = 84, 52
    grid = []
    for iy in range(ny + 1):
        row = []
        ly = -240.0 + (iy / ny) * 360.0
        for ix in range(nx + 1):
            lx = -310.0 + (ix / nx) * 600.0
            lz = _dune_height(lx, ly)
            row.append(bm_s.verts.new(Vector((lx, ly, lz))))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            v00, v10, v11, v01 = grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]
            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
            # Skip concrete pad interior, underwater areas, and curving asphalt access road!
            if cz < 2.2:
                continue
            if abs(cx + 12.0) < 74.0 and abs(cy) < 42.0:
                continue
            # Keep sweeping Storyboard F18 S-curve coastal highway + bright sandy shoulder clear of grass!
            road_pts_chk = (
                (-245.0, -185.0), (-188.0, -142.0), (-145.0, -98.0), (-118.0, -56.0),
                (-108.0, -16.0), (-92.0, 14.0), (-72.0, 16.0), (-56.0, 4.0),
            )
            near_road = False
            for ri in range(len(road_pts_chk) - 1):
                ax, ay = road_pts_chk[ri]
                bx, by = road_pts_chk[ri + 1]
                abx, aby = bx - ax, by - ay
                ab2 = max(1e-6, abx * abx + aby * aby)
                tr = max(0.0, min(1.0, ((cx - ax) * abx + (cy - ay) * aby) / ab2))
                if math.hypot(cx - (ax + abx * tr), cy - (ay + aby * tr)) < 14.5:
                    near_road = True
                    break
            if near_road:
                continue
            clump_val = math.sin(cx * 0.055 + cy * 0.038) * math.cos(cx * 0.032 - cy * 0.062)
            if clump_val < -0.35:
                continue
            bm_s.faces.new((v00, v10, v11, v01))
    m_strip = bpy.data.meshes.new("S04_GrassEmitter_Mesh")
    bm_s.to_mesh(m_strip)
    bm_s.free()
    emitter = bpy.data.objects.new("Pad_GrassField", m_strip)
    bpy.context.scene.collection.objects.link(emitter)
    emitter.location = (ox, oy, 0.0)
    emitter.parent = parent

    mod = emitter.modifiers.new("DuneGrassGN", "NODES")
    ng = bpy.data.node_groups.new("S04_DuneGrass_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    mod.node_group = ng

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    dist = ng.nodes.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "POISSON"
    dist.inputs["Distance Min"].default_value = 0.48
    dist.inputs["Density Max"].default_value = 2.40
    dist.inputs["Seed"].default_value = 42

    obj_info = ng.nodes.new("GeometryNodeObjectInfo")
    obj_info.inputs["Object"].default_value = tuft
    # ORIGINAL space keeps instance origin at (0,0,0) so tufts sit RIGHT ON the dune surface (NOT -80m underground!)
    obj_info.transform_space = "ORIGINAL"

    r_rot = ng.nodes.new("FunctionNodeRandomValue")
    r_rot.data_type = "FLOAT_VECTOR"
    r_rot.inputs["Min"].default_value = (-0.15, -0.15, 0.0)
    r_rot.inputs["Max"].default_value = (0.15, 0.15, 6.283)

    r_scl = ng.nodes.new("FunctionNodeRandomValue")
    r_scl.data_type = "FLOAT"
    r_scl.inputs["Min"].default_value = 0.70
    r_scl.inputs["Max"].default_value = 1.35

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(n_in.outputs["Geometry"], dist.inputs["Mesh"])
    ng.links.new(dist.outputs["Points"], inst.inputs["Points"])
    ng.links.new(obj_info.outputs["Geometry"], inst.inputs["Instance"])
    ng.links.new(r_rot.outputs["Value"], inst.inputs["Rotation"])
    ng.links.new(r_scl.outputs["Value"], inst.inputs["Scale"])
    ng.links.new(inst.outputs["Instances"], n_out.inputs["Geometry"])
    return emitter


def _build_coastal_landscape(parent: Any, ox: float, oy: float, tripo_dir: Path | None) -> list[Any]:
    objs: list[Any] = []

    # --- 1. Physical 3D Morning Atlantic Ocean with Deep Cobalt Swells & Organic Breaking White Surf (ZERO flat snow bands!) ---
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=200, size=1.0, location=(ox, oy, 0.0))
    sea = bpy.context.active_object
    sea.name = "Pad_MorningSea"
    bm_sea = bmesh.new()
    bm_sea.from_mesh(sea.data)
    shore_vals: list[float] = []
    for v in bm_sea.verts:
        ux = v.co.x * 2.0  # [-1, +1]
        uy = v.co.y + 0.5  # [0, 1]
        lx = ux * (950.0 + 3600.0 * (uy * uy))
        ly = -160.0 + 420.0 * uy + 6200.0 * (uy ** 2.35)
        # Bake WIDE shoreline proximity (-7.2m..+1.0m depth -> crisp continuous multi-band breaking white Atlantic surf
        # hugging EVERY beach, cove & island headland!)
        dh = _dune_height(lx, ly)
        shore_prox = max(0.0, min(1.0, (dh + 7.2) / 8.2))
        shal = max(0.0, min(1.0, (dh + 8.5) / 8.8))
        shore_vals.extend((shore_prox, shal, 0.0, 1.0))
        atten = max(0.45, 1.0 - max(0.0, (ly - 1400.0) / 4800.0))
        # Non-periodic 5-component open-ocean Atlantic swell displacement (ZERO mechanical horizontal striping!)
        w1 = math.sin(ly * 0.052 + lx * 0.019 + math.sin(lx * 0.008) * 1.4) * 1.95
        w2 = math.sin(ly * 0.112 - lx * 0.044 + 1.3) * 1.05
        w3 = math.cos(ly * 0.195 + lx * 0.078 + math.cos(ly * 0.025) * 1.2) * 0.55
        w4 = math.sin(ly * 0.310 - lx * 0.135) * 0.28
        v.co = Vector((lx, ly, (w1 + w2 + w3 + w4) * atten))
    bm_sea.to_mesh(sea.data)
    bm_sea.free()
    shore_attr = sea.data.color_attributes.new(name="S04_ShoreDepth", type="FLOAT_COLOR", domain="POINT")
    shore_attr.data.foreach_set("color", shore_vals)
    set_smooth_shading(sea, True)

    mat_sea = bpy.data.materials.new("Mat_S04_MorningSea")
    mat_sea.use_nodes = True
    nt = mat_sea.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])
    cam_z = nt.nodes.new("ShaderNodeCameraData").outputs["View Z Depth"]

    v_shore = nt.nodes.new("ShaderNodeVertexColor")
    v_shore.layer_name = "S04_ShoreDepth"
    sep_sh = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(v_shore.outputs["Color"], sep_sh.inputs["Color"])
    shore_prox_s = sep_sh.outputs["Red"]
    shallow_s = sep_sh.outputs["Green"]

    # Organic multi-octave Atlantic ocean swells & wind chop (ZERO repetitive Wave striping!)
    w_vec1 = nt.nodes.new("ShaderNodeVectorMath")
    w_vec1.operation = "MULTIPLY"
    w_vec1.inputs[1].default_value = (0.012, 0.055, 0.03)
    nt.links.new(pos, w_vec1.inputs[0])
    w_vec2 = nt.nodes.new("ShaderNodeVectorMath")
    w_vec2.operation = "MULTIPLY"
    w_vec2.inputs[1].default_value = (0.048, 0.19, 0.08)
    nt.links.new(pos, w_vec2.inputs[0])
    w_vec3 = nt.nodes.new("ShaderNodeVectorMath")
    w_vec3.operation = "MULTIPLY"
    w_vec3.inputs[1].default_value = (0.18, 0.72, 0.24)
    nt.links.new(pos, w_vec3.inputs[0])

    n_swell = noise_texture(nt, w_vec1.outputs["Vector"], 1.15, 7.0, 0.65)
    n_swell.inputs["Distortion"].default_value = 0.45
    n_chop = noise_texture(nt, w_vec2.outputs["Vector"], 1.35, 6.0, 0.68)
    n_cap = noise_texture(nt, w_vec3.outputs["Vector"], 1.75, 5.0, 0.64)
    n_foam = noise_texture(nt, pos, 0.048, 7.0, 0.72)

    wave_h = math_node(
        nt, "ADD",
        math_node(nt, "MULTIPLY", n_swell.outputs["Fac"], 0.54),
        math_node(nt, "ADD", math_node(nt, "MULTIPLY", n_chop.outputs["Fac"], 0.30),
                  math_node(nt, "MULTIPLY", n_cap.outputs["Fac"], 0.16)),
    )
    bump_water = nt.nodes.new("ShaderNodeBump")
    bump_water.inputs["Strength"].default_value = 3.60
    bump_water.inputs["Distance"].default_value = 2.60
    nt.links.new(wave_h, bump_water.inputs["Height"])

    # Vivid deep Storyboard F18 Atlantic cobalt-royal blue (low grazing reflection -> NEVER washed-out lavender grey!)
    water_body_col = mix_colors(
        nt, "MIX", shallow_s,
        (0.005, 0.085, 0.360, 1.0),     # vivid Storyboard F18 Atlantic cobalt-royal blue!
        (0.018, 0.250, 0.440, 1.0),     # sunlit emerald-turquoise coastal shallows!
    )
    water_body_col = mix_colors(
        nt, "MIX", map_texture(nt, wave_h, 0.26, 0.72),
        (0.001, 0.020, 0.140, 1.0), water_body_col,
    )

    bsdf_body = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(water_body_col, bsdf_body.inputs["Base Color"])
    bsdf_body.inputs["Roughness"].default_value = 0.34
    bsdf_body.inputs["Specular IOR Level"].default_value = 0.24
    nt.links.new(water_body_col, bsdf_body.inputs["Emission Color"])
    bsdf_body.inputs["Emission Strength"].default_value = 0.42
    nt.links.new(bump_water.outputs["Normal"], bsdf_body.inputs["Normal"])

    bsdf_refl = nt.nodes.new("ShaderNodeBsdfGlossy")
    bsdf_refl.inputs["Color"].default_value = (1.0, 0.88, 0.64, 1.0)
    r_dist = map_texture(nt, cam_z, 180.0, 2800.0)
    r_refl = math_node(nt, "ADD", 0.045, math_node(nt, "MULTIPLY", r_dist, 0.085))
    nt.links.new(r_refl, bsdf_refl.inputs["Roughness"])
    nt.links.new(bump_water.outputs["Normal"], bsdf_refl.inputs["Normal"])

    fres_w = nt.nodes.new("ShaderNodeFresnel")
    fres_w.inputs["IOR"].default_value = 1.333
    nt.links.new(bump_water.outputs["Normal"], fres_w.inputs["Normal"])
    # Restrained grazing reflection so sky peach/lavender NEVER washes out deep cobalt Atlantic water!
    refl_w = math_node(nt, "ADD", 0.015, math_node(nt, "MULTIPLY", fres_w.outputs["Fac"], 0.065))
    refl_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(refl_w, refl_mix.inputs[0])
    nt.links.new(bsdf_body.outputs["BSDF"], refl_mix.inputs[1])
    nt.links.new(bsdf_refl.outputs["BSDF"], refl_mix.inputs[2])

    # Organic lacy breaking white Atlantic surf waves (strictly wave-modulated -> ZERO flat pasted snow bands!)
    n_foam_fine = noise_texture(nt, pos, 0.16, 7.0, 0.74)
    surf_shore_ring = math_node(
        nt, "MULTIPLY",
        map_texture(nt, shore_prox_s, 0.66, 0.86),
        map_texture(nt, n_foam_fine.outputs["Fac"], 0.34, 0.68),
    )
    surf_breaker1 = math_node(
        nt, "MULTIPLY",
        math_node(nt, "MULTIPLY", map_texture(nt, shore_prox_s, 0.34, 0.56), math_node(nt, "SUBTRACT", 1.0, map_texture(nt, shore_prox_s, 0.54, 0.68))),
        math_node(nt, "MULTIPLY", map_texture(nt, n_swell.outputs["Fac"], 0.46, 0.72), map_texture(nt, n_foam.outputs["Fac"], 0.36, 0.66)),
    )
    surf_breaker2 = math_node(
        nt, "MULTIPLY",
        math_node(nt, "MULTIPLY", map_texture(nt, shore_prox_s, 0.14, 0.32), math_node(nt, "SUBTRACT", 1.0, map_texture(nt, shore_prox_s, 0.30, 0.42))),
        math_node(nt, "MULTIPLY", map_texture(nt, n_swell.outputs["Fac"], 0.54, 0.76), map_texture(nt, n_foam_fine.outputs["Fac"], 0.42, 0.70)),
    )
    whitecaps = math_node(
        nt, "MULTIPLY",
        map_texture(nt, wave_h, 0.64, 0.78),
        math_node(nt, "MULTIPLY", map_texture(nt, n_foam_fine.outputs["Fac"], 0.46, 0.74), 0.72),
    )
    foam_alpha = math_node(nt, "MAXIMUM", surf_shore_ring, math_node(nt, "MAXIMUM", math_node(nt, "MULTIPLY", surf_breaker1, 1.3), math_node(nt, "MAXIMUM", surf_breaker2, whitecaps)))

    bsdf_foam = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_foam.inputs["Base Color"].default_value = (1.0, 0.99, 0.97, 1.0)
    bsdf_foam.inputs["Emission Color"].default_value = (0.96, 0.96, 0.98, 1.0)
    bsdf_foam.inputs["Emission Strength"].default_value = 0.68
    bsdf_foam.inputs["Roughness"].default_value = 0.56
    nt.links.new(bump_water.outputs["Normal"], bsdf_foam.inputs["Normal"])

    final_sea = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(foam_alpha, final_sea.inputs[0])
    nt.links.new(refl_mix.outputs["Shader"], final_sea.inputs[1])
    nt.links.new(bsdf_foam.outputs["BSDF"], final_sea.inputs[2])
    nt.links.new(final_sea.outputs["Shader"], out.inputs["Surface"])

    sea.data.materials.append(mat_sea)
    sea.parent = parent
    objs.append(sea)

    # --- 2. Sculpted High-Res Coastal Cape + Horizon-Connected Peninsulas & Sea-Bluffs ---
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=180, size=1.0, location=(ox, oy, 0.0))
    cape = bpy.context.active_object
    cape.name = "Pad_CoastalCape"
    bm = bmesh.new()
    bm.from_mesh(cape.data)
    for v in bm.verts:
        lx = v.co.x * 2700.0 + 40.0     # X in [-1310, +1390] (spans full left & right horizon continuously!)
        ly = (v.co.y + 0.5) * 2080.0 - 340.0  # Y in [-340, +1740]
        v.co = Vector((lx, ly, _dune_height(lx, ly)))
    bm.to_mesh(cape.data)
    bm.free()
    set_smooth_shading(cape, True)

    mat_cape = bpy.data.materials.new("Mat_S04_CoastalCape")
    mat_cape.use_nodes = True
    nt = mat_cape.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.24

    geo_c = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geo_c.outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo_c.outputs["Normal"], sep_n.inputs["Vector"])
    cam_z_c = nt.nodes.new("ShaderNodeCameraData").outputs["View Z Depth"]

    n_grass = noise_texture(nt, pos, 0.042, 7.0, 0.66)
    n_tuft = noise_texture(nt, pos, 0.36, 7.0, 0.68)
    n_rock = noise_texture(nt, pos, 0.14, 8.0, 0.72)

    # Wet glossy dark swash sand right at ocean waterline (Z < 1.3m) -> warm dry golden beach sand (1.3..3.4m)
    wet_sand_t = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep.outputs["Z"], 0.15, 1.35))
    dry_sand = ramp_texture(nt, n_tuft.outputs["Fac"], (
        (0.20, (0.68, 0.54, 0.34)),
        (0.76, (0.92, 0.78, 0.54)),
    ))
    sand_col = mix_colors(nt, "MIX", wet_sand_t, dry_sand, (0.28, 0.20, 0.12, 1.0))

    # Rich multi-tone Cape Canaveral dune scrub & forested bluff undergrowth
    grass_col = ramp_texture(nt, n_grass.outputs["Fac"], (
        (0.18, (0.042, 0.092, 0.022)),
        (0.52, (0.145, 0.195, 0.042)),
        (0.84, (0.36, 0.28, 0.078)),
    ), "B_SPLINE")
    # Weathered coastal coquina limestone sea-cliff rock on steeper slopes (Normal.Z < 0.92) & high bluffs!
    rock_col = ramp_texture(nt, n_rock.outputs["Fac"], (
        (0.20, (0.18, 0.15, 0.12)),
        (0.60, (0.38, 0.31, 0.24)),
        (0.88, (0.58, 0.48, 0.36)),
    ), "B_SPLINE")
    # Generous sunlit golden sandy coastline along ALL islands & headlands (Z < 5.2m) + warm sunlit Florida dune grass!
    slope_rock = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep_n.outputs["Z"], 0.84, 0.945))
    sand_blend = map_texture(nt, sep.outputs["Z"], 3.8, 7.2)
    grass_sand_mix = math_node(nt, "MULTIPLY", sand_blend, map_texture(nt, n_grass.outputs["Fac"], 0.34, 0.66))
    col = mix_colors(nt, "MIX", grass_sand_mix, sand_col, grass_col)
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", slope_rock, 0.85), col, rock_col)

    # Subtle coastal marine sunrise aerial perspective haze on distant peninsulas & islands (> 580m)!
    haze_c = math_node(nt, "MULTIPLY", map_texture(nt, cam_z_c, 580.0, 2300.0), 0.54)
    col_final = mix_colors(nt, "MIX", haze_c, col, (0.38, 0.38, 0.52, 1.0))
    nt.links.new(col_final, bsdf.inputs["Base Color"])

    # Wet glossy beach shoreline (Roughness ~0.16) vs matte dry dunes & coastal rock (Roughness ~0.88)
    rough_c = math_node(nt, "SUBTRACT", 0.88, math_node(nt, "MULTIPLY", wet_sand_t, 0.72))
    nt.links.new(rough_c, bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.54
    bump.inputs["Distance"].default_value = 0.34
    nt.links.new(math_node(nt, "ADD", math_node(nt, "MULTIPLY", n_tuft.outputs["Fac"], 0.55), math_node(nt, "MULTIPLY", n_rock.outputs["Fac"], 0.45)), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    cape.data.materials.append(mat_cape)
    cape.parent = parent
    objs.append(cape)

    # Scatter Geometry Nodes coastal grass over foreground dunes + 3D coastal pine forest over distant headlands!
    objs.append(_add_foreground_coastal_grass(parent, cape, ox, oy))
    objs.extend(_add_distant_coastal_forest(parent, ox, oy))

    # --- 3. Sunlit Sweeping S-Curve Coastal Highway prominently visible across lower-left dunes (matches Storyboard F18!) ---
    ctrl_pts = (
        (-245.0, -185.0),
        (-188.0, -142.0),
        (-145.0, -98.0),
        (-118.0, -56.0),
        (-108.0, -16.0),
        (-92.0, 14.0),
        (-72.0, 16.0),
        (-56.0, 4.0),
    )
    road_pts: list[tuple[float, float]] = []
    for i in range(len(ctrl_pts) - 1):
        ax, ay = ctrl_pts[i]
        bx, by = ctrl_pts[i + 1]
        steps = 6
        for k in range(steps):
            t = k / steps
            road_pts.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    road_pts.append(ctrl_pts[-1])

    bm_r = bmesh.new()
    uv_layer = bm_r.loops.layers.uv.new("UVMap")
    road_w = 20.5
    prev_l = prev_r = None
    cum_u = 0.0
    for idx, (rx, ry) in enumerate(road_pts):
        if idx < len(road_pts) - 1:
            nx_p, ny_p = road_pts[idx + 1]
            tangent = Vector((nx_p - rx, ny_p - ry, 0.0)).normalized()
        else:
            px_p, py_p = road_pts[idx - 1]
            tangent = Vector((rx - px_p, ry - py_p, 0.0)).normalized()
        side = Vector((-tangent.y, tangent.x, 0.0)).normalized()
        lx_p, ly_p = rx - side.x * (road_w * 0.5), ry - side.y * (road_w * 0.5)
        rx_p, ry_p = rx + side.x * (road_w * 0.5), ry + side.y * (road_w * 0.5)
        vl = bm_r.verts.new(Vector((ox + lx_p, oy + ly_p, max(0.8, _dune_height(lx_p, ly_p)) + 0.24)))
        vr = bm_r.verts.new(Vector((ox + rx_p, oy + ry_p, max(0.8, _dune_height(rx_p, ry_p)) + 0.24)))
        if prev_l is not None:
            f = bm_r.faces.new((prev_l, prev_r, vr, vl))
            u0, u1 = cum_u - 1.0, cum_u
            f.loops[0][uv_layer].uv = (0.0, u0)
            f.loops[1][uv_layer].uv = (1.0, u0)
            f.loops[2][uv_layer].uv = (1.0, u1)
            f.loops[3][uv_layer].uv = (0.0, u1)
        prev_l, prev_r = vl, vr
        cum_u += 1.0
    mesh_r = bpy.data.meshes.new("S04_AccessRoad_Mesh")
    bm_r.to_mesh(mesh_r)
    bm_r.free()
    road_obj = bpy.data.objects.new("Pad_AccessRoad", mesh_r)
    bpy.context.scene.collection.objects.link(road_obj)

    mat_road = bpy.data.materials.new("Mat_S04_AsphaltRoad")
    mat_road.use_nodes = True
    rnt = mat_road.node_tree
    rnt.nodes.clear()
    rout = rnt.nodes.new("ShaderNodeOutputMaterial")
    rbsdf = rnt.nodes.new("ShaderNodeBsdfPrincipled")
    rbsdf.inputs["Roughness"].default_value = 0.78
    ruv = rnt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    rsep = rnt.nodes.new("ShaderNodeSeparateXYZ")
    rnt.links.new(ruv, rsep.inputs["Vector"])
    r_pos = rnt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    r_grain = noise_texture(rnt, r_pos, 0.85, 6.0, 0.70)
    center_line = math_node(rnt, "LESS_THAN", math_node(rnt, "ABSOLUTE", math_node(rnt, "SUBTRACT", rsep.outputs["X"], 0.5), 0.0), 0.044)
    edge_l = math_node(rnt, "LESS_THAN", math_node(rnt, "ABSOLUTE", math_node(rnt, "SUBTRACT", rsep.outputs["X"], 0.08), 0.0), 0.042)
    edge_r = math_node(rnt, "LESS_THAN", math_node(rnt, "ABSOLUTE", math_node(rnt, "SUBTRACT", rsep.outputs["X"], 0.92), 0.0), 0.042)
    asph = mix_colors(rnt, "MIX", r_grain.outputs["Fac"], (0.08, 0.09, 0.11, 1.0), (0.17, 0.18, 0.20, 1.0))
    rcol = mix_colors(rnt, "MIX", center_line, asph, (0.98, 0.78, 0.16, 1.0))
    rcol = mix_colors(rnt, "MIX", math_node(rnt, "MAXIMUM", edge_l, edge_r), rcol, (0.96, 0.96, 0.94, 1.0))
    rnt.links.new(rcol, rbsdf.inputs["Base Color"])
    rbump = rnt.nodes.new("ShaderNodeBump")
    rbump.inputs["Strength"].default_value = 0.18
    rbump.inputs["Distance"].default_value = 0.04
    rnt.links.new(r_grain.outputs["Fac"], rbump.inputs["Height"])
    rnt.links.new(rbump.outputs["Normal"], rbsdf.inputs["Normal"])
    rnt.links.new(rbsdf.outputs["BSDF"], rout.inputs["Surface"])
    road_obj.data.materials.append(mat_road)
    road_obj.parent = parent
    objs.append(road_obj)

    # --- 4. High-Detail NASA Kennedy Space Center VAB Complex + LCC + LOX Spheres + Support Facilities! ---
    vab_lx, vab_ly = -445.0, 820.0
    vab_ground = max(4.5, _dune_height(vab_lx, vab_ly))
    vab_x, vab_y = ox + vab_lx, oy + vab_ly

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(vab_x, vab_y, vab_ground - 1.2))
    apron = bpy.context.active_object
    apron.name = "Pad_VAB_Apron"
    apron.scale = (210.0, 160.0, 3.0)
    apron.data.materials.append(_make_metal_material("Mat_S04_VAB_Apron", (0.48, 0.45, 0.40), roughness=0.88, metallic=0.0))
    apron.parent = parent
    objs.append(apron)

    # Corrugated crisp off-white/cream aluminum VAB cladding material with pronounced vertical architectural ribs
    mat_vab_cladding = bpy.data.materials.new("Mat_S04_VAB_Cladding")
    mat_vab_cladding.use_nodes = True
    vnt = mat_vab_cladding.node_tree
    vnt.nodes.clear()
    vout = vnt.nodes.new("ShaderNodeOutputMaterial")
    vbsdf = vnt.nodes.new("ShaderNodeBsdfPrincipled")
    vbsdf.inputs["Roughness"].default_value = 0.54
    vbsdf.inputs["Metallic"].default_value = 0.18
    vpos = vnt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    vrib = vnt.nodes.new("ShaderNodeTexWave")
    vrib.wave_type = "BANDS"
    vrib.bands_direction = "X"
    vrib.inputs["Scale"].default_value = 0.65
    vnt.links.new(vpos, vrib.inputs["Vector"])
    vcol_base = mix_colors(vnt, "MIX", vrib.outputs["Fac"], (0.62, 0.62, 0.64, 1.0), (0.90, 0.88, 0.84, 1.0))
    v_camz = vnt.nodes.new("ShaderNodeCameraData").outputs["View Z Depth"]
    v_haze = math_node(vnt, "MULTIPLY", map_texture(vnt, v_camz, 650.0, 2600.0), 0.24)
    vnt.links.new(mix_colors(vnt, "MIX", v_haze, vcol_base, (0.64, 0.62, 0.72, 1.0)), vbsdf.inputs["Base Color"])
    vbump = vnt.nodes.new("ShaderNodeBump")
    vbump.inputs["Strength"].default_value = 0.45
    vbump.inputs["Distance"].default_value = 0.16
    vnt.links.new(vrib.outputs["Fac"], vbump.inputs["Height"])
    vnt.links.new(vbump.outputs["Normal"], vbsdf.inputs["Normal"])
    vnt.links.new(vbsdf.outputs["BSDF"], vout.inputs["Surface"])

    mat_vab_trim = _make_metal_material("Mat_S04_VAB_Trim", (0.48, 0.50, 0.54), roughness=0.52, metallic=0.36)
    mat_vab_bay = _make_metal_material("Mat_S04_VAB_BayDoor", (0.11, 0.13, 0.19), roughness=0.56, metallic=0.35)
    mat_vab_blue = _make_metal_material("Mat_S04_VAB_FlagBlue", (0.05, 0.12, 0.44), roughness=0.56, metallic=0.05)
    mat_vab_red = _make_metal_material("Mat_S04_VAB_FlagRed", (0.68, 0.09, 0.07), roughness=0.56, metallic=0.05)
    mat_vab_glass = _make_metal_material("Mat_S04_VAB_LCCGlass", (0.05, 0.11, 0.24), roughness=0.10, metallic=0.78)

    vab_root = bpy.data.objects.new("Pad_VAB_Complex_Hero", None)
    bpy.context.scene.collection.objects.link(vab_root)
    vab_root.parent = parent
    vab_root.location = (vab_x, vab_y, vab_ground)
    vab_root.rotation_euler = (0.0, 0.0, math.radians(-12.0))
    objs.append(vab_root)

    def _vab_part(name: str, loc: tuple[float, float, float], size: tuple[float, float, float], mat: Any) -> Any:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(mat)
        o.parent = vab_root
        objs.append(o)
        return o

    # Monumental architectural NASA High-Bay Structure (84m W x 62m D x 82m H) with real 3D structural ribs & horizontal bands!
    _vab_part("Pad_VAB_HighBay", (0.0, 0.0, 41.0), (84.0, 62.0, 82.0), mat_vab_cladding)
    # 3D structural vertical steel pilaster ribs & horizontal wind-girt bands across facade (eliminates flat box look!)
    for rx_p in (-39.0, -32.0, -21.0, -10.5, 10.5, 21.0, 32.0, 39.0):
        _vab_part(f"Pad_VAB_Rib_{int(rx_p)}", (rx_p, -31.4, 41.0), (1.8, 1.4, 82.0), mat_vab_trim)
    for hz_p in (22.0, 44.0, 66.0):
        _vab_part(f"Pad_VAB_Band_{int(hz_p)}", (0.0, -31.2, hz_p), (84.8, 0.9, 1.6), mat_vab_trim)
    # Stepped rooftop parapet, transfer aisle ridge, bridge crane penthouse & HVAC towers
    _vab_part("Pad_VAB_RoofParapet", (0.0, 0.0, 83.2), (85.6, 63.6, 2.8), mat_vab_bay)
    _vab_part("Pad_VAB_RoofCrown", (0.0, 0.0, 86.2), (56.0, 42.0, 3.6), mat_vab_cladding)
    for hx in (-22.0, 0.0, 22.0):
        _vab_part(f"Pad_VAB_HVAC_{int(hx)}", (hx, 2.0, 89.6), (12.0, 15.0, 4.2), mat_vab_trim)
    # Deeply recessed unmistakable iconic inverted-T High-Bay Doors (tall narrow upper slot + wide lower Saturn-V bay!)
    _vab_part("Pad_VAB_BayFrame", (0.0, -31.2, 37.0), (19.0, 2.4, 72.0), mat_vab_trim)
    _vab_part("Pad_VAB_CenterBayDoor", (0.0, -31.7, 44.0), (14.2, 2.0, 56.0), mat_vab_bay)
    _vab_part("Pad_VAB_CenterBayLower", (0.0, -32.0, 12.0), (32.0, 2.4, 24.0), mat_vab_bay)
    for dz in (18.0, 30.0, 42.0, 54.0, 64.0):
        _vab_part(f"Pad_VAB_DoorBar_{int(dz)}", (0.0, -32.4, dz), (13.8, 0.6, 0.9), mat_vab_trim)
    for sx in (-29.5, 29.5):
        _vab_part(f"Pad_VAB_SideLouver_{int(sx)}", (sx, -31.3, 40.0), (7.2, 1.6, 66.0), mat_vab_bay)
    # Iconic giant American Flag & NASA stripe painted high on sunlit High-Bay facade (right of center bay!)
    _vab_part("Pad_VAB_FlagBg", (17.5, -31.35, 55.0), (14.5, 0.6, 24.0), mat_vab_cladding)
    _vab_part("Pad_VAB_FlagCanton", (14.2, -31.60, 62.2), (6.4, 0.5, 9.4), mat_vab_blue)
    for fi in range(6):
        _vab_part(f"Pad_VAB_FlagStripe_{fi}", (17.5, -31.55, 44.5 + fi * 3.6), (14.0, 0.45, 1.6), mat_vab_red)
    # Adjoining Low-Bay Annex (left) + prominent terraced Launch Control Center (LCC) with overhanging firing-room window & columns (right)!
    _vab_part("Pad_VAB_LowBay", (-58.0, 4.0, 19.0), (32.0, 48.0, 38.0), mat_vab_cladding)
    _vab_part("Pad_VAB_LowBayBand", (-58.0, -20.2, 34.5), (32.8, 1.2, 4.5), mat_vab_bay)
    _vab_part("Pad_VAB_LowBayDoor", (-58.0, -20.4, 12.0), (12.0, 1.2, 22.0), mat_vab_bay)
    _vab_part("Pad_VAB_LCC_Base", (64.0, -10.0, 7.0), (46.0, 32.0, 14.0), mat_vab_cladding)
    _vab_part("Pad_VAB_LCC_Upper", (64.0, -12.0, 20.5), (48.0, 34.0, 13.0), mat_vab_cladding)
    _vab_part("Pad_VAB_LCC_Window", (64.0, -29.2, 20.5), (42.0, 1.2, 8.8), mat_vab_glass)
    _vab_part("Pad_VAB_LCC_Eave", (64.0, -30.4, 26.8), (50.0, 4.2, 2.2), mat_vab_trim)
    for lcol_x in (46.0, 58.0, 70.0, 82.0):
        _vab_part(f"Pad_VAB_LCC_Col_{int(lcol_x)}", (lcol_x, -29.4, 13.5), (1.6, 1.8, 26.0), mat_vab_trim)
    # Support hangar & white cryogenic LOX storage spheres framing the KSC industrial complex!
    _vab_part("Pad_VAB_SupportHangar", (-88.0, -16.0, 7.5), (26.0, 22.0, 15.0), mat_vab_cladding)
    _vab_part("Pad_VAB_SupportRoof", (-88.0, -16.0, 15.5), (26.8, 22.8, 1.5), mat_vab_bay)
    for s_idx, sx_sp in enumerate((98.0, 114.0)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=6.2, location=(sx_sp, -18.0, 7.2))
        sp = bpy.context.active_object
        sp.name = f"Pad_VAB_LOXSphere_{s_idx}"
        set_smooth_shading(sp, True)
        sp.data.materials.append(mat_vab_cladding)
        sp.parent = vab_root
        objs.append(sp)

    mat_vab_w = _make_metal_material("Mat_S04_TelWhite", (0.72, 0.74, 0.80), roughness=0.60, metallic=0.08)
    mat_tel_red = _make_metal_material("Mat_S04_TelRed", (0.76, 0.24, 0.18), roughness=0.56, metallic=0.18)
    tel_lx, tel_ly = -365.0, 835.0
    tel_ground = max(3.0, _dune_height(tel_lx, tel_ly))
    tel_x, tel_y = ox + tel_lx, oy + tel_ly
    for seg in range(7):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.35 - seg * 0.10, depth=5.6, location=(tel_x, tel_y, tel_ground + 2.8 + seg * 5.6))
        ts = bpy.context.active_object
        ts.name = f"Pad_TelemetrySeg_{seg}"
        ts.data.materials.append(mat_tel_red if seg % 2 == 0 else mat_vab_w)
        ts.parent = parent
        objs.append(ts)

    return objs


def build_coastal_launchpad(*, tripo_dir: Path | None) -> dict[str, Any]:
    """Build the Frame 18 sunrise coastal cape & Saturn V launchpad set."""
    pad_root = bpy.data.objects.new("Launchpad_Root", None)
    bpy.context.scene.collection.objects.link(pad_root)

    pad_col = bpy.data.collections.new("S04_Launchpad_LightReceivers")
    bpy.context.scene.collection.children.link(pad_col)

    saturn = _load_trimmed_saturn_v(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z, tripo_dir)
    lut_info: dict[str, Any] = {}
    if os.environ.get("S04_LUT", "tripo").strip().lower() == "procedural":
        lut_objs = _build_red_lut_tower(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z, PAD_ORIGIN_X)
    else:
        lut_objs, lut_info = _build_tripo_lut_tower(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z, PAD_ORIGIN_X, tripo_dir)
    pad_objs = _build_concrete_pad_structure(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z, tripo_dir)
    land_objs = _build_coastal_landscape(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y, tripo_dir)

    def _collect(obj: Any) -> None:
        if obj.type == "MESH" and obj.name not in pad_col.objects:
            pad_col.objects.link(obj)
        for ch in obj.children:
            _collect(ch)

    _collect(pad_root)

    # Dramatic LOW-ANGLE (11 deg!) golden sunrise raking from UPPER-RIGHT:
    # Blazing warm amber-gold highlights on right flank of Saturn V & LUT + long sculptural shadows across concrete & dunes!
    sun_key = add_light(
        "Pad_Sun_SunriseKey", "SUN",
        (PAD_ORIGIN_X + 440.0, PAD_ORIGIN_Y - 115.0, 84.0),
        energy=14.0, color=(1.0, 0.52, 0.18),
        target=(PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 38.0),
        angle_deg=0.60,
    )
    # Restrained cool cobalt sky fill so shadow side of Saturn V & concrete stays richly twilight-blue (high warm/cool contrast!)
    sky_fill = add_light(
        "Pad_Sun_CobaltSkyFill", "SUN",
        (PAD_ORIGIN_X - 240.0, PAD_ORIGIN_Y - 120.0, 260.0),
        energy=0.42, color=(0.18, 0.42, 1.0),
        target=(PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 35.0),
        angle_deg=36.0,
    )
    # Restrained warm sunrise bounce fill so concrete pad glows warmly while Saturn V keeps strong warm/cool cylindrical contrast!
    dawn_bounce = add_light(
        "Pad_Sun_WarmBounce", "SUN",
        (PAD_ORIGIN_X + 180.0, PAD_ORIGIN_Y - 290.0, 72.0),
        energy=0.55, color=(1.0, 0.72, 0.42),
        target=(PAD_ORIGIN_X, PAD_ORIGIN_Y - 20.0, PAD_TOP_Z * 0.5),
        angle_deg=24.0,
    )
    # The pad suns are hidden until the swap (f=332) and nothing but the pad is in view afterwards (the workshop is ~830 m from the F18
    # camera and out of frame), so they need no receiver collection: default unlinked, S04_PAD_LIGHT_LINK=1 links them to the pad collection.
    # NOTE (review.md 10-10): the glint of the Scene 3 moon road (f<=72) is clamp limited (sample_clamp_direct 7.0), so its brightness follows
    # the light-selection state of Cycles' light tree. That state is a per-PROCESS latch worth exactly 6/7 on the glint column of f=1
    # (mean luma x 520..800, y 440..720: 0.509 "bright" = the Scene 3 look, 0.437 "dim"); nothing else in the frame changes. It moves with
    # the pad structure but not reproducibly (Tripo tower: pad suns linked -> dim in 4 of 4 processes, unlinked -> bright in 3 of 8), and
    # re-creating every light, re-rendering or changing the lights' address order does not flip it. Until the cause is found, render the
    # hand-over frames with S04_QA_REQUIRE_GLINT=0.47 (s04_stills_qa.py) and repeat the process while it comes up "dim".
    if os.environ.get("S04_PAD_LIGHT_LINK", "0").strip() == "1":
        sun_key.light_linking.receiver_collection = pad_col
        sky_fill.light_linking.receiver_collection = pad_col
        dawn_bounce.light_linking.receiver_collection = pad_col

    return {
        "root": pad_root,
        "collection": pad_col,
        "saturn": saturn,
        "lut_objects": lut_objs,
        "lut_info": lut_info,
        "pad_objects": pad_objs,
        "landscape_objects": land_objs,
        "lights": [sun_key, sky_fill, dawn_bounce],
        "origin_x": PAD_ORIGIN_X,
        "origin_y": PAD_ORIGIN_Y,
        "pad_top_z": PAD_TOP_Z,
        "saturn_height": SATURN_V_HEIGHT,
    }
