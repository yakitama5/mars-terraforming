#!/usr/bin/env python3
"""Scene 04 1950s wooden study / workshop builder (Frames 14-17 — Cinema-Grade Stills Overhaul).

Local coordinate convention inside Workshop_Root:
  +Y : 12 o'clock (carved wooden triple window overlooking the Moonlit Ocean)
  +X :  3 o'clock (von Braun-inspired engineer seated angled directly toward the large blueprint)
  -X :  9 o'clock (bookshelf with 3 rocket models, glowing green banker's lamp, mug, slide rule, compass)
  -Y :  6 o'clock (camera pullback interior side)
  +Z :  up (floor at Z = 0.0, desk top surface at Z = 0.78)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from .blender_common import add_light, load_tripo_asset, set_smooth_shading
from .s02_skies import mix_colors, set_keys
from .s02_terrain import map_texture, math_node, noise_texture, ramp_texture
from .spec import resolve_texture

DESK_TOP_Z = 0.78
BP_CENTER = (-0.02, 0.54, DESK_TOP_Z + 0.0025)
BP_WIDTH = 1.00
BP_HEIGHT = BP_WIDTH * 9.0 / 16.0  # 0.5625 m

# Measured Saturn V elevation ratios inside tex_saturn_v_blueprint_clean.png (1664x936)
BP_ROCKET_AXIS_X_NORM = 0.5615
BP_ROCKET_TIP_Y_NORM = 0.0897
BP_ROCKET_BOT_Y_NORM = 0.8462


def _make_wood_material(
    name: str,
    dark_col: tuple[float, float, float],
    light_col: tuple[float, float, float],
    *,
    roughness: float = 0.30,
    grain_scale: float = 4.5,
    bump_strength: float = 0.055,
    coat: float = 0.45,
    coat_roughness: float = 0.16,
) -> Any:
    """Rich, finely grained antique mahogany / walnut wood with warm varnished sheen."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness

    coord = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (grain_scale * 0.40, grain_scale * 6.8, grain_scale * 2.2)
    nt.links.new(coord, mapping.inputs["Vector"])

    n_long = noise_texture(nt, mapping.outputs["Vector"], 3.0, 9.0, 0.66)
    n_long.inputs["Distortion"].default_value = 0.95
    n_fine = noise_texture(nt, mapping.outputs["Vector"], 16.0, 6.0, 0.58)
    grain = math_node(
        nt, "ADD",
        math_node(nt, "MULTIPLY", n_long.outputs["Fac"], 0.68),
        math_node(nt, "MULTIPLY", n_fine.outputs["Fac"], 0.32),
    )
    col = ramp_texture(nt, grain, ((0.20, dark_col), (0.80, light_col)), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])

    rough_var = math_node(nt, "ADD", max(0.06, roughness - 0.06), math_node(nt, "MULTIPLY", grain, 0.14))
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
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    coord = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    n = noise_texture(nt, coord, noise_scale, 5.0, 0.58)
    col_var = mix_colors(
        nt, "MIX", math_node(nt, "MULTIPLY", n.outputs["Fac"], 0.28),
        (*color, 1.0), (color[0] * 0.74, color[1] * 0.74, color[2] * 0.74, 1.0),
    )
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
    """Smooth glowing Victorian cased emerald-green glass shade (Z-height masked, ZERO texture mottling!) & antique brass."""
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
                nt.links.remove(bc_in.links[0])
                sep = nt.nodes.new("ShaderNodeSeparateColor")
                nt.links.new(src, sep.inputs["Color"])
                # Detect emerald glass shade cleanly (generous threshold so specular highlights on shade stay smooth emerald!)
                g_dom = math_node(nt, "SUBTRACT", sep.outputs["Green"], math_node(nt, "MULTIPLY", sep.outputs["Red"], 0.92))
                is_shade_col = map_texture(nt, g_dom, -0.01, 0.05)
                # Also combine with local/object Z (shade is upper 35% of the 0.38m lamp -> 100% uniform green glass!)
                gen = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
                sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
                nt.links.new(gen, sep_z.inputs["Vector"])
                is_shade_z = map_texture(nt, sep_z.outputs["Z"], 0.60, 0.72)
                is_green = math_node(nt, "MAXIMUM", is_shade_col, math_node(nt, "MULTIPLY", is_shade_z, map_texture(nt, sep.outputs["Green"], 0.08, 0.25)))

                # Authentic antique dark Victorian cased emerald glass (rich deep dark emerald, ZERO neon plastic green!)
                clean_bc = mix_colors(nt, "MIX", is_green, src, (0.008, 0.085, 0.018, 1.0))
                nt.links.new(clean_bc, bc_in)
                rim_warm = math_node(nt, "POWER", math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep_z.outputs["Z"], 0.62, 0.90)), 1.8)
                shade_glow = mix_colors(nt, "MIX", rim_warm, (0.010, 0.11, 0.022, 1.0), (0.14, 0.36, 0.055, 1.0))
                emit_col = mix_colors(nt, "MIX", is_green, (0.0, 0.0, 0.0, 1.0), shade_glow)
                nt.links.new(emit_col, bsdf.inputs["Emission Color"])
                nt.links.new(math_node(nt, "MULTIPLY", is_green, 0.48), bsdf.inputs["Emission Strength"])
                r_in = bsdf.inputs["Roughness"]
                if r_in.is_linked:
                    nt.links.remove(r_in.links[0])
                nt.links.new(math_node(nt, "ADD", math_node(nt, "MULTIPLY", is_green, 0.06), math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, is_green), 0.26)), r_in)
                if "Coat Weight" in bsdf.inputs:
                    nt.links.new(math_node(nt, "MULTIPLY", is_green, 1.0), bsdf.inputs["Coat Weight"])
                    bsdf.inputs["Coat Roughness"].default_value = 0.03


