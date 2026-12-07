#!/usr/bin/env python3
"""Scene 04 1950s wooden study / workshop builder (Frames 14-17, Pass 2 refined).

Local coordinate convention inside Workshop_Root:
  +Y : 12 o'clock (carved wooden triple window overlooking the Moonlit Ocean)
  +X :  3 o'clock (von Braun-inspired engineer seated at the desk)
  -X :  9 o'clock (bookshelf with 3 rocket models, green banker's lamp, mug, slide rule, compass)
  -Y :  6 o'clock (camera pullback interior side)
  +Z :  up (floor at Z = 0.0, desk top surface at Z = 0.78)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Quaternion, Vector

from .blender_common import add_light, load_tripo_asset, set_smooth_shading
from .s02_skies import mix_colors, set_keys
from .s02_terrain import map_texture, math_node, noise_texture, ramp_texture
from .spec import resolve_texture

DESK_TOP_Z = 0.78
BP_CENTER = (-0.04, 0.56, DESK_TOP_Z + 0.0025)
BP_WIDTH = 0.88
BP_HEIGHT = BP_WIDTH * 9.0 / 16.0  # 0.495 m

# Measured Saturn V elevation ratios inside tex_saturn_v_blueprint_clean.png (1664x936)
BP_ROCKET_AXIS_X_NORM = 0.5615
BP_ROCKET_TIP_Y_NORM = 0.0897
BP_ROCKET_BOT_Y_NORM = 0.8462


def _make_wood_material(
    name: str,
    dark_col: tuple[float, float, float],
    light_col: tuple[float, float, float],
    *,
    roughness: float = 0.34,
    grain_scale: float = 4.5,
    bump_strength: float = 0.06,
    coat: float = 0.32,
) -> Any:
    """Rich, finely grained dark walnut / mahogany wood (no zebra striping!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.22

    coord = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    mapping = nt.nodes.new("ShaderNodeMapping")
    # Stretched long fine wood fibers along X (horizontal desk planks)
    mapping.inputs["Scale"].default_value = (grain_scale * 0.45, grain_scale * 6.5, grain_scale * 2.2)
    nt.links.new(coord, mapping.inputs["Vector"])

    n_long = noise_texture(nt, mapping.outputs["Vector"], 3.2, 8.0, 0.65)
    n_long.inputs["Distortion"].default_value = 0.85
    n_fine = noise_texture(nt, mapping.outputs["Vector"], 14.0, 6.0, 0.58)
    grain = math_node(
        nt, "ADD",
        math_node(nt, "MULTIPLY", n_long.outputs["Fac"], 0.68),
        math_node(nt, "MULTIPLY", n_fine.outputs["Fac"], 0.32),
    )
    col = ramp_texture(nt, grain, ((0.22, dark_col), (0.78, light_col)), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])

    rough_var = math_node(nt, "ADD", max(0.08, roughness - 0.05), math_node(nt, "MULTIPLY", grain, 0.12))
    nt.links.new(rough_var, bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(grain, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_pbr_solid(
    name: str,
    color: tuple[float, float, float],
    *,
    roughness: float = 0.45,
    metallic: float = 0.0,
    coat: float = 0.0,
    noise_scale: float = 28.0,
    bump_strength: float = 0.04,
) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.15

    coord = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    n = noise_texture(nt, coord, noise_scale, 5.0, 0.58)
    col_var = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", n.outputs["Fac"], 0.25),
                         (*color, 1.0), (color[0] * 0.78, color[1] * 0.78, color[2] * 0.78, 1.0))
    nt.links.new(col_var, bsdf.inputs["Base Color"])
    r_out = math_node(nt, "ADD", max(0.05, roughness - 0.05), math_node(nt, "MULTIPLY", n.outputs["Fac"], 0.10))
    nt.links.new(r_out, bsdf.inputs["Roughness"])

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.0025
        nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_box(
    name: str,
    parent: Any,
    loc: tuple[float, float, float],
    size_xyz: tuple[float, float, float],
    mat: Any,
    *,
    bevel_w: float = 0.005,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Any:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size_xyz
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel_w > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.limit_method = "ANGLE"
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def _import_forma_glb(
    glb_path: Path,
    name: str,
    parent: Any,
    loc: tuple[float, float, float],
    *,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float = 1.0,
    material: Any | None = None,
) -> Any:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.parent = parent
    for o in imported:
        if o.parent is None:
            o.parent = root
        if o.type == "MESH":
            set_smooth_shading(o, True)
            if material is not None:
                o.data.materials.clear()
                o.data.materials.append(material)
    root.location = loc
    root.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    root.scale = (scale, scale, scale)
    return root


def _build_carved_pilaster(name: str, parent: Any, x: float, y_wall: float, z0: float, z1: float, mat: Any) -> None:
    """Fluted classical wooden window mullion pilaster with stepped plinth & capital."""
    h = z1 - z0
    zc = 0.5 * (z0 + z1)
    _add_box(f"{name}_Core", parent, (x, y_wall, zc), (0.115, 0.19, h), mat, bevel_w=0.005)
    for dx in (-0.036, 0.0, 0.036):
        _add_box(f"{name}_Rib_{dx:+.3f}", parent, (x + dx, y_wall - 0.098, zc), (0.016, 0.018, h - 0.14), mat, bevel_w=0.003)
    _add_box(f"{name}_Base1", parent, (x, y_wall - 0.015, z0 + 0.035), (0.148, 0.225, 0.070), mat, bevel_w=0.004)
    _add_box(f"{name}_Base2", parent, (x, y_wall - 0.010, z0 + 0.082), (0.132, 0.208, 0.028), mat, bevel_w=0.003)
    _add_box(f"{name}_Cap1", parent, (x, y_wall - 0.015, z1 - 0.032), (0.156, 0.235, 0.064), mat, bevel_w=0.004)
    _add_box(f"{name}_Cap2", parent, (x, y_wall - 0.010, z1 - 0.078), (0.136, 0.212, 0.030), mat, bevel_w=0.003)


def _enhance_bankers_lamp_material(lamp_asset: dict[str, Any]) -> None:
    """Authentic glowing emerald-green glass shade & warm brushed antique brass."""
    for obj in lamp_asset["meshes"]:
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                src = bc_in.links[0].from_socket
                sep = nt.nodes.new("ShaderNodeSeparateColor")
                nt.links.new(src, sep.inputs["Color"])
                g_over_r = math_node(nt, "SUBTRACT", sep.outputs["Green"], math_node(nt, "MULTIPLY", sep.outputs["Red"], 1.18))
                g_over_b = math_node(nt, "SUBTRACT", sep.outputs["Green"], math_node(nt, "MULTIPLY", sep.outputs["Blue"], 1.18))
                is_green = math_node(nt, "MULTIPLY", map_texture(nt, g_over_r, 0.02, 0.14), map_texture(nt, g_over_b, 0.02, 0.14))
                emit_col = mix_colors(nt, "MIX", is_green, (0.0, 0.0, 0.0, 1.0), (0.18, 0.62, 0.09, 1.0))
                nt.links.new(emit_col, bsdf.inputs["Emission Color"])
                nt.links.new(math_node(nt, "MULTIPLY", is_green, 1.15), bsdf.inputs["Emission Strength"])
                if "Coat Weight" in bsdf.inputs:
                    nt.links.new(math_node(nt, "MULTIPLY", is_green, 0.90), bsdf.inputs["Coat Weight"])
                    bsdf.inputs["Coat Roughness"].default_value = 0.07


def _make_blueprint_material(previs_root: Path | None) -> dict[str, Any]:
    """Warm antique drafting parchment with crisp high-contrast black Saturn V ink lines & soft golden dawn corner glow."""
    mat = bpy.data.materials.new("Mat_S04_SaturnV_Blueprint")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.08

    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    bp_path = resolve_texture("blueprint_2d", previs_root)
    if bp_path:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(bp_path), check_existing=True)
        tex.interpolation = "Cubic"
        tex.extension = "EXTEND"
        nt.links.new(uv, tex.inputs["Vector"])
        base_col = tex.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (0.82, 0.68, 0.48, 1.0)
        base_col = rgb.outputs[0]

    # Deepen ink blacks & warm antique cream paper (prevents washed-out white look under AgX!)
    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.inputs["Gamma"].default_value = 1.48
    nt.links.new(base_col, gamma.inputs["Color"])

    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.inputs["Bright"].default_value = -0.04
    bc.inputs["Contrast"].default_value = 0.16
    nt.links.new(gamma.outputs["Color"], bc.inputs["Color"])

    warm_paper = mix_colors(nt, "MULTIPLY", 1.0, bc.outputs["Color"], (0.94, 0.76, 0.50, 1.0))
    nt.links.new(warm_paper, bsdf.inputs["Base Color"])

    n_paper = noise_texture(nt, uv, 140.0, 6.0, 0.65)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.001
    nt.links.new(n_paper.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Soft golden dawn light kissing the upper-right corner in Frame 17 (never blowing out ink!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    ur_grad = math_node(
        nt, "POWER",
        math_node(nt, "MULTIPLY", map_texture(nt, sep.outputs["X"], 0.42, 1.0), map_texture(nt, sep.outputs["Y"], 0.42, 1.0)),
        1.65,
    )
    # Protect dark ink lines from being washed out by the dawn emission
    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(base_col, rgb2bw.inputs["Color"])
    paper_mask = map_texture(nt, rgb2bw.outputs["Val"], 0.35, 0.80)

    dawn_wash = nt.nodes.new("ShaderNodeValue")
    dawn_wash.label = "BP_Dawn_Wash"
    dawn_wash.outputs[0].default_value = 0.0
    base_emit = nt.nodes.new("ShaderNodeValue")
    base_emit.label = "BP_Base_Emit"
    base_emit.outputs[0].default_value = 0.02

    dawn_tint = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", ur_grad, dawn_wash.outputs[0]), warm_paper, (1.0, 0.78, 0.42, 1.0))
    nt.links.new(dawn_tint, bsdf.inputs["Emission Color"])
    emit_amt = math_node(
        nt, "MULTIPLY",
        paper_mask,
        math_node(
            nt, "ADD",
            base_emit.outputs[0],
            math_node(nt, "MULTIPLY", dawn_wash.outputs[0], math_node(nt, "ADD", 0.08, math_node(nt, "MULTIPLY", ur_grad, 0.48))),
        ),
    )
    nt.links.new(emit_amt, bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return {"material": mat, "dawn_wash": dawn_wash.outputs[0], "base_emit": base_emit.outputs[0]}


def _make_orbit_sketch_material() -> Any:
    mat = bpy.data.materials.new("Mat_S04_OrbitSketch")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88

    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    dx = math_node(nt, "SUBTRACT", sep.outputs["X"], 0.48)
    dy = math_node(nt, "SUBTRACT", sep.outputs["Y"], 0.52)
    r = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", dx, dx), math_node(nt, "MULTIPLY", dy, dy)), 0.0)
    ring1 = math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", r, 0.16), 0.0), 0.004)
    ring2 = math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", r, 0.28), 0.0), 0.004)
    ring3 = math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", r, 0.39), 0.0), 0.004)
    rings = math_node(nt, "MAXIMUM", ring1, math_node(nt, "MAXIMUM", ring2, ring3))

    mdx = math_node(nt, "SUBTRACT", sep.outputs["X"], 0.64)
    mdy = math_node(nt, "SUBTRACT", sep.outputs["Y"], 0.44)
    mr = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", mdx, mdx), math_node(nt, "MULTIPLY", mdy, mdy)), 0.0)
    mars_dot = math_node(nt, "LESS_THAN", mr, 0.065)

    paper = (0.62, 0.50, 0.34, 1.0)
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", rings, 0.72), paper, (0.12, 0.09, 0.06, 1.0))
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", mars_dot, 0.80), col, (0.42, 0.16, 0.08, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _world_delta_bone(arm: Any, bone_name: str, world_rot_quat: Any) -> None:
    pb = arm.pose.bones.get(bone_name)
    if pb is None:
        return
    bpy.context.view_layer.update()
    pb.rotation_mode = "QUATERNION"
    cur_world_q = (arm.matrix_world @ pb.matrix).to_3x3().normalized().to_quaternion()
    local_delta = cur_world_q.inverted() @ world_rot_quat @ cur_world_q
    pb.rotation_quaternion = pb.rotation_quaternion @ local_delta
    bpy.context.view_layer.update()


def _aim_bone_world(arm: Any, bone_name: str, target_world: Any, *, child_name: str | None = None) -> None:
    pb = arm.pose.bones.get(bone_name)
    if pb is None:
        return
    bpy.context.view_layer.update()
    head_w = arm.matrix_world @ pb.head
    if child_name and child_name in arm.pose.bones:
        tip_w = arm.matrix_world @ arm.pose.bones[child_name].head
    else:
        tip_w = arm.matrix_world @ pb.tail
    cur_dir = (tip_w - head_w).normalized()
    want_dir = (target_world - head_w).normalized()
    if cur_dir.length < 1e-5 or want_dir.length < 1e-5:
        return
    delta_w = cur_dir.rotation_difference(want_dir)
    _world_delta_bone(arm, bone_name, delta_w)


def _solve_2bone_ik_world(arm: Any, upper_name: str, lower_name: str, hand_name: str, target_world: Any, pole_world: Any) -> None:
    bpy.context.view_layer.update()
    u_pb = arm.pose.bones[upper_name]
    l_pb = arm.pose.bones[lower_name]
    h_pb = arm.pose.bones[hand_name]
    p0 = arm.matrix_world @ u_pb.head
    p1 = arm.matrix_world @ l_pb.head
    p2 = arm.matrix_world @ h_pb.head
    len1 = (p1 - p0).length
    len2 = (p2 - p1).length
    to_t = target_world - p0
    dist = max(abs(len1 - len2) + 0.01, min(to_t.length, len1 + len2 - 0.01))
    axis = to_t.normalized()
    pole_vec = pole_world - p0
    bend_dir = pole_vec - axis * pole_vec.dot(axis)
    if bend_dir.length < 1e-5:
        bend_dir = (p1 - p0) - axis * (p1 - p0).dot(axis)
    bend_dir.normalize()
    along = (len1 * len1 - len2 * len2 + dist * dist) / (2.0 * dist)
    perp = math.sqrt(max(0.0, len1 * len1 - along * along))
    elbow_w = p0 + axis * along + bend_dir * perp
    _aim_bone_world(arm, upper_name, elbow_w, child_name=lower_name)
    _aim_bone_world(arm, lower_name, target_world, child_name=hand_name)


def _reset_armature_pose(arm: Any) -> None:
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()


def _keyframe_all_pose_bones(arm: Any, frame: int) -> None:
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)


def _normalize_skinned_height(eng: dict[str, Any], target_height: float = 1.78) -> None:
    for obj in list(eng["meshes"]):
        if obj.name.startswith("Icosphere"):
            obj.hide_render = True
            obj.hide_viewport = True
    body_meshes = [o for o in eng["meshes"] if not o.name.startswith("Icosphere")]
    bpy.context.view_layer.update()
    zs = [(o.matrix_world @ Vector(c)).z for o in body_meshes for c in o.bound_box]
    cur_h = max(zs) - min(zs)
    if cur_h > 1e-4:
        s = target_height / cur_h
        eng["root"].scale = tuple(c * s for c in eng["root"].scale)
        bpy.context.view_layer.update()
        zs = [(o.matrix_world @ Vector(c)).z for o in body_meshes for c in o.bound_box]
        eng["root"].location.z -= min(zs)
        bpy.context.view_layer.update()


def _calibrate_von_braun_shader(eng: dict[str, Any]) -> None:
    """Opus-5.5-verified Scene 4 shader polish for char_von_braun_4k.glb."""
    for obj in eng["meshes"]:
        if obj.name.startswith("Icosphere"):
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            for node in nt.nodes:
                if node.type == "NORMAL_MAP":
                    node.inputs["Strength"].default_value = 0.45
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                src = r_in.links[0].from_socket
                nt.links.remove(r_in.links[0])
                mx = nt.nodes.new("ShaderNodeMath")
                mx.operation = "MAXIMUM"
                mx.inputs[1].default_value = 0.48
                nt.links.new(src, mx.inputs[0])
                nt.links.new(mx.outputs[0], r_in)
            else:
                r_in.default_value = max(float(r_in.default_value), 0.48)
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.04
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.010
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.22


def _curl_hand_fingers(
    arm: Any,
    side: str,
    curl_deg: float,
    thumb_deg: float = 20.0,
    *,
    curl_sign: float = -1.0,
) -> None:
    """Naturally curl fingers toward palm.

    When a hand points horizontally along -X (drafting on desk), ``curl_sign=-1.0``
    rotates around +Y toward -Z (down into desk/palm). When a hand points upright
    along +Z (resting under chin), ``curl_sign=+1.0`` rotates around +Y toward +X
    (tucking fingers inward into the palm beneath the chin).
    """
    axis = Vector((0.0, 1.0, 0.0))
    for finger in ("Index", "Mid", "Ring", "Pinky"):
        for seg, mult in ((1, 1.0), (2, 0.90), (3, 0.70)):
            _world_delta_bone(arm, f"{side}_{finger}{seg}", Quaternion(axis, math.radians(curl_sign * curl_deg * mult)))
    for seg in (1, 2):
        _world_delta_bone(arm, f"{side}_Thumb{seg}", Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(-thumb_deg if side == "R" else thumb_deg)))


def _pose_engineer_frame(arm: Any, *, mode: str, frame: int) -> dict[str, Vector]:
    """Author a natural seated pose in workshop local space (Workshop_Root at identity) and keyframe all bones."""
    _reset_armature_pose(arm)

    pitch_fwd = lambda deg: Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(-deg))
    yaw_right = lambda deg: Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(-deg))
    roll_left = lambda deg: Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(deg))

    # Seated legs tucked cleanly underneath desk
    _solve_2bone_ik_world(arm, "L_Thigh", "L_Calf", "L_Foot", Vector((0.46, 0.36, 0.06)), Vector((0.36, 0.34, 0.56)))
    _solve_2bone_ik_world(arm, "R_Thigh", "R_Calf", "R_Foot", Vector((0.46, 0.64, 0.06)), Vector((0.36, 0.66, 0.56)))

    if mode == "contemplating":
        # Frame 14: Left profile gazing out triple window at Full Moon; left elbow on desk,
        # left forearm upright with softly curled hand supporting chin; right arm resting on desk!
        _world_delta_bone(arm, "Spine01", pitch_fwd(5.0))
        _world_delta_bone(arm, "Spine02", pitch_fwd(4.0))
        _world_delta_bone(arm, "Neck", yaw_right(12.0) @ pitch_fwd(-4.0))
        _world_delta_bone(arm, "Head", yaw_right(12.0) @ pitch_fwd(-4.0))
        bpy.context.view_layer.update()
        head_w = arm.matrix_world @ arm.pose.bones["Head"].head
        # Position L_Hand (wrist) cleanly forward of neck directly beneath chin, elbow resting toward desk edge,
        # and curl fingers INWARD (curl_sign=+1.0) into a relaxed supporting fist under the jawline!
        chin_wrist = head_w + Vector((-0.095, -0.024, -0.116))
        _solve_2bone_ik_world(
            arm, "L_Upperarm", "L_Forearm", "L_Hand",
            target_world=chin_wrist,
            pole_world=Vector((0.40, 0.24, DESK_TOP_Z - 0.14)),
        )
        _aim_bone_world(arm, "L_Hand", head_w + Vector((-0.088, -0.016, -0.014)))
        _solve_2bone_ik_world(
            arm, "R_Upperarm", "R_Forearm", "R_Hand",
            target_world=Vector((0.20, 0.66, DESK_TOP_Z + 0.022)),
            pole_world=Vector((0.68, 0.94, 0.84)),
        )
        _world_delta_bone(arm, "R_Hand", Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(-10.0)))
        _curl_hand_fingers(arm, "L", 68.0, 32.0, curl_sign=+1.0)
        _curl_hand_fingers(arm, "R", 12.0, 8.0)

    elif mode == "drafting_f15":
        # Frame 15: Leaning intently over Saturn V blueprint.
        # Left hand (near -Y side) gently curled pressing brass ruler; right hand (far +Y side) gripping pencil!
        _world_delta_bone(arm, "Spine01", pitch_fwd(18.0))
        _world_delta_bone(arm, "Spine02", pitch_fwd(16.0))
        _world_delta_bone(arm, "Neck", pitch_fwd(10.0))
        _world_delta_bone(arm, "Head", pitch_fwd(15.0))
        _solve_2bone_ik_world(
            arm, "L_Upperarm", "L_Forearm", "L_Hand",
            target_world=Vector((0.28, 0.37, DESK_TOP_Z + 0.026)),
            pole_world=Vector((0.72, 0.02, 0.86)),
        )
        _solve_2bone_ik_world(
            arm, "R_Upperarm", "R_Forearm", "R_Hand",
            target_world=Vector((0.23, 0.56, DESK_TOP_Z + 0.044)),
            pole_world=Vector((0.68, 0.96, 0.92)),
        )
        # Gently pitch palms downward toward paper surface
        _world_delta_bone(arm, "L_Hand", Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(-12.0)))
        _world_delta_bone(arm, "R_Hand", Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(-18.0)))
        _curl_hand_fingers(arm, "L", 22.0, 14.0)
        _curl_hand_fingers(arm, "R", 42.0, 28.0)

    elif mode == "drafting_f16":
        # Frame 16 (45deg shoulder orbit): Left hand steadies lower-left margin of paper naturally flat;
        # right hand holds pencil drawing along the angled brass ruler near lower-right!
        _world_delta_bone(arm, "Spine01", pitch_fwd(20.0) @ yaw_right(-5.0))
        _world_delta_bone(arm, "Spine02", pitch_fwd(17.0) @ yaw_right(-5.0))
        _world_delta_bone(arm, "Neck", pitch_fwd(12.0))
        _world_delta_bone(arm, "Head", pitch_fwd(17.0) @ roll_left(-4.0))
        _solve_2bone_ik_world(
            arm, "L_Upperarm", "L_Forearm", "L_Hand",
            target_world=Vector((0.04, 0.27, DESK_TOP_Z + 0.024)),
            pole_world=Vector((0.64, -0.10, 0.84)),
        )
        _solve_2bone_ik_world(
            arm, "R_Upperarm", "R_Forearm", "R_Hand",
            target_world=Vector((0.25, 0.51, DESK_TOP_Z + 0.044)),
            pole_world=Vector((0.70, 0.94, 0.92)),
        )
        _world_delta_bone(arm, "L_Hand", Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(-10.0)))
        _world_delta_bone(arm, "R_Hand", Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(-18.0)))
        _curl_hand_fingers(arm, "L", 16.0, 10.0)
        _curl_hand_fingers(arm, "R", 42.0, 28.0)

    elif mode == "retract_f17":
        # Frame 17 (90deg overhead): Lean back slightly & withdraw both hands cleanly outside blueprint!
        _world_delta_bone(arm, "Spine01", pitch_fwd(-4.0))
        _world_delta_bone(arm, "Spine02", pitch_fwd(-2.0))
        _world_delta_bone(arm, "Neck", pitch_fwd(4.0))
        _world_delta_bone(arm, "Head", pitch_fwd(6.0))
        _solve_2bone_ik_world(
            arm, "L_Upperarm", "L_Forearm", "L_Hand",
            target_world=Vector((0.64, 0.20, DESK_TOP_Z + 0.03)),
            pole_world=Vector((0.92, -0.02, 0.86)),
        )
        _solve_2bone_ik_world(
            arm, "R_Upperarm", "R_Forearm", "R_Hand",
            target_world=Vector((0.66, 0.80, DESK_TOP_Z + 0.03)),
            pole_world=Vector((0.94, 1.04, 0.88)),
        )
        _curl_hand_fingers(arm, "L", 18.0, 10.0)
        _curl_hand_fingers(arm, "R", 18.0, 10.0)

    bpy.context.view_layer.update()
    _keyframe_all_pose_bones(arm, frame)
    r_tip = arm.matrix_world @ arm.pose.bones["R_Index1"].head if "R_Index1" in arm.pose.bones else (arm.matrix_world @ arm.pose.bones["R_Hand"].head)
    return {
        "head": (arm.matrix_world @ arm.pose.bones["Head"].head).copy(),
        "lhand": (arm.matrix_world @ arm.pose.bones["L_Hand"].head).copy(),
        "rhand": (arm.matrix_world @ arm.pose.bones["R_Hand"].head).copy(),
        "r_grip": r_tip.copy(),
    }


