#!/usr/bin/env python3
"""Scene 04 Frame 18 sunrise coastal cape & Saturn V launchpad (Pass 2 cinematic overhaul).

Matches Storyboard Frame 18 (and shares Cape/VAB/coastline landmarks with Frame 21):
  - Full-scale 110.54m Saturn V (wooden display pedestal cleanly trimmed) standing on exact match-cut axis
  - Precision open red steel Launch Umbilical Tower (LUT) with 17 levels, 4-face X-bracing, elevator core,
    hammerhead deck, tall lightning mast with glowing red beacon & 3 lattice swing arms
  - Monumental 20m stepped concrete launchpad, deep recessed darkened trapezoidal flame trench with angled
    rust-streaked walls, industrial pipes, stairs, yellow safety handrails, 4 hold-down clamps & 6 light masts
  - Sculpted sandy coastal dunes populated with thousands of Geometry Nodes coastal grass tufts, curving
    2-lane asphalt access road with yellow dashed centerline & white edge stripes, sweeping left crescent
    beach with multi-band breaking white surf, deep cobalt-ultramarine morning ocean, distant right headland,
    and properly scaled distant white VAB + red-white telemetry tower on the far-left coastal peninsula
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector

from .blender_common import add_light, load_tripo_asset, set_smooth_shading
from .s02_skies import mix_colors
from .s02_terrain import map_texture, math_node, noise_texture, ramp_texture

PAD_ORIGIN_X = 800.0
PAD_ORIGIN_Y = 0.0
PAD_GROUND_Z = 0.0
PAD_TOP_Z = 20.0
SATURN_V_HEIGHT = 110.54


def _make_concrete_material() -> Any:
    mat = bpy.data.materials.new("Mat_S04_PadConcrete")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.22

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])

    n_macro = noise_texture(nt, pos, 0.07, 6.0, 0.65)
    n_micro = noise_texture(nt, pos, 0.55, 7.0, 0.62)
    streak_vec = nt.nodes.new("ShaderNodeVectorMath")
    streak_vec.operation = "MULTIPLY"
    streak_vec.inputs[1].default_value = (0.38, 0.38, 0.04)
    nt.links.new(pos, streak_vec.inputs[0])
    n_streak = noise_texture(nt, streak_vec.outputs["Vector"], 1.0, 5.0, 0.6)

    base = ramp_texture(nt, n_macro.outputs["Fac"], (
        (0.22, (0.20, 0.19, 0.175)),
        (0.55, (0.34, 0.32, 0.295)),
        (0.84, (0.48, 0.45, 0.41)),
    ), "B_SPLINE")
    rust_mask = math_node(
        nt, "MULTIPLY",
        map_texture(nt, n_streak.outputs["Fac"], 0.48, 0.78),
        math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep.outputs["Z"], 2.0, 18.0)),
    )
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", rust_mask, 0.68), base, (0.32, 0.16, 0.065, 1.0))
    col = mix_colors(nt, "MULTIPLY", 0.24, col, n_micro.outputs["Color"])
    nt.links.new(col, bsdf.inputs["Base Color"])

    rough = math_node(nt, "ADD", 0.74, math_node(nt, "MULTIPLY", n_micro.outputs["Fac"], 0.20))
    nt.links.new(rough, bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.09
    nt.links.new(
        math_node(nt, "ADD", math_node(nt, "MULTIPLY", n_macro.outputs["Fac"], 0.5),
                  math_node(nt, "MULTIPLY", n_micro.outputs["Fac"], 0.5)),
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
    bsdf.inputs["Metallic"].default_value = 0.38
    bsdf.inputs["Specular IOR Level"].default_value = 0.55

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n = noise_texture(nt, pos, 0.25, 6.0, 0.6)
    col = ramp_texture(nt, n.outputs["Fac"], (
        (0.20, (0.42, 0.042, 0.016)),
        (0.55, (0.72, 0.088, 0.028)),
        (0.86, (0.90, 0.145, 0.042)),
    ), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(math_node(nt, "ADD", 0.32, math_node(nt, "MULTIPLY", n.outputs["Fac"], 0.18)), bsdf.inputs["Roughness"])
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

    # Spacing matching Storyboard Frame 18: crisp gap between red LUT & Saturn V
    tx = saturn_x - 31.5
    ty = pad_y + 1.5
    half_w = 5.5
    half_d = 5.5
    num_levels = 17
    level_h = 5.8
    tower_h = num_levels * level_h

    bm = bmesh.new()

    def _corner(lvl_z: float, sx: int, sy: int) -> Vector:
        flare = 1.40 if lvl_z < 1.0 else (1.18 if lvl_z < level_h * 1.5 else 1.0)
        return Vector((tx + sx * half_w * flare, ty + sy * half_d * flare, pad_z + lvl_z))

    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for i in range(num_levels):
        z0 = i * level_h
        z1 = (i + 1) * level_h
        pts0 = [_corner(z0, sx, sy) for sx, sy in corners]
        pts1 = [_corner(z1, sx, sy) for sx, sy in corners]

        for k in range(4):
            _bm_add_box(bm, pts0[k], pts1[k], 0.90 if i < 2 else 0.72)

        for k in range(4):
            kn = (k + 1) % 4
            _bm_add_box(bm, pts1[k], pts1[kn], 0.50)
            _bm_add_box(bm, pts0[k], pts1[kn], 0.34)
            _bm_add_box(bm, pts0[kn], pts1[k], 0.34)

        _bm_add_plate(bm, Vector((tx, ty, pad_z + z1)), (half_w * 2.08, half_d * 2.08, 0.28))
        for k in range(4):
            kn = (k + 1) % 4
            _bm_add_box(bm, pts1[k] + Vector((0, 0, 1.05)), pts1[kn] + Vector((0, 0, 1.05)), 0.14)

    core_w = 2.0
    for sx, sy in corners:
        _bm_add_box(bm, Vector((tx + sx * core_w, ty + sy * core_w, pad_z)),
                    Vector((tx + sx * core_w, ty + sy * core_w, pad_z + tower_h)), 0.38)
    for i in range(0, num_levels, 2):
        zz = pad_z + (i + 1) * level_h
        _bm_add_plate(bm, Vector((tx, ty, zz)), (core_w * 2.2, core_w * 2.2, 0.24))

    top_z = pad_z + tower_h
    _bm_add_plate(bm, Vector((tx, ty, top_z + 0.4)), (half_w * 2.35, half_d * 2.35, 0.68))
    for k in range(4):
        kn = (k + 1) % 4
        p0 = Vector((tx + corners[k][0] * half_w * 1.14, ty + corners[k][1] * half_d * 1.14, top_z + 2.2))
        p1 = Vector((tx + corners[kn][0] * half_w * 1.14, ty + corners[kn][1] * half_d * 1.14, top_z + 2.2))
        _bm_add_box(bm, p0, p1, 0.20)
        _bm_add_box(bm, p0 - Vector((0, 0, 1.8)), p0, 0.20)

    mast_x = tx + 2.2
    _bm_add_box(bm, Vector((mast_x, ty, top_z)), Vector((mast_x, ty, top_z + 18.5)), 0.58)
    _bm_add_box(bm, Vector((mast_x, ty, top_z + 8.0)), Vector((mast_x, ty, top_z + 22.5)), 0.28)
    for sx in (-2.0, 2.0):
        _bm_add_box(bm, Vector((mast_x + sx, ty, top_z + 0.5)), Vector((mast_x, ty, top_z + 7.5)), 0.28)

    # 3 Truss Swing Arms positioned matching Frame 18 (lower, mid, upper!)
    for arm_z, rocket_r in ((36.5, 6.2), (62.5, 5.4), (87.5, 3.8)):
        z_abs = pad_z + arm_z
        x_start = tx + half_w
        x_end = saturn_x - rocket_r - 1.1
        arm_len = x_end - x_start
        bays = 5
        arm_h = 2.8
        arm_d = 1.8
        for dy in (-arm_d * 0.5, arm_d * 0.5):
            _bm_add_box(bm, Vector((x_start, ty + dy, z_abs)), Vector((x_end, ty + dy, z_abs)), 0.36)
            _bm_add_box(bm, Vector((x_start, ty + dy, z_abs + arm_h)), Vector((x_end, ty + dy, z_abs + arm_h)), 0.36)
            for b in range(bays):
                xa = x_start + arm_len * (b / bays)
                xb = x_start + arm_len * ((b + 1) / bays)
                _bm_add_box(bm, Vector((xa, ty + dy, z_abs)), Vector((xa, ty + dy, z_abs + arm_h)), 0.24)
                if b % 2 == 0:
                    _bm_add_box(bm, Vector((xa, ty + dy, z_abs)), Vector((xb, ty + dy, z_abs + arm_h)), 0.24)
                else:
                    _bm_add_box(bm, Vector((xa, ty + dy, z_abs + arm_h)), Vector((xb, ty + dy, z_abs)), 0.24)
            _bm_add_box(bm, Vector((x_end, ty + dy, z_abs)), Vector((x_end, ty + dy, z_abs + arm_h)), 0.28)
        _bm_add_box(bm, Vector((x_start, ty - 0.85, z_abs - 4.8)), Vector((x_start + arm_len * 0.44, ty - 0.85, z_abs)), 0.32)
        _bm_add_box(bm, Vector((x_start, ty + 0.85, z_abs - 4.8)), Vector((x_start + arm_len * 0.44, ty + 0.85, z_abs)), 0.32)
        _bm_add_plate(bm, Vector((x_end + 0.5, ty, z_abs + arm_h * 0.5)), (1.1, arm_d * 1.25, arm_h * 1.15))

    mesh = bpy.data.meshes.new("S04_Red_LUT_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    lut_obj = bpy.data.objects.new("S04_Red_LUT_Tower", mesh)
    bpy.context.scene.collection.objects.link(lut_obj)
    lut_obj.data.materials.append(mat_red)
    lut_obj.parent = parent

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.72, location=(mast_x, ty, top_z + 22.8))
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

    return [lut_obj, beacon]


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

    # Diagonal exterior concrete access staircase climbing left face
    _box("Pad_Stairs_L", (pad_cx - 21.0, front_y - 1.6, pad_z * 0.48), (18.0, 2.2, 1.2), mat_pipe, rot_deg=(0, -34.0, 0))

    # Yellow safety handrail along upper pad edge
    _box("Pad_Rail_Top", (pad_cx, front_y - 0.5, pad_z + 1.5), (118.0, 0.24, 0.24), mat_rail)
    _box("Pad_Rail_Mid", (pad_cx, front_y - 0.5, pad_z + 0.78), (118.0, 0.18, 0.18), mat_rail)
    for rx in range(-58, 60, 6):
        _box(f"Pad_RailPost_{rx}", (pad_cx + float(rx), front_y - 0.5, pad_z + 0.76), (0.20, 0.20, 1.55), mat_rail)

    # Utility sheds on left deck
    _box("Pad_UtilityBox_L", (pad_cx - 46.0, oy - 16.0, pad_z + 2.2), (7.5, 5.2, 4.4), mat_pipe)

    # 4 Hold-Down Clamps surrounding Saturn V engine skirt
    for i in range(4):
        ang = i * (math.pi * 0.5) + math.pi * 0.25
        cl = load_tripo_asset("holddown_clamp", name=f"Pad_Clamp_{i}", target_height=6.8, tripo_dir=tripo_dir)
        cl["root"].parent = parent
        cl["root"].location = (ox + math.cos(ang) * 8.0, oy + math.sin(ang) * 8.0, pad_z)
        cl["root"].rotation_euler = (0.0, 0.0, ang + math.pi)
        objs.append(cl["root"])

    # 6 Perimeter floodlight masts
    mat_lamp = bpy.data.materials.new("Mat_S04_MastLamp")
    mat_lamp.use_nodes = True
    lnt = mat_lamp.node_tree
    lnt.nodes.clear()
    lout = lnt.nodes.new("ShaderNodeOutputMaterial")
    lemit = lnt.nodes.new("ShaderNodeEmission")
    lemit.inputs["Color"].default_value = (1.0, 0.86, 0.56, 1.0)
    lemit.inputs["Strength"].default_value = 16.0
    lnt.links.new(lemit.outputs["Emission"], lout.inputs["Surface"])

    mast_coords = (
        (pad_cx - 56.0, front_y + 1.0, 21.0),
        (pad_cx - 42.0, front_y + 1.0, 15.0),
        (pad_cx + 16.0, front_y + 1.0, 15.0),
        (pad_cx + 30.0, front_y + 1.0, 15.0),
        (pad_cx + 46.0, front_y + 1.0, 15.5),
        (pad_cx + 56.0, front_y + 1.0, 22.0),
    )
    for idx, (mx, my, mh) in enumerate(mast_coords):
        _box(f"Pad_Mast_{idx}", (mx, my, pad_z + mh * 0.5), (0.44, 0.44, mh), mat_pipe)
        _box(f"Pad_MastBar_{idx}", (mx, my, pad_z + mh), (2.4, 0.45, 0.45), mat_pipe)
        _box(f"Pad_MastGlow_{idx}", (mx, my - 0.35, pad_z + mh), (2.1, 0.35, 0.55), mat_lamp)

    return objs


def _load_trimmed_saturn_v(parent: Any, ox: float, oy: float, pad_z: float, tripo_dir: Path | None) -> dict[str, Any]:
    """Load detailed Tripo Saturn V, trim wooden display pedestal via bmesh, normalize to exact 110.54m,
    and calibrate crisp white aerospace skin + deep black roll pattern contrast.
    """
    sat = load_tripo_asset("saturn_v", name="S04_SaturnV_Hero", target_height=None, ground_z=False, center_xy=False, tripo_dir=tripo_dir)
    bpy.context.view_layer.update()

    for m_obj in sat["meshes"]:
        bpy.context.view_layer.update()
        zs = [(m_obj.matrix_world @ Vector(c)).z for c in m_obj.bound_box]
        z_min, z_max = min(zs), max(zs)
        h_raw = z_max - z_min
        if h_raw < 1e-4:
            continue
        cut_z_world = z_min + h_raw * 0.068
        bm = bmesh.new()
        bm.from_mesh(m_obj.data)
        mw = m_obj.matrix_world
        del_verts = [v for v in bm.verts if (mw @ v.co).z < cut_z_world]
        if del_verts:
            bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
            bm.to_mesh(m_obj.data)
            m_obj.data.update()
        bm.free()
        print(f"[S04 SATURN V] Trimmed {len(del_verts)} wooden pedestal vertices below z_norm=0.068", flush=True)

        for mat in m_obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                src = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                # Deepen blacks & keep sunlit white slightly warm-crisp so cylindrical form reads sculpturally!
                gamma = nt.nodes.new("ShaderNodeGamma")
                gamma.inputs["Gamma"].default_value = 1.32
                nt.links.new(src, gamma.inputs["Color"])
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Saturation"].default_value = 0.42
                hsv.inputs["Value"].default_value = 1.05
                nt.links.new(gamma.outputs["Color"], hsv.inputs["Color"])
                bcon = nt.nodes.new("ShaderNodeBrightContrast")
                bcon.inputs["Bright"].default_value = -0.02
                bcon.inputs["Contrast"].default_value = 0.22
                nt.links.new(hsv.outputs["Color"], bcon.inputs["Color"])
                nt.links.new(bcon.outputs["Color"], bc_in)

    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    for m_obj in sat["meshes"]:
        for v in m_obj.data.vertices:
            wc = m_obj.matrix_world @ v.co
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    h_now = max(zs) - min(zs)
    scale_f = SATURN_V_HEIGHT / max(h_now, 1e-4)
    sat["root"].scale = tuple(c * scale_f for c in sat["root"].scale)
    bpy.context.view_layer.update()

    xs2, ys2, zs2 = [], [], []
    for m_obj in sat["meshes"]:
        for v in m_obj.data.vertices:
            wc = m_obj.matrix_world @ v.co
            xs2.append(wc.x)
            ys2.append(wc.y)
            zs2.append(wc.z)
    cx = 0.5 * (min(xs2) + max(xs2))
    cy = 0.5 * (min(ys2) + max(ys2))
    z0 = min(zs2)
    sat["root"].location = (ox - cx, oy - cy, pad_z - z0)
    sat["root"].rotation_euler = (0.0, 0.0, math.radians(-18.0))
    sat["root"].parent = parent
    bpy.context.view_layer.update()

    zs3 = [(m_obj.matrix_world @ v.co).z for m_obj in sat["meshes"] for v in m_obj.data.vertices]
    print(f"[S04 SATURN V] Final world Z=[{min(zs3):.2f}, {max(zs3):.2f}] (H={max(zs3)-min(zs3):.2f}m)", flush=True)
    return sat


def _dune_height(lx: float, ly: float) -> float:
    """Analytical coastal cape terrain height function tuned for low-angle Z=22m hero Framing (Frame 18)."""
    z = -6.0
    # Foreground coastal dunes cradling the bottom of Frame 18 (Z ~ 4..10m so grass dunes frame the pad base!)
    if ly < 90.0:
        pen_r = math.hypot((lx + 15.0) / 260.0, (ly + 115.0) / 225.0)
        if pen_r < 1.38:
            h_pen = max(0.0, 1.0 - (pen_r / 1.38) ** 2) * 11.0
            dune = (math.sin(lx * 0.042) * math.cos(ly * 0.052) + 0.55 * math.sin((lx * 0.09 - ly * 0.07))) * 2.1
            z = max(z, h_pen + dune - 1.0)
    # Left sweeping crescent coastline peninsula curving out toward distant VAB (lx ~ -440, ly ~ +680)
    if ly < 840.0:
        t_bay = max(0.0, min(1.0, (ly + 120.0) / 760.0))
        shore_x = -135.0 - 115.0 * math.sin(t_bay * math.pi) - 0.14 * max(0.0, ly + 120.0)
        if lx < shore_x + 28.0:
            inland = max(0.0, (shore_x + 28.0 - lx) / 140.0)
            h_coast = min(1.0, inland ** 0.85) * 10.5 + math.sin(lx * 0.024 + ly * 0.022) * 2.0
            z = max(z, h_coast - 1.2)
    # Far-right low coastal headland & barrier islands on horizon (matching Frame 18 right edge!)
    d_isl = math.hypot((lx - 370.0) / 220.0, (ly - 580.0) / 95.0)
    if d_isl < 1.0:
        z = max(z, (1.0 - d_isl * d_isl) * 18.0 - 0.6)
    # Concrete pad apron
    d_pad = math.hypot((lx + 12.0) / 82.0, ly / 46.0)
    if d_pad < 1.0:
        z = max(z, 0.5)
    return z


def _add_foreground_coastal_grass(parent: Any, cape_obj: Any, ox: float, oy: float) -> Any:
    """Geometry Nodes coastal sea-oats & dune grass scattered across foreground dunes (zero flat plastic!)."""
    # Create a small multi-blade coastal grass tuft template hidden underground
    bm = bmesh.new()
    for bi in range(7):
        ang = bi * (2.0 * math.pi / 7.0) + 0.25
        lean = 0.60 + (bi % 3) * 0.25
        h = 2.8 + (bi % 4) * 0.75
        w = 0.34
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
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.18
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n = noise_texture(nt, pos, 0.06, 4.0, 0.6)
    col = ramp_texture(nt, n.outputs["Fac"], (
        (0.20, (0.075, 0.125, 0.025)),
        (0.55, (0.19, 0.22, 0.045)),
        (0.85, (0.38, 0.30, 0.072)),
    ), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tuft.data.materials.append(mat_g)

    # Create dedicated foreground dune strip mesh (Y in [-245..-22], X in [-240..+240]) for fast dense grass scatter!
    bm_s = bmesh.new()
    nx, ny = 64, 34
    grid = []
    for iy in range(ny + 1):
        row = []
        ly = -245.0 + (iy / ny) * 222.0
        for ix in range(nx + 1):
            lx = -240.0 + (ix / nx) * 480.0
            lz = _dune_height(lx, ly)
            # Keep grass strictly above beach level and outside concrete pad & road!
            row.append(bm_s.verts.new(Vector((lx, ly, lz))))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            v00, v10, v11, v01 = grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]
            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
            # Skip concrete pad interior and underwater areas
            if cz < 2.2:
                continue
            if abs(cx + 12.0) < 62.0 and cy > -38.0:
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
    dist.inputs["Distance Min"].default_value = 1.45
    dist.inputs["Density Max"].default_value = 0.45
    dist.inputs["Seed"].default_value = 42

    obj_info = ng.nodes.new("GeometryNodeObjectInfo")
    obj_info.inputs["Object"].default_value = tuft
    obj_info.transform_space = "RELATIVE"

    r_rot = ng.nodes.new("FunctionNodeRandomValue")
    r_rot.data_type = "FLOAT_VECTOR"
    r_rot.inputs["Min"].default_value = (-0.12, -0.12, 0.0)
    r_rot.inputs["Max"].default_value = (0.12, 0.12, 6.283)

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
    return emitter


def _build_coastal_landscape(parent: Any, ox: float, oy: float) -> list[Any]:
    objs: list[Any] = []

    # --- 1. Deep Cobalt-Ultramarine Morning Sea with Multi-Band Breaking White Surf! ---
    bpy.ops.mesh.primitive_plane_add(size=8000.0, location=(ox, oy + 2600.0, 0.0))
    sea = bpy.context.active_object
    sea.name = "Pad_MorningSea"
    mat_sea = bpy.data.materials.new("Mat_S04_MorningSea")
    mat_sea.use_nodes = True
    nt = mat_sea.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = 1.333
    # Keep specular moderate & roughness crisp so sea stays DEEP COBALT BLUE rather than grey sky mirror!
    bsdf.inputs["Specular IOR Level"].default_value = 0.34
    bsdf.inputs["Roughness"].default_value = 0.24

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])

    # Horizontal ocean swell ripples
    w_vec = nt.nodes.new("ShaderNodeVectorMath")
    w_vec.operation = "MULTIPLY"
    w_vec.inputs[1].default_value = (0.025, 0.14, 0.04)
    nt.links.new(pos, w_vec.inputs[0])
    n_wave = noise_texture(nt, w_vec.outputs["Vector"], 1.0, 7.0, 0.68)
    n_foam = noise_texture(nt, pos, 0.032, 5.0, 0.62)

    dx = math_node(nt, "SUBTRACT", sep.outputs["X"], ox)
    dy = math_node(nt, "SUBTRACT", sep.outputs["Y"], oy)
    # Strictly localize white breaking surf to the coastal crescent bay (Y in [-120..+520]) so ZERO straight lines ever stretch to horizon!
    bay_y_env = math_node(
        nt, "MULTIPLY",
        map_texture(nt, dy, -140.0, -30.0),
        math_node(nt, "SUBTRACT", 1.0, map_texture(nt, dy, 380.0, 560.0)),
    )
    shore_l_est = math_node(nt, "SUBTRACT", -175.0, math_node(nt, "MULTIPLY", dy, 0.24))
    d_left = math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", dx, shore_l_est), 0.0)
    surf_l1 = math_node(nt, "MULTIPLY", bay_y_env, math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d_left, 4.0, 26.0)))
    surf_l2 = math_node(nt, "MULTIPLY", bay_y_env, math_node(nt, "SUBTRACT", 1.0, map_texture(nt, math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", d_left, 34.0), 0.0), 2.0, 12.0)))
    # Right cove breaking surf strictly near right foreground cape (X > 95, Y in [-80..+120])
    d_right = math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", dy, -15.0), 0.0)
    right_zone = math_node(nt, "MULTIPLY", map_texture(nt, dx, 95.0, 175.0), math_node(nt, "SUBTRACT", 1.0, map_texture(nt, dy, 60.0, 160.0)))
    surf_r = math_node(nt, "MULTIPLY", right_zone, math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d_right, 4.0, 24.0)))

    surf_raw = math_node(nt, "MAXIMUM", math_node(nt, "MAXIMUM", surf_l1, surf_l2), surf_r)
    surf_mask = math_node(nt, "MULTIPLY", surf_raw, map_texture(nt, n_foam.outputs["Fac"], 0.36, 0.68))

    # Rich Civ VI deep cobalt-ultramarine water palette (with subtle emission floor so shadows stay rich blue!)
    deep_sea = ramp_texture(nt, n_wave.outputs["Fac"], (
        (0.18, (0.005, 0.042, 0.165)),
        (0.55, (0.010, 0.088, 0.295)),
        (0.86, (0.032, 0.175, 0.440)),
    ), "B_SPLINE")
    sea_col = mix_colors(nt, "MIX", surf_mask, deep_sea, (0.88, 0.94, 1.0, 1.0))
    nt.links.new(sea_col, bsdf.inputs["Base Color"])
    nt.links.new(sea_col, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.24

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.35
    nt.links.new(n_wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    sea.data.materials.append(mat_sea)
    sea.parent = parent
    objs.append(sea)

    # --- 2. Sculpted Coastal Cape Terrain ---
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=180, y_subdivisions=150, size=1.0, location=(ox, oy, 0.0))
    cape = bpy.context.active_object
    cape.name = "Pad_CoastalCape"
    bm = bmesh.new()
    bm.from_mesh(cape.data)
    for v in bm.verts:
        lx = (v.co.x + 0.10) * 1450.0   # X in [-580, +870]
        ly = (v.co.y + 0.26) * 1450.0   # Y in [-348, +1102]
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
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.12

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])
    n_grass = noise_texture(nt, pos, 0.055, 6.0, 0.65)
    n_tuft = noise_texture(nt, pos, 0.42, 7.0, 0.68)

    # Warm sunlit sandy beach along shoreline (Z < 2.4m), golden-olive dunes & lush scrub above!
    sand_col = ramp_texture(nt, n_tuft.outputs["Fac"], (
        (0.20, (0.58, 0.47, 0.30)),
        (0.75, (0.82, 0.70, 0.50)),
    ))
    grass_col = ramp_texture(nt, n_grass.outputs["Fac"], (
        (0.20, (0.048, 0.092, 0.020)),
        (0.55, (0.125, 0.175, 0.036)),
        (0.84, (0.26, 0.22, 0.058)),
    ), "B_SPLINE")
    sand_blend = map_texture(nt, sep.outputs["Z"], 0.6, 3.2)
    grass_sand_mix = math_node(nt, "MULTIPLY", sand_blend, map_texture(nt, n_grass.outputs["Fac"], 0.18, 0.50))
    col = mix_colors(nt, "MIX", grass_sand_mix, sand_col, grass_col)
    nt.links.new(col, bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.28
    nt.links.new(n_tuft.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    cape.data.materials.append(mat_cape)
    cape.parent = parent
    objs.append(cape)

    # Scatter Geometry Nodes coastal grass over foreground dunes!
    objs.append(_add_foreground_coastal_grass(parent, cape, ox, oy))

    # --- 3. Winding 2-Lane Asphalt Access Road with Yellow Centerline & White Edge Stripes! ---
    road_pts = (
        (-182.0, -242.0),
        (-152.0, -195.0),
        (-125.0, -152.0),
        (-106.0, -112.0),
        (-98.0, -72.0),
        (-94.0, -34.0),
        (-76.0, -8.0),
    )
    bm_r = bmesh.new()
    uv_layer = bm_r.loops.layers.uv.new("UVMap")
    road_w = 10.0
    prev_l = prev_r = None
    cum_u = 0.0
    for idx, (rx, ry) in enumerate(road_pts):
        rz = _dune_height(rx, ry) + 0.55
        p = Vector((ox + rx, oy + ry, rz))
        if idx < len(road_pts) - 1:
            nx_p, ny_p = road_pts[idx + 1]
            tangent = Vector((nx_p - rx, ny_p - ry, 0.0)).normalized()
        else:
            px_p, py_p = road_pts[idx - 1]
            tangent = Vector((rx - px_p, ry - py_p, 0.0)).normalized()
        side = Vector((-tangent.y, tangent.x, 0.0)).normalized()
        vl = bm_r.verts.new(p - side * (road_w * 0.5))
        vr = bm_r.verts.new(p + side * (road_w * 0.5))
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
    rbsdf.inputs["Roughness"].default_value = 0.80
    ruv = rnt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    rsep = rnt.nodes.new("ShaderNodeSeparateXYZ")
    rnt.links.new(ruv, rsep.inputs["Vector"])
    # Yellow centerline at u=0.5 & white edge lines at u=0.08, u=0.92
    center_line = math_node(rnt, "LESS_THAN", math_node(rnt, "ABSOLUTE", math_node(rnt, "SUBTRACT", rsep.outputs["X"], 0.5), 0.0), 0.030)
    edge_l = math_node(rnt, "LESS_THAN", math_node(rnt, "ABSOLUTE", math_node(rnt, "SUBTRACT", rsep.outputs["X"], 0.08), 0.0), 0.022)
    edge_r = math_node(rnt, "LESS_THAN", math_node(rnt, "ABSOLUTE", math_node(rnt, "SUBTRACT", rsep.outputs["X"], 0.92), 0.0), 0.022)
    rcol = mix_colors(rnt, "MIX", center_line, (0.14, 0.145, 0.16, 1.0), (0.85, 0.65, 0.16, 1.0))
    rcol = mix_colors(rnt, "MIX", math_node(rnt, "MAXIMUM", edge_l, edge_r), rcol, (0.76, 0.78, 0.80, 1.0))
    rnt.links.new(rcol, rbsdf.inputs["Base Color"])
    rnt.links.new(rbsdf.outputs["BSDF"], rout.inputs["Surface"])
    road_obj.data.materials.append(mat_road)
    road_obj.parent = parent
    objs.append(road_obj)

    # --- 4. Distant Far-Left Cape Landmarks (on dry coastal peninsula matching Frame 18 & Frame 21!) ---
    mat_vab = _make_metal_material("Mat_S04_VAB_White", (0.82, 0.85, 0.89), roughness=0.55, metallic=0.05)
    mat_vab_stripe = _make_metal_material("Mat_S04_VAB_DarkStripe", (0.18, 0.24, 0.34), roughness=0.62, metallic=0.10)
    vab_lx, vab_ly = -450.0, 720.0
    vab_ground = max(4.0, _dune_height(vab_lx, vab_ly))
    vab_x, vab_y, vab_z = ox + vab_lx, oy + vab_ly, vab_ground + 10.5
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(vab_x, vab_y, vab_z))
    vab = bpy.context.active_object
    vab.name = "Pad_VAB_Building"
    vab.scale = (19.0, 16.0, 21.0)
    vab.data.materials.append(mat_vab)
    vab.parent = parent
    objs.append(vab)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(vab_x + 2.2, vab_y - 8.4, vab_z))
    vab_door = bpy.context.active_object
    vab_door.name = "Pad_VAB_BayDoor"
    vab_door.scale = (4.2, 0.8, 18.0)
    vab_door.data.materials.append(mat_vab_stripe)
    vab_door.parent = parent
    objs.append(vab_door)

    # Red-and-white striped telemetry tower standing cleanly on the left coastal spit!
    mat_tel_red = _make_metal_material("Mat_S04_TelRed", (0.78, 0.14, 0.08), roughness=0.48, metallic=0.22)
    tel_lx, tel_ly = -335.0, 560.0
    tel_ground = max(3.0, _dune_height(tel_lx, tel_ly))
    tel_x, tel_y = ox + tel_lx, oy + tel_ly
    for seg in range(6):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.5 - seg * 0.14, depth=5.0, location=(tel_x, tel_y, tel_ground + 2.5 + seg * 5.0))
        ts = bpy.context.active_object
        ts.name = f"Pad_TelemetrySeg_{seg}"
        ts.data.materials.append(mat_tel_red if seg % 2 == 0 else mat_vab)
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
    lut_objs = _build_red_lut_tower(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z, PAD_ORIGIN_X)
    pad_objs = _build_concrete_pad_structure(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z, tripo_dir)
    land_objs = _build_coastal_landscape(pad_root, PAD_ORIGIN_X, PAD_ORIGIN_Y)

    def _collect(obj: Any) -> None:
        if obj.type == "MESH" and obj.name not in pad_col.objects:
            pad_col.objects.link(obj)
        for ch in obj.children:
            _collect(ch)

    _collect(pad_root)

    # Dramatic golden sunrise raking from UPPER-RIGHT (matching Storyboard Frame 18 sunlight & shadow side!)
    sun_key = add_light(
        "Pad_Sun_SunriseKey", "SUN",
        (PAD_ORIGIN_X + 320.0, PAD_ORIGIN_Y - 110.0, 115.0),
        energy=6.5, color=(1.0, 0.76, 0.46),
        target=(PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 48.0),
        angle_deg=1.1,
    )
    # Cool cobalt morning sky fill on the left shadow flank of Saturn V & concrete trench
    sky_fill = add_light(
        "Pad_Sun_CobaltSkyFill", "SUN",
        (PAD_ORIGIN_X - 240.0, PAD_ORIGIN_Y - 120.0, 260.0),
        energy=1.15, color=(0.30, 0.56, 1.0),
        target=(PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 35.0),
        angle_deg=28.0,
    )
    sun_key.light_linking.receiver_collection = pad_col
    sky_fill.light_linking.receiver_collection = pad_col

    return {
        "root": pad_root,
        "collection": pad_col,
        "saturn": saturn,
        "lut_objects": lut_objs,
        "pad_objects": pad_objs,
        "landscape_objects": land_objs,
        "lights": [sun_key, sky_fill],
        "origin_x": PAD_ORIGIN_X,
        "origin_y": PAD_ORIGIN_Y,
        "pad_top_z": PAD_TOP_Z,
        "saturn_height": SATURN_V_HEIGHT,
    }