def _make_blueprint_material(previs_root: Path | None) -> dict[str, Any]:
    """Warm antique drafting parchment with crisp high-contrast ink readable in F14, F15, F16 & F17 (ZERO white blowout!)."""
    mat = bpy.data.materials.new("Mat_S04_SaturnV_Blueprint")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.04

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
        rgb.outputs[0].default_value = (0.76, 0.62, 0.42, 1.0)
        base_col = rgb.outputs[0]

    # Deepen ink blacks strongly so blueprint lines stay razor-sharp even under warm banker's lamp pool!
    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.inputs["Gamma"].default_value = 1.85
    nt.links.new(base_col, gamma.inputs["Color"])

    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.inputs["Bright"].default_value = -0.05
    bc.inputs["Contrast"].default_value = 0.22
    nt.links.new(gamma.outputs["Color"], bc.inputs["Color"])

    # Warm antique drafting vellum albedo (restrained luminance so desk lamp never clips paper to white!)
    warm_paper = mix_colors(nt, "MULTIPLY", 1.0, bc.outputs["Color"], (0.62, 0.48, 0.30, 1.0))
    nt.links.new(warm_paper, bsdf.inputs["Base Color"])

    n_paper = noise_texture(nt, uv, 160.0, 6.0, 0.65)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.001
    nt.links.new(n_paper.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Golden dawn corner wash for Frame 17 (protects dark ink lines!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    ur_grad = math_node(
        nt, "POWER",
        math_node(nt, "MULTIPLY", map_texture(nt, sep.outputs["X"], 0.40, 1.0), map_texture(nt, sep.outputs["Y"], 0.40, 1.0)),
        1.65,
    )
    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(base_col, rgb2bw.inputs["Color"])
    paper_mask = map_texture(nt, rgb2bw.outputs["Val"], 0.38, 0.82)

    dawn_wash = nt.nodes.new("ShaderNodeValue")
    dawn_wash.label = "BP_Dawn_Wash"
    dawn_wash.outputs[0].default_value = 0.0
    base_emit = nt.nodes.new("ShaderNodeValue")
    base_emit.label = "BP_Base_Emit"
    base_emit.outputs[0].default_value = 0.0

    dawn_tint = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", ur_grad, dawn_wash.outputs[0]), warm_paper, (1.0, 0.78, 0.42, 1.0))
    nt.links.new(dawn_tint, bsdf.inputs["Emission Color"])
    emit_amt = math_node(
        nt, "MULTIPLY",
        paper_mask,
        math_node(
            nt, "ADD",
            base_emit.outputs[0],
            math_node(nt, "MULTIPLY", dawn_wash.outputs[0], math_node(nt, "ADD", 0.06, math_node(nt, "MULTIPLY", ur_grad, 0.44))),
        ),
    )
    nt.links.new(emit_amt, bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return {"material": mat, "dawn_wash": dawn_wash.outputs[0], "base_emit": base_emit.outputs[0]}


def _make_orbit_sketch_material() -> Any:
    """Secondary hand-drawn orbital transfer sketch sheet resting beside the Saturn V blueprint (Frame 14/15)."""
    mat = bpy.data.materials.new("Mat_S04_OrbitSketch")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.05

    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    dx = math_node(nt, "SUBTRACT", sep.outputs["X"], 0.48)
    dy = math_node(nt, "SUBTRACT", sep.outputs["Y"], 0.52)
    r = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", dx, dx), math_node(nt, "MULTIPLY", dy, dy)), 0.0)
    ring1 = math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", r, 0.15), 0.0), 0.0045)
    ring2 = math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", r, 0.28), 0.0), 0.0045)
    ring3 = math_node(nt, "LESS_THAN", math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", r, 0.40), 0.0), 0.0045)
    rings = math_node(nt, "MAXIMUM", ring1, math_node(nt, "MAXIMUM", ring2, ring3))

    mdx = math_node(nt, "SUBTRACT", sep.outputs["X"], 0.64)
    mdy = math_node(nt, "SUBTRACT", sep.outputs["Y"], 0.44)
    mr = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", mdx, mdx), math_node(nt, "MULTIPLY", mdy, mdy)), 0.0)
    mars_dot = math_node(nt, "LESS_THAN", mr, 0.068)

    paper = (0.50, 0.39, 0.25, 1.0)
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", rings, 0.78), paper, (0.09, 0.06, 0.04, 1.0))
    col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", mars_dot, 0.85), col, (0.38, 0.13, 0.05, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Precision Armature & Bone-Local Hand Posing + Anti-Clipping Guard
# ---------------------------------------------------------------------------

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


def _orient_hand_world(arm: Any, side: str, finger_dir_w: Vector, palm_dir_w: Vector) -> None:
    """Orient L_Hand or R_Hand cleanly in world space using verified Tripo rig local axes:
      +Y = wrist->fingers
      L_Hand: -Z = palm, +Z = dorsal back of hand
      R_Hand: +Z = palm, -Z = dorsal back of hand
    """
    pb = arm.pose.bones.get(f"{side}_Hand")
    if pb is None:
        return
    bpy.context.view_layer.update()
    pb.rotation_mode = "QUATERNION"
    y_w = finger_dir_w.normalized()
    # Desired local +Z in world space
    z_want = (-palm_dir_w if side == "L" else palm_dir_w).normalized()
    # Orthogonalize x_w = y_w x z_want
    x_w = y_w.cross(z_want)
    if x_w.length < 1e-4:
        x_w = y_w.cross(Vector((0.0, 0.0, 1.0)))
    x_w.normalize()
    z_w = x_w.cross(y_w).normalized()
    target_mat3 = Matrix((
        (x_w.x, y_w.x, z_w.x),
        (x_w.y, y_w.y, z_w.y),
        (x_w.z, y_w.z, z_w.z),
    ))
    cur_mat3 = (arm.matrix_world @ pb.matrix).to_3x3().normalized()
    delta_w = (target_mat3 @ cur_mat3.transposed()).to_quaternion()
    _world_delta_bone(arm, f"{side}_Hand", delta_w)


def _curl_finger_local(arm: Any, side: str, finger: str, deg1: float, deg2: float, deg3: float, splay_deg: float = 0.0) -> None:
    """Curl a finger anatomically into the palm using its OWN local X hinge axis (always inward regardless of hand pose!)."""
    # Verified from forensic rig inspection:
    # L_Hand fingers: local +Z = dorsal -> -X rotation curls +Y toward -Z (palm)
    # R_Hand fingers: local +Z = palm   -> +X rotation curls +Y toward +Z (palm)
    sign = -1.0 if side == "L" else +1.0
    for seg, deg in ((1, deg1), (2, deg2), (3, deg3)):
        pb = arm.pose.bones.get(f"{side}_{finger}{seg}")
        if pb is None:
            continue
        pb.rotation_mode = "QUATERNION"
        q_curl = Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(sign * deg))
        if seg == 1 and abs(splay_deg) > 1e-3:
            q_splay = Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(sign * splay_deg))
            pb.rotation_quaternion = q_splay @ q_curl
        else:
            pb.rotation_quaternion = q_curl


def _pose_thumb_local(
    arm: Any,
    side: str,
    rot1_deg: tuple[float, float, float],
    rot2_deg: tuple[float, float, float],
    rot3_deg: tuple[float, float, float],
) -> None:
    for seg, rdeg in ((1, rot1_deg), (2, rot2_deg), (3, rot3_deg)):
        pb = arm.pose.bones.get(f"{side}_Thumb{seg}")
        if pb is None:
            continue
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Euler(tuple(math.radians(a) for a in rdeg), "XYZ").to_quaternion()


def _solve_2bone_ik_world(
    arm: Any,
    upper_name: str,
    lower_name: str,
    hand_name: str,
    target_world: Any,
    pole_world: Any,
    *,
    forearm_palm_hint: Vector | None = None,
    side: str = "",
) -> None:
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
    dist = max(abs(len1 - len2) + 0.01, min(to_t.length, len1 + len2 - 0.008))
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

    # Distribute pronation/supination twist onto the forearm (75%) so the wrist NEVER candy-wrap pinches!
    if forearm_palm_hint is not None and side in ("L", "R"):
        bpy.context.view_layer.update()
        f_mat = (arm.matrix_world @ l_pb.matrix).to_3x3().normalized()
        f_axis = (f_mat @ Vector((0.0, 1.0, 0.0))).normalized()
        cur_palm = (f_mat @ Vector((0.0, 0.0, -1.0 if side == "L" else 1.0))).normalized()
        cur_p = cur_palm - f_axis * cur_palm.dot(f_axis)
        want_p = forearm_palm_hint - f_axis * forearm_palm_hint.dot(f_axis)
        if cur_p.length > 1e-4 and want_p.length > 1e-4:
            cur_p.normalize()
            want_p.normalize()
            ang = math.atan2(f_axis.dot(cur_p.cross(want_p)), max(-1.0, min(1.0, cur_p.dot(want_p))))
            _world_delta_bone(arm, lower_name, Quaternion(f_axis, ang * 0.84))


def _min_hand_mesh_z(mesh_obj: Any, side: str, *, include_forearm: bool = False) -> float:
    """Measure exact minimum world Z of evaluated skinned vertices on Hand + Fingers (optionally Forearm)."""
    vg_names = ([f"{side}_Forearm"] if include_forearm else []) + [f"{side}_Hand"] + [
        f"{side}_{f}{s}" for f in ("Thumb", "Index", "Mid", "Ring", "Pinky") for s in (1, 2, 3)
    ]
    vg_idxs = {mesh_obj.vertex_groups[n].index for n in vg_names if n in mesh_obj.vertex_groups}
    target_vids = [
        v.index for v in mesh_obj.data.vertices
        if any(g.group in vg_idxs and g.weight > 0.35 for g in v.groups)
    ]
    if not target_vids:
        return 999.0
    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = mesh_obj.evaluated_get(deps)
    eval_mesh = eval_obj.to_mesh()
    try:
        mw = eval_obj.matrix_world
        min_z = min((mw @ eval_mesh.vertices[i].co).z for i in target_vids)
    finally:
        eval_obj.to_mesh_clear()
    return float(min_z)


def _flatten_thumb_dorsal(arm: Any, side: str) -> None:
    """Align thumb cleanly flush with the palm plane (zero downward dangle AND zero upward lift!)."""
    bpy.context.view_layer.update()
    h_pb = arm.pose.bones.get(f"{side}_Hand")
    t1 = arm.pose.bones.get(f"{side}_Thumb1")
    if not h_pb or not t1:
        return
    h_m3 = (arm.matrix_world @ h_pb.matrix).to_3x3().normalized()
    finger_w = (h_m3 @ Vector((0.0, 1.0, 0.0))).normalized()
    radial_w = (h_m3 @ Vector((1.0, 0.0, 0.0))).normalized()
    dorsal_w = (h_m3 @ Vector((0.0, 0.0, 1.0 if side == "L" else -1.0))).normalized()
    # Keep thumb comfortably aligned beside index finger, flush with desk/paper plane (dorsal_w <= 0.05!)
    t1_hd = arm.matrix_world @ t1.head
    want_dir1 = (finger_w * 0.84 + radial_w * 0.46 + dorsal_w * 0.06).normalized()
    _aim_bone_world(arm, f"{side}_Thumb1", t1_hd + want_dir1 * 0.08, child_name=f"{side}_Thumb2")
    t2 = arm.pose.bones.get(f"{side}_Thumb2")
    if t2:
        t2_hd = arm.matrix_world @ t2.head
        want_dir2 = (finger_w * 0.92 + radial_w * 0.34 + dorsal_w * 0.02).normalized()
        _aim_bone_world(arm, f"{side}_Thumb2", t2_hd + want_dir2 * 0.06, child_name=f"{side}_Thumb3")
    t3 = arm.pose.bones.get(f"{side}_Thumb3")
    if t3:
        t3_hd = arm.matrix_world @ t3.head
        want_dir3 = (finger_w * 0.95 + radial_w * 0.24 - dorsal_w * 0.03).normalized()
        _aim_bone_world(arm, f"{side}_Thumb3", t3_hd + want_dir3 * 0.05)


def _oppose_thumb_to_target(arm: Any, side: str, target_w: Vector) -> None:
    """Anatomically oppose Thumb1..3 in world space so Thumb3 tip cleanly meets target_w (e.g. Index3 pinch)."""
    for bn, ch in ((f"{side}_Thumb1", f"{side}_Thumb2"), (f"{side}_Thumb2", f"{side}_Thumb3"), (f"{side}_Thumb3", None)):
        pb = arm.pose.bones.get(bn)
        if pb is None:
            continue
        bpy.context.view_layer.update()
        hd = arm.matrix_world @ pb.head
        if ch and ch in arm.pose.bones:
            # Aim partially toward target (natural gentle arch on Thumb1/2, exact touch on Thumb3!)
            frac = 0.68 if bn.endswith("1") else 0.85
            cur_tip = arm.matrix_world @ arm.pose.bones[ch].head
            cur_d = (cur_tip - hd).normalized()
            want_d = (target_w - hd).normalized()
            q_d = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(cur_d.rotation_difference(want_d), frac)
            _world_delta_bone(arm, bn, q_d)
        else:
            _aim_bone_world(arm, bn, target_w)


def _reset_armature_pose(arm: Any) -> None:
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def _keyframe_all_pose_bones(arm: Any, frame: int) -> None:
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        pb.keyframe_insert(data_path="scale", frame=frame)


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


# ---------------------------------------------------------------------------
# Living Character Upgrades: Multi-Region PBR, Facial Shape Keys & Catchlight Eyes
# ---------------------------------------------------------------------------

def _build_von_braun_region_masks_and_expressions(eng: dict[str, Any]) -> dict[str, Any]:
    """Paint vertex-space Skin/Hair/Fabric region mask & sculpt real procedural facial expression shape keys
    using forensic millimeter measurements of char_von_braun_4k.glb (in 1.78m rest pose before posing!).
    """
    arm = eng["armature"]
    body_meshes = [o for o in eng["meshes"] if not o.name.startswith("Icosphere")]
    if not body_meshes or arm is None:
        return {}
    mesh_obj = body_meshes[0]
    mesh = mesh_obj.data

    bpy.context.view_layer.update()
    head_pb = arm.pose.bones["Head"]
    head_origin = arm.matrix_world @ head_pb.head
    inv_mesh_rot = mesh_obj.matrix_world.inverted().to_3x3()

    # Collect bone indices for accurate Skin vs Hair vs Fabric masking (strictly excluding rolled shirt sleeves!)
    head_vg_idx = mesh_obj.vertex_groups["Head"].index if "Head" in mesh_obj.vertex_groups else -1
    neck_vg_idx = mesh_obj.vertex_groups["Neck"].index if "Neck" in mesh_obj.vertex_groups else -1
    hand_vgs = {
        mesh_obj.vertex_groups[n].index
        for n in ("L_Hand", "R_Hand")
        if n in mesh_obj.vertex_groups
    }
    for side in ("L", "R"):
        for f in ("Thumb", "Index", "Mid", "Ring", "Pinky"):
            for s in (1, 2, 3):
                vn = f"{side}_{f}{s}"
                if vn in mesh_obj.vertex_groups:
                    hand_vgs.add(mesh_obj.vertex_groups[vn].index)
    forearm_vgs = {
        mesh_obj.vertex_groups[n].index
        for n in ("L_Forearm", "R_Forearm")
        if n in mesh_obj.vertex_groups
    }
    l_fore_head = arm.matrix_world @ arm.pose.bones["L_Forearm"].head
    l_hand_head = arm.matrix_world @ arm.pose.bones["L_Hand"].head
    r_fore_head = arm.matrix_world @ arm.pose.bones["R_Forearm"].head
    r_hand_head = arm.matrix_world @ arm.pose.bones["R_Hand"].head

    # 1. Paint S04_RegionMask (R=Skin, G=Hair, B=Fabric, A=EyeWetness) AND
    #          S04_SkinDetail (R=VascularRedness, G=FrownCrease, B=FingernailTint, A=TZoneSpec)
    attr = mesh.color_attributes.get("S04_RegionMask")
    if attr is None:
        attr = mesh.color_attributes.new(name="S04_RegionMask", type="FLOAT_COLOR", domain="POINT")
    det_attr = mesh.color_attributes.get("S04_SkinDetail")
    if det_attr is None:
        det_attr = mesh.color_attributes.new(name="S04_SkinDetail", type="FLOAT_COLOR", domain="POINT")

    # Identify fingertip bone tips for subtle fingernail & knuckle redness painting
    tip_vgs = {
        mesh_obj.vertex_groups[f"{sd}_{fn}3"].index
        for sd in ("L", "R") for fn in ("Thumb", "Index", "Mid", "Ring", "Pinky")
        if f"{sd}_{fn}3" in mesh_obj.vertex_groups
    }
    knuckle_vgs = {
        mesh_obj.vertex_groups[f"{sd}_{fn}1"].index
        for sd in ("L", "R") for fn in ("Index", "Mid", "Ring", "Pinky")
        if f"{sd}_{fn}1" in mesh_obj.vertex_groups
    }

    def _gauss(val: float, center: float, sigma: float) -> float:
        u = (val - center) / sigma
        return math.exp(-0.5 * u * u)

    head_rel_pts: dict[int, Vector] = {}
    scalp_verts: list[tuple[Vector, Vector, float]] = []  # (world_pos, world_normal, temple_silver)
    mesh_rot3 = mesh_obj.matrix_world.to_3x3().normalized()

    for v in mesh.vertices:
        p_w = mesh_obj.matrix_world @ v.co
        d = p_w - head_origin
        w_head = 0.0
        w_neck = 0.0
        w_hand = 0.0
        w_fore = 0.0
        w_tip = 0.0
        w_knk = 0.0
        for g in v.groups:
            if g.group == head_vg_idx:
                w_head = max(w_head, g.weight)
            elif g.group == neck_vg_idx:
                w_neck = max(w_neck, g.weight)
            if g.group in hand_vgs:
                w_hand = max(w_hand, g.weight)
            if g.group in forearm_vgs:
                w_fore = max(w_fore, g.weight)
            if g.group in tip_vgs:
                w_tip = max(w_tip, g.weight)
            if g.group in knuckle_vgs:
                w_knk = max(w_knk, g.weight)

        if w_head > 0.25:
            head_rel_pts[v.index] = d

        is_hair = 0.0
        is_eye = 0.0
        vasc_red = 0.0
        frown_c = 0.0
        nail_t = 0.0
        tzone = 0.25

        if w_head > 0.20:
            hair_z_thresh = 0.122 if d.x > 0.055 else (0.056 + 0.66 * max(0.0, d.x)) if d.x > 0.0 else 0.005
            in_ear = (abs(d.y) > 0.062 and 0.008 <= d.z <= 0.076 and -0.048 <= d.x <= 0.032)
            if d.z > hair_z_thresh and not in_ear:
                is_hair = min(1.0, (d.z - hair_z_thresh) / 0.018)
                if is_hair > 0.58:
                    # Temple silver-grey streaks (classic distinguished von Braun silver temples!)
                    temple_silver = _gauss(abs(d.y), 0.068, 0.024) * _gauss(d.z, 0.092, 0.032) * _gauss(d.x, 0.015, 0.045)
                    scalp_verts.append((p_w.copy(), (mesh_rot3 @ v.normal).normalized(), min(1.0, temple_silver)))
            if d.x > 0.072 and 0.058 <= d.z <= 0.070 and 0.024 <= abs(d.y) <= 0.038:
                is_eye = 1.0
            if d.x > 0.045 and is_hair < 0.4:
                # Realistic anatomical vascular redness (cheeks, nose tip, ears, lips!)
                w_cheek = _gauss(d.z, 0.032, 0.022) * _gauss(abs(d.y), 0.046, 0.020)
                w_nose = _gauss(d.z, 0.033, 0.014) * _gauss(abs(d.y), 0.0, 0.014) * _gauss(d.x, 0.120, 0.020)
                w_lips = _gauss(d.z, 0.005, 0.009) * _gauss(abs(d.y), 0.0, 0.022) * _gauss(d.x, 0.106, 0.016)
                vasc_red = min(1.0, 0.55 * w_cheek + 0.72 * w_nose + 0.85 * w_lips)
                # Glabellar twin vertical frown furrows + nasal-bridge crease + deep brow-socket shadow (for F15/F16!)
                w_glab_l = _gauss(d.z, 0.082, 0.012) * _gauss(d.y - 0.007, 0.0, 0.0045)
                w_glab_r = _gauss(d.z, 0.082, 0.012) * _gauss(d.y + 0.007, 0.0, 0.0045)
                w_nasal = _gauss(d.z, 0.070, 0.0055) * _gauss(abs(d.y), 0.0, 0.013)
                w_socket = _gauss(d.z, 0.073, 0.007) * _gauss(abs(d.y), 0.026, 0.014)
                frown_c = min(1.0, 1.0 * max(w_glab_l, w_glab_r) + 0.75 * w_nasal + 0.55 * w_socket)
                # Natural T-zone oiliness (smoother specular on forehead, nose bridge & cheekbones!)
                w_tzone = (
                    _gauss(d.z, 0.100, 0.020) * _gauss(abs(d.y), 0.0, 0.038)
                    + _gauss(d.z, 0.048, 0.022) * _gauss(abs(d.y), 0.0, 0.014)
                    + 0.7 * _gauss(d.z, 0.044, 0.014) * _gauss(abs(d.y), 0.042, 0.016)
                )
                tzone = min(1.0, 0.22 + 0.78 * w_tzone)
            elif in_ear:
                vasc_red = 0.72

        is_skin = 0.0
        if w_head > 0.25 and is_hair < 0.5:
            is_skin = 1.0 - is_hair
        elif w_neck > 0.35 and p_w.z > head_origin.z - 0.085:
            is_skin = 1.0 - is_hair
        elif w_hand > 0.30:
            is_skin = 1.0
            # Warm rosy knuckles & fingertip pads + subtle satin fingernails on dorsal distal tips!
            vasc_red = min(1.0, 0.48 * w_knk + 0.55 * w_tip)
            if w_tip > 0.65:
                n_w = (mesh_rot3 @ v.normal).normalized()
                # Dorsal side of rest-pose fingers is +Y (L) or -Y (R)
                is_dorsal = (n_w.y > 0.45) if p_w.y >= 0.0 else (n_w.y < -0.45)
                if is_dorsal:
                    nail_t = min(1.0, (w_tip - 0.65) / 0.25)
        elif w_fore > 0.35:
            if p_w.y >= 0.0:
                seg = l_hand_head - l_fore_head
                frac = (p_w - l_fore_head).dot(seg) / max(1e-5, seg.length_squared)
            else:
                seg = r_hand_head - r_fore_head
                frac = (p_w - r_fore_head).dot(seg) / max(1e-5, seg.length_squared)
            if frac > 0.32:
                is_skin = min(1.0, (frac - 0.32) / 0.12)

        is_fabric = max(0.0, 1.0 - max(is_skin, is_hair))
        attr.data[v.index].color = (is_skin, is_hair, is_fabric, is_eye)
        det_attr.data[v.index].color = (vasc_red, frown_c, nail_t, tzone)

    # 2. Build Real 3D Combed Hair-Strand Ribbons Deforming Rigidly With the Head Bone!
    # Replaces clay-like sculpted hair silhouette with ~2,200 fine tapered swept silver-chestnut locks!
    hair_obj = _build_von_braun_hair_strands(eng, mesh_obj, arm, head_origin, scalp_verts)

    # 3. Sculpt Real Procedural Facial Expression Shape Keys!
    if mesh.shape_keys is None:
        mesh_obj.shape_key_add(name="Basis", from_mix=False)

    # Shape Key A: Contemplative Moon-Gazing Expression (Frame 14)
    sk_dream = mesh_obj.shape_key_add(name="Expr_Dreaming_F14", from_mix=False)
    for vid, d in head_rel_pts.items():
        if d.x < 0.045:
            continue
        disp_w = Vector((0.0, 0.0, 0.0))
        # Clearly OPEN admiring eyes & lifted brows gazing UP at Full Moon (visible iris & moonlight catchlight in CU1!)
        w_eye_up = _gauss(d.z, 0.071, 0.008) * _gauss(abs(d.y), 0.031, 0.014) * _gauss(d.x, 0.085, 0.020)
        disp_w.z += 0.0046 * w_eye_up
        w_eye_lo = _gauss(d.z, 0.058, 0.006) * _gauss(abs(d.y), 0.031, 0.013) * _gauss(d.x, 0.085, 0.018)
        disp_w.z -= 0.0014 * w_eye_lo
        w_brow_out = _gauss(d.z, 0.085, 0.010) * _gauss(abs(d.y), 0.036, 0.016) * _gauss(d.x, 0.090, 0.020)
        disp_w.z += 0.0032 * w_brow_out
        # Subtle warm serene mouth-corner lift (gentle thoughtful wonder, not grinning!)
        w_mouth_c = _gauss(d.z, 0.003, 0.009) * _gauss(abs(d.y), 0.026, 0.010) * _gauss(d.x, 0.098, 0.018)
        disp_w.z += 0.0024 * w_mouth_c
        disp_w.x -= 0.0014 * w_mouth_c
        if disp_w.length > 1e-6:
            sk_dream.data[vid].co = mesh.vertices[vid].co + (inv_mesh_rot @ disp_w)

    # Shape Key B: Deeply Focused Drafting Expression with Sculpted Glabellar Furrows (Frames 15 & 16!)
    sk_focus = mesh_obj.shape_key_add(name="Expr_Focused_Drafting", from_mix=False)
    for vid, d in head_rel_pts.items():
        if d.x < 0.045:
            continue
        disp_w = Vector((0.0, 0.0, 0.0))
        # Strong lowered & pinched corrugator brows
        w_inner_brow = _gauss(d.z, 0.084, 0.012) * _gauss(abs(d.y), 0.020, 0.018) * _gauss(d.x, 0.095, 0.022)
        disp_w.z -= 0.0062 * w_inner_brow
        disp_w.x += 0.0034 * w_inner_brow
        disp_w.y -= (0.0032 if d.y >= 0.0 else -0.0032) * w_inner_brow
        # Deep twin vertical glabellar frown valleys (|y| ~ 0.007 pushed IN, flanking muscle ridges |y| ~ 0.016 pushed OUT!)
        w_val_c = _gauss(d.z, 0.083, 0.013) * _gauss(abs(d.y), 0.005, 0.005) * _gauss(d.x, 0.095, 0.020)
        w_ridge = _gauss(d.z, 0.084, 0.013) * _gauss(abs(d.y), 0.016, 0.006) * _gauss(d.x, 0.095, 0.020)
        disp_w.x -= 0.0044 * w_val_c
        disp_w.x += 0.0034 * w_ridge
        # Subtle horizontal forehead concentration creases above brows
        w_fh1 = _gauss(d.z, 0.096, 0.0035) * _gauss(abs(d.y), 0.0, 0.032) * _gauss(d.x, 0.095, 0.020)
        w_fh2 = _gauss(d.z, 0.104, 0.0035) * _gauss(abs(d.y), 0.0, 0.028) * _gauss(d.x, 0.095, 0.020)
        disp_w.x -= 0.0018 * (w_fh1 + w_fh2)
        # OPEN upper eyelids cleanly (+0.0042) under the intensely furrowed brow so eyes & catchlight are clearly visible in CU2!
        w_lid_up = _gauss(d.z, 0.070, 0.007) * _gauss(abs(d.y), 0.031, 0.013) * _gauss(d.x, 0.085, 0.018)
        disp_w.z += 0.0042 * w_lid_up
        w_lid_lo = _gauss(d.z, 0.058, 0.006) * _gauss(abs(d.y), 0.031, 0.012) * _gauss(d.x, 0.085, 0.018)
        disp_w.z -= 0.0012 * w_lid_lo
        # Determined firmly set lips & tensed jaw
        w_lips = _gauss(d.z, 0.004, 0.009) * _gauss(abs(d.y), 0.012, 0.018) * _gauss(d.x, 0.106, 0.016)
        disp_w.x -= 0.0022 * w_lips
        disp_w.z -= 0.0010 * w_lips
        if disp_w.length > 1e-6:
            sk_focus.data[vid].co = mesh.vertices[vid].co + (inv_mesh_rot @ disp_w)

    return {
        "mesh_obj": mesh_obj,
        "hair_obj": hair_obj,
        "sk_dream": sk_dream,
        "sk_focus": sk_focus,
        "corneas": [],
    }


def _build_von_braun_hair_strands(
    eng: dict[str, Any],
    mesh_obj: Any,
    arm: Any,
    head_origin: Vector,
    scalp_verts: list[tuple[Vector, Vector, float]],
) -> Any:
    """Build 6,500 ultra-fine native Blender 4.5 Cycles 3D rounded Hair Curves (radius 0.36mm -> 0.08mm)
    sweeping smoothly over von Braun's sculpted 1950s hair waves, shaded with real Principled Hair BSDF
    (Marschner dual-lobe anisotropic specular + natural salt-and-pepper silver temple streaks) and parented
    100% rigidly to the Head bone! (ZERO flat ribbon/feather/scale artifacts!)
    """
    if not scalp_verts:
        return None
    bpy.context.view_layer.update()

    # Subsample/jitter ~22,000 ultra-fine silky hair strands smoothly hugging von Braun's sculpted 1950s hair waves!
    n_target = 22000
    n_src = len(scalp_verts)
    n_pts = 7

    positions: list[float] = []
    radii: list[float] = []
    silver_vals: list[float] = []

    for idx in range(n_target):
        p_w, n_w, silver_t = scalp_verts[(idx * 7919) % n_src]
        h1 = math.sin(idx * 12.9898 + 0.3) * 43758.5453
        r1 = h1 - math.floor(h1)
        h2 = math.sin(idx * 78.233 + 1.9) * 43758.5453
        r2 = h2 - math.floor(h2)
        h3 = math.sin(idx * 37.719 + 4.1) * 43758.5453
        r3 = h3 - math.floor(h3)

        d = p_w - head_origin
        side_sign = 1.0 if d.y >= 0.0 else -1.0
        # Smooth, tightly combed 1950s wave sweeping backward & slightly right (ZERO spiky/wire lift!)
        if d.z > 0.130:
            flow_w = Vector((-0.92, -0.30 + 0.08 * (r1 - 0.5), -0.02 - 0.18 * max(0.0, -d.x / 0.10)))
        else:
            flow_w = Vector((-0.92, side_sign * 0.03, -0.36 + 0.08 * (r1 - 0.5)))
        tang = flow_w - n_w * flow_w.dot(n_w)
        if tang.length < 1e-4:
            tang = Vector((-1.0, 0.0, 0.0))
        tang.normalize()
        side_v = tang.cross(n_w).normalized()
        if side_v.length < 1e-4:
            side_v = Vector((0.0, 1.0, 0.0))

        # Tight velvety scalp coverage with silky 0.16mm -> 0.035mm strands hugging the wave contour flush!
        root_w = p_w + tang * ((r1 - 0.5) * 0.0045) + side_v * ((r2 - 0.5) * 0.0045)
        base_len = (0.024 + 0.008 * r3) if d.z > 0.118 else (0.015 + 0.006 * r3)
        lift = 0.0007 if d.z > 0.124 else 0.0004
        root_r = 0.00016 + 0.00005 * r1

        # Distinguished 1950s salt-and-pepper slate grey hair (matching Storyboard F14/F15/F16!)
        is_silver = 1.0 if (r2 < (0.28 + 0.58 * silver_t)) else 0.0
        silver_vals.append(is_silver)

        for s in range(n_pts):
            t = s / (n_pts - 1)
            wave = math.sin(t * math.pi * 1.05 + d.y * 18.0 + r1 * 1.2) * 0.0012 * t
            # Hug scalp contour seamlessly so tips NEVER poke outward like spikes or wire!
            arch = math.sin(t * math.pi) * lift - 0.0014 * (t * t) - 0.0008 * (1.0 - t)
            pt = root_w + tang * (base_len * t) + n_w * arch + side_v * wave
            pt.z -= 0.0016 * (t * t)
            positions.extend((pt.x, pt.y, pt.z))
            radii.append(root_r * (1.0 - 0.78 * (t ** 1.25)))

    curves = bpy.data.hair_curves.new("WS_Engineer_HairCurves_Data")
    curves.add_curves([n_pts] * n_target)
    curves.points.foreach_set("position", positions)
    curves.points.foreach_set("radius", radii)
    silv_attr = curves.attributes.new("S04_HairSilver", "FLOAT", "CURVE")
    silv_attr.data.foreach_set("value", silver_vals)

    hair_obj = bpy.data.objects.new("WS_Engineer_HairCurves", curves)
    bpy.context.scene.collection.objects.link(hair_obj)

    head_pb = arm.pose.bones["Head"]
    bone_tail_world = arm.matrix_world @ head_pb.matrix @ Matrix.Translation((0.0, head_pb.length, 0.0))
    hair_obj.parent = arm
    hair_obj.parent_type = "BONE"
    hair_obj.parent_bone = "Head"
    hair_obj.matrix_parent_inverse = bone_tail_world.inverted()
    hair_obj.matrix_basis = Matrix.Identity(4)

    # Physical Marschner Principled Hair BSDF in DIRECT COLOR mode: cool charcoal-slate + distinguished silver-grey!
    # (Eliminates warm golden-blond cast under lamp light -> exact Storyboard salt-and-pepper grey!)
    mat_h = bpy.data.materials.new("Mat_WS_EngineerPrincipledHair")
    mat_h.use_nodes = True
    nt = mat_h.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    hbsdf = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hbsdf.parametrization = "COLOR"
    if hasattr(hbsdf, "model"):
        hbsdf.model = "CHIANG"

    a_silv = nt.nodes.new("ShaderNodeAttribute")
    a_silv.attribute_name = "S04_HairSilver"
    hinfo = nt.nodes.new("ShaderNodeHairInfo")
    # Combine per-strand silver-at-temples attribute with subtle per-strand hair randomness
    silv_var = math_node(
        nt,
        "ADD",
        a_silv.outputs["Fac"],
        math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", hinfo.outputs["Random"], 0.5), 0.18),
    )
    hair_col = mix_colors(nt, "MIX", silv_var, (0.042, 0.045, 0.052, 1.0), (0.22, 0.24, 0.28, 1.0))
    nt.links.new(hair_col, hbsdf.inputs["Color"])
    if "Roughness" in hbsdf.inputs:
        hbsdf.inputs["Roughness"].default_value = 0.45
    if "Radial Roughness" in hbsdf.inputs:
        hbsdf.inputs["Radial Roughness"].default_value = 0.54
    if "Coat" in hbsdf.inputs:
        hbsdf.inputs["Coat"].default_value = 0.0
    if "Random Roughness" in hbsdf.inputs:
        hbsdf.inputs["Random Roughness"].default_value = 0.14
    nt.links.new(hbsdf.outputs["BSDF"], out.inputs["Surface"])
    hair_obj.data.materials.append(mat_h)

    eng["meshes"].append(hair_obj)
    return hair_obj


def _calibrate_von_braun_cinema_shader(eng: dict[str, Any]) -> dict[str, Any]:
    """True multi-region feature-film chiaroscuro PBR shader for char_von_braun_4k.glb using S04_RegionMask + S04_SkinDetail:
      - Skin (R): Organic vascular mottling + T-zone roughness variation + Random Walk SSS (0.22) + Cavity AO + animated FrownCrease shadow + fine pores!
      - Hair scalp (G): Dark matte under-layer beneath 3D combed hair strands (zero clay highlight!)
      - Fabric (B): Crisp matte woven cotton shirt & tweed vest darkened to Value=0.66 + strong fold AO (ZERO white blowout!)
      - Eyes (A): Wet glossy catchlight directly on eye surface (ZERO protruding bubble!)
    """
    frown_nodes: list[Any] = []
    for obj in eng["meshes"]:
        if obj.name.startswith("Icosphere") or obj.type == "CURVES":
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue

            vcol = nt.nodes.new("ShaderNodeVertexColor")
            vcol.layer_name = "S04_RegionMask"
            sep_m = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(vcol.outputs["Color"], sep_m.inputs["Color"])
            m_skin = sep_m.outputs["Red"]
            m_hair = sep_m.outputs["Green"]
            m_fab = sep_m.outputs["Blue"]
            m_eye = vcol.outputs["Alpha"]

            vdet = nt.nodes.new("ShaderNodeVertexColor")
            vdet.layer_name = "S04_SkinDetail"
            sep_d = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(vdet.outputs["Color"], sep_d.inputs["Color"])
            d_vasc = sep_d.outputs["Red"]
            d_frown = sep_d.outputs["Green"]
            d_nail = sep_d.outputs["Blue"]
            d_tzone = vdet.outputs["Alpha"]

            frown_weight = nt.nodes.new("ShaderNodeValue")
            frown_weight.label = "S04_FrownCreaseWeight"
            frown_weight.outputs[0].default_value = 0.0
            frown_nodes.append(frown_weight.outputs[0])

            obj_pos = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
            n_mottle_lo = noise_texture(nt, obj_pos, 18.0, 5.0, 0.58)
            n_mottle_hi = noise_texture(nt, obj_pos, 95.0, 6.0, 0.62)

            # Cavity & fold Ambient Occlusion (carves realistic shadows between fingers, knuckles, eyelids, under chin & shirt folds!)
            ao_skin = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao_skin.samples = 8
            ao_skin.inputs["Distance"].default_value = 0.024
            ao_fab = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao_fab.samples = 8
            ao_fab.inputs["Distance"].default_value = 0.070

            # 1. Rich organic chiaroscuro Base Color calibration
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                orig_bc = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])

                # Strongly lift pitch-black baked ear-concha shadows in Tripo albedo toward warm translucent skin (ZERO black ear hole!)
                orig_skin_lifted = mix_colors(nt, "LIGHTEN", 1.0, orig_bc, (0.30, 0.155, 0.105, 1.0))

                # Skin: rich natural warm tone with micro-variation, vascular flush & warm translucent SSS!
                hsv_skin = nt.nodes.new("ShaderNodeHueSaturation")
                hsv_skin.inputs["Hue"].default_value = 0.502
                hsv_skin.inputs["Saturation"].default_value = 0.92
                hsv_skin.inputs["Value"].default_value = 0.68
                nt.links.new(orig_skin_lifted, hsv_skin.inputs["Color"])

                # Multi-frequency organic epidermal color variation (subtle warm/cool freckles & capillaries, ZERO plastic wax!)
                mottle_col = mix_colors(nt, "MIX", n_mottle_hi.outputs["Fac"], (0.88, 0.85, 0.85, 1.0), (1.10, 0.95, 0.88, 1.0))
                skin_c = mix_colors(nt, "MULTIPLY", 0.44, hsv_skin.outputs["Color"], mottle_col)
                # Natural rosy hemoglobin warmth on cheeks, nose tip, ears, lips, knuckles & fingertips
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", d_vasc, 0.48), skin_c, (0.52, 0.14, 0.088, 1.0))
                # Subtle pale pinkish-ivory satin fingernails on dorsal distal fingertips
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", d_nail, 0.56), skin_c, (0.56, 0.40, 0.34, 1.0))
                # Animated glabellar frown & brow-socket darkening (0.0 in F14 -> 1.0 in F15/F16!)
                frown_mask = math_node(nt, "MULTIPLY", d_frown, frown_weight.outputs[0])
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", frown_mask, 0.54), skin_c, (0.16, 0.062, 0.040, 1.0))
                # Warm reddish-brown crevice AO floor (0.58 minimum -> ZERO black ear cavity, crisp subtle joint folds!)
                ao_warm = mix_colors(nt, "MIX", ao_skin.outputs["AO"], (0.58, 0.32, 0.22, 1.0), (1.0, 1.0, 1.0, 1.0))
                skin_c = mix_colors(nt, "MULTIPLY", 0.46, skin_c, ao_warm)

                # Cool charcoal-slate under-scalp beneath the 16,000 silky silver-grey Cycles Hair Curves
                hsv_hair = nt.nodes.new("ShaderNodeHueSaturation")
                hsv_hair.inputs["Hue"].default_value = 0.50
                hsv_hair.inputs["Saturation"].default_value = 0.18
                hsv_hair.inputs["Value"].default_value = 0.28
                nt.links.new(orig_bc, hsv_hair.inputs["Color"])

                # Crisp matte shirt & tweed vest (Value=0.64 + strong fold AO prevents white sleeve blowout in F16!)
                hsv_fab = nt.nodes.new("ShaderNodeHueSaturation")
                hsv_fab.inputs["Hue"].default_value = 0.50
                hsv_fab.inputs["Saturation"].default_value = 0.88
                hsv_fab.inputs["Value"].default_value = 0.64
                nt.links.new(orig_bc, hsv_fab.inputs["Color"])
                fab_c = mix_colors(nt, "MULTIPLY", 0.72, hsv_fab.outputs["Color"], ao_fab.outputs["AO"])

                bc1 = mix_colors(nt, "MIX", m_skin, fab_c, skin_c)
                bc_final = mix_colors(nt, "MIX", m_hair, bc1, hsv_hair.outputs["Color"])
                nt.links.new(bc_final, bc_in)

            # 2. Spatially varying Roughness (T-zone oily ~0.34 vs matte cheeks/arms ~0.56 + fine pore variation; matte fabric 0.90!)
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                nt.links.remove(r_in.links[0])
            r_skin_base = math_node(nt, "SUBTRACT", 0.58, math_node(nt, "MULTIPLY", d_tzone, 0.22))
            r_skin_var = math_node(nt, "ADD", r_skin_base, math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", n_mottle_hi.outputs["Fac"], 0.5), 0.14))
            # Nails slightly smoother (0.28)
            r_skin = math_node(nt, "SUBTRACT", r_skin_var, math_node(nt, "MULTIPLY", d_nail, 0.20))
            r_sh = math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_skin, r_skin), math_node(nt, "MULTIPLY", m_hair, 0.78))
            r_all = math_node(nt, "ADD", r_sh, math_node(nt, "MULTIPLY", m_fab, 0.90))
            r_eye = math_node(nt, "MULTIPLY", r_all, math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", m_eye, 0.92)))
            nt.links.new(r_eye, r_in)

            bsdf.inputs["Specular IOR Level"].default_value = 0.36

            # 3. Living Random Walk SSS strictly on Skin (0.48 with deeper warm red radius = glowing ears, nostrils & living skin!)
            if "Subsurface Weight" in bsdf.inputs:
                if hasattr(bsdf, "subsurface_method"):
                    bsdf.subsurface_method = "RANDOM_WALK"
                nt.links.new(math_node(nt, "MULTIPLY", m_skin, 0.48), bsdf.inputs["Subsurface Weight"])
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.018
            if "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.40, 0.22)

            if "Anisotropic" in bsdf.inputs:
                nt.links.new(math_node(nt, "MULTIPLY", m_hair, 0.45), bsdf.inputs["Anisotropic"])
            if "Sheen Weight" in bsdf.inputs:
                sheen_w = math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_fab, 0.78), math_node(nt, "MULTIPLY", m_skin, 0.06))
                nt.links.new(sheen_w, bsdf.inputs["Sheen Weight"])
            if "Coat Weight" in bsdf.inputs:
                # Glossy wet catchlight on eyes + natural sebum oil sheen on forehead/nose T-zone + satin fingernails!
                tzone_sebum = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", m_skin, d_tzone), 0.16)
                coat_w = math_node(nt, "MAXIMUM", math_node(nt, "MULTIPLY", m_eye, 1.0), math_node(nt, "MAXIMUM", math_node(nt, "MULTIPLY", d_nail, 0.42), tzone_sebum))
                nt.links.new(coat_w, bsdf.inputs["Coat Weight"])
                bsdf.inputs["Coat Roughness"].default_value = 0.24

            # 4. High-Resolution Multi-Region Micro-Bump (true 1.2mm skin pores + knuckle/tendon folds + fine 1.6mm wool tweed weave!)
            n_pore = noise_texture(nt, obj_pos, 1350.0, 6.0, 0.66)
            n_crease = noise_texture(nt, obj_pos, 260.0, 5.0, 0.62)
            n_fab = noise_texture(nt, obj_pos, 1150.0, 6.0, 0.72)

            skin_h = math_node(
                nt, "ADD",
                math_node(nt, "MULTIPLY", n_pore.outputs["Fac"], 0.48),
                math_node(nt, "MULTIPLY", n_crease.outputs["Fac"], 0.34),
            )
            h_comb = math_node(
                nt, "ADD",
                math_node(nt, "MULTIPLY", skin_h, m_skin),
                math_node(nt, "MULTIPLY", n_fab.outputs["Fac"], math_node(nt, "MULTIPLY", m_fab, 0.36)),
            )

            norm_in = bsdf.inputs["Normal"]
            base_norm = norm_in.links[0].from_socket if norm_in.is_linked else None
            for node in nt.nodes:
                if node.type == "NORMAL_MAP":
                    node.inputs["Strength"].default_value = 0.56
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.58
            bump.inputs["Distance"].default_value = 0.0018
            nt.links.new(h_comb, bump.inputs["Height"])
            if base_norm is not None:
                nt.links.new(base_norm, bump.inputs["Normal"])
            nt.links.new(bump.outputs["Normal"], norm_in)
    return {"frown_weights": frown_nodes}