def build_workshop(
    *,
    tripo_dir: Path | None,
    previs_root: Path | None,
    frames: dict[str, int],
) -> dict[str, Any]:
    """Build the complete enclosed 1950s wooden study at identity, ready to orient to Scene 3's endpoint."""
    ws_root = bpy.data.objects.new("Workshop_Root", None)
    bpy.context.scene.collection.objects.link(ws_root)

    ws_col = bpy.data.collections.new("S04_Workshop_LightReceivers")
    bpy.context.scene.collection.children.link(ws_col)

    mat_walnut = _make_wood_material("Mat_WS_Walnut", (0.028, 0.012, 0.005), (0.072, 0.032, 0.012), roughness=0.44, grain_scale=5.0, bump_strength=0.06, coat=0.18)
    mat_desk_top = _make_wood_material("Mat_WS_DeskOak", (0.040, 0.016, 0.006), (0.115, 0.048, 0.016), roughness=0.28, grain_scale=4.0, bump_strength=0.04, coat=0.48)
    mat_floor = _make_wood_material("Mat_WS_Floor", (0.025, 0.011, 0.004), (0.055, 0.025, 0.010), roughness=0.52, grain_scale=3.5, coat=0.10)
    mat_wall_plaster = _make_pbr_solid("Mat_WS_WallPlaster", (0.042, 0.034, 0.028), roughness=0.86, noise_scale=12.0, bump_strength=0.06)
    mat_brass = _make_pbr_solid("Mat_WS_Brass", (0.74, 0.52, 0.19), roughness=0.28, metallic=0.92, noise_scale=40.0, bump_strength=0.03)
    mat_ivory = _make_pbr_solid("Mat_WS_IvoryRule", (0.82, 0.72, 0.54), roughness=0.40, metallic=0.02, noise_scale=65.0, bump_strength=0.02)
    mat_ceramic = _make_pbr_solid("Mat_WS_CeramicMug", (0.56, 0.50, 0.42), roughness=0.30, metallic=0.0, coat=0.55, noise_scale=24.0, bump_strength=0.04)
    mat_coffee = _make_pbr_solid("Mat_WS_Coffee", (0.018, 0.008, 0.003), roughness=0.06, metallic=0.0, coat=0.8)
    mat_pencil_wood = _make_pbr_solid("Mat_WS_Pencil", (0.82, 0.48, 0.10), roughness=0.42, metallic=0.04, noise_scale=30.0, bump_strength=0.02)

    # --- 1. Enclosed Study Architecture (12 o'clock triple window wall at Y = +1.75) ---
    y_win = 1.75
    z_sill = 0.98
    z_head = 2.42
    _add_box("WS_Wall_Left", ws_root, (-2.60, y_win, 1.55), (2.16, 0.24, 3.10), mat_walnut, bevel_w=0.006)
    _add_box("WS_Wall_Right", ws_root, (2.60, y_win, 1.55), (2.16, 0.24, 3.10), mat_walnut, bevel_w=0.006)
    _add_box("WS_Wall_BelowWin", ws_root, (0.0, y_win, z_sill * 0.5), (3.10, 0.24, z_sill), mat_walnut, bevel_w=0.005)
    _add_box("WS_Wall_AboveWin", ws_root, (0.0, y_win, 2.78), (3.10, 0.24, 0.72), mat_walnut, bevel_w=0.005)

    _add_box("WS_SideWall_Left", ws_root, (-1.82, 0.0, 1.55), (0.14, 4.2, 3.10), mat_walnut, bevel_w=0.004)
    _add_box("WS_SideWall_Right", ws_root, (2.25, 0.0, 1.55), (0.14, 4.2, 3.10), mat_wall_plaster, bevel_w=0.004)
    _add_box("WS_BackWall", ws_root, (0.20, -2.15, 1.55), (4.40, 0.14, 3.10), mat_wall_plaster, bevel_w=0.004)
    _add_box("WS_Floor", ws_root, (0.20, 0.0, -0.05), (4.60, 4.40, 0.10), mat_floor, bevel_w=0.0)
    _add_box("WS_Ceiling", ws_root, (0.20, 0.0, 3.14), (4.60, 4.40, 0.12), mat_walnut, bevel_w=0.0)

    # Carved triple window sill, header, cornice & fluted pilasters (clean dark walnut, ZERO blown highlights!)
    _add_box("WS_Win_SillMain", ws_root, (0.0, y_win - 0.05, z_sill - 0.025), (3.24, 0.34, 0.055), mat_walnut, bevel_w=0.006)
    _add_box("WS_Win_SillApron", ws_root, (0.0, y_win - 0.14, z_sill - 0.075), (3.16, 0.06, 0.055), mat_walnut, bevel_w=0.004)
    _add_box("WS_Win_Header", ws_root, (0.0, y_win - 0.04, z_head + 0.035), (3.28, 0.30, 0.075), mat_walnut, bevel_w=0.006)
    _add_box("WS_Win_Cornice", ws_root, (0.0, y_win - 0.08, z_head + 0.088), (3.36, 0.36, 0.038), mat_walnut, bevel_w=0.004)
    _build_carved_pilaster("WS_Win_PilasterL", ws_root, -0.78, y_win - 0.01, z_sill, z_head, mat_walnut)
    _build_carved_pilaster("WS_Win_PilasterR", ws_root, +0.78, y_win - 0.01, z_sill, z_head, mat_walnut)
    _add_box("WS_Win_JambL", ws_root, (-1.53, y_win - 0.02, 0.5 * (z_sill + z_head)), (0.09, 0.22, z_head - z_sill), mat_walnut, bevel_w=0.004)
    _add_box("WS_Win_JambR", ws_root, (+1.53, y_win - 0.02, 0.5 * (z_sill + z_head)), (0.09, 0.22, z_head - z_sill), mat_walnut, bevel_w=0.004)

    # --- 2. Left Wooden Bookshelf (9 o'clock, holding 3 rocket models & leather books) ---
    shelf_x = -1.26
    _add_box("WS_Shelf_Back", ws_root, (shelf_x - 0.22, 1.12, 1.40), (0.05, 1.15, 2.75), mat_walnut, bevel_w=0.003)
    _add_box("WS_Shelf_SideN", ws_root, (shelf_x, 1.66, 1.40), (0.48, 0.05, 2.75), mat_walnut, bevel_w=0.004)
    _add_box("WS_Shelf_SideS", ws_root, (shelf_x, 0.56, 1.40), (0.48, 0.05, 2.75), mat_walnut, bevel_w=0.004)
    for s_idx, sz in enumerate((0.82, 1.24, 1.88, 2.34)):
        _add_box(f"WS_Shelf_Board_{s_idx}", ws_root, (shelf_x + 0.02, 1.11, sz), (0.46, 1.08, 0.036), mat_walnut, bevel_w=0.004)

    book_palette = (
        (0.14, 0.05, 0.022), (0.08, 0.05, 0.024), (0.18, 0.07, 0.028),
        (0.05, 0.07, 0.038), (0.11, 0.035, 0.018),
    )
    book_mats = [_make_pbr_solid(f"Mat_WS_BookSpine_{i}", c, roughness=0.62, noise_scale=35.0, bump_strength=0.05) for i, c in enumerate(book_palette)]
    for shelf_z, y_start, count in ((0.84, 0.64, 14), (1.26, 0.64, 7), (1.90, 0.64, 14)):
        cur_y = y_start
        for bi in range(count):
            bw = 0.032 + (bi % 3) * 0.009
            bh = 0.24 + ((bi * 7) % 5) * 0.022
            bd = 0.19 + (bi % 2) * 0.02
            _add_box(
                f"WS_Book_{int(shelf_z*100)}_{bi}", ws_root,
                (shelf_x - 0.05, cur_y + bw * 0.5, shelf_z + bh * 0.5 + 0.018),
                (bd, bw - 0.003, bh),
                book_mats[(bi + int(shelf_z * 10)) % len(book_mats)],
                bevel_w=0.0025,
            )
            cur_y += bw

    # --- 3. Varnished Oak Drafting Desk ---
    _add_box("WS_Desk_Top", ws_root, (-0.28, 0.65, DESK_TOP_Z - 0.028), (1.72, 1.18, 0.056), mat_desk_top, bevel_w=0.008)
    _add_box("WS_Desk_Apron", ws_root, (-0.28, 0.65, DESK_TOP_Z - 0.095), (1.62, 1.06, 0.095), mat_walnut, bevel_w=0.004)
    _add_box("WS_Desk_PedestalL", ws_root, (-0.88, 0.62, 0.36), (0.46, 0.98, 0.72), mat_walnut, bevel_w=0.006)
    for dz in (0.56, 0.34, 0.14):
        _add_box(f"WS_DrawerFace_{int(dz*100)}", ws_root, (-0.88, 0.125, dz), (0.39, 0.025, 0.17), mat_walnut, bevel_w=0.003)
        _add_box(f"WS_DrawerPull_{int(dz*100)}", ws_root, (-0.88, 0.105, dz), (0.085, 0.022, 0.016), mat_brass, bevel_w=0.002)
    for ly in (0.16, 1.12):
        _add_box(f"WS_Desk_LegR_{int(ly*100)}", ws_root, (0.50, ly, 0.36), (0.075, 0.075, 0.72), mat_walnut, bevel_w=0.004)

    # --- 4. Saturn V General Arrangement Blueprint Sheet ---
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=BP_CENTER)
    bp = bpy.context.active_object
    bp.name = "WS_Blueprint_Sheet"
    bp.scale = (BP_WIDTH, BP_HEIGHT, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bp_mat_info = _make_blueprint_material(previs_root)
    bp.data.materials.append(bp_mat_info["material"])
    bp.parent = ws_root

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.24, 0.94, DESK_TOP_Z + 0.0018))
    orb_sheet = bpy.context.active_object
    orb_sheet.name = "WS_Orbit_Sketch"
    orb_sheet.scale = (0.34, 0.24, 1.0)
    orb_sheet.rotation_euler = (0.0, 0.0, math.radians(-11.0))
    orb_sheet.data.materials.append(_make_orbit_sketch_material())
    orb_sheet.parent = ws_root

    # --- 5. Tripo Hero Props ---
    lamp = load_tripo_asset("bankers_lamp", name="WS_Bankers_Lamp", target_height=0.39, tripo_dir=tripo_dir)
    lamp["root"].parent = ws_root
    lamp["root"].location = (-0.70, 0.72, DESK_TOP_Z)
    lamp["root"].rotation_euler = (0.0, 0.0, math.radians(-24.0))
    _enhance_bankers_lamp_material(lamp)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.024, location=(-0.67, 0.69, DESK_TOP_Z + 0.305))
    bulb = bpy.context.active_object
    bulb.name = "WS_Lamp_Bulb"
    bulb.parent = ws_root
    mat_bulb = bpy.data.materials.new("Mat_WS_LampBulb")
    mat_bulb.use_nodes = True
    bnt = mat_bulb.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bemit = bnt.nodes.new("ShaderNodeEmission")
    bemit.inputs["Color"].default_value = (1.0, 0.80, 0.42, 1.0)
    bemit.inputs["Strength"].default_value = 12.0
    bnt.links.new(bemit.outputs["Emission"], bout.inputs["Surface"])
    bulb.data.materials.append(mat_bulb)

    shelf_ledge_z = 1.258
    for key, rname, h, loc, rotz in (
        ("model_rocket_1", "WS_RocketModel_1", 0.28, (-1.12, 1.02, shelf_ledge_z), -20.0),
        ("model_rocket_2", "WS_RocketModel_2", 0.38, (-1.08, 1.18, shelf_ledge_z), -15.0),
        ("saturn_v", "WS_RocketModel_3_SaturnV", 0.52, (-1.05, 1.36, shelf_ledge_z), -18.0),
    ):
        rm = load_tripo_asset(key, name=rname, target_height=h, tripo_dir=tripo_dir)
        rm["root"].parent = ws_root
        rm["root"].location = loc
        rm["root"].rotation_euler = (0.0, 0.0, math.radians(rotz))

    books = load_tripo_asset("workshop_books", name="WS_Desk_Books", target_height=0.115, tripo_dir=tripo_dir)
    books["root"].parent = ws_root
    books["root"].location = (0.28, 1.00, DESK_TOP_Z)
    books["root"].rotation_euler = (0.0, 0.0, math.radians(16.0))

    chair = load_tripo_asset("workshop_chair", name="WS_Engineer_Chair", target_height=0.92, tripo_dir=tripo_dir)
    chair["root"].parent = ws_root
    chair["root"].location = (0.94, 0.52, 0.0)
    chair["root"].rotation_euler = (0.0, 0.0, math.radians(-90.0))

    # --- 6. Forma v0.4.2 Desk Instruments ---
    forma_dir = (previs_root or Path(__file__).resolve().parent.parent) / "assets" / "forma_s04"
    mug_obj = _import_forma_glb(
        forma_dir / "s04_ceramic_mug.glb", "WS_Forma_Mug", ws_root,
        (-0.80, 0.44, DESK_TOP_Z), rot_deg=(0.0, 0.0, 148.0), scale=1.05, material=mat_ceramic,
    )
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.039, depth=0.004, location=(-0.80, 0.44, DESK_TOP_Z + 0.082))
    coffee = bpy.context.active_object
    coffee.name = "WS_Mug_Coffee"
    coffee.data.materials.append(mat_coffee)
    coffee.parent = ws_root

    _import_forma_glb(
        forma_dir / "s04_slide_rule.glb", "WS_Forma_SlideRule", ws_root,
        (-0.64, 0.42, DESK_TOP_Z), rot_deg=(0.0, 0.0, 52.0), scale=0.95, material=mat_ivory,
    )
    _import_forma_glb(
        forma_dir / "s04_drafting_compass.glb", "WS_Forma_Compass", ws_root,
        (-0.54, 0.37, DESK_TOP_Z), rot_deg=(0.0, 0.0, -28.0), scale=1.10, material=mat_brass,
    )
    _import_forma_glb(
        forma_dir / "s04_brass_compass_case.glb", "WS_Forma_CompassCase", ws_root,
        (0.06, 0.96, DESK_TOP_Z), rot_deg=(0.0, 0.0, 18.0), scale=1.05, material=mat_brass,
    )

    ruler_obj = _import_forma_glb(
        forma_dir / "s04_brass_ruler.glb", "WS_Forma_BrassRuler", ws_root,
        (0.28, 0.54, DESK_TOP_Z + 0.003), rot_deg=(0.0, 0.0, -8.0), scale=1.0, material=mat_brass,
    )
    pencil_obj = _import_forma_glb(
        forma_dir / "s04_drafting_pencil.glb", "WS_Forma_Pencil", ws_root,
        (0.32, 0.62, DESK_TOP_Z + 0.008), rot_deg=(90.0, 0.0, -12.0), scale=1.0, material=mat_pencil_wood,
    )

    f_14 = frames["f14"]
    f_15 = frames["f15"]
    f_16 = frames["f16"]
    f_17 = frames["f17"]
    f_end = frames["f_end"]

    # --- 7. 4K PBR Engineer (char_von_braun_4k.glb) ---
    eng = load_tripo_asset("von_braun_4k", name="WS_Engineer_VonBraun4K", target_height=None, ground_z=False, center_xy=True, tripo_dir=tripo_dir)
    _normalize_skinned_height(eng, 1.78)
    _calibrate_von_braun_shader(eng)
    eng["root"].parent = ws_root
    eng["root"].rotation_euler = (0.0, 0.0, math.radians(180.0))
    eng["root"].location = (0.82, 0.52, 0.0)
    bpy.context.view_layer.update()

    arm = eng["armature"]
    p15_info: dict[str, Vector] = {}
    p16_info: dict[str, Vector] = {}
    if arm is not None:
        hip_pb = arm.pose.bones.get("L_Thigh") or arm.pose.bones.get("Pelvis")
        hip_z0 = (arm.matrix_world @ hip_pb.head).z
        eng["root"].location.z += (0.58 - hip_z0)
        bpy.context.view_layer.update()

        _pose_engineer_frame(arm, mode="contemplating", frame=1)
        _pose_engineer_frame(arm, mode="contemplating", frame=f_14 + 8)
        p15_info = _pose_engineer_frame(arm, mode="drafting_f15", frame=f_15)
        p16_info = _pose_engineer_frame(arm, mode="drafting_f16", frame=f_16)
        _pose_engineer_frame(arm, mode="retract_f17", frame=f_17 - 12)
        _pose_engineer_frame(arm, mode="retract_f17", frame=f_end)

    # Align brass ruler & drafting pencil directly to the engineer's exact grip coordinates!
    def _key_prop(obj: Any, frame: int, loc: tuple[float, float, float], rot_deg: tuple[float, float, float]) -> None:
        obj.location = loc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        obj.keyframe_insert("location", frame=frame)
        obj.keyframe_insert("rotation_euler", frame=frame)

    g15 = p15_info.get("r_grip", Vector((0.20, 0.56, DESK_TOP_Z + 0.04)))
    g16 = p16_info.get("r_grip", Vector((0.22, 0.50, DESK_TOP_Z + 0.04)))
    # Place ruler edge directly beside the pencil contact point, underneath left hand!
    _key_prop(ruler_obj, 1, (0.34, 0.86, DESK_TOP_Z + 0.003), (0.0, 0.0, 76.0))
    _key_prop(ruler_obj, f_14 + 10, (0.34, 0.86, DESK_TOP_Z + 0.003), (0.0, 0.0, 76.0))
    _key_prop(ruler_obj, f_15, (g15.x + 0.022, 0.48, DESK_TOP_Z + 0.003), (0.0, 0.0, -14.0))
    _key_prop(ruler_obj, f_16, (g16.x + 0.022, 0.45, DESK_TOP_Z + 0.003), (0.0, 0.0, -6.0))
    _key_prop(ruler_obj, f_17 - 12, (0.50, 0.84, DESK_TOP_Z + 0.003), (0.0, 0.0, 10.0))
    _key_prop(ruler_obj, f_end, (0.50, 0.84, DESK_TOP_Z + 0.003), (0.0, 0.0, 10.0))

    # Pencil local Z=0 is graphite tip! Position tip touching paper right inside right-hand grip!
    _key_prop(pencil_obj, 1, (0.36, 0.82, DESK_TOP_Z + 0.008), (90.0, 0.0, 82.0))
    _key_prop(pencil_obj, f_14 + 10, (0.36, 0.82, DESK_TOP_Z + 0.008), (90.0, 0.0, 82.0))
    _key_prop(pencil_obj, f_15, (g15.x - 0.015, g15.y - 0.015, DESK_TOP_Z + 0.004), (-26.0, 26.0, -8.0))
    _key_prop(pencil_obj, f_16, (g16.x - 0.015, g16.y - 0.015, DESK_TOP_Z + 0.004), (-22.0, 28.0, -4.0))
    _key_prop(pencil_obj, f_17 - 10, (0.52, 0.78, DESK_TOP_Z + 0.008), (90.0, 0.0, 22.0))
    _key_prop(pencil_obj, f_end, (0.52, 0.78, DESK_TOP_Z + 0.008), (90.0, 0.0, 22.0))

    def _collect_descendants(obj: Any) -> None:
        if obj.type == "MESH" and obj.name not in ws_col.objects:
            ws_col.objects.link(obj)
        for ch in obj.children:
            _collect_descendants(ch)

    _collect_descendants(ws_root)

    # --- 8. Sculptural Chiaroscuro Study Lighting (No Blown Mullions or Skin!) ---
    lights: list[Any] = []
    # Warm golden banker's lamp downward pool onto blueprint, hands, slide rule & mug
    l_lamp_down = add_light("WS_Light_LampPool", "SPOT", (-0.65, 0.68, DESK_TOP_Z + 0.29), energy=34.0, color=(1.0, 0.60, 0.20), target=(-0.18, 0.54, DESK_TOP_Z), size=0.14)
    l_lamp_down.data.spot_size = math.radians(122.0)
    l_lamp_down.data.spot_blend = 0.72
    lights.append(l_lamp_down)

    # Sculptural warm amber side key onto engineer's brow, cheekbone & drafting forearms
    l_lamp_key = add_light("WS_Light_LampFaceKey", "AREA", (-0.54, 0.52, DESK_TOP_Z + 0.30), energy=12.5, color=(1.0, 0.56, 0.18), target=(0.56, 0.52, 1.18), size=0.38)
    lights.append(l_lamp_key)

    # Subtle warm paper bounce under engineer's jaw & forearms
    l_bounce = add_light("WS_Light_PaperBounce", "AREA", (-0.04, 0.54, DESK_TOP_Z + 0.08), energy=4.2, color=(1.0, 0.72, 0.38), target=(0.54, 0.52, 1.22), size=0.65)
    lights.append(l_bounce)

    # Warm accent grazing the 3 rocket models on the left bookshelf
    l_shelf = add_light("WS_Light_ShelfModels", "AREA", (-0.64, 1.18, 1.56), energy=11.0, color=(1.0, 0.66, 0.28), target=(-1.12, 1.18, 1.48), size=0.45)
    lights.append(l_shelf)

    # Cool silver-blue moonlight placed JUST INSIDE the window plane (Y=1.52) aimed strictly inward/right
    # so the wooden mullions & sill NEVER blow out white while the room & engineer catch crisp moonlight!
    l_moon_win = add_light("WS_Light_WindowMoon", "AREA", (0.0, 1.52, 1.98), energy=26.0, color=(0.36, 0.64, 1.0), target=(0.32, 0.35, 0.96), size=1.15)
    if hasattr(l_moon_win.data, "spread"):
        l_moon_win.data.spread = math.radians(82.0)
    lights.append(l_moon_win)

    # Subtle crisp cool moonlight rim carving engineer's silver-streaked hair & right shoulder
    l_hair_rim = add_light("WS_Light_HairRim", "SPOT", (0.28, 1.50, 1.98), energy=18.0, color=(0.56, 0.80, 1.0), target=(0.64, 0.52, 1.32), size=0.22)
    l_hair_rim.data.spot_size = math.radians(58.0)
    l_hair_rim.data.spot_blend = 0.60
    lights.append(l_hair_rim)

    # Soft shadow-free golden dawn wash illuminating the overhead blueprint evenly for Frame 17 (ZERO shadow seam!)
    l_dawn_bp = add_light("WS_Light_DawnBlueprint", "AREA", (0.14, 0.72, 1.85), energy=0.0, color=(1.0, 0.80, 0.46), target=(-0.04, 0.56, DESK_TOP_Z), size=1.25)
    l_dawn_bp.data.use_shadow = False
    lights.append(l_dawn_bp)

    for lt in lights:
        lt.parent = ws_root
        lt.light_linking.receiver_collection = ws_col

    # Keep ALL directional study lights subdued during Frame 17 overhead so the paper is 100% evenly lit (zero vertical shadow seam!)
    set_keys(l_lamp_down.data, "energy", ((1, 34.0), (f_16, 36.0), (f_17 - 16, 4.0), (f_17, 0.5), (f_end, 0.5)))
    set_keys(l_lamp_key.data, "energy", ((1, 12.5), (f_16, 12.5), (f_17 - 16, 2.0), (f_17, 0.2), (f_end, 0.2)))
    set_keys(l_bounce.data, "energy", ((1, 4.2), (f_16, 4.2), (f_17 - 16, 1.0), (f_17, 0.2), (f_end, 0.2)))
    set_keys(l_shelf.data, "energy", ((1, 11.0), (f_16, 11.0), (f_17 - 16, 2.0), (f_17, 0.2), (f_end, 0.2)))
    set_keys(l_moon_win.data, "energy", ((1, 26.0), (f_16, 26.0), (f_17 - 16, 4.0), (f_17, 0.5), (f_end, 0.5)))
    set_keys(l_hair_rim.data, "energy", ((1, 18.0), (f_16, 18.0), (f_17 - 16, 2.0), (f_17, 0.0), (f_end, 0.0)))
    set_keys(bp_mat_info["dawn_wash"], "default_value", (
        (1, 0.0), (f_16, 0.0), (f_17 - 24, 0.18), (f_17, 0.68), (f_17 + 8, 0.85), (f_end, 0.85),
    ))
    set_keys(bp_mat_info["base_emit"], "default_value", (
        (1, 0.015), (f_16, 0.02), (f_17 - 16, 0.05), (f_17, 0.08), (f_end, 0.08),
    ))
    set_keys(l_dawn_bp.data, "energy", (
        (1, 0.0), (f_16, 0.0), (f_17 - 24, 14.0), (f_17, 40.0), (f_end, 40.0),
    ))

    return {
        "root": ws_root,
        "collection": ws_col,
        "engineer": eng,
        "blueprint": bp,
        "blueprint_mat": bp_mat_info,
        "lamp": lamp,
        "mug": mug_obj,
        "ruler": ruler_obj,
        "pencil": pencil_obj,
        "lights": lights,
    }