# ---------------------------------------------------------------------------
# Anatomical Posing Across Frames 14, 15, 16, 17 (With Automated Anti-Clipping!)
# ---------------------------------------------------------------------------

def _pose_engineer_frame(
    arm: Any,
    mesh_obj: Any,
    *,
    mode: str,
    frame: int,
    moon_target_local: Vector,
) -> dict[str, Vector]:
    """Author an anatomically accurate, anti-clipped seated pose in workshop local space and keyframe all bones."""
    _reset_armature_pose(arm)

    # Local forward direction of engineer in rest pose (BEFORE any spine/neck/head rotations!)
    eng_fwd = (arm.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    eng_left = (arm.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
    eng_up = Vector((0.0, 0.0, 1.0))

    # Capture EXACT rest-pose Head bone matrix so _aim_head_world is 100% immune to Mixamo/Tripo bone roll!
    # At rest, the character's anatomical face basis is R_rest = [eng_fwd | eng_left | eng_up].
    # Thus for ANY posed Head bone matrix M_head, its current anatomical face basis in world space is:
    #   R_face_cur = M_head @ (M_head_rest^T @ R_rest)
    head_rest_m3 = (arm.matrix_world @ arm.pose.bones["Head"].matrix).to_3x3().normalized()
    r_rest_face = Matrix((
        (eng_fwd.x, eng_left.x, eng_up.x),
        (eng_fwd.y, eng_left.y, eng_up.y),
        (eng_fwd.z, eng_left.z, eng_up.z),
    ))
    head_local_to_face = head_rest_m3.transposed() @ r_rest_face

    pitch_fwd = lambda deg: Quaternion(eng_left, math.radians(deg))
    yaw_left = lambda deg: Quaternion(eng_up, math.radians(deg))
    roll_cw = lambda deg: Quaternion(eng_fwd, math.radians(deg))

    # Seated legs tucked cleanly under desk
    pelv_w = arm.matrix_world @ arm.pose.bones["Pelvis"].head
    _solve_2bone_ik_world(
        arm, "L_Thigh", "L_Calf", "L_Foot",
        pelv_w + eng_fwd * 0.36 + eng_left * 0.14 + Vector((0.0, 0.0, -0.52)),
        pelv_w + eng_fwd * 0.45 + eng_left * 0.16 + Vector((0.0, 0.0, -0.05)),
    )
    _solve_2bone_ik_world(
        arm, "R_Thigh", "R_Calf", "R_Foot",
        pelv_w + eng_fwd * 0.36 - eng_left * 0.14 + Vector((0.0, 0.0, -0.52)),
        pelv_w + eng_fwd * 0.45 - eng_left * 0.16 + Vector((0.0, 0.0, -0.05)),
    )

    def _solve_clamped_arm(
        side: str,
        wrist_target: Vector,
        pole_w: Vector,
        finger_dir: Vector,
        palm_dir: Vector,
        finger_fn: Any,
        min_z_surface: float,
        *,
        settle_down: bool = True,
    ) -> Vector:
        """Bidirectional physical contact solver: lifts if clipping (< min_z_surface) AND lowers if floating
        (> min_z_surface + 0.0018) so hands physically kiss the desk/blueprint within 0.5-1.8mm and cast real contact shadows!
        """
        t = wrist_target.copy()
        for _ in range(7):
            _solve_2bone_ik_world(
                arm, f"{side}_Upperarm", f"{side}_Forearm", f"{side}_Hand",
                t, pole_w, forearm_palm_hint=palm_dir, side=side,
            )
            _orient_hand_world(arm, side, finger_dir, palm_dir)
            finger_fn()
            bpy.context.view_layer.update()
            mz = _min_hand_mesh_z(mesh_obj, side, include_forearm=False)
            if mz < min_z_surface:
                t.z += (min_z_surface - mz) + 0.0007
            elif settle_down and mz > min_z_surface + 0.0018:
                t.z -= min(0.015, (mz - (min_z_surface + 0.0006)) * 0.85)
            else:
                break
        return t

    def _get_face_basis_world() -> tuple[Vector, Vector, Vector]:
        """Return exact current world-space (face_fwd, face_left, face_up) regardless of Head bone roll!"""
        bpy.context.view_layer.update()
        cur_m3 = (arm.matrix_world @ arm.pose.bones["Head"].matrix).to_3x3().normalized()
        r_face = cur_m3 @ head_local_to_face
        f_fwd = Vector((r_face[0][0], r_face[1][0], r_face[2][0])).normalized()
        f_left = Vector((r_face[0][1], r_face[1][1], r_face[2][1])).normalized()
        f_up = Vector((r_face[0][2], r_face[1][2], r_face[2][2])).normalized()
        return f_fwd, f_left, f_up

    def _aim_head_world(gaze_dir_w: Vector, *, roll_deg: float = 0.0, neck_share: float = 0.42) -> None:
        """Exact roll-free 3D world-space head gaze solver using captured anatomical rest-pose face basis!"""
        x_w = gaze_dir_w.normalized()
        up_ref = Vector((0.0, 0.0, 1.0))
        y_w = up_ref.cross(x_w)
        if y_w.length < 1e-4:
            y_w = Vector((-1.0, 0.0, 0.0))
        y_w.normalize()
        z_w = x_w.cross(y_w).normalized()
        if abs(roll_deg) > 1e-3:
            rq = Quaternion(x_w, math.radians(roll_deg))
            y_w = (rq @ y_w).normalized()
            z_w = (rq @ z_w).normalized()
        target_face_m3 = Matrix((
            (x_w.x, y_w.x, z_w.x),
            (x_w.y, y_w.y, z_w.y),
            (x_w.z, y_w.z, z_w.z),
        ))
        bpy.context.view_layer.update()
        cur_face_m3 = (arm.matrix_world @ arm.pose.bones["Head"].matrix).to_3x3().normalized() @ head_local_to_face
        delta_total = (target_face_m3 @ cur_face_m3.transposed()).to_quaternion()
        _world_delta_bone(arm, "Neck", Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(delta_total, neck_share))
        bpy.context.view_layer.update()
        cur_face_m3_after = (arm.matrix_world @ arm.pose.bones["Head"].matrix).to_3x3().normalized() @ head_local_to_face
        delta_rem = (target_face_m3 @ cur_face_m3_after.transposed()).to_quaternion()
        _world_delta_bone(arm, "Head", delta_rem)
        bpy.context.view_layer.update()

    def _solve_natural_drafting_right(
        wrist_init: Vector,
        elbow_pole: Vector,
        finger_dir: Vector,
        palm_dir: Vector,
        bp_top_z: float,
        *,
        preferred_shaft_dir: Vector | None = None,
    ) -> tuple[Vector, Euler]:
        """Anatomically natural right-handed drafting tripod grip with exact 0.5-1.5mm paper contact!
        1. Poses R_Hand in a relaxed writing posture with pinky/ulnar edge kissing the blueprint (0.5-1.5mm).
        2. Curls Index & Mid into a crisp drafting pinch, Ring & Pinky tucked naturally underneath.
        3. Opposes R_Thumb1..3 directly in world space so Thumb3 pad visibly meets Index3 tip!
        4. Places the drafting pencil along a crisp 48-54 deg draftsman slant passing directly through
           pinch_pt & purlicue web so the graphite tip touches the blueprint right beside the Saturn V & brass ruler!
        """
        def _tripod_fingers() -> None:
            # Open graceful draftsman tripod arch: Index lifted slightly so 2.6cm tapered cedar cone & graphite tip are 100% VISIBLE in CU3!
            _curl_finger_local(arm, "R", "Index", 20.0, 32.0, 18.0, splay_deg=5.0)
            _curl_finger_local(arm, "R", "Mid", 36.0, 48.0, 26.0, splay_deg=-1.0)
            _curl_finger_local(arm, "R", "Ring", 58.0, 74.0, 44.0, splay_deg=-5.0)
            _curl_finger_local(arm, "R", "Pinky", 68.0, 82.0, 50.0, splay_deg=-8.0)
            bpy.context.view_layer.update()
            # Taper swollen Tripo R_Thumb2/3 clay bulk so thumb looks slender & anatomical!
            for tbn, sc in (("R_Thumb2", (0.86, 0.96, 0.86)), ("R_Thumb3", (0.74, 0.90, 0.74))):
                tpb = arm.pose.bones.get(tbn)
                if tpb is not None:
                    tpb.scale = sc
            h_m3_tmp = (arm.matrix_world @ arm.pose.bones["R_Hand"].matrix).to_3x3().normalized()
            radial_tmp = (h_m3_tmp @ Vector((1.0, 0.0, 0.0))).normalized()
            palm_tmp = (h_m3_tmp @ Vector((0.0, 0.0, 1.0))).normalized()
            idx_tip = arm.matrix_world @ arm.pose.bones["R_Index3"].tail
            mid_side = (arm.matrix_world @ arm.pose.bones["R_Mid3"].head) * 0.40 + (arm.matrix_world @ arm.pose.bones["R_Mid3"].tail) * 0.60
            # Leave exact 8mm barrel slot between Index tip pad and opposing Thumb tip pad right above Mid finger!
            barrel_pt = idx_tip * 0.68 + mid_side * 0.32 + palm_tmp * 0.004
            thumb_contact = barrel_pt + radial_tmp * 0.008 + palm_tmp * 0.003
            _oppose_thumb_to_target(arm, "R", thumb_contact)

        _solve_clamped_arm(
            "R", wrist_init, elbow_pole,
            finger_dir=finger_dir, palm_dir=palm_dir,
            finger_fn=_tripod_fingers, min_z_surface=bp_top_z + 0.001, settle_down=True,
        )
        bpy.context.view_layer.update()

        h_m3 = (arm.matrix_world @ arm.pose.bones["R_Hand"].matrix).to_3x3().normalized()
        radial_w = (h_m3 @ Vector((1.0, 0.0, 0.0))).normalized()
        palm_w = (h_m3 @ Vector((0.0, 0.0, 1.0))).normalized()
        dorsal_w = -palm_w
        idx_tip = arm.matrix_world @ arm.pose.bones["R_Index3"].tail
        mid_side = (arm.matrix_world @ arm.pose.bones["R_Mid3"].head) * 0.40 + (arm.matrix_world @ arm.pose.bones["R_Mid3"].tail) * 0.60
        r_thb_tip = arm.matrix_world @ arm.pose.bones["R_Thumb3"].tail
        r_idx_knuckle = arm.matrix_world @ arm.pose.bones["R_Index1"].head
        r_thb_mid = arm.matrix_world @ arm.pose.bones["R_Thumb2"].head

        # Place pencil barrel DIRECTLY between Index tip, Thumb tip & Mid side with 2.4-3.2cm of exposed tip kissing paper!
        pinch_pt = 0.44 * idx_tip + 0.24 * mid_side + 0.32 * r_thb_tip + palm_w * 0.003
        # Ensure pinch_pt sits cleanly ~2.4cm above paper so the tapered cedar cone & black graphite tip are 100% VISIBLE!
        if pinch_pt.z < bp_top_z + 0.022:
            pinch_pt.z = bp_top_z + 0.022
        web_pt = 0.52 * r_idx_knuckle + 0.48 * r_thb_mid + radial_w * 0.026 + dorsal_w * 0.010
        shaft_dir = (web_pt - pinch_pt).normalized()
        if preferred_shaft_dir is not None:
            shaft_dir = (shaft_dir * 0.14 + preferred_shaft_dir.normalized() * 0.86).normalized()
        t_paper = (pinch_pt.z - (bp_top_z + 0.0002)) / max(0.35, shaft_dir.z)
        t_paper = max(0.024, min(0.052, t_paper))
        tip_pos = pinch_pt - shaft_dir * t_paper
        tip_pos.z = bp_top_z + 0.0002
        print(
            f"[S04 PENCIL] tip=({tip_pos.x:+.3f},{tip_pos.y:+.3f},{tip_pos.z:+.3f}) "
            f"pinch_z={pinch_pt.z:.3f} shaft=({shaft_dir.x:+.2f},{shaft_dir.y:+.2f},{shaft_dir.z:+.2f}) "
            f"elev={math.degrees(math.asin(max(-1.0,min(1.0,shaft_dir.z)))):.1f}deg t_paper={t_paper:.3f}",
            flush=True,
        )
        return tip_pos, shaft_dir.to_track_quat("Z", "Y").to_euler("XYZ")

    pencil_pose: tuple[Vector, Euler] | None = None
    bp_top_z = BP_CENTER[2] + 0.001

    if mode == "contemplating":
        # Frame 14 (Storyboard F14): Classic sculpted LEFT PROFILE gazing UP-LEFT at the Full Moon!
        # Left elbow GROUNDED ON DESK clearly inside frame, left fist tucked neatly UNDER CHIN,
        # Right forearm & open flat hand resting solidly ON TOP of desk beside blueprint (0.5-1.5mm contact!).
        _world_delta_bone(arm, "Spine01", pitch_fwd(9.5))
        _world_delta_bone(arm, "Spine02", pitch_fwd(7.5))
        bpy.context.view_layer.update()

        # Natural dignified upward moon-gaze (+14.5 deg elevation clearly looking UP at Full Moon without over-craning neck!)
        gaze_dir = Vector((-0.78, 0.56, 0.25)).normalized()
        _aim_head_world(gaze_dir, roll_deg=0.0, neck_share=0.40)

        head_pos = arm.matrix_world @ arm.pose.bones["Head"].head
        face_fwd, face_left, face_up = _get_face_basis_world()
        face_el_deg = math.degrees(math.asin(max(-1.0, min(1.0, face_fwd.z))))
        print(
            f"[S04 F14 GAZE] face_fwd=({face_fwd.x:+.3f},{face_fwd.y:+.3f},{face_fwd.z:+.3f}) "
            f"face_up=({face_up.x:+.2f},{face_up.y:+.2f},{face_up.z:+.2f}) elev={face_el_deg:+.1f}deg",
            flush=True,
        )

        # Distinct clenched thoughtful FIST positioned cleanly FORWARD under chin tip (1.8cm clear of throat, showing 3 stepped knuckles!)
        chin_under = head_pos + face_fwd * 0.094 - face_up * 0.056
        l_wrist = chin_under - Vector((0.0, 0.0, 0.068)) + face_left * 0.030 - face_fwd * 0.008
        l_elbow_pole = Vector((0.36, 0.30, DESK_TOP_Z - 0.14))

        def _f14_left_fist() -> None:
            # Stepped 3-knuckle clenched fist profile clearly separated from chin & neck!
            for f, c, sp in (
                ("Index", (88, 104, 86), 3.0),
                ("Mid", (96, 108, 90), 0.0),
                ("Ring", (102, 110, 92), -3.0),
                ("Pinky", (108, 112, 94), -6.0),
            ):
                _curl_finger_local(arm, "L", f, *c, splay_deg=sp)
            _pose_thumb_local(arm, "L", (-40.0, 32.0, -42.0), (-40.0, 0.0, 0.0), (-32.0, 0.0, 0.0))

        _solve_clamped_arm(
            "L", l_wrist, l_elbow_pole,
            finger_dir=(face_left * 0.55 - face_fwd * 0.65 + face_up * 0.52).normalized(),
            palm_dir=(-face_fwd * 0.72 - face_left * 0.68).normalized(),
            finger_fn=_f14_left_fist,
            min_z_surface=DESK_TOP_Z + 0.001, settle_down=False,
        )

        # Right forearm & relaxed open hand resting comfortably BENT beside blueprint (natural arm length, NOT stretched!)
        r_wrist = Vector((0.23, 0.48, DESK_TOP_Z + 0.022))
        r_pole = Vector((0.52, 0.72, DESK_TOP_Z + 0.06))

        def _f14_right_rest() -> None:
            for f, c, sp in (
                ("Index", (5, 8, 4), 4.0),
                ("Mid", (6, 9, 5), 1.0),
                ("Ring", (8, 11, 6), -2.0),
                ("Pinky", (10, 12, 7), -5.0),
            ):
                _curl_finger_local(arm, "R", f, *c, splay_deg=sp)
            _flatten_thumb_dorsal(arm, "R")

        _solve_clamped_arm(
            "R", r_wrist, r_pole,
            finger_dir=Vector((-0.96, 0.14, -0.02)).normalized(),
            palm_dir=Vector((0.0, 0.0, -1.0)),
            finger_fn=_f14_right_rest,
            min_z_surface=DESK_TOP_Z + 0.001, settle_down=True,
        )

    elif mode == "drafting_f15":
        # Frame 15 (Storyboard F15): Leaning directly over the Saturn V rocket on the blueprint!
        # Right hand grips slanted (50 deg) yellow pencil right beside the Saturn V rocket body (X ~ +0.13);
        # Left hand rests COMPLETELY FLAT (0.5-1.5mm) on the lower-right side of the antique brass ruler (zero crossing!).
        _world_delta_bone(arm, "Spine01", pitch_fwd(14.0))
        _world_delta_bone(arm, "Spine02", pitch_fwd(13.0))
        bpy.context.view_layer.update()

        head_w15 = arm.matrix_world @ arm.pose.bones["Head"].head
        look_pt15 = Vector((0.12, 0.46, bp_top_z))
        _aim_head_world((look_pt15 - head_w15).normalized(), roll_deg=1.5, neck_share=0.40)

        def _f15_left_flat() -> None:
            for f, c, sp in (
                ("Index", (5, 7, 3), 4.5),
                ("Mid", (6, 8, 4), 1.5),
                ("Ring", (8, 10, 5), -2.0),
                ("Pinky", (10, 11, 6), -4.5),
            ):
                _curl_finger_local(arm, "L", f, *c, splay_deg=sp)
            _flatten_thumb_dorsal(arm, "L")

        # Frame 15 (Storyboard F15): UNOBSTRUCTED 3-FINGER TRIPOD GRIP!
        # Right hand grips slanted ~50 deg yellow pencil on the LEFT/ROCKET side of the vertical antique brass ruler
        # (X ~ +0.18, completely unobstructed from camera!), while Left hand rests FLAT strictly to the RIGHT
        # (wrist X=+0.43, fingertips X >= +0.28 -> 15cm clear of camera-to-pencil sightline — ZERO occlusion!).
        _solve_clamped_arm(
            "L", Vector((0.43, 0.30, bp_top_z + 0.018)), Vector((0.64, 0.12, DESK_TOP_Z + 0.10)),
            finger_dir=Vector((-0.82, 0.56, -0.02)).normalized(),
            palm_dir=Vector((0.0, 0.0, -1.0)),
            finger_fn=_f15_left_flat,
            min_z_surface=bp_top_z + 0.0005, settle_down=True,
        )
        pencil_pose = _solve_natural_drafting_right(
            wrist_init=Vector((0.18, 0.55, bp_top_z + 0.036)),
            elbow_pole=Vector((0.50, 0.80, DESK_TOP_Z + 0.14)),
            finger_dir=Vector((-0.78, -0.50, -0.37)).normalized(),
            palm_dir=Vector((-0.28, -0.62, -0.73)).normalized(),
            bp_top_z=bp_top_z,
            preferred_shaft_dir=Vector((0.64, 0.16, 0.75)).normalized(),
        )

    elif mode == "drafting_f16":
        # Frame 16 (45deg shoulder orbit): Left hand lies 100% FLAT on blueprint steadying lower edge/ruler;
        # Right hand holds slanted ~52 deg yellow pencil drawing along antique brass ruler near S-IC / STA 0.0!
        _world_delta_bone(arm, "Spine01", pitch_fwd(14.5) @ yaw_left(5.0))
        _world_delta_bone(arm, "Spine02", pitch_fwd(12.5) @ yaw_left(5.0))
        bpy.context.view_layer.update()

        head_w16 = arm.matrix_world @ arm.pose.bones["Head"].head
        look_pt16 = Vector((0.12, 0.44, bp_top_z))
        _aim_head_world((look_pt16 - head_w16).normalized(), roll_deg=1.5, neck_share=0.40)

        def _f16_left_flat() -> None:
            for f, c, sp in (
                ("Index", (5, 7, 3), 5.0),
                ("Mid", (6, 8, 4), 1.5),
                ("Ring", (8, 10, 5), -2.0),
                ("Pinky", (10, 11, 6), -4.5),
            ):
                _curl_finger_local(arm, "L", f, *c, splay_deg=sp)
            _flatten_thumb_dorsal(arm, "L")

        # Place left hand cleanly on lower-left paper margin (X ~ -0.14, Y ~ 0.22) so S-IC & STA 0.0 stay 100% UNOBSTRUCTED!
        _solve_clamped_arm(
            "L", Vector((-0.02, 0.16, bp_top_z + 0.018)), Vector((0.40, 0.04, DESK_TOP_Z + 0.10)),
            finger_dir=Vector((-0.82, 0.56, -0.02)).normalized(),
            palm_dir=Vector((0.0, 0.0, -1.0)),
            finger_fn=_f16_left_flat,
            min_z_surface=bp_top_z + 0.0005, settle_down=True,
        )
        # Shift drafting right hand slightly lower-right in F16 so S-II / STA 3458.0 / STA 2184.0 labels stay 100% UNOBSTRUCTED!
        pencil_pose = _solve_natural_drafting_right(
            wrist_init=Vector((0.28, 0.44, bp_top_z + 0.036)),
            elbow_pole=Vector((0.56, 0.72, DESK_TOP_Z + 0.14)),
            finger_dir=Vector((-0.78, -0.48, -0.39)).normalized(),
            palm_dir=Vector((-0.28, -0.66, -0.70)).normalized(),
            bp_top_z=bp_top_z,
            preferred_shaft_dir=Vector((0.60, 0.22, 0.77)).normalized(),
        )

    elif mode == "retract_f17":
        # Frame 17 (90deg overhead): Lean back cleanly so ZERO sleeve/elbow ever enters Frame 17 right edge!
        _world_delta_bone(arm, "Spine01", pitch_fwd(-12.0))
        _world_delta_bone(arm, "Spine02", pitch_fwd(-8.0))
        _world_delta_bone(arm, "Neck", pitch_fwd(6.0))
        _world_delta_bone(arm, "Head", pitch_fwd(8.0))
        bpy.context.view_layer.update()

        def _f17_rel_l() -> None:
            for f in ("Index", "Mid", "Ring", "Pinky"):
                _curl_finger_local(arm, "L", f, 14.0, 16.0, 8.0)
            _flatten_thumb_dorsal(arm, "L")

        def _f17_rel_r() -> None:
            for f in ("Index", "Mid", "Ring", "Pinky"):
                _curl_finger_local(arm, "R", f, 14.0, 16.0, 8.0)
            _flatten_thumb_dorsal(arm, "R")

        _solve_clamped_arm(
            "L", Vector((0.78, 0.10, DESK_TOP_Z + 0.03)), Vector((0.98, -0.02, DESK_TOP_Z + 0.12)),
            finger_dir=Vector((-0.8, 0.5, 0.0)).normalized(), palm_dir=Vector((0.0, 0.0, -1.0)),
            finger_fn=_f17_rel_l, min_z_surface=DESK_TOP_Z + 0.004, settle_down=False,
        )
        _solve_clamped_arm(
            "R", Vector((0.82, 0.68, DESK_TOP_Z + 0.03)), Vector((1.02, 0.86, DESK_TOP_Z + 0.12)),
            finger_dir=Vector((-0.8, 0.4, 0.0)).normalized(), palm_dir=Vector((0.0, 0.0, -1.0)),
            finger_fn=_f17_rel_r, min_z_surface=DESK_TOP_Z + 0.004, settle_down=False,
        )

    bpy.context.view_layer.update()
    _keyframe_all_pose_bones(arm, frame)

    # Report exact anti-clipping verification!
    mz_l = _min_hand_mesh_z(mesh_obj, "L", include_forearm=False)
    mz_r = _min_hand_mesh_z(mesh_obj, "R", include_forearm=False)
    print(f"[S04 POSE {mode:14s}] f={frame:03d} minZ_L={mz_l:.4f} minZ_R={mz_r:.4f} (desk={DESK_TOP_Z:.3f})", flush=True)

    out_info: dict[str, Any] = {
        "head": (arm.matrix_world @ arm.pose.bones["Head"].head).copy(),
        "lhand": (arm.matrix_world @ arm.pose.bones["L_Hand"].head).copy(),
        "rhand": (arm.matrix_world @ arm.pose.bones["R_Hand"].head).copy(),
    }
    if pencil_pose is not None:
        out_info["pencil_tip"] = pencil_pose[0]
        out_info["pencil_rot"] = pencil_pose[1]
    return out_info


def _place_pencil_from_tripod(pinch_w: Vector, purlicue_w: Vector, bp_top_z: float) -> tuple[Vector, Euler]:
    """Compute exact drafting pencil position & orientation directly from the posed 3-finger tripod grip:
    local Z=0 is graphite tip touching the blueprint; shaft passes cleanly through the thumb-index pinch & purlicue!
    """
    shaft_dir = (purlicue_w - pinch_w).normalized()
    if shaft_dir.z < 0.35:
        shaft_dir = Vector((shaft_dir.x, shaft_dir.y, 0.55)).normalized()
    # Intersect line through pinch_w along -shaft_dir with plane Z = bp_top_z + 0.0015
    t_hit = (pinch_w.z - (bp_top_z + 0.0015)) / max(0.25, shaft_dir.z)
    t_hit = max(0.015, min(0.065, t_hit))
    tip_pos = pinch_w - shaft_dir * t_hit
    tip_pos.z = bp_top_z + 0.0015
    q = shaft_dir.to_track_quat("Z", "Y")
    return tip_pos, q.to_euler("XYZ")


def build_workshop(
    *,
    tripo_dir: Path | None,
    previs_root: Path | None,
    frames: dict[str, int],
) -> dict[str, Any]:
    """Build the complete cinema-grade 1950s mahogany study at identity, ready to orient to Scene 3's endpoint."""
    ws_root = bpy.data.objects.new("Workshop_Root", None)
    bpy.context.scene.collection.objects.link(ws_root)

    ws_col = bpy.data.collections.new("S04_Workshop_LightReceivers")
    bpy.context.scene.collection.children.link(ws_col)

    mat_walnut = _make_wood_material(
        "Mat_WS_Walnut", (0.032, 0.013, 0.005), (0.095, 0.038, 0.014),
        roughness=0.38, grain_scale=5.0, bump_strength=0.06, coat=0.28,
    )
    mat_desk_top = _make_wood_material(
        "Mat_WS_MahoganyDesk", (0.048, 0.015, 0.005), (0.145, 0.046, 0.014),
        roughness=0.22, grain_scale=4.2, bump_strength=0.045, coat=0.68, coat_roughness=0.14,
    )
    mat_floor = _make_wood_material("Mat_WS_Floor", (0.025, 0.011, 0.004), (0.060, 0.026, 0.010), roughness=0.50, grain_scale=3.5, coat=0.12)
    mat_wall_plaster = _make_pbr_solid("Mat_WS_WallPlaster", (0.048, 0.036, 0.026), roughness=0.84, noise_scale=12.0, bump_strength=0.06)
    mat_brass = _make_pbr_solid("Mat_WS_Brass", (0.72, 0.50, 0.16), roughness=0.26, metallic=0.93, noise_scale=42.0, bump_strength=0.03)
    # Dedicated solid dark aged antique brushed brass ruler with engraved dark millimeter ticks (NEVER pale/translucent!)
    mat_brass_ruler = bpy.data.materials.new("Mat_WS_AntiqueBrassRuler")
    mat_brass_ruler.use_nodes = True
    rnt = mat_brass_ruler.node_tree
    rnt.nodes.clear()
    rout = rnt.nodes.new("ShaderNodeOutputMaterial")
    rbsdf = rnt.nodes.new("ShaderNodeBsdfPrincipled")
    rbsdf.inputs["Metallic"].default_value = 0.88
    rbsdf.inputs["Roughness"].default_value = 0.32
    rgen = rnt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    rsep = rnt.nodes.new("ShaderNodeSeparateXYZ")
    rnt.links.new(rgen, rsep.inputs["Vector"])
    rn = noise_texture(rnt, rgen, 45.0, 5.0, 0.60)
    # Crisp dark engraved graduation ticks along the ruler edge
    tick_wave = rnt.nodes.new("ShaderNodeTexWave")
    tick_wave.wave_type = "BANDS"
    tick_wave.bands_direction = "X"
    tick_wave.inputs["Scale"].default_value = 28.0
    rnt.links.new(rgen, tick_wave.inputs["Vector"])
    on_edge = math_node(rnt, "LESS_THAN", rsep.outputs["Y"], 0.24)
    is_tick = math_node(rnt, "MULTIPLY", on_edge, math_node(rnt, "GREATER_THAN", tick_wave.outputs["Fac"], 0.78))
    brass_base = mix_colors(rnt, "MIX", rn.outputs["Fac"], (0.28, 0.17, 0.045, 1.0), (0.46, 0.30, 0.085, 1.0))
    ruler_col = mix_colors(rnt, "MIX", is_tick, brass_base, (0.04, 0.025, 0.01, 1.0))
    rnt.links.new(ruler_col, rbsdf.inputs["Base Color"])
    rbump = rnt.nodes.new("ShaderNodeBump")
    rbump.inputs["Strength"].default_value = 0.08
    rbump.inputs["Distance"].default_value = 0.001
    rnt.links.new(rn.outputs["Fac"], rbump.inputs["Height"])
    rnt.links.new(rbump.outputs["Normal"], rbsdf.inputs["Normal"])
    rnt.links.new(rbsdf.outputs["BSDF"], rout.inputs["Surface"])
    # Engraved bamboo/ivory drafting slide rule with dark logarithmic graduation ticks & red central cursor hairline!
    mat_ivory = bpy.data.materials.new("Mat_WS_IvoryRule")
    mat_ivory.use_nodes = True
    snt = mat_ivory.node_tree
    snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    sbsdf = snt.nodes.new("ShaderNodeBsdfPrincipled")
    sbsdf.inputs["Roughness"].default_value = 0.34
    sbsdf.inputs["Specular IOR Level"].default_value = 0.42
    sgen = snt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    ssep = snt.nodes.new("ShaderNodeSeparateXYZ")
    snt.links.new(sgen, ssep.inputs["Vector"])
    swave = snt.nodes.new("ShaderNodeTexWave")
    swave.wave_type = "BANDS"
    swave.bands_direction = "X"
    swave.inputs["Scale"].default_value = 34.0
    snt.links.new(sgen, swave.inputs["Vector"])
    in_scale = math_node(snt, "LESS_THAN", math_node(snt, "ABSOLUTE", math_node(snt, "SUBTRACT", ssep.outputs["Y"], 0.5), 0.0), 0.34)
    tick_m = math_node(snt, "MULTIPLY", in_scale, math_node(snt, "GREATER_THAN", swave.outputs["Fac"], 0.72))
    hairline = math_node(snt, "LESS_THAN", math_node(snt, "ABSOLUTE", math_node(snt, "SUBTRACT", ssep.outputs["X"], 0.52), 0.0), 0.012)
    scol = mix_colors(snt, "MIX", tick_m, (0.74, 0.62, 0.40, 1.0), (0.06, 0.04, 0.02, 1.0))
    scol = mix_colors(snt, "MIX", hairline, scol, (0.68, 0.08, 0.04, 1.0))
    snt.links.new(scol, sbsdf.inputs["Base Color"])
    snt.links.new(sbsdf.outputs["BSDF"], sout.inputs["Surface"])
    mat_ceramic = _make_pbr_solid("Mat_WS_CeramicMug", (0.34, 0.22, 0.13), roughness=0.22, metallic=0.0, coat=0.74, noise_scale=38.0, bump_strength=0.05)
    mat_coffee = _make_pbr_solid("Mat_WS_Coffee", (0.016, 0.007, 0.003), roughness=0.05, metallic=0.0, coat=0.85)
    mat_pencil_wood = bpy.data.materials.new("Mat_WS_DraftingPencil")
    mat_pencil_wood.use_nodes = True
    pnt = mat_pencil_wood.node_tree
    pnt.nodes.clear()
    pout = pnt.nodes.new("ShaderNodeOutputMaterial")
    pbsdf = pnt.nodes.new("ShaderNodeBsdfPrincipled")
    pgen = pnt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    psep = pnt.nodes.new("ShaderNodeSeparateXYZ")
    pnt.links.new(pgen, psep.inputs["Vector"])
    # Generated Z in [0, 1] runs from graphite tip (0.0) -> cedar cone (0.04..0.14) -> classic yellow barrel (0.14..0.86) -> brass ferrule (0.86..0.94) -> pink eraser (0.94..1.0)
    pcol = ramp_texture(pnt, psep.outputs["Z"], (
        (0.035, (0.03, 0.03, 0.035)),   # dark graphite tip
        (0.055, (0.68, 0.50, 0.32)),    # sharpened pale cedar wood
        (0.140, (0.68, 0.50, 0.32)),
        (0.155, (0.92, 0.62, 0.06)),    # iconic yellow drafting lacquer barrel
        (0.855, (0.92, 0.62, 0.06)),
        (0.870, (0.76, 0.58, 0.22)),    # brass ferrule
        (0.935, (0.76, 0.58, 0.22)),
        (0.945, (0.72, 0.30, 0.26)),    # warm pink-terracotta eraser
    ), "LINEAR")
    pnt.links.new(pcol, pbsdf.inputs["Base Color"])
    pbsdf.inputs["Roughness"].default_value = 0.32
    if "Coat Weight" in pbsdf.inputs:
        pbsdf.inputs["Coat Weight"].default_value = 0.35
    pnt.links.new(pbsdf.outputs["BSDF"], pout.inputs["Surface"])

    # --- 1. Enclosed Study Architecture (12 o'clock carved triple window wall at Y = +1.75) ---
    y_win = 1.75
    z_sill = 0.96
    z_head = 2.40
    _add_box("WS_Wall_Left", ws_root, (-2.60, y_win, 1.55), (2.16, 0.24, 3.10), mat_walnut, bevel_w=0.006)
    _add_box("WS_Wall_Right", ws_root, (2.60, y_win, 1.55), (2.16, 0.24, 3.10), mat_walnut, bevel_w=0.006)
    _add_box("WS_Wall_BelowWin", ws_root, (0.0, y_win, z_sill * 0.5), (3.20, 0.24, z_sill), mat_walnut, bevel_w=0.005)
    _add_box("WS_Wall_AboveWin", ws_root, (0.0, y_win, 2.76), (3.20, 0.24, 0.72), mat_walnut, bevel_w=0.005)

    _add_box("WS_SideWall_Left", ws_root, (-1.75, 0.0, 1.55), (0.14, 4.2, 3.10), mat_walnut, bevel_w=0.004)
    _add_box("WS_SideWall_Right", ws_root, (2.20, 0.0, 1.55), (0.14, 4.2, 3.10), mat_wall_plaster, bevel_w=0.004)
    _add_box("WS_BackWall", ws_root, (0.20, -2.15, 1.55), (4.40, 0.14, 3.10), mat_wall_plaster, bevel_w=0.004)
    _add_box("WS_Floor", ws_root, (0.20, 0.0, -0.05), (4.60, 4.40, 0.10), mat_floor, bevel_w=0.0)
    _add_box("WS_Ceiling", ws_root, (0.20, 0.0, 3.14), (4.60, 4.40, 0.12), mat_walnut, bevel_w=0.0)

    # Carved triple window sill, header, cornice & fluted pilasters
    _add_box("WS_Win_SillMain", ws_root, (0.0, y_win - 0.05, z_sill - 0.025), (3.30, 0.34, 0.055), mat_walnut, bevel_w=0.006)
    _add_box("WS_Win_SillApron", ws_root, (0.0, y_win - 0.14, z_sill - 0.075), (3.20, 0.06, 0.055), mat_walnut, bevel_w=0.004)
    _add_box("WS_Win_Header", ws_root, (0.0, y_win - 0.04, z_head + 0.035), (3.32, 0.30, 0.075), mat_walnut, bevel_w=0.006)
    _add_box("WS_Win_Cornice", ws_root, (0.0, y_win - 0.08, z_head + 0.088), (3.40, 0.36, 0.038), mat_walnut, bevel_w=0.004)
    _build_carved_pilaster("WS_Win_PilasterL", ws_root, -0.78, y_win - 0.01, z_sill, z_head, mat_walnut)
    _build_carved_pilaster("WS_Win_PilasterR", ws_root, +0.78, y_win - 0.01, z_sill, z_head, mat_walnut)
    _add_box("WS_Win_JambL", ws_root, (-1.53, y_win - 0.02, 0.5 * (z_sill + z_head)), (0.09, 0.22, z_head - z_sill), mat_walnut, bevel_w=0.004)
    _add_box("WS_Win_JambR", ws_root, (+1.53, y_win - 0.02, 0.5 * (z_sill + z_head)), (0.09, 0.22, z_head - z_sill), mat_walnut, bevel_w=0.004)

    # --- 2. Left Wooden Bookshelf (9 o'clock, holding 3 rocket models & antique leather books) ---
    shelf_x = -1.18
    _add_box("WS_Shelf_Back", ws_root, (shelf_x - 0.22, 1.08, 1.40), (0.05, 1.18, 2.75), mat_walnut, bevel_w=0.003)
    _add_box("WS_Shelf_SideN", ws_root, (shelf_x, 1.64, 1.40), (0.48, 0.05, 2.75), mat_walnut, bevel_w=0.004)
    _add_box("WS_Shelf_SideS", ws_root, (shelf_x, 0.50, 1.40), (0.48, 0.05, 2.75), mat_walnut, bevel_w=0.004)
    for s_idx, sz in enumerate((0.82, 1.24, 1.88, 2.34)):
        _add_box(f"WS_Shelf_Board_{s_idx}", ws_root, (shelf_x + 0.02, 1.07, sz), (0.46, 1.10, 0.036), mat_walnut, bevel_w=0.004)

    book_palette = (
        (0.16, 0.055, 0.022), (0.08, 0.05, 0.024), (0.20, 0.075, 0.028),
        (0.05, 0.075, 0.040), (0.12, 0.038, 0.018),
    )
    book_mats = [_make_pbr_solid(f"Mat_WS_BookSpine_{i}", c, roughness=0.58, noise_scale=35.0, bump_strength=0.05) for i, c in enumerate(book_palette)]
    for shelf_z, y_start, count in ((0.84, 0.56, 14), (1.26, 0.56, 6), (1.90, 0.56, 14)):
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

    # --- 2b. Right Study Wall Architecture (wainscoting, right mahogany bookshelf edge & framed lunar chart!) ---
    # Eliminates blank dark wall behind the engineer in F14/F15!
    _add_box("WS_RightWall_BookcaseBack", ws_root, (1.84, 1.48, 1.45), (0.58, 0.10, 2.65), mat_walnut, bevel_w=0.004)
    _add_box("WS_RightWall_BookcaseSideL", ws_root, (1.56, 1.38, 1.45), (0.05, 0.34, 2.65), mat_walnut, bevel_w=0.004)
    for r_idx, rsz in enumerate((0.92, 1.30, 1.68, 2.06)):
        _add_box(f"WS_RightShelf_Board_{r_idx}", ws_root, (1.84, 1.38, rsz), (0.54, 0.32, 0.035), mat_walnut, bevel_w=0.003)
        cur_x = 1.60
        for rbi in range(11):
            rbw = 0.036 + (rbi % 3) * 0.008
            rbh = 0.23 + ((rbi * 5 + r_idx) % 4) * 0.024
            _add_box(
                f"WS_RightBook_{r_idx}_{rbi}", ws_root,
                (cur_x + rbw * 0.5, 1.38, rsz + rbh * 0.5 + 0.018),
                (rbw - 0.003, 0.20, rbh),
                book_mats[(rbi + r_idx * 2) % len(book_mats)],
                bevel_w=0.002,
            )
            cur_x += rbw
    # Mounted SOLIDLY on the right walnut wall (X = 1.88, outside window jamb at +1.53 — NEVER floating in the window pane!)
    _add_box("WS_RightFrame_Outer", ws_root, (1.88, y_win - 0.14, 1.72), (0.44, 0.03, 0.56), mat_brass, bevel_w=0.003)
    _add_box("WS_RightFrame_Mat", ws_root, (1.88, y_win - 0.155, 1.72), (0.38, 0.012, 0.50), _make_orbit_sketch_material(), bevel_w=0.0)

    # --- 3. Varnished Antique Mahogany Drafting Desk (right edge X_max = +0.52 cleanly in front of engineer's waist!) ---
    _add_box("WS_Desk_Top", ws_root, (-0.43, 0.62, DESK_TOP_Z - 0.028), (1.90, 1.24, 0.056), mat_desk_top, bevel_w=0.008)
    _add_box("WS_Desk_Apron", ws_root, (-0.43, 0.62, DESK_TOP_Z - 0.095), (1.80, 1.12, 0.095), mat_walnut, bevel_w=0.004)
    for lx, ly in ((-1.26, 0.14), (-1.26, 1.10), (0.44, 0.14), (0.44, 1.10)):
        _add_box(f"WS_Desk_Leg_{lx:+.1f}_{ly:+.1f}", ws_root, (lx, ly, DESK_TOP_Z * 0.5 - 0.05), (0.075, 0.075, DESK_TOP_Z - 0.10), mat_walnut, bevel_w=0.004)

    # --- 4. Large Hero Saturn V General Arrangement Blueprint + Overlapping Orbital Sketch Sheet ---
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=BP_CENTER)
    bp = bpy.context.active_object
    bp.name = "WS_Blueprint_Sheet"
    bp.scale = (BP_WIDTH, BP_HEIGHT, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bp_mat_info = _make_blueprint_material(previs_root)
    bp.data.materials.append(bp_mat_info["material"])
    bp.parent = ws_root

    # Secondary orbital transfer sketch tucked cleanly behind/right of blueprint (matching Storyboard F14/F15!)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.24, 0.88, DESK_TOP_Z + 0.0012))
    orb = bpy.context.active_object
    orb.name = "WS_Orbit_SketchSheet"
    orb.scale = (0.42, 0.28, 1.0)
    orb.rotation_euler = (0.0, 0.0, math.radians(-11.0))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    orb.data.materials.append(_make_orbit_sketch_material())
    orb.parent = ws_root

    # --- 5. Tripo Study Props: Green Banker's Lamp (+ Glowing Bulb!), 3 Shelf Rocket Models, Leather Books, Chair ---
    lamp_loc = (-0.70, 0.62, DESK_TOP_Z)
    lamp = load_tripo_asset("bankers_lamp", name="WS_Bankers_Lamp", target_height=0.38, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
    _enhance_bankers_lamp_material(lamp)
    lamp["root"].parent = ws_root
    lamp["root"].location = lamp_loc
    lamp["root"].rotation_euler = (0.0, 0.0, math.radians(-38.0))

    # Visible warm glowing tungsten bulb nestled directly under the emerald glass shade!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.024, location=(lamp_loc[0] + 0.02, lamp_loc[1] - 0.01, DESK_TOP_Z + 0.275))
    bulb = bpy.context.active_object
    bulb.name = "WS_Lamp_GlowingBulb"
    bulb.parent = ws_root
    mat_bulb = bpy.data.materials.new("Mat_WS_LampBulb")
    mat_bulb.use_nodes = True
    bnt = mat_bulb.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bemit = bnt.nodes.new("ShaderNodeEmission")
    bemit.inputs["Color"].default_value = (1.0, 0.72, 0.30, 1.0)
    bemit.inputs["Strength"].default_value = 28.0
    bnt.links.new(bemit.outputs["Emission"], bout.inputs["Surface"])
    bulb.data.materials.append(mat_bulb)

    # 3 chronological scale rocket models on shelf (V-2 -> Redstone -> Saturn V!)
    for r_key, r_name, r_h, r_y in (
        ("model_rocket_1", "WS_Shelf_Rocket_V2", 0.27, 0.88),
        ("model_rocket_2", "WS_Shelf_Rocket_Redstone", 0.36, 1.08),
        ("saturn_v", "WS_Shelf_Rocket_SaturnV", 0.48, 1.32),
    ):
        rm = load_tripo_asset(r_key, name=r_name, target_height=r_h, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
        rm["root"].parent = ws_root
        rm["root"].location = (shelf_x + 0.09, r_y, 1.258)
        rm["root"].rotation_euler = (0.0, 0.0, math.radians(-20.0))

    books = load_tripo_asset("workshop_books", name="WS_Desk_Books", target_height=0.14, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
    books["root"].parent = ws_root
    # Placed cleanly beyond the blueprint top edge (Y > 0.82) so ZERO book corner ever enters Frame 17!
    books["root"].location = (0.48, 1.04, DESK_TOP_Z)
    books["root"].rotation_euler = (0.0, 0.0, math.radians(-16.0))

    chair = load_tripo_asset("workshop_chair", name="WS_Engineer_Chair", target_height=0.94, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
    chair["root"].parent = ws_root
    chair["root"].location = (0.76, 0.40, 0.0)
    chair["root"].rotation_euler = (0.0, 0.0, math.radians(164.0))

    # --- 6. Forma v0.4.2 Watertight Close-Up Desk Instruments ---
    forma_dir = (previs_root or Path(__file__).resolve().parent.parent) / "assets" / "forma_s04"
    # Rotate ceramic mug to +52 deg so its curved Forma handle is clearly visible in F14 & F16!
    mug_obj = _import_forma_glb(
        forma_dir / "s04_ceramic_mug.glb", "WS_Forma_Mug", ws_root,
        (-0.76, 0.40, DESK_TOP_Z), rot_deg=(0.0, 0.0, 52.0), scale=1.08, material=mat_ceramic,
    )
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.040, depth=0.004, location=(-0.76, 0.40, DESK_TOP_Z + 0.084))
    coffee = bpy.context.active_object
    coffee.name = "WS_Mug_Coffee"
    coffee.data.materials.append(mat_coffee)
    coffee.parent = ws_root

    # Slide rule & brass compass kept strictly left of X=-0.56 -> ZERO stray white tip ever enters Frame 17 (X_min=-0.52)!
    _import_forma_glb(
        forma_dir / "s04_slide_rule.glb", "WS_Forma_SlideRule", ws_root,
        (-0.68, 0.40, DESK_TOP_Z), rot_deg=(0.0, 0.0, 72.0), scale=1.10, material=mat_ivory,
    )
    _import_forma_glb(
        forma_dir / "s04_drafting_compass.glb", "WS_Forma_Compass", ws_root,
        (-0.64, 0.28, DESK_TOP_Z), rot_deg=(0.0, 0.0, -24.0), scale=1.22, material=mat_brass,
    )
    _import_forma_glb(
        forma_dir / "s04_brass_compass_case.glb", "WS_Forma_CompassCase", ws_root,
        (0.14, 0.90, DESK_TOP_Z), rot_deg=(0.0, 0.0, 18.0), scale=1.12, material=mat_brass,
    )

    ruler_obj = _import_forma_glb(
        forma_dir / "s04_brass_ruler.glb", "WS_Forma_BrassRuler", ws_root,
        (0.20, 0.44, DESK_TOP_Z + 0.004), rot_deg=(0.0, 0.0, -10.0), scale=1.34, material=mat_brass_ruler,
    )
    pencil_obj = _import_forma_glb(
        forma_dir / "s04_drafting_pencil.glb", "WS_Forma_Pencil", ws_root,
        (0.24, 0.50, DESK_TOP_Z + 0.010), rot_deg=(90.0, 0.0, -12.0), scale=1.22, material=mat_pencil_wood,
    )

    f_14 = frames["f14"]
    f_15 = frames["f15"]
    f_16 = frames["f16"]
    f_17 = frames["f17"]
    f_end = frames["f_end"]

    # --- 7. 4K PBR Engineer (char_von_braun_4k.glb) + 3D Combed Hair + Facial Expressions + Multi-Region PBR ---
    eng = load_tripo_asset("von_braun_4k", name="WS_Engineer_VonBraun4K", target_height=None, ground_z=False, center_xy=True, tripo_dir=tripo_dir)
    _normalize_skinned_height(eng, 1.78)
    expr_info = _build_von_braun_region_masks_and_expressions(eng)
    shader_info = _calibrate_von_braun_cinema_shader(eng)

    # Seat engineer cleanly OUTSIDE the right edge of the desk (X_desk_max = +0.52, engineer at X = +0.64 -> ZERO waist-desk clipping!)
    eng["root"].parent = ws_root
    eng["root"].rotation_euler = (0.0, 0.0, math.radians(164.0))
    eng["root"].location = (0.64, 0.44, 0.0)
    bpy.context.view_layer.update()

    # Animate procedural facial expressions & glabellar frown crease shadows: Dreaming (F14) -> Deeply Furrowed Focus (F15/F16)!
    if expr_info:
        set_keys(expr_info["sk_dream"], "value", ((1, 1.0), (f_14 + 10, 1.0), (f_15 - 12, 0.0), (f_end, 0.0)))
        set_keys(expr_info["sk_focus"], "value", ((1, 0.0), (f_14 + 12, 0.0), (f_15 - 6, 1.0), (f_16 + 16, 1.0), (f_17 - 10, 0.35), (f_end, 0.35)))
    for fw in shader_info.get("frown_weights", ()):
        set_keys(fw, "default_value", ((1, 0.0), (f_14 + 12, 0.0), (f_15 - 6, 1.0), (f_16 + 16, 1.0), (f_17 - 10, 0.25), (f_end, 0.25)))

    arm = eng["armature"]
    mesh_obj = expr_info.get("mesh_obj")
    p15_info: dict[str, Vector] = {}
    p16_info: dict[str, Vector] = {}
    # Full Moon direction in Workshop local space (+Y = MOON_AZIMUTH, el = +7.6 deg, distant at 480m!)
    moon_local_target = Vector((0.0, 480.0 * math.cos(math.radians(7.6)), 1.62 + 480.0 * math.sin(math.radians(7.6))))

    if arm is not None and mesh_obj is not None:
        hip_pb = arm.pose.bones.get("L_Thigh") or arm.pose.bones.get("Pelvis")
        hip_z0 = (arm.matrix_world @ hip_pb.head).z
        eng["root"].location.z += (0.58 - hip_z0)
        bpy.context.view_layer.update()

        _pose_engineer_frame(arm, mesh_obj, mode="contemplating", frame=1, moon_target_local=moon_local_target)
        _pose_engineer_frame(arm, mesh_obj, mode="contemplating", frame=f_14 + 8, moon_target_local=moon_local_target)
        p15_info = _pose_engineer_frame(arm, mesh_obj, mode="drafting_f15", frame=f_15, moon_target_local=moon_local_target)
        p16_info = _pose_engineer_frame(arm, mesh_obj, mode="drafting_f16", frame=f_16, moon_target_local=moon_local_target)
        _pose_engineer_frame(arm, mesh_obj, mode="retract_f17", frame=f_17 - 12, moon_target_local=moon_local_target)
        _pose_engineer_frame(arm, mesh_obj, mode="retract_f17", frame=f_end, moon_target_local=moon_local_target)
        # Slide chair & engineer back 22cm as he steps back for Frame 17 overhead -> 100% clean blueprint edge!
        base_z_eng = float(eng["root"].location.z)
        set_keys(eng["root"], "location", (
            (1, (0.64, 0.44, base_z_eng)),
            (f_16 + 8, (0.64, 0.44, base_z_eng)),
            (f_17 - 12, (0.88, 0.44, base_z_eng)),
            (f_end, (0.88, 0.44, base_z_eng)),
        ))

    # Align brass ruler & drafting pencil DIRECTLY to the engineer's exact posed tripod grip coordinates!
    def _key_prop(obj: Any, frame: int, loc: tuple[float, float, float] | Vector, rot_eul: tuple[float, float, float] | Euler) -> None:
        obj.location = loc
        obj.rotation_euler = rot_eul
        obj.keyframe_insert("location", frame=frame)
        obj.keyframe_insert("rotation_euler", frame=frame)

    bp_top_z = BP_CENTER[2] + 0.0015
    tip15 = p15_info.get("pencil_tip", Vector((0.14, 0.46, bp_top_z)))
    rot15 = p15_info.get("pencil_rot", Euler((0.0, 0.0, 0.0)))
    tip16 = p16_info.get("pencil_tip", Vector((0.20, 0.38, bp_top_z)))
    rot16 = p16_info.get("pencil_rot", Euler((0.0, 0.0, 0.0)))

    # Place dark antique brass ruler PARALLEL along the right edge of the Saturn V rocket in F15 & F16
    # (NEVER cutting perpendicularly across the rocket drawing! Matches Storyboard F15 & F16!)
    _key_prop(ruler_obj, 1, (0.42, 0.88, DESK_TOP_Z + 0.004), Euler((0.0, 0.0, math.radians(74.0))))
    _key_prop(ruler_obj, f_14 + 10, (0.42, 0.88, DESK_TOP_Z + 0.004), Euler((0.0, 0.0, math.radians(74.0))))
    _key_prop(ruler_obj, f_15, (tip15.x + 0.022, tip15.y - 0.030, bp_top_z + 0.0002), Euler((0.0, 0.0, math.radians(-6.0))))
    _key_prop(ruler_obj, f_16, (tip16.x + 0.024, tip16.y - 0.005, bp_top_z + 0.0002), Euler((0.0, 0.0, math.radians(-6.0))))
    _key_prop(ruler_obj, f_17 - 12, (0.58, 0.86, DESK_TOP_Z + 0.004), Euler((0.0, 0.0, math.radians(12.0))))
    _key_prop(ruler_obj, f_end, (0.58, 0.86, DESK_TOP_Z + 0.004), Euler((0.0, 0.0, math.radians(12.0))))

    _key_prop(pencil_obj, 1, (0.44, 0.80, DESK_TOP_Z + 0.008), Euler((math.radians(90.0), 0.0, math.radians(82.0))))
    _key_prop(pencil_obj, f_14 + 10, (0.44, 0.80, DESK_TOP_Z + 0.008), Euler((math.radians(90.0), 0.0, math.radians(82.0))))
    _key_prop(pencil_obj, f_15, tip15, rot15)
    _key_prop(pencil_obj, f_16, tip16, rot16)
    _key_prop(pencil_obj, f_17 - 10, (0.60, 0.78, DESK_TOP_Z + 0.008), Euler((math.radians(90.0), 0.0, math.radians(24.0))))
    _key_prop(pencil_obj, f_end, (0.60, 0.78, DESK_TOP_Z + 0.008), Euler((math.radians(90.0), 0.0, math.radians(24.0))))

    def _collect_descendants(obj: Any) -> None:
        if obj.type in ("MESH", "CURVES") and obj.name not in ws_col.objects:
            ws_col.objects.link(obj)
        for ch in obj.children:
            _collect_descendants(ch)

    _collect_descendants(ws_root)

    # --- 8. Sculptural Two-Tone Chiaroscuro Study Lighting (Warm Lamp Key + Crisp Cool Moonlight Rim!) ---
    lights: list[Any] = []
    # 8a. Authentic downward warm golden pool directly from inside the green banker's lamp shade (illuminates mahogany left desk in F16!)
    l_lamp_down = add_light(
        "WS_Light_LampPool", "SPOT",
        (lamp_loc[0] + 0.04, lamp_loc[1] - 0.02, DESK_TOP_Z + 0.27),
        energy=24.0, color=(1.0, 0.62, 0.22),
        target=(-0.22, 0.46, DESK_TOP_Z), size=0.14,
    )
    l_lamp_down.data.spot_size = math.radians(136.0)
    l_lamp_down.data.spot_blend = 0.78
    lights.append(l_lamp_down)

    # 8b. Sculptural warm golden side key from the banker's lamp carving engineer's left profile, brow, cheek & hands!
    l_lamp_key = add_light(
        "WS_Light_LampFaceKey", "AREA",
        (lamp_loc[0] + 0.16, lamp_loc[1] - 0.14, DESK_TOP_Z + 0.29),
        energy=24.0, color=(1.0, 0.56, 0.18),
        target=(0.50, 0.44, 1.24), size=0.32,
    )
    lights.append(l_lamp_key)

    # 8c. Soft warm vellum paper bounce illuminating the underside of his chin, jaw, and forearms
    l_bounce = add_light(
        "WS_Light_PaperBounce", "AREA",
        (0.04, 0.50, DESK_TOP_Z + 0.05),
        energy=5.2, color=(1.0, 0.68, 0.32),
        target=(0.50, 0.44, 1.20), size=0.68,
    )
    lights.append(l_bounce)

    # 8d. Warm museum accent grazing the 3 rocket models & leather spines on the left mahogany bookshelf
    l_shelf = add_light(
        "WS_Light_ShelfModels", "AREA",
        (-0.56, 1.12, 1.54),
        energy=13.5, color=(1.0, 0.66, 0.28),
        target=(-1.10, 1.12, 1.46), size=0.45,
    )
    lights.append(l_shelf)

    # 8e. Cool silver-blue moonlight pouring inward from the triple window onto desk, face & right wall!
    l_moon_win = add_light(
        "WS_Light_WindowMoon", "AREA",
        (0.05, 1.52, 1.94),
        energy=44.0, color=(0.36, 0.68, 1.0),
        target=(0.44, 0.46, 1.14), size=1.10,
    )
    if hasattr(l_moon_win.data, "spread"):
        l_moon_win.data.spread = math.radians(74.0)
    lights.append(l_moon_win)

    # 8f. Crisp silver-blue moonlight rim spotlight carving engineer's 3D hair strands, nose bridge, forehead & shoulder!
    l_hair_rim = add_light(
        "WS_Light_HairRim", "SPOT",
        (0.22, 1.54, 1.96),
        energy=88.0, color=(0.48, 0.78, 1.0),
        target=(0.52, 0.44, 1.32), size=0.14,
    )
    l_hair_rim.data.spot_size = math.radians(46.0)
    l_hair_rim.data.spot_blend = 0.52
    lights.append(l_hair_rim)

    # 8g. Subtle warm interior fill grazing carved walnut pilasters, framed lunar chart & right bookcase!
    l_room_warm = add_light(
        "WS_Light_RoomFill", "AREA",
        (-0.20, -0.35, 1.65),
        energy=8.5, color=(1.0, 0.66, 0.30),
        target=(0.35, 1.50, 1.48), size=1.35,
    )
    l_room_warm.data.use_shadow = False
    lights.append(l_room_warm)

    # 8h. Shadow-free golden dawn wash illuminating the overhead blueprint evenly for Frame 17 (ZERO shadow seam!)
    l_dawn_bp = add_light(
        "WS_Light_DawnBlueprint", "AREA",
        (0.14, 0.72, 1.88),
        energy=0.0, color=(1.0, 0.82, 0.48),
        target=(BP_CENTER[0], BP_CENTER[1], DESK_TOP_Z), size=1.35,
    )
    l_dawn_bp.data.use_shadow = False
    lights.append(l_dawn_bp)

    # Subtle desk-level warm eye catchlight fill so engineer's open eyes & iris catch a living pinpoint glint in F15/CU2!
    l_eye_catch = add_light(
        "WS_Light_EyeCatch", "AREA",
        (0.06, 0.36, DESK_TOP_Z + 0.14),
        energy=1.6, color=(1.0, 0.84, 0.58),
        target=(0.50, 0.44, 1.18), size=0.14,
    )
    l_eye_catch.data.use_shadow = False
    lights.append(l_eye_catch)

    for lt in lights:
        lt.parent = ws_root
        lt.light_linking.receiver_collection = ws_col

    # Calibrated study lights: warm lamp key + restrained hair rim (ZERO blown-out white streaks in F16!)
    set_keys(l_lamp_down.data, "energy", ((1, 22.0), (f_15, 20.0), (f_16, 17.5), (f_17 - 16, 2.0), (f_17, 0.2), (f_end, 0.2)))
    set_keys(l_lamp_key.data, "energy", ((1, 22.0), (f_15, 18.0), (f_16, 12.0), (f_17 - 16, 1.5), (f_17, 0.1), (f_end, 0.1)))
    set_keys(l_bounce.data, "energy", ((1, 4.6), (f_15, 4.4), (f_16, 2.8), (f_17 - 16, 0.5), (f_17, 0.1), (f_end, 0.1)))
    set_keys(l_eye_catch.data, "energy", ((1, 2.2), (f_14, 2.4), (f_15, 2.8), (f_16, 0.8), (f_17 - 16, 0.0), (f_end, 0.0)))
    set_keys(l_shelf.data, "energy", ((1, 13.5), (f_16, 13.0), (f_17 - 16, 1.5), (f_17, 0.1), (f_end, 0.1)))
    set_keys(l_moon_win.data, "energy", ((1, 36.0), (f_15, 30.0), (f_16, 14.0), (f_17 - 16, 3.0), (f_17, 0.2), (f_end, 0.2)))
    set_keys(l_hair_rim.data, "energy", ((1, 22.0), (f_15, 18.0), (f_16, 6.0), (f_17 - 16, 0.5), (f_17, 0.0), (f_end, 0.0)))
    set_keys(l_room_warm.data, "energy", ((1, 8.5), (f_16, 6.0), (f_17 - 16, 1.0), (f_17, 0.0), (f_end, 0.0)))

    set_keys(bp_mat_info["dawn_wash"], "default_value", (
        (1, 0.0), (f_16, 0.0), (f_17 - 24, 0.20), (f_17, 0.72), (f_17 + 8, 0.90), (f_end, 0.90),
    ))
    set_keys(bp_mat_info["base_emit"], "default_value", (
        (1, 0.008), (f_16, 0.010), (f_17 - 16, 0.04), (f_17, 0.08), (f_end, 0.08),
    ))
    set_keys(l_dawn_bp.data, "energy", (
        (1, 0.0), (f_16, 0.0), (f_17 - 24, 20.0), (f_17, 68.0), (f_end, 68.0),
    ))

    return {
        "root": ws_root,
        "collection": ws_col,
        "engineer": eng,
        "expressions": expr_info,
        "blueprint": bp,
        "blueprint_mat": bp_mat_info,
        "lamp": lamp,
        "mug": mug_obj,
        "ruler": ruler_obj,
        "pencil": pencil_obj,
        "lights": lights,
    }
