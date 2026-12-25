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
import os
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
BP_CENTER = (0.11, 0.54, DESK_TOP_Z + 0.0025)
BP_WIDTH = 1.00
BP_HEIGHT = BP_WIDTH * 9.0 / 16.0  # 0.5625 m
BP_YAW = math.pi / 2  # paper top points away from the engineer at +X

# Measured Saturn V elevation ratios inside tex_saturn_v_blueprint_clean.png (1664x936)
BP_ROCKET_AXIS_X_NORM = 0.5615
BP_ROCKET_TIP_Y_NORM = 0.0897
BP_ROCKET_BOT_Y_NORM = 0.8462
S04_HAIR_OFF_FRAME = 332  # hair curves are hidden once the camera is on the pad (> F17 swap)

# qa_v40_3 (user feedback on qa_v40_2: "設計書が白すぎる ... 時代背景もあってもう少しくすんだ色の紙"): the sheet is 1960s drafting paper,
# a dull ecru / pale ochre with faint uneven yellowing and slightly browner margins, never near-white. ONE definition shared by the 3D sheet
# (_make_blueprint_material: F15 / F16 / F17) and the camera-locked f=332 swap overlay (scenes/s04_workshop_to_pad.py), so the f=331 -> f=332
# match cut keeps the same paper. The texture's own paper is (250, 241, 226) sRGB = (0.956, 0.880, 0.761) linear.
BP_PAPER_BASE_TINT = (0.62, 0.48, 0.30)    # qa_v40_2 albedo multiplier (kept as the reference the tint below is applied on top of)
BP_PAPER_TINT = (0.72, 0.76, 0.64)         # qa_v40_3: linear RGB multiplier on that albedo (duller ochre, not saturated; calibrated with the Colab trials)
BP_ORBIT_PAPER_TINT = (0.86, 0.82, 0.74)   # the secondary orbit-sketch sheet gets the same ageing (a bit lighter) so it never reads as white next to the blueprint
BP_PAPER_AGE_COLOR = (0.90, 0.83, 0.68, 1.0)  # multiplier at the most stained spots of the mottling / at the sheet margin
BP_PAPER_AGE_MOTTLE = 0.65                 # share of BP_PAPER_AGE_COLOR reached where the broad noise is at its darkest
BP_PAPER_AGE_MARGIN = 0.50                 # share reached right at the sheet edge (fades out over the outer 6 % of the sheet width)
BP_PAPER_AGE_SCALES = (2.6, 9.0)           # UV noise scales: broad yellowing blotches / smaller foxing (sheet == UV square)

# qa_v40_3 desk props (props team, docs/opening-previs/scene4_handoff.md "机の小物 8 点の素材と配置案"): Workshop-local XY of the bounding-box centre [m]
# (base on the desk, z = DESK_TOP_Z), yaw about +Z (counter-clockwise, degrees; the file's long axis +X turns with it) and an optional length cap.
# Everything sits OUTSIDE the F17 sheet frame (x -0.52..0.48, y 0.26..0.82; nearest = the round spectacles at 32 mm) and clear of the hand / pencil / ruler paths.
# (key in spec.TRIPO_ASSETS, object name, (x, y), yaw_deg, target_length or None)
DESK_PROPS: tuple[tuple[str, str, tuple[float, float], float, float | None], ...] = (
    ("desk_compass_4k", "WS_Tripo_DraftingCompass", (-0.635, 0.235), 18.0, None),
    ("desk_protractor_4k", "WS_Tripo_Protractor", (-0.90, 0.30), 20.0, None),
    ("desk_technical_pen_4k", "WS_Tripo_TechnicalPen", (-0.64, 0.835), 75.0, None),
    ("desk_ink_bottle_4k", "WS_Tripo_InkBottle", (-0.585, 0.925), 0.0, None),
    ("desk_pencil_cup_2k", "WS_Tripo_PencilCup", (-0.55, 1.07), 0.0, None),
    ("desk_round_spectacles_4k", "WS_Tripo_RoundSpectacles", (-0.38, 0.95), 20.0, None),
    ("desk_magnifying_glass_4k", "WS_Tripo_MagnifyingGlass", (-0.17, 1.12), 186.0, None),
    ("desk_set_squares_4k", "WS_Tripo_SetSquares", (-0.30, 0.0695), 0.0, 0.22),   # 0.88 x: the full 0.25 m would not fit the strip in front of the desk
)
# the plywood-looking set squares become thin tinted acrylic: slight green large square, slight amber small one
SET_SQUARE_TINT_LARGE = (0.80, 0.93, 0.84, 1.0)
SET_SQUARE_TINT_SMALL = (0.97, 0.80, 0.50, 1.0)
# qa_v40_3 desk fill: the left / far / front-left desk is nearly black (the banker's lamp spot throws its pool toward the blueprint), so the new props would sink.
# A weak warm soft area light above the left half of the desk lights ONLY the desk top and the small objects on it (light linking; the blueprint sheet, the engineer,
# the window and the whole of Scene 3 are not receivers), is keyed to zero before the F17 overhead, and stays hidden from camera + glossy rays (no reflection on the varnish).
DESK_FILL_POS = (-0.62, 0.52, DESK_TOP_Z + 0.85)
DESK_FILL_TARGET = (-0.60, 0.66, DESK_TOP_Z)
DESK_FILL_SIZE = (1.30, 1.00)
DESK_FILL_SPREAD_DEG = 84.0
DESK_FILL_COLOR = (1.0, 0.72, 0.42)
DESK_FILL_ENERGY = 12.0   # W; the Colab scan (trial3: x0 / x1 / x2.5 of 6 W) kept the chiaroscuro at x2 and still lifts the far band, the protractor and the set squares
# a small glossy-visible kicker that only the glass / acrylic / metal props receive: the room lights are all hidden from glossy rays, so without it the lenses,
# the ink bottle and the set-square edges would have no specular highlight at all
DESK_GLINT_POS = (-0.30, 0.10, DESK_TOP_Z + 0.55)
DESK_GLINT_TARGET = (-0.55, 0.80, DESK_TOP_Z + 0.03)
DESK_GLINT_SIZE = 0.10
DESK_GLINT_COLOR = (1.0, 0.86, 0.64)
DESK_GLINT_ENERGY = 4.5   # W (trial3: a x1 / x3 scan of 1.5 W showed the highlights only at x3 on the lens rims and the set-square edges)
DESK_GLINT_PROPS = ("WS_Tripo_SetSquares", "WS_Tripo_RoundSpectacles", "WS_Tripo_MagnifyingGlass", "WS_Tripo_InkBottle", "WS_Tripo_DraftingCompass", "WS_Tripo_Protractor")

# Scene 4 drafting pencil (prop_drafting_pencil_v3_4k.glb) in canonical pencil space: tip at the origin, shaft along +Z.
PENCIL_LENGTH_M = 0.185
PENCIL_BARREL_DIAM_M = 0.008   # outer diameter (2 x p95 radius around the barrel axis); the tripod grip solver leaves an 8 mm barrel slot

# Frame 14 chin-rest knobs. Module-level so the QA sweep (s04_stills_qa.py --pose-sweep) and the env override
# S04_F14_POSE="spine00,spine01,spine02" can tune the lean without touching the solver; the F15 / F16 poses never read them.
F14_POSE: dict[str, Any] = {
    "spine00": 10.0,   # qa_v40_2: was 0.0 / 9.5 / 7.5 (elbow 11.9 cm above the desk); with the 8.5 cm slouch (s04_von_braun_v40.V40_F14_SLOUCH_DZ) the elbow rests on the desk
    "spine01": 14.0,
    "spine02": 12.0,
    "pole": (0.39, 0.41, DESK_TOP_Z - 0.10),
}

# qa_v40_3 (user feedback on qa_v40_2 F14: "the right hand sits more inward than the storyboard; the arms are spread about shoulder width"):
# the right (far) arm of the chin-rest pose is built from the MEASURED shoulder frame instead of fixed desk numbers. The right elbow is put
# `elbow_span` x (shoulder width) away from the chin-rest left elbow, at the same height, then slid back inside the upper-arm reach if needed;
# the forearm runs forward and `fore_inward_deg` toward the body centre line to a relaxed flat hand on the far part of the sheet
# (storyboard F14: the far arm lies along the far edge of the desk, long forearm visible between the sleeve and the hand).
F14_RIGHT_ARM: dict[str, float] = {
    "elbow_span": 1.00,         # lateral distance between the two elbows / shoulder width (L_Upperarm -> R_Upperarm bone heads)
    "fore_inward_deg": 30.0,    # forearm heading: 0 = straight forward, + = toward the body centre line
    "hand_inward_deg": 14.0,    # finger heading relative to straight forward (the wrist clamp keeps it within 15 deg of the forearm)
    "wrist_above_paper": 0.030, # initial wrist height over the paper (the contact solver settles the hand onto the sheet)
    "thumb_radial": 0.034,       # fingertip target outside the curled index finger
    "palm_roll_deg": 40.0,      # rest the fist on its little-finger side
    "finger_curl": 1.04,       # lightly close the fingers around the resting fist
    "legacy": 0.0,              # 1.0 = the qa_v40_2 placement (wrist 0.23 / 0.48, pole 0.52 / 0.68): look-dev reference for before / after renders only
}

# qa_v40_3 (user feedback on qa_v40_2 F16: "from the left shoulder the right and left arms are badly balanced; spread them about shoulder width"):
# qa_v40_2 had the left arm fully straight (wrist target unreachable: elbow 18 cm above the desk, 0.30 m outside the body centre line) while the
# pencil arm was tucked in (elbow 0.09 m inside its shoulder line, wrist crossing the centre line). Both arms now reach ~0.40 m (comfortably bent),
# the elbows sit ~1.2 shoulder widths apart and the hands ~0.9 shoulder widths apart, symmetric about the body. xy only: z comes from the contact solvers.
F16_ARMS: dict[str, Any] = {
    "l_wrist": (0.28, 0.22),
    "l_pole": (0.435, 0.224, DESK_TOP_Z + 0.02),
    "r_wrist": (0.35, 0.55),
    "r_pole": (0.486, 0.660, DESK_TOP_Z + 0.02),
}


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


def _make_desk_wood_material() -> Any:
    """Fine, restrained longitudinal grain in a finished mahogany tabletop."""
    mat = bpy.data.materials.new("Mat_WS_MahoganyDesk")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.48
    bsdf.inputs["Coat Weight"].default_value = 0.22
    bsdf.inputs["Coat Roughness"].default_value = 0.25
    coord = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.7, 24.0, 4.0)
    nt.links.new(coord, mapping.inputs["Vector"])
    grain = noise_texture(nt, mapping.outputs["Vector"], 2.5, 5.0, 0.65)
    col = ramp_texture(nt, grain.outputs["Fac"], ((0.25, (0.033, 0.009, 0.0048)), (0.75, (0.060, 0.0165, 0.008))), "B_SPLINE")
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(math_node(nt, "ADD", 0.31, math_node(nt, "MULTIPLY", grain.outputs["Fac"], 0.055)), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(grain.outputs["Fac"], bump.inputs["Height"])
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
                # Strictly restrict emerald shade emission to Camera Rays ONLY -> glowing green shade stays vivid on camera
                # while ZERO bright green bounce light ever tints the engineer's hair crown yellow-green!
                lp_lamp = nt.nodes.new("ShaderNodeLightPath")
                nt.links.new(math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", is_green, 0.48), lp_lamp.outputs["Is Camera Ray"]), bsdf.inputs["Emission Strength"])
                r_in = bsdf.inputs["Roughness"]
                if r_in.is_linked:
                    nt.links.remove(r_in.links[0])
                nt.links.new(math_node(nt, "ADD", math_node(nt, "MULTIPLY", is_green, 0.06), math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, is_green), 0.26)), r_in)
                if "Coat Weight" in bsdf.inputs:
                    nt.links.new(math_node(nt, "MULTIPLY", is_green, 1.0), bsdf.inputs["Coat Weight"])
                    bsdf.inputs["Coat Roughness"].default_value = 0.03


def paper_tint_rgb(base: tuple[float, float, float]) -> tuple[float, float, float, float]:
    """`base` albedo multiplier x BP_PAPER_TINT (RGBA for a MixRGB socket)."""
    return (base[0] * BP_PAPER_TINT[0], base[1] * BP_PAPER_TINT[1], base[2] * BP_PAPER_TINT[2], 1.0)


def paper_aging_color(nt: Any, uv: Any) -> Any:
    """Colour socket (RGB multiplier <= 1.0) that ages the drafting sheet: broad uneven yellowing, faint foxing, browner margins.
    A pure function of the sheet UV, so the 3D sheet (F17: sheet == frame) and the f=332 overlay evaluate the IDENTICAL pattern."""
    n_lo = noise_texture(nt, uv, BP_PAPER_AGE_SCALES[0], 4.0, 0.55)
    n_hi = noise_texture(nt, uv, BP_PAPER_AGE_SCALES[1], 6.0, 0.62)
    mott = math_node(
        nt, "ADD",
        math_node(nt, "MULTIPLY", n_lo.outputs["Fac"], 0.68),
        math_node(nt, "MULTIPLY", n_hi.outputs["Fac"], 0.32),
    )
    stain = map_texture(nt, mott, 0.38, 0.62, "LINEAR")          # 0 = clean paper .. 1 = most yellowed spot
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    ex = math_node(nt, "MINIMUM", sep.outputs["X"], math_node(nt, "SUBTRACT", 1.0, sep.outputs["X"]))
    ey = math_node(
        nt, "MULTIPLY",
        math_node(nt, "MINIMUM", sep.outputs["Y"], math_node(nt, "SUBTRACT", 1.0, sep.outputs["Y"])),
        BP_HEIGHT / BP_WIDTH,                                      # sheet-width units
    )
    margin = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, math_node(nt, "MINIMUM", ex, ey), 0.0, 0.06))
    age = math_node(
        nt, "MAXIMUM",
        math_node(nt, "MULTIPLY", stain, BP_PAPER_AGE_MOTTLE),
        math_node(nt, "MULTIPLY", margin, BP_PAPER_AGE_MARGIN),
    )
    return mix_colors(nt, "MIX", age, (1.0, 1.0, 1.0, 1.0), BP_PAPER_AGE_COLOR)


def _make_blueprint_material(previs_root: Path | None, image_path: Path | None = None) -> dict[str, Any]:
    """Aged 1960s drafting paper (dull ecru / pale ochre, faint mottling) with crisp high-contrast ink readable in F14, F15, F16 & F17."""
    mat = bpy.data.materials.new("Mat_S04_SaturnV_Blueprint")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.04

    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    bp_path = image_path if image_path is not None else resolve_texture("blueprint_2d", previs_root)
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

    # Aged drafting-paper albedo (restrained luminance so the desk lamp never clips the paper to white; qa_v40_3: duller ochre + faint mottling)
    warm_paper = mix_colors(nt, "MULTIPLY", 1.0, bc.outputs["Color"], paper_tint_rgb(BP_PAPER_BASE_TINT))
    warm_paper.node.name = "BP_TINT"   # s04_stills_qa.py look-dev variants (S04_QA_LOOK) scale this node's colour
    warm_paper = mix_colors(nt, "MULTIPLY", 1.0, warm_paper, paper_aging_color(nt, uv))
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


def _make_set_square_acrylic_material() -> Any:
    """Thin transparent acrylic for the two set squares (the Tripo texture is plywood): clear, a faint green (large square) / amber (small square) body tint
    chosen from the stacked bounding box height, glossy faces so the lamp lights the cut edges and the surface."""
    mat = bpy.data.materials.new("Mat_WS_SetSquareAcrylic")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.49
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.7
    gen = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(gen, sep.inputs["Vector"])
    on_top = map_texture(nt, sep.outputs["Z"], 0.46, 0.52, "LINEAR")   # 0 = the large square (lower plate), 1 = the small square lying on it
    nt.links.new(mix_colors(nt, "MIX", on_top, SET_SQUARE_TINT_LARGE, SET_SQUARE_TINT_SMALL), bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_desk_props(ws_root: Any, tripo_dir: Path | None) -> dict[str, Any]:
    """Place the eight desk props of DESK_PROPS on the desk (base on DESK_TOP_Z) and return {name: asset root}."""
    placed: dict[str, Any] = {}
    for key, name, (x, y), yaw, target_len in DESK_PROPS:
        info = load_tripo_asset(key, name=name, target_length=target_len, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
        if key == "desk_set_squares_4k":
            acrylic = _make_set_square_acrylic_material()
            for mo in info["meshes"]:
                mo.data.materials.clear()
                mo.data.materials.append(acrylic)
        info["root"].parent = ws_root
        info["root"].location = (x, y, DESK_TOP_Z)
        info["root"].rotation_euler = (0.0, 0.0, math.radians(yaw))
        placed[name] = info["root"]
    return placed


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

    paper = (0.50 * BP_ORBIT_PAPER_TINT[0], 0.39 * BP_ORBIT_PAPER_TINT[1], 0.25 * BP_ORBIT_PAPER_TINT[2], 1.0)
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
    neck_vgs = {
        mesh_obj.vertex_groups[n].index
        for n in ("Neck", "NeckTwist01", "NeckTwist02")
        if n in mesh_obj.vertex_groups
    }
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

    # 1. Create S04_RegionMask, S04_SkinDetail & S04_SkinAnatomy attributes FIRST, then re-fetch after
    #    all allocations so Blender CustomData reallocations never invalidate Python attribute wrappers!
    for cname in ("S04_RegionMask", "S04_SkinDetail", "S04_SkinAnatomy"):
        if mesh.color_attributes.get(cname) is None:
            mesh.color_attributes.new(name=cname, type="FLOAT_COLOR", domain="POINT")
    attr = mesh.color_attributes["S04_RegionMask"]
    det_attr = mesh.color_attributes["S04_SkinDetail"]
    anat_attr = mesh.color_attributes["S04_SkinAnatomy"]
    n_verts = len(mesh.vertices)
    reg_rgba = [0.0] * (n_verts * 4)
    det_rgba = [0.0] * (n_verts * 4)
    anat_rgba = [0.0] * (n_verts * 4)

    # Identify fingertip & finger-joint bone groups for fingernails, knuckle creases & dorsal hand veins!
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
    midjoint_vgs = {
        mesh_obj.vertex_groups[f"{sd}_{fn}2"].index
        for sd in ("L", "R") for fn in ("Thumb", "Index", "Mid", "Ring", "Pinky")
        if f"{sd}_{fn}2" in mesh_obj.vertex_groups
    }

    def _gauss(val: float, center: float, sigma: float) -> float:
        u = (val - center) / sigma
        return math.exp(-0.5 * u * u)

    head_rel_pts: dict[int, Vector] = {}
    scalp_verts: list[tuple[Vector, Vector, float, float]] = []  # (world_pos, world_normal, temple_silver, hair_edge_depth)
    brow_verts: list[tuple[Vector, Vector]] = []
    vellus_src: dict[str, list[tuple[Vector, Vector]]] = {"L_fore": [], "R_fore": [], "L_hand": [], "R_hand": []}
    eye_sample_l: list[Vector] = []
    eye_sample_r: list[Vector] = []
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
        w_midj = 0.0
        for g in v.groups:
            if g.group == head_vg_idx:
                w_head = max(w_head, g.weight)
            elif g.group in neck_vgs:
                w_neck = max(w_neck, g.weight)
            if g.group in hand_vgs:
                w_hand = max(w_hand, g.weight)
            if g.group in forearm_vgs:
                w_fore = max(w_fore, g.weight)
            if g.group in tip_vgs:
                w_tip = max(w_tip, g.weight)
            if g.group in knuckle_vgs:
                w_knk = max(w_knk, g.weight)
            if g.group in midjoint_vgs:
                w_midj = max(w_midj, g.weight)

        if w_head > 0.25:
            head_rel_pts[v.index] = d

        is_hair = 0.0
        is_eye = 0.0
        vasc_red = 0.0
        frown_c = 0.0
        nail_t = 0.0
        tzone = 0.25
        anat_vein = 0.0
        anat_knuckle = 0.0
        anat_beard = 0.0
        anat_wrinkle = 0.0

        if w_head > 0.20:
            # Smooth continuous organic hairline curve (ZERO sudden 3cm step discontinuity at d.x=0.055!)
            hairline_jitter = 0.0055 * math.sin(d.y * 58.0) + 0.0032 * math.cos(d.y * 125.0 + d.x * 40.0)
            if d.x <= 0.0:
                hair_z_base = 0.008
            else:
                tx_h = min(1.0, max(0.0, d.x / 0.088))
                hair_z_base = 0.042 + 0.072 * (tx_h * tx_h * (3.0 - 2.0 * tx_h))
            hair_z_thresh = hair_z_base + hairline_jitter
            # Include full ear & ear canal recess (up to d.z=0.095!) so ZERO ear vertices ever get hair/fabric bleed!
            in_ear = (abs(d.y) > 0.044 and 0.000 <= d.z <= 0.095 and -0.055 <= d.x <= 0.032)
            in_sideburn_hair = (0.052 < abs(d.y) < 0.086 and 0.002 <= d.x <= 0.056 and 0.036 <= d.z <= 0.098)
            if (d.z > hair_z_thresh or in_sideburn_hair) and not in_ear:
                if in_sideburn_hair and d.z <= hair_z_thresh:
                    # Feathered natural sideburn baby hairs growing seamlessly over warm skin (ZERO hard wig cut!)
                    sb_fade = max(0.0, min(1.0, (d.z - 0.036) / 0.034)) * max(0.0, min(1.0, (0.056 - d.x) / 0.028))
                    is_hair = 0.0
                    if sb_fade > 0.08:
                        scalp_verts.append((p_w.copy(), (mesh_rot3 @ v.normal).normalized(), 0.55, sb_fade * 0.62))
                else:
                    # Smooth 4.5cm feathered hairline ramp with tapered baby-hairs right onto forehead & temples!
                    raw_h = min(1.0, max(0.0, (d.z - hair_z_thresh) / 0.045))
                    is_hair = max(0.0, (raw_h - 0.52) / 0.48)
                    if raw_h > 0.06:
                        temple_silver = _gauss(abs(d.y), 0.066, 0.028) * _gauss(d.z, 0.088, 0.034) * _gauss(d.x, 0.022, 0.048)
                        scalp_verts.append((p_w.copy(), (mesh_rot3 @ v.normal).normalized(), min(1.0, temple_silver), raw_h))
            # Collect exact eye-region surface points for real 3D recessed eyeball & cornea placement!
            if d.x > 0.070 and 0.057 <= d.z <= 0.071 and 0.022 <= abs(d.y) <= 0.040:
                is_eye = 1.0
                if d.y > 0.0:
                    eye_sample_l.append(d.copy())
                else:
                    eye_sample_r.append(d.copy())
            # Collect brow-arch points for real 3D Eyebrow Hair Curves!
            if d.x > 0.076 and 0.077 <= d.z <= 0.086 and 0.011 <= abs(d.y) <= 0.050:
                brow_verts.append((p_w.copy(), (mesh_rot3 @ v.normal).normalized()))
            if d.x > 0.042 and is_hair < 0.65:
                w_cheek = _gauss(d.z, 0.032, 0.022) * _gauss(abs(d.y), 0.046, 0.020)
                w_nose = _gauss(d.z, 0.033, 0.014) * _gauss(abs(d.y), 0.0, 0.014) * _gauss(d.x, 0.120, 0.020)
                w_lips = _gauss(d.z, 0.005, 0.009) * _gauss(abs(d.y), 0.0, 0.022) * _gauss(d.x, 0.106, 0.016)
                vasc_red = min(1.0, 0.62 * w_cheek + 0.78 * w_nose + 0.88 * w_lips)
                w_glab_l = _gauss(d.z, 0.082, 0.012) * _gauss(d.y - 0.007, 0.0, 0.0045)
                w_glab_r = _gauss(d.z, 0.082, 0.012) * _gauss(d.y + 0.007, 0.0, 0.0045)
                w_nasal = _gauss(d.z, 0.070, 0.0055) * _gauss(abs(d.y), 0.0, 0.013)
                w_socket = _gauss(d.z, 0.073, 0.007) * _gauss(abs(d.y), 0.026, 0.014)
                frown_c = min(1.0, 1.0 * max(w_glab_l, w_glab_r) + 0.75 * w_nasal + 0.55 * w_socket)
                w_tzone = (
                    _gauss(d.z, 0.100, 0.020) * _gauss(abs(d.y), 0.0, 0.038)
                    + _gauss(d.z, 0.048, 0.022) * _gauss(abs(d.y), 0.0, 0.014)
                    + 0.7 * _gauss(d.z, 0.044, 0.014) * _gauss(abs(d.y), 0.042, 0.016)
                )
                tzone = min(1.0, 0.22 + 0.78 * w_tzone)
                # Subtle cool slate-olive 5-o'clock beard-stubble undertone along jawline, chin & upper lip!
                w_jaw = _gauss(d.z, -0.018, 0.026) * _gauss(abs(d.y), 0.028, 0.034) * _gauss(d.x, 0.085, 0.032)
                w_ulip = _gauss(d.z, 0.014, 0.008) * _gauss(abs(d.y), 0.0, 0.024) * _gauss(d.x, 0.106, 0.018)
                anat_beard = min(1.0, 0.85 * w_jaw + 0.65 * w_ulip)
                # Facial wrinkle zones (forehead lines, crow's feet, nasolabial folds & under-eye creases!)
                w_fh = _gauss(d.z, 0.102, 0.016) * _gauss(abs(d.y), 0.0, 0.042)
                w_crow = _gauss(d.z, 0.064, 0.012) * _gauss(abs(d.y), 0.048, 0.012)
                w_nlab = _gauss(d.z, 0.022, 0.018) * _gauss(abs(d.y), 0.028, 0.012)
                anat_wrinkle = min(1.0, 0.95 * w_fh + 0.90 * w_crow + 0.85 * w_nlab)
            elif in_ear:
                vasc_red = 0.74

        is_skin = 0.0
        if w_head > 0.05 and abs(d.y) > 0.044 and 0.000 <= d.z <= 0.095 and -0.055 <= d.x <= 0.032:
            # Force entire ear & ear canal strictly to living skin (ZERO white "earbud" spot in CU2/CU5/kf_15!)
            is_skin = 1.0
            is_hair = 0.0
            vasc_red = max(vasc_red, 0.72)
        elif w_head > 0.25 and is_hair < 0.75:
            is_skin = 1.0 - is_hair
        elif w_neck > 0.25 and p_w.z > head_origin.z - 0.042:
            # Strictly cover NeckTwist01/02 skin cleanly down to shirt collar edge (ZERO jagged white neck border in CU5!)
            is_skin = 1.0 - is_hair
            vasc_red = max(vasc_red, 0.28)
        elif w_hand > 0.30:
            is_skin = 1.0
            n_w = (mesh_rot3 @ v.normal).normalized()
            is_dorsal = (n_w.y > 0.30) if p_w.y >= 0.0 else (n_w.y < -0.30)
            # Continuous warm living skin vascular base (0.30) across hand/wrist plus extra warmth on knuckles & tips!
            vasc_red = min(1.0, 0.30 + 0.34 * w_knk + 0.38 * w_tip + 0.18 * w_midj)
            # Restrict dorsal veins strictly to back of hand palm-to-knuckle zone (ZERO veins on fingers or forearm!)
            if is_dorsal and w_tip < 0.05 and w_midj < 0.05:
                anat_vein = min(1.0, 0.65 * (1.0 - w_knk))
            if is_dorsal and w_tip < 0.25:
                _side_h = "L" if any(
                    mesh_obj.vertex_groups[g.group].name.startswith("L_") and g.weight > 0.30 for g in v.groups
                ) else "R"
                vellus_src[f"{_side_h}_hand"].append((p_w.copy(), n_w.copy()))
            if is_dorsal:
                anat_knuckle = min(1.0, 0.95 * max(w_knk, w_midj))
            if w_tip > 0.65 and is_dorsal:
                nail_t = min(1.0, (w_tip - 0.65) / 0.25)
        elif w_fore > 0.25:
            # Determine side strictly by bone vertex-group membership and match exact rolled-cuff edge (frac > 0.17 -> 0.24)!
            is_l_fore = any(
                mesh_obj.vertex_groups[g.group].name == "L_Forearm" and g.weight > 0.20
                for g in v.groups
            )
            seg = (l_hand_head - l_fore_head) if is_l_fore else (r_hand_head - r_fore_head)
            base_h = l_fore_head if is_l_fore else r_fore_head
            frac = (p_w - base_h).dot(seg) / max(1e-5, seg.length_squared)
            if frac > 0.17:
                is_skin = min(1.0, (frac - 0.17) / 0.07)
                # Match hand/wrist warm living vascular tone continuously along the full exposed forearm (ZERO plaster-grey cutoff!)
                vasc_red = 0.28 * is_skin
                anat_vein = 0.0
                if is_skin > 0.95:
                    vellus_src["L_fore" if is_l_fore else "R_fore"].append(
                        (p_w.copy(), (mesh_rot3 @ v.normal).normalized())
                    )

        # CRITICAL: Use (is_skin + is_hair), NEVER max(is_skin, is_hair), so feathered hairline/ear/neck boundaries
        # NEVER leak white shirt fabric (is_fabric > 0) into skin-hair transition zones!
        is_fabric = max(0.0, 1.0 - min(1.0, is_skin + is_hair))
        if w_head > 0.20 and is_hair > 0.04:
            # Temple + wave-ridge silver encoded in the Blue anatomy channel (beard is never present on scalp verts)
            anat_beard = min(1.0, _gauss(abs(d.y), 0.066, 0.030) * _gauss(d.z, 0.092, 0.036) * _gauss(d.x, 0.022, 0.052) * 1.15)
        i4 = v.index * 4
        reg_rgba[i4:i4 + 4] = (is_skin, is_hair, is_fabric, is_eye)
        det_rgba[i4:i4 + 4] = (vasc_red, frown_c, nail_t, tzone)
        anat_rgba[i4:i4 + 4] = (anat_vein, anat_knuckle, anat_beard, anat_wrinkle)

    attr.data.foreach_set("color", reg_rgba)
    det_attr.data.foreach_set("color", det_rgba)
    anat_attr.data.foreach_set("color", anat_rgba)

    # 1b. Carve REAL Anatomical Open Eye Sockets + Sculpt Mature Facial Wrinkles Directly onto Basis Mesh!
    eye_y_abs = 0.031
    eye_z_c = 0.0655
    eye_x_front = 0.092
    if eye_sample_l and eye_sample_r:
        eye_y_abs = 0.5 * (
            sum(p.y for p in eye_sample_l) / len(eye_sample_l)
            - sum(p.y for p in eye_sample_r) / len(eye_sample_r)
        )
        all_eye = eye_sample_l + eye_sample_r
        eye_z_c = sum(p.z for p in all_eye) / len(all_eye)
        # Measure the OUTERMOST front eyelid surface right at pupil center (98th percentile, NOT recessed inner socket!)
        center_eye_xs = sorted(
            p.x for p in all_eye
            if abs(abs(p.y) - eye_y_abs) < 0.008 and abs(p.z - eye_z_c) < 0.006
        )
        if center_eye_xs:
            eye_x_front = center_eye_xs[min(len(center_eye_xs) - 1, int(0.96 * len(center_eye_xs)))]
            print(
                f"[S04 EYES] center_x min={center_eye_xs[0]:.4f} med={center_eye_xs[len(center_eye_xs)//2]:.4f} "
                f"max={center_eye_xs[-1]:.4f} -> chosen={eye_x_front:.4f} y_abs={eye_y_abs:.4f} z_c={eye_z_c:.4f}",
                flush=True,
            )
        else:
            xs_eye = sorted(p.x for p in all_eye)
            eye_x_front = xs_eye[-1]
            print(f"[S04 EYES] fallback eye_x_front={eye_x_front:.4f} y_abs={eye_y_abs:.4f} z_c={eye_z_c:.4f}", flush=True)

    for vid, d in head_rel_pts.items():
        if d.x < 0.045:
            continue
        disp_b = Vector((0.0, 0.0, 0.0))
        # Slightly tuck sculpted clay hair volume (-2.6mm) so 32,000 natural Cycles Hair Curves define the true soft silhouette!
        raw_h_v = 0.0
        hair_z_base_v = 0.118 if d.x > 0.055 else (0.054 + 0.64 * max(0.0, d.x)) if d.x > 0.0 else 0.005
        if d.z > hair_z_base_v + 0.015 and not (abs(d.y) > 0.062 and 0.008 <= d.z <= 0.074):
            raw_h_v = min(1.0, (d.z - (hair_z_base_v + 0.015)) / 0.030)
            n_loc = (mesh_rot3 @ mesh.vertices[vid].normal).normalized()
            disp_b -= n_loc * (0.0026 * raw_h_v)

        # Carve genuine WIDE OPEN almond-shaped eye apertures (-18mm deep behind eyeball!) so real 3D layered eyeballs,
        # vivid steel-blue irises, crisp white sclera & glistening wet corneas are 100% VISIBLE in F14, F15, CU1 & CU2!
        ey_u = (abs(d.y) - eye_y_abs) / 0.0135
        ez_u = (d.z - eye_z_c) / 0.0068
        e_r2 = ey_u * ey_u + ez_u * ez_u
        if e_r2 < 1.0 and d.x > eye_x_front - 0.025:
            socket_depth = (1.0 - e_r2) ** 0.45
            disp_b.x -= 0.020 * socket_depth
        # Crisp sculpted upper & lower eyelid rims framing the glistening 3D eyeball
        w_ulid = _gauss(d.z, eye_z_c + 0.0074, 0.0022) * _gauss(abs(d.y), eye_y_abs, 0.0115) * _gauss(d.x, eye_x_front, 0.016)
        w_llid = _gauss(d.z, eye_z_c - 0.0066, 0.0022) * _gauss(abs(d.y), eye_y_abs, 0.0110) * _gauss(d.x, eye_x_front, 0.016)
        disp_b.x += 0.0022 * w_ulid + 0.0014 * w_llid
        # Gentle anatomical facial contour creases (subtle natural relief — ZERO deep clay-cut grooves in CU5!)
        for fz in (0.093, 0.102, 0.111):
            w_line = _gauss(d.z, fz, 0.0022) * _gauss(abs(d.y), 0.0, 0.040) * _gauss(d.x, 0.095, 0.024)
            disp_b.x -= 0.00045 * w_line
        if 0.000 <= d.z <= 0.045:
            nl_y = 0.016 + 0.42 * max(0.0, 0.042 - d.z)
            w_nl = _gauss(abs(d.y), nl_y, 0.0044) * _gauss(d.x, 0.098, 0.022)
            disp_b.x -= 0.00075 * w_nl
        w_cf = _gauss(abs(d.y), eye_y_abs + 0.017, 0.0065) * _gauss(d.z, eye_z_c - 0.001, 0.0045) * _gauss(d.x, eye_x_front - 0.006, 0.016)
        disp_b.x -= 0.00045 * w_cf
        if disp_b.length > 1e-6:
            mesh.vertices[vid].co = mesh.vertices[vid].co + (inv_mesh_rot @ disp_b)
    mesh.update()
    # Clean smooth normals without modifying Tripo hand/forearm vertex topology
    # (prevents boundary 1-ring micro-triangle inversions that created black dots in CU4!)
    set_smooth_shading(mesh_obj, True)

    # 2. Implant REAL 3D Layered Eyeballs (Detailed Iris + Black Pupil + Living Sclera + Wet Specular Corneas) & 3D Eyebrows!
    eye_objs, cornea_objs = _build_von_braun_real_3d_eyes(eng, arm, head_origin, eye_x_front, eye_y_abs, eye_z_c)
    brow_obj = _build_von_braun_3d_eyebrows(eng, arm, head_origin, brow_verts)

    # 2b. Build 24,000 Ultra-Fine Graduated Native Hair Curves with Seamless Feathered Hairline (ZERO wig seam!)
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
        disp_w.z -= 0.0034 * w_eye_up  # calm 25% lowered lid (NO wide-eyed stare)
        w_eye_lo = _gauss(d.z, 0.058, 0.006) * _gauss(abs(d.y), 0.031, 0.013) * _gauss(d.x, 0.085, 0.018)
        disp_w.z += 0.0006 * w_eye_lo
        w_brow_out = _gauss(d.z, 0.085, 0.010) * _gauss(abs(d.y), 0.036, 0.016) * _gauss(d.x, 0.090, 0.020)
        disp_w.z += 0.0012 * w_brow_out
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
        disp_w.z -= 0.0040 * w_inner_brow
        disp_w.x += 0.0022 * w_inner_brow
        disp_w.y -= (0.0021 if d.y >= 0.0 else -0.0021) * w_inner_brow
        # Deep twin vertical glabellar frown valleys (|y| ~ 0.007 pushed IN, flanking muscle ridges |y| ~ 0.016 pushed OUT!)
        w_val_c = _gauss(d.z, 0.083, 0.013) * _gauss(abs(d.y), 0.005, 0.005) * _gauss(d.x, 0.095, 0.020)
        w_ridge = _gauss(d.z, 0.084, 0.013) * _gauss(abs(d.y), 0.016, 0.006) * _gauss(d.x, 0.095, 0.020)
        disp_w.x -= 0.0029 * w_val_c
        disp_w.x += 0.0022 * w_ridge
        # Subtle horizontal forehead concentration creases above brows
        w_fh1 = _gauss(d.z, 0.096, 0.0035) * _gauss(abs(d.y), 0.0, 0.032) * _gauss(d.x, 0.095, 0.020)
        w_fh2 = _gauss(d.z, 0.104, 0.0035) * _gauss(abs(d.y), 0.0, 0.028) * _gauss(d.x, 0.095, 0.020)
        disp_w.x -= 0.0012 * (w_fh1 + w_fh2)
        # Calm deeply focused upper eyelids (-0.0030 -> drapes cleanly over top of sapphire iris so ZERO upper sclera shows in CU2/kf_15!)
        w_lid_up = _gauss(d.z, 0.070, 0.007) * _gauss(abs(d.y), 0.031, 0.013) * _gauss(d.x, 0.085, 0.018)
        disp_w.z -= 0.0042 * w_lid_up
        w_lid_lo = _gauss(d.z, 0.058, 0.006) * _gauss(abs(d.y), 0.031, 0.012) * _gauss(d.x, 0.085, 0.018)
        disp_w.z += 0.0010 * w_lid_lo
        # Determined firmly set lips & tensed jaw
        w_lips = _gauss(d.z, 0.004, 0.009) * _gauss(abs(d.y), 0.012, 0.018) * _gauss(d.x, 0.106, 0.016)
        disp_w.x -= 0.0022 * w_lips
        disp_w.z -= 0.0010 * w_lips
        if disp_w.length > 1e-6:
            sk_focus.data[vid].co = mesh.vertices[vid].co + (inv_mesh_rot @ disp_w)

    lash_objs = _build_von_braun_lashes_and_tearline(eng, arm, mesh_obj, head_origin, eye_x_front, eye_y_abs, eye_z_c)
    vellus_objs = _build_von_braun_vellus_hair(eng, arm, vellus_src)
    for _ho in (hair_obj, brow_obj):
        if _ho is not None:
            _ho.hide_viewport = True
            _ho.hide_render = False

    return {
        "lash_objs": lash_objs,
        "vellus_objs": vellus_objs,
        "mesh_obj": mesh_obj,
        "hair_obj": hair_obj,
        "brow_obj": brow_obj,
        "eyes": eye_objs,
        "corneas": cornea_objs,
        "sk_dream": sk_dream,
        "sk_focus": sk_focus,
        "vellus_src": vellus_src,
        "eye_geo": (head_origin.copy(), eye_x_front, eye_y_abs, eye_z_c),
    }


def _build_von_braun_real_3d_eyes(
    eng: dict[str, Any],
    arm: Any,
    head_origin: Vector,
    eye_x_front: float,
    eye_y_abs: float,
    eye_z_c: float,
) -> tuple[list[Any], list[Any]]:
    """Implant REAL 3D layered eyeballs (living sclera + radial fibrous steel-blue iris + dark limbal ring +
    jet-black pupil) + wet optical Fresnel cornea shells rigidly parented to Head bone!
    Eliminates the 'no-eyes mannequin' look completely in F14, F15, CU1 & CU2!
    """
    # 1. Eyeball Material (Object space, +X = gaze forward!)
    # CRITICAL: Subsurface Weight MUST be 0.0 on the 12mm eyeball! (Even 4mm SSS bleeds white sclera straight across
    # the 3mm jet-black pupil & dark blue iris, washing them into a milky white mannequin sphere!)
    mat_eye = bpy.data.materials.new("Mat_WS_RealEyeball")
    mat_eye.use_nodes = True
    nt = mat_eye.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0

    obj_c = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_c, sep.inputs["Vector"])
    # Radial distance in Y-Z plane (generous anatomical 12.6mm iris -> deep expressive sapphire eyes, minimal white sclera!)
    r2 = math_node(nt, "ADD", math_node(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
                   math_node(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"]))
    r_norm = math_node(nt, "DIVIDE", math_node(nt, "SQRT", r2, 0.0), 0.0082)
    is_front = math_node(nt, "GREATER_THAN", sep.outputs["X"], 0.0)

    # Photorealistic Storyboard-grade human eyeball: deep royal-sapphire radial iris (#1E3F8A -> #091838, NOT bright cyan!),
    # bold dark limbal ring, pure zero-albedo black pupil (r=0.36) & warm off-white sclera!
    n_fib = noise_texture(nt, obj_c, 260.0, 6.0, 0.72)
    n_fib.inputs["Distortion"].default_value = 1.8
    # Calm dark hazel (inner collarette) -> smoky grey-blue (outer) iris, NEVER bright/glowing (Opus Pass-2 prescription)
    hazel = mix_colors(nt, "MIX", n_fib.outputs["Fac"], (0.050, 0.032, 0.016, 1.0), (0.120, 0.078, 0.040, 1.0))
    smoky = mix_colors(nt, "MIX", n_fib.outputs["Fac"], (0.016, 0.022, 0.030, 1.0), (0.058, 0.072, 0.086, 1.0))
    iris_col = mix_colors(nt, "MIX", map_texture(nt, r_norm, 0.40, 0.64), hazel, smoky)
    # Bold dark natural limbal ring framing the iris outer border
    limbal = math_node(nt, "MULTIPLY", map_texture(nt, r_norm, 0.54, 0.60), math_node(nt, "SUBTRACT", 1.0, map_texture(nt, r_norm, 0.66, 0.70)))
    iris_col = mix_colors(nt, "MIX", limbal, iris_col, (0.0008, 0.0012, 0.0022, 1.0))
    # Pure jet-black pupil
    in_pupil = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, r_norm, 0.34, 0.38))
    eye_front_col = mix_colors(nt, "MIX", in_pupil, iris_col, (0.0, 0.0, 0.0, 1.0))
    # Shadowed natural off-white sclera #BFB3AA (linear ~0.52,0.45,0.40) + faint peripheral redness; darker next to the limbus (lid shadow)
    sclera_in = mix_colors(nt, "MIX", map_texture(nt, r_norm, 0.70, 1.00), (0.30, 0.25, 0.22, 1.0), (0.52, 0.45, 0.40, 1.0))
    sclera_col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", map_texture(nt, r_norm, 1.05, 1.45), 0.55), sclera_in, (0.46, 0.20, 0.16, 1.0))
    in_iris = math_node(nt, "MULTIPLY", is_front, math_node(nt, "SUBTRACT", 1.0, map_texture(nt, r_norm, 0.65, 0.70)))
    final_eye = mix_colors(nt, "MIX", in_iris, sclera_col, eye_front_col)
    nt.links.new(final_eye, bsdf.inputs["Base Color"])
    # Subtle emission ONLY on deep sapphire iris ring (0.0 on pupil & sclera) so eyes stay calm & natural, NEVER staring!
    iris_only_emit = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", in_iris, math_node(nt, "SUBTRACT", 1.0, in_pupil)), (0.0, 0.0, 0.0, 1.0), eye_front_col)
    nt.links.new(iris_only_emit, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.010
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. Ultra-Clear Optical Cornea Shell (IOR 1.376, ZERO milky haze; ONLY crisp pinpoint corneal catchlight!)
    mat_cornea = bpy.data.materials.new("Mat_WS_RealCornea")
    mat_cornea.use_nodes = True
    cnt = mat_cornea.node_tree
    cnt.nodes.clear()
    cout = cnt.nodes.new("ShaderNodeOutputMaterial")
    fres = cnt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.376
    ctrans = cnt.nodes.new("ShaderNodeBsdfTransparent")
    cgloss = cnt.nodes.new("ShaderNodeBsdfGlossy")
    cgloss.inputs["Roughness"].default_value = 0.010
    cmix = cnt.nodes.new("ShaderNodeMixShader")
    cnt.links.new(math_node(cnt, "MULTIPLY", fres.outputs["Fac"], 0.18), cmix.inputs[0])
    cnt.links.new(ctrans.outputs["BSDF"], cmix.inputs[1])
    cnt.links.new(cgloss.outputs["BSDF"], cmix.inputs[2])
    cnt.links.new(cmix.outputs["Shader"], cout.inputs["Surface"])

    head_pb = arm.pose.bones["Head"]
    bone_tail_world = arm.matrix_world @ head_pb.matrix @ Matrix.Translation((0.0, head_pb.length, 0.0))
    inv_head = bone_tail_world.inverted()

    eye_objs: list[Any] = []
    cornea_objs: list[Any] = []
    for side_tag, y_sign in (("L", +1.0), ("R", -1.0)):
        # Place eyeball front cleanly nestled in carved socket (+0.8mm forward so iris & pupil shine clearly in CU5!)
        eye_center_w = head_origin + Vector((eye_x_front - 0.0126, y_sign * eye_y_abs, eye_z_c - 0.0002))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.0120, location=(0, 0, 0))
        eobj = bpy.context.active_object
        eobj.name = f"WS_Engineer_Eye_{side_tag}"
        set_smooth_shading(eobj, True)
        eobj.data.materials.append(mat_eye)
        eobj.parent = arm
        eobj.parent_type = "BONE"
        eobj.parent_bone = "Head"
        eobj.matrix_parent_inverse = inv_head
        eobj.matrix_basis = Matrix.Translation(eye_center_w)
        eng["meshes"].append(eobj)
        eye_objs.append(eobj)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.0126, location=(0, 0, 0))
        cobj = bpy.context.active_object
        cobj.name = f"WS_Engineer_Cornea_{side_tag}"
        set_smooth_shading(cobj, True)
        cobj.visible_shadow = False
        cobj.data.materials.append(mat_cornea)
        cobj.parent = eobj
        cobj.location = (0.0005, 0.0, 0.0)
        eng["meshes"].append(cobj)
        cornea_objs.append(cobj)
    return eye_objs, cornea_objs


def _build_von_braun_lashes_and_tearline(
    eng: dict[str, Any],
    arm: Any,
    mesh_obj: Any,
    head_origin: Vector,
    eye_x_front: float,
    eye_y_abs: float,
    eye_z_c: float,
) -> list[Any]:
    """3D upper lashes (dark casting shadow) + thin glassy tear-meniscus tube along the lower lid, per eye.
    Rigid on the Head bone, vertically driven by the Expr_* shape-key lid displacement so they ride the lids.
    """
    head_pb = arm.pose.bones["Head"]
    bone_tail_world = arm.matrix_world @ head_pb.matrix @ Matrix.Translation((0.0, head_pb.length, 0.0))
    inv_head = bone_tail_world.inverted()
    # Lash material: very dark Marschner hair
    mat_l = bpy.data.materials.new("Mat_WS_EngineerLashes")
    mat_l.use_nodes = True
    lnt = mat_l.node_tree
    lnt.nodes.clear()
    lout = lnt.nodes.new("ShaderNodeOutputMaterial")
    lh = lnt.nodes.new("ShaderNodeBsdfHairPrincipled")
    lh.parametrization = "MELANIN"
    lh.inputs["Melanin"].default_value = 0.92
    lh.inputs["Roughness"].default_value = 0.40
    lnt.links.new(lh.outputs["BSDF"], lout.inputs["Surface"])
    # Tear meniscus: clear wet glass tube
    mat_t = bpy.data.materials.new("Mat_WS_EngineerTearline")
    mat_t.use_nodes = True
    tnt = mat_t.node_tree
    tnt.nodes.clear()
    tout = tnt.nodes.new("ShaderNodeOutputMaterial")
    tg = tnt.nodes.new("ShaderNodeBsdfGlass")
    tg.inputs["IOR"].default_value = 1.333
    tg.inputs["Roughness"].default_value = 0.02
    tg.inputs["Color"].default_value = (0.97, 0.98, 1.0, 1.0)
    tnt.links.new(tg.outputs["BSDF"], tout.inputs["Surface"])

    def _make(name: str, pts_list: list[list[Vector]], radii0: float, mat: Any, lid_gain: tuple[float, float]) -> Any:
        positions: list[float] = []
        radii: list[float] = []
        n_pts = len(pts_list[0])
        for pts in pts_list:
            for i, pt in enumerate(pts):
                positions.extend((pt.x, pt.y, pt.z))
                radii.append(radii0 * (1.0 - 0.55 * (i / max(1, n_pts - 1))))
        cd = bpy.data.hair_curves.new(name + "_Data")
        cd.add_curves([n_pts] * len(pts_list))
        cd.points.foreach_set("position", positions)
        cd.points.foreach_set("radius", radii)
        ob = bpy.data.objects.new(name, cd)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = arm
        ob.parent_type = "BONE"
        ob.parent_bone = "Head"
        ob.matrix_parent_inverse = inv_head
        ob.matrix_basis = Matrix.Identity(4)
        ob.data.materials.append(mat)
        ob.hide_viewport = True
        ob.hide_render = False
        # Ride the lid: dz = gain_dream*sk_dream + gain_focus*sk_focus (driver on location Z)
        key = mesh_obj.data.shape_keys
        if key is not None:
            fc = ob.driver_add("location", 2)
            drv = fc.driver
            drv.type = "SCRIPTED"
            for vname, kname in (("kd", "Expr_Dreaming_F14"), ("kf", "Expr_Focused_Drafting")):
                var = drv.variables.new()
                var.name = vname
                var.type = "SINGLE_PROP"
                var.targets[0].id_type = "KEY"
                var.targets[0].id = key
                var.targets[0].data_path = f'key_blocks["{kname}"].value'
            drv.expression = f"{lid_gain[0]:.5f}*kd + {lid_gain[1]:.5f}*kf"
        eng["meshes"].append(ob)
        return ob

    out: list[Any] = []
    for side_tag, ys in (("L", 1.0), ("R", -1.0)):
        up_pts: list[list[Vector]] = []
        n_l = 34
        for k in range(n_l):
            u = -0.92 + 1.84 * k / (n_l - 1)
            jit = math.sin(k * 12.9898) * 43758.5453
            jit = jit - math.floor(jit)
            yy = eye_y_abs * ys + ys * 0.0125 * u
            zz = eye_z_c + 0.0068 * math.sqrt(max(0.0, 1.0 - u * u)) + 0.0002
            # eyeball surface x at that lid point (eye center x = eye_x_front-0.0126, R=0.012)
            dy = 0.0125 * u
            dz = 0.0068 * math.sqrt(max(0.0, 1.0 - u * u))
            xx = eye_x_front - 0.0126 + math.sqrt(max(1e-8, 0.012 ** 2 - dy * dy - dz * dz)) + 0.0004
            root = head_origin + Vector((xx, yy, zz))
            # lashes fan outward-temporal and up/forward with a gentle curl
            ln = 0.0080 + 0.0030 * jit
            tang0 = Vector((0.62, ys * 0.20 * u, 0.55 + 0.20 * (1.0 - abs(u)))).normalized()
            pts = []
            for i in range(4):
                t = i / 3.0
                curl = Vector((0.0, 0.0, 0.0030 * t * t)) + Vector((0.0016 * t * t, 0.0, 0.0))
                pts.append(root + tang0 * (ln * t) + curl)
            up_pts.append(pts)
        out.append(_make(f"WS_Engineer_Lashes_{side_tag}", up_pts, 0.00005, mat_l, (-0.0034, -0.0042)))
        # lower sparse short lashes
        lo_pts: list[list[Vector]] = []
        for k in range(14):
            u = -0.75 + 1.5 * k / 13.0
            yy = eye_y_abs * ys + ys * 0.0125 * u
            dy = 0.0125 * u
            dz = 0.0066 * math.sqrt(max(0.0, 1.0 - u * u))
            zz = eye_z_c - dz - 0.0002
            xx = eye_x_front - 0.0126 + math.sqrt(max(1e-8, 0.012 ** 2 - dy * dy - dz * dz)) + 0.0004
            root = head_origin + Vector((xx, yy, zz))
            tang0 = Vector((0.60, 0.0, -0.42)).normalized()
            lo_pts.append([root + tang0 * (0.0035 * i / 2.0) for i in range(3)])
        out.append(_make(f"WS_Engineer_LowerLashes_{side_tag}", lo_pts, 0.00004, mat_l, (0.0006, 0.0010)))
        # tear meniscus tube along lower lid edge
        tear: list[Vector] = []
        for k in range(12):
            u = -0.86 + 1.72 * k / 11.0
            yy = eye_y_abs * ys + ys * 0.0125 * u
            dy = 0.0125 * u
            dz = 0.0064 * math.sqrt(max(0.0, 1.0 - u * u))
            zz = eye_z_c - dz + 0.0003
            xx = eye_x_front - 0.0126 + math.sqrt(max(1e-8, 0.012 ** 2 - dy * dy - dz * dz)) + 0.0002
            tear.append(head_origin + Vector((xx, yy, zz)))
        out.append(_make(f"WS_Engineer_Tearline_{side_tag}", [tear], 0.00030, mat_t, (0.0006, 0.0010)))
    return out


def _build_von_braun_3d_eyebrows(
    eng: dict[str, Any],
    arm: Any,
    head_origin: Vector,
    brow_verts: list[tuple[Vector, Vector]],
) -> Any:
    """Build 700 fine native Cycles 3D eyebrow hair curves following von Braun's brow arch (replaces painted clay brows!)."""
    if not brow_verts:
        return None
    n_target = 650
    n_src = len(brow_verts)
    n_pts = 5
    positions: list[float] = []
    radii: list[float] = []
    for idx in range(n_target):
        p_w, n_w = brow_verts[(idx * 1009) % n_src]
        h1 = math.sin(idx * 17.31 + 0.7) * 43758.5453
        r1 = h1 - math.floor(h1)
        h2 = math.sin(idx * 63.17 + 2.3) * 43758.5453
        r2 = h2 - math.floor(h2)
        d = p_w - head_origin
        sy = 1.0 if d.y >= 0.0 else -1.0
        # Eyebrow hairs sweep outward away from glabella and slightly up/down along the brow ridge
        flow = Vector((-0.18, sy * 0.92, 0.25 * (1.0 - abs(d.y) / 0.055) - 0.14)).normalized()
        tang = (flow - n_w * flow.dot(n_w)).normalized()
        side_v = tang.cross(n_w).normalized()
        root_w = p_w + tang * ((r1 - 0.5) * 0.003) + side_v * ((r2 - 0.5) * 0.003)
        blen = 0.0062 + 0.0024 * r1
        rr = 0.00010 + 0.00003 * r2
        for s in range(n_pts):
            t = s / (n_pts - 1)
            pt = root_w + tang * (blen * t) + n_w * (0.0004 * math.sin(t * math.pi) - 0.0003)
            positions.extend((pt.x, pt.y, pt.z))
            radii.append(rr * (1.0 - 0.75 * t))
    curves = bpy.data.hair_curves.new("WS_Engineer_Eyebrows_Data")
    curves.add_curves([n_pts] * n_target)
    curves.points.foreach_set("position", positions)
    curves.points.foreach_set("radius", radii)
    bobj = bpy.data.objects.new("WS_Engineer_Eyebrows", curves)
    bpy.context.scene.collection.objects.link(bobj)
    head_pb = arm.pose.bones["Head"]
    bone_tail_world = arm.matrix_world @ head_pb.matrix @ Matrix.Translation((0.0, head_pb.length, 0.0))
    bobj.parent = arm
    bobj.parent_type = "BONE"
    bobj.parent_bone = "Head"
    bobj.matrix_parent_inverse = bone_tail_world.inverted()
    bobj.matrix_basis = Matrix.Identity(4)
    mat_b = bpy.data.materials.new("Mat_WS_EngineerEyebrows")
    mat_b.use_nodes = True
    bnt = mat_b.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bh = bnt.nodes.new("ShaderNodeBsdfHairPrincipled")
    bh.parametrization = "MELANIN"
    if "Melanin" in bh.inputs:
        bh.inputs["Melanin"].default_value = 0.76
    if "Melanin Redness" in bh.inputs:
        bh.inputs["Melanin Redness"].default_value = 0.25
    if "Roughness" in bh.inputs:
        bh.inputs["Roughness"].default_value = 0.48
    if "Coat" in bh.inputs:
        bh.inputs["Coat"].default_value = 0.0
    bnt.links.new(bh.outputs["BSDF"], bout.inputs["Surface"])
    bobj.data.materials.append(mat_b)
    eng["meshes"].append(bobj)
    return bobj


def _build_von_braun_vellus_hair(
    eng: dict[str, Any],
    arm: Any,
    vellus_src: dict[str, list[tuple[Vector, Vector]]],
) -> list[Any]:
    """Ultra-fine vellus (peach-fuzz) hair on forearms & hand backs: 3 mm long, ~9 um radius, Principled Hair Melanin 0.32.
    Hosted on Curves objects parented to the matching bone (forearm / hand) so it follows each pose.
    """
    mat_v = bpy.data.materials.new("Mat_WS_EngineerVellus")
    mat_v.use_nodes = True
    vnt = mat_v.node_tree
    vnt.nodes.clear()
    vout = vnt.nodes.new("ShaderNodeOutputMaterial")
    vh = vnt.nodes.new("ShaderNodeBsdfHairPrincipled")
    vh.parametrization = "MELANIN"
    vh.inputs["Melanin"].default_value = 0.32
    vh.inputs["Melanin Redness"].default_value = 0.55
    vh.inputs["Roughness"].default_value = 0.42
    vnt.links.new(vh.outputs["BSDF"], vout.inputs["Surface"])
    objs: list[Any] = []
    for key, bone_name, per_vert in (
        ("L_fore", "L_Forearm", 3), ("R_fore", "R_Forearm", 3), ("L_hand", "L_Hand", 6), ("R_hand", "R_Hand", 6),
    ):
        src = vellus_src.get(key, [])
        if not src or bone_name not in arm.pose.bones:
            continue
        pb = arm.pose.bones[bone_name]
        bone_w = arm.matrix_world @ pb.matrix
        axis = (bone_w.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()  # bone Y = toward the hand
        n_target = min(24000, len(src) * per_vert)
        n_pts = 3
        positions: list[float] = []
        radii: list[float] = []
        for idx in range(n_target):
            p_w, n_w = src[idx % len(src)]
            h1 = math.sin(idx * 12.9898 + 5.1) * 43758.5453
            r1 = h1 - math.floor(h1)
            h2 = math.sin(idx * 78.233 + 0.7) * 43758.5453
            r2 = h2 - math.floor(h2)
            tang = axis - n_w * axis.dot(n_w)
            tang = tang.normalized() if tang.length > 1e-4 else axis
            side_v = tang.cross(n_w).normalized()
            root = p_w + tang * ((r1 - 0.5) * 0.004) + side_v * ((r2 - 0.5) * 0.004) - n_w * 0.0002
            ln = 0.0030 * (0.75 + 0.5 * r1)
            for s_i in range(n_pts):
                t = s_i / (n_pts - 1)
                pt = root + tang * (ln * 0.85 * t) + n_w * (ln * 0.55 * t) + side_v * ((r2 - 0.5) * 0.0006 * t)
                positions.extend((pt.x, pt.y, pt.z))
                radii.append(0.0000095 * (1.0 - 0.6 * t))
        cd = bpy.data.hair_curves.new(f"WS_Engineer_Vellus_{key}_Data")
        cd.add_curves([n_pts] * n_target)
        cd.points.foreach_set("position", positions)
        cd.points.foreach_set("radius", radii)
        ob = bpy.data.objects.new(f"WS_Engineer_Vellus_{key}", cd)
        bpy.context.scene.collection.objects.link(ob)
        tail_w = arm.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))
        ob.parent = arm
        ob.parent_type = "BONE"
        ob.parent_bone = bone_name
        ob.matrix_parent_inverse = tail_w.inverted()
        ob.matrix_basis = Matrix.Identity(4)
        ob.data.materials.append(mat_v)
        ob.hide_viewport = True
        ob.hide_render = False
        eng["meshes"].append(ob)
        objs.append(ob)
        print(f"[S04 VELLUS] {key}: {n_target} hairs from {len(src)} src verts", flush=True)
    return objs


def _build_von_braun_hair_strands(
    eng: dict[str, Any],
    mesh_obj: Any,
    arm: Any,
    head_origin: Vector,
    scalp_verts: list[tuple[Vector, Vector, float, float]],
) -> Any:
    """Build 24,000 ultra-fine native Cycles 3D Hair Curves with GRADUATED HAIRLINE BABY-HAIRS & TAPERED SIDEBURNS
    growing seamlessly out of the skin (ZERO wig/toupee hard edge!)
    """
    if not scalp_verts:
        return None
    bpy.context.view_layer.update()

    n_target = 50000
    n_src = len(scalp_verts)
    n_pts = 8
    clump_n = 12

    positions: list[float] = []
    radii: list[float] = []
    silver_vals: list[float] = []

    for idx in range(n_target):
        # Clump: 12 neighbouring strands share one source vertex & wave phase -> believable ringlet/wave locks
        clump_id = idx // clump_n
        p_w, n_w, silver_t, edge_depth = scalp_verts[(clump_id * 7919) % n_src]
        hc = math.sin(clump_id * 91.3 + 0.4) * 43758.5453
        rc = hc - math.floor(hc)
        h1 = math.sin(idx * 12.9898 + 0.3) * 43758.5453
        r1 = h1 - math.floor(h1)
        h2 = math.sin(idx * 78.233 + 1.9) * 43758.5453
        r2 = h2 - math.floor(h2)
        h3 = math.sin(idx * 37.719 + 4.1) * 43758.5453
        r3 = h3 - math.floor(h3)

        d = p_w - head_origin
        side_sign = 1.0 if d.y >= 0.0 else -1.0
        # Soft flowing 1950s salt-and-pepper waves sweeping organically over crown, temples & sideburns (ZERO clay helmet!)
        if d.z > 0.125:
            flow_w = Vector((-0.90, -0.34 + 0.14 * (r1 - 0.5), 0.08 - 0.22 * max(0.0, -d.x / 0.10)))
        else:
            flow_w = Vector((-0.86, side_sign * 0.05, -0.50 + 0.12 * (r1 - 0.5)))
        tang = flow_w - n_w * flow_w.dot(n_w)
        if tang.length < 1e-4:
            tang = Vector((-1.0, 0.0, 0.0))
        tang.normalize()
        side_v = tang.cross(n_w).normalized()
        if side_v.length < 1e-4:
            side_v = Vector((0.0, 1.0, 0.0))

        grad = max(0.22, min(1.0, edge_depth))
        root_w = p_w + tang * ((r1 - 0.5) * 0.0075) + side_v * ((r2 - 0.5) * 0.0075) - n_w * 0.0008
        # Smooth combed 50s waves hugging scalp neatly (ZERO frizzy white cotton/spiky tufts!)
        base_len = ((0.026 + 0.008 * r3) if d.z > 0.116 else (0.016 + 0.006 * r3)) * grad * 0.80
        lift = (0.0010 + 0.0006 * r2 if d.z > 0.120 else 0.0004 + 0.0003 * r2) * (grad * grad)
        root_r = (0.00015 + 0.00004 * r1) * (0.48 + 0.52 * grad)

        # Distinct temple-only silver strands (~48% at temples so 50s silver temples read unmistakably in F14/F15!)
        # Per-clump silver: strong at temples, plus scattered silver locks along wave ridges (50s salt-and-pepper)
        is_silver = 1.0 if (rc < (0.08 + 0.50 * silver_t) and r2 < 0.65) else 0.0
        silver_vals.append(is_silver)

        for s in range(n_pts):
            t = s / (n_pts - 1)
            wave = math.sin(t * math.pi * 1.15 + d.y * 18.0 + rc * 6.0 + r1 * 0.25) * 0.0014 * t * grad
            arch = math.sin(t * math.pi) * lift - 0.0014 * (t * t) - 0.0005 * (1.0 - t)
            pt = root_w + tang * (base_len * t) + n_w * arch + side_v * wave
            pt.z -= 0.0016 * (t * t)
            positions.extend((pt.x, pt.y, pt.z))
            radii.append(root_r * (1.0 - 0.85 * (t ** 1.15)))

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

    # Physically accurate Melanin Marschner Hair BSDF: rich dark brown (Melanin=0.72, Redness=0.30) + subtle silver ONLY at temples (Melanin=0.14), Coat=0.0!
    # Eliminates blown-out white crown cotton & uniform grey F16 streaks 100%!
    mat_h = bpy.data.materials.new("Mat_WS_EngineerPrincipledHair")
    mat_h.use_nodes = True
    nt = mat_h.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    hbsdf = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hbsdf.parametrization = "MELANIN"
    if hasattr(hbsdf, "model"):
        hbsdf.model = "CHIANG"

    a_silv = nt.nodes.new("ShaderNodeAttribute")
    a_silv.attribute_name = "S04_HairSilver"
    hinfo = nt.nodes.new("ShaderNodeHairInfo")
    # Root 0.58 -> tip 0.18 along the strand (Hair Info Intercept), small per-strand variation; silver strands pushed to ~0.06
    mel_grad = math_node(nt, "SUBTRACT", 0.58, math_node(nt, "MULTIPLY", hinfo.outputs["Intercept"], 0.40))
    mel_base = math_node(nt, "ADD", mel_grad, math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", hinfo.outputs["Random"], 0.5), 0.08))
    mel_silv = math_node(nt, "MULTIPLY", mel_grad, 0.14)
    mel_final = math_node(
        nt, "ADD",
        math_node(nt, "MULTIPLY", mel_base, math_node(nt, "SUBTRACT", 1.0, a_silv.outputs["Fac"])),
        math_node(nt, "MULTIPLY", a_silv.outputs["Fac"], mel_silv),
    )
    if "Melanin" in hbsdf.inputs:
        nt.links.new(mel_final, hbsdf.inputs["Melanin"])
    if "Melanin Redness" in hbsdf.inputs:
        hbsdf.inputs["Melanin Redness"].default_value = 0.14
    if "Roughness" in hbsdf.inputs:
        hbsdf.inputs["Roughness"].default_value = 0.34
    if "Radial Roughness" in hbsdf.inputs:
        hbsdf.inputs["Radial Roughness"].default_value = 0.44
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
        if (
            obj.name.startswith("Icosphere")
            or obj.name.startswith("WS_Engineer_Eye")
            or obj.name.startswith("WS_Engineer_Cornea")
            or obj.type == "CURVES"
        ):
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
            # v3.5 4K delight BaseColor is clean: classify skin vs cloth from the TEXTURE (peach: R-B large, bright)
            # so neck/collar/cuff borders follow the real UV islands (no torn white patches); hair stays vertex-masked.
            _bcl = bsdf.inputs["Base Color"]
            if _bcl.is_linked:
                sep_tx = nt.nodes.new("ShaderNodeSeparateColor")
                nt.links.new(_bcl.links[0].from_socket, sep_tx.inputs["Color"])
                sk_tex = math_node(nt, "MULTIPLY",
                                   map_texture(nt, math_node(nt, "SUBTRACT", sep_tx.outputs["Red"], sep_tx.outputs["Blue"]), 0.13, 0.28),
                                   map_texture(nt, sep_tx.outputs["Red"], 0.40, 0.60))
                m_skin = math_node(nt, "MULTIPLY", sk_tex, math_node(nt, "SUBTRACT", 1.0, m_hair))
                m_fab = math_node(nt, "MAXIMUM", math_node(nt, "SUBTRACT", math_node(nt, "SUBTRACT", 1.0, m_skin), m_hair), 0.0)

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
            vanat = nt.nodes.new("ShaderNodeVertexColor")
            vanat.layer_name = "S04_SkinAnatomy"
            sep_a = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(vanat.outputs["Color"], sep_a.inputs["Color"])
            a_vein = sep_a.outputs["Red"]
            a_knuckle = sep_a.outputs["Green"]
            a_beard = sep_a.outputs["Blue"]
            a_wrinkle = vanat.outputs["Alpha"]

            n_mottle_lo = noise_texture(nt, obj_pos, 32.0, 6.0, 0.62)
            n_mottle_hi = noise_texture(nt, obj_pos, 180.0, 7.0, 0.66)

            # Ultra-fine delicate dorsal hand veins ONLY (narrow crisp threads -> ZERO blue bruises or ink smudges on hands!)
            vein_wave = nt.nodes.new("ShaderNodeTexWave")
            vein_wave.wave_type = "BANDS"
            vein_wave.bands_direction = "Z"
            vein_wave.inputs["Scale"].default_value = 34.0
            vein_wave.inputs["Distortion"].default_value = 4.2
            vein_wave.inputs["Detail"].default_value = 2.0
            vein_wave.inputs["Detail Scale"].default_value = 1.2
            nt.links.new(obj_pos, vein_wave.inputs["Vector"])
            vein_mask_n = noise_texture(nt, obj_pos, 18.0, 3.0, 0.55)
            vein_line = math_node(
                nt, "MULTIPLY", a_vein,
                math_node(nt, "MULTIPLY", map_texture(nt, vein_wave.outputs["Fac"], 0.92, 0.985), map_texture(nt, vein_mask_n.outputs["Fac"], 0.45, 0.72)),
            )

            # Delicate anatomical transverse knuckle & facial skin-fold creases (soft supple human skin, NOT carved ridges!)
            knk_wave = nt.nodes.new("ShaderNodeTexWave")
            knk_wave.wave_type = "BANDS"
            knk_wave.bands_direction = "Y"
            knk_wave.inputs["Scale"].default_value = 125.0
            knk_wave.inputs["Distortion"].default_value = 2.6
            knk_wave.inputs["Detail"].default_value = 3.0
            nt.links.new(obj_pos, knk_wave.inputs["Vector"])
            knk_crease = math_node(nt, "MULTIPLY", a_knuckle, map_texture(nt, knk_wave.outputs["Fac"], 0.62, 0.92))

            face_wave = nt.nodes.new("ShaderNodeTexWave")
            face_wave.wave_type = "BANDS"
            face_wave.bands_direction = "Z"
            face_wave.inputs["Scale"].default_value = 115.0
            face_wave.inputs["Distortion"].default_value = 2.4
            face_wave.inputs["Detail"].default_value = 3.0
            nt.links.new(obj_pos, face_wave.inputs["Vector"])
            face_crease = math_node(nt, "MULTIPLY", a_wrinkle, map_texture(nt, face_wave.outputs["Fac"], 0.58, 0.90))

            # Cavity & fold Ambient Occlusion (carves unmistakable shadows between fingers, knuckles, eyelids, under chin!)
            ao_skin = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao_skin.samples = 12
            ao_skin.inputs["Distance"].default_value = 0.025
            ao_fab = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao_fab.samples = 8
            ao_fab.inputs["Distance"].default_value = 0.070

            # 1. Mature Photorealistic 50-Year-Old Human Skin Calibration (CU5 88mm-grade pore, melanin, vein & age character!)
            tweed_pat = 0.0
            is_vest_dark = 0.0
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                orig_bc = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])

                # Smooth, seamless replacement of any grey/white cuff/temple pixels into clean warm skin (NO hard patch seams in CU1/CU4/kf_16!)
                sep_obc = nt.nodes.new("ShaderNodeSeparateColor")
                nt.links.new(orig_bc, sep_obc.inputs["Color"])
                rg_diff = math_node(nt, "SUBTRACT", sep_obc.outputs["Red"], sep_obc.outputs["Green"])
                is_low_sat = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, rg_diff, 0.030, 0.140))
                # Softly normalize raw Tripo bake outliers (dark spots & white cuff bleed) on hands/forearms & temples into smooth living skin!
                orig_skin_clean = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", is_low_sat, 0.25), orig_bc, (0.38, 0.22, 0.15, 1.0))
                # Clamp out dark baked speckling/lumps & cuff bleed in raw Tripo texture on hands & forearms (clean unified warm skin!)
                is_hand_arm = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, d_tzone, 0.28, 0.42))
                orig_skin_clean = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", is_hand_arm, 0.22), orig_skin_clean, (0.44, 0.23, 0.14, 1.0))

                # Natural restrained photorealistic 50-year-old human skin (rich living warmth, ZERO grey plaster desaturation!)
                hsv_skin = nt.nodes.new("ShaderNodeHueSaturation")
                hsv_skin.inputs["Hue"].default_value = 0.498
                hsv_skin.inputs["Saturation"].default_value = 0.78
                hsv_skin.inputs["Value"].default_value = 0.76
                nt.links.new(orig_skin_clean, hsv_skin.inputs["Color"])

                # Photorealistic 50-year-old multi-zone skin albedo (smooth organic mottling, rosy cheek/nose/knuckle warmth,
                # cool slate-blue beard shadow, subtle dorsal hand veins — ZERO dark Voronoi spots on hands in CU4!)
                n_sallow = noise_texture(nt, obj_pos, 14.0, 5.0, 0.60)
                n_cap = noise_texture(nt, obj_pos, 48.0, 6.0, 0.64)
                mottle_lo = mix_colors(nt, "MIX", n_sallow.outputs["Fac"], (0.76, 0.72, 0.62, 1.0), (1.12, 0.96, 0.86, 1.0))
                mottle_hi = mix_colors(nt, "MIX", n_cap.outputs["Fac"], (0.84, 0.78, 0.74, 1.0), (1.10, 0.98, 0.92, 1.0))
                # Pull the pink/peach plastic cast toward a calm sallow warm-brown 50s complexion
                skin_base_tint = mix_colors(nt, "MULTIPLY", 1.0, hsv_skin.outputs["Color"], (0.86, 0.74, 0.66, 1.0))
                skin_c = mix_colors(nt, "MULTIPLY", 0.65, skin_base_tint, mottle_lo)
                skin_c = mix_colors(nt, "MULTIPLY", 0.45, skin_c, mottle_hi)
                # Distinct rosy hemoglobin blush on cheeks, nose tip, ears, lips, knuckles & fingertips
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", d_vasc, 0.30), skin_c, (0.46, 0.085, 0.060, 1.0))
                # Distinct cool slate-blue 5-o'clock beard shadow along jawline, chin & upper lip!
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", a_beard, 0.48), skin_c, (0.09, 0.12, 0.16, 1.0))
                # Subtle whisper-thin desaturated dorsal hand veins ONLY (Multiply 0.14 -> natural anatomy, ZERO smudges!)
                vein_tint = mix_colors(nt, "MIX", vein_line, (1.0, 1.0, 1.0, 1.0), (0.76, 0.78, 0.85, 1.0))
                skin_c = mix_colors(nt, "MULTIPLY", 0.16, skin_c, vein_tint)
                # Subtle facial age-fold shading ONLY (ZERO dark stripes on hands/fingers!)
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", face_crease, 0.16), skin_c, (0.16, 0.085, 0.062, 1.0))
                # Clean subtle pinkish-ivory fingernails visually separated from finger skin
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", d_nail, 0.55), skin_c, (0.40, 0.26, 0.22, 1.0))
                # Animated glabellar frown & subtle sallow orbital eye-socket depth shading
                frown_mask = math_node(nt, "MULTIPLY", d_frown, frown_weight.outputs[0])
                skin_c = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", frown_mask, 0.68), skin_c, (0.09, 0.048, 0.030, 1.0))
                # Crisp warm crevice AO separating fingers, knuckles, eyelids & ear folds (restrained on forearm to avoid dark blotches!)
                ao_warm = mix_colors(nt, "MIX", ao_skin.outputs["AO"], (0.16, 0.055, 0.036, 1.0), (1.0, 1.0, 1.0, 1.0))
                skin_c = mix_colors(nt, "MULTIPLY", 0.48, skin_c, ao_warm)  # crevices sink into deep red-brown

                # Scalp under-layer / clay silhouette: dark charcoal -> ash-brown, silver at temples & along wave ridges
                n_hr = noise_texture(nt, obj_pos, 38.0, 6.0, 0.60)
                ridge = map_texture(nt, n_hr.outputs["Fac"], 0.52, 0.74)
                ash = mix_colors(nt, "MIX", n_hr.outputs["Fac"], (0.020, 0.018, 0.017, 1.0), (0.062, 0.052, 0.046, 1.0))
                silver_w = math_node(nt, "MAXIMUM", math_node(nt, "MULTIPLY", a_beard, 0.95), math_node(nt, "MULTIPLY", ridge, 0.16))
                hair_base_c = mix_colors(nt, "MIX", silver_w, ash, (0.30, 0.30, 0.31, 1.0))
                hsv_hair = nt.nodes.new("ShaderNodeHueSaturation")
                hsv_hair.inputs["Hue"].default_value = 0.5
                hsv_hair.inputs["Saturation"].default_value = 1.0
                hsv_hair.inputs["Value"].default_value = 1.0
                nt.links.new(hair_base_c, hsv_hair.inputs["Color"])

                # Clean matte woven cotton shirt + NOISE-FREE authentic herringbone tweed vest (eliminates white vest speckles 100%!)
                hsv_fab = nt.nodes.new("ShaderNodeHueSaturation")
                hsv_fab.inputs["Hue"].default_value = 0.50
                hsv_fab.inputs["Saturation"].default_value = 0.78
                hsv_fab.inputs["Value"].default_value = 0.72
                nt.links.new(orig_bc, hsv_fab.inputs["Color"])
                # Deep Storyboard-accurate charcoal-brown herringbone tweed (coarser scale 55/115 -> ZERO moire aliasing in CU2!)
                sep_tw = nt.nodes.new("ShaderNodeSeparateXYZ")
                nt.links.new(obj_pos, sep_tw.inputs["Vector"])
                tw_col_w = nt.nodes.new("ShaderNodeTexWave")
                tw_col_w.wave_type = "BANDS"
                tw_col_w.bands_direction = "X"
                tw_col_w.inputs["Scale"].default_value = 55.0
                nt.links.new(obj_pos, tw_col_w.inputs["Vector"])
                tw_diag_a = nt.nodes.new("ShaderNodeTexWave")
                tw_diag_a.wave_type = "BANDS"
                tw_diag_a.bands_direction = "DIAGONAL"
                tw_diag_a.inputs["Scale"].default_value = 115.0
                tw_diag_a.inputs["Distortion"].default_value = 0.35
                nt.links.new(obj_pos, tw_diag_a.inputs["Vector"])
                tw_zig = nt.nodes.new("ShaderNodeCombineXYZ")
                nt.links.new(math_node(nt, "MULTIPLY", sep_tw.outputs["X"], -1.0), tw_zig.inputs["X"])
                nt.links.new(sep_tw.outputs["Y"], tw_zig.inputs["Y"])
                nt.links.new(sep_tw.outputs["Z"], tw_zig.inputs["Z"])
                tw_diag_b = nt.nodes.new("ShaderNodeTexWave")
                tw_diag_b.wave_type = "BANDS"
                tw_diag_b.bands_direction = "DIAGONAL"
                tw_diag_b.inputs["Scale"].default_value = 115.0
                tw_diag_b.inputs["Distortion"].default_value = 0.35
                nt.links.new(tw_zig.outputs["Vector"], tw_diag_b.inputs["Vector"])
                tw_col_mask = math_node(nt, "GREATER_THAN", tw_col_w.outputs["Fac"], 0.5)
                tw_herring = math_node(
                    nt, "ADD",
                    math_node(nt, "MULTIPLY", tw_diag_a.outputs["Fac"], tw_col_mask),
                    math_node(nt, "MULTIPLY", tw_diag_b.outputs["Fac"], math_node(nt, "SUBTRACT", 1.0, tw_col_mask)),
                )
                tw_slub = noise_texture(nt, obj_pos, 240.0, 5.0, 0.62)
                tweed_pat = math_node(nt, "ADD", math_node(nt, "MULTIPLY", tw_herring, 0.72), math_node(nt, "MULTIPLY", tw_slub.outputs["Fac"], 0.28))
                sep_fab = nt.nodes.new("ShaderNodeSeparateColor")
                nt.links.new(orig_bc, sep_fab.inputs["Color"])
                is_vest_dark = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep_fab.outputs["Red"], 0.44, 0.62))
                # Rich dark Storyboard charcoal-brown herringbone tweed (deep espresso-brown wool, ZERO pale grey sheen!)
                tweed_clean = mix_colors(nt, "MIX", tweed_pat, (0.014, 0.008, 0.005, 1.0), (0.040, 0.025, 0.015, 1.0))
                vest_tex = mix_colors(nt, "MULTIPLY", 1.0, hsv_fab.outputs["Color"], (1.45, 1.02, 0.70, 1.0))
                vest_blended = mix_colors(nt, "MIX", 0.22, vest_tex, tweed_clean)
                shirt_clean = mix_colors(nt, "MIX", 0.12, hsv_fab.outputs["Color"], (0.60, 0.56, 0.50, 1.0))
                fab_weave_mod = mix_colors(nt, "MIX", is_vest_dark, shirt_clean, vest_blended)
                # Restrained fabric AO (0.42) so ZERO dark blotches or crease specks appear on white shirt or lower vest!
                fab_c = mix_colors(nt, "MULTIPLY", 0.42, fab_weave_mod, ao_fab.outputs["AO"])

                # Exact normalized 3-region blend: when m_fab == 0 (all skin/hair & feathered hairline/ear borders),
                # ZERO white shirt fab_c can EVER leak into ear canals, sideburns, or hairline!
                sh_sum = math_node(nt, "MAXIMUM", math_node(nt, "ADD", m_skin, m_hair), 1e-4)
                hair_ratio = math_node(nt, "DIVIDE", m_hair, sh_sum)
                skin_hair_c = mix_colors(nt, "MIX", hair_ratio, skin_c, hsv_hair.outputs["Color"])
                bc_final = mix_colors(nt, "MIX", m_fab, skin_hair_c, fab_c)
                nt.links.new(bc_final, bc_in)

            # 2. High-Contrast Realistic Human Skin Roughness (glossy sebum T-zone 0.28 vs satin cheeks/arms 0.54 -> eliminates uniform clay sheen!)
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                nt.links.remove(r_in.links[0])
            r_skin_base = math_node(nt, "SUBTRACT", 0.42, math_node(nt, "MULTIPLY", d_tzone, 0.12))
            r_skin_var = math_node(nt, "ADD", r_skin_base, math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", n_cap.outputs["Fac"], 0.5), 0.10))
            r_skin = math_node(nt, "SUBTRACT", r_skin_var, math_node(nt, "MULTIPLY", d_nail, 0.20))
            r_sh = math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_skin, r_skin), math_node(nt, "MULTIPLY", m_hair, 0.88))
            r_all = math_node(nt, "ADD", r_sh, math_node(nt, "MULTIPLY", m_fab, 0.96))
            r_eye = math_node(nt, "MULTIPLY", r_all, math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", m_eye, 0.92)))
            nt.links.new(r_eye, r_in)

            # Physical skin specular (0.52) catching crisp T-zone highlights vs pure matte cloth (0.01)
            nt.links.new(math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_skin, 0.46), math_node(nt, "MULTIPLY", m_fab, 0.01)), bsdf.inputs["Specular IOR Level"])

            # 3. Physically Accurate Random Walk SSS (Weight=0.22, Scale=0.0055, Radius=(1.0, 0.40, 0.25) -> supple living skin!)
            if "Subsurface Weight" in bsdf.inputs:
                if hasattr(bsdf, "subsurface_method"):
                    try:
                        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                    except TypeError:
                        bsdf.subsurface_method = "RANDOM_WALK"
                nt.links.new(math_node(nt, "MULTIPLY", m_skin, 0.22), bsdf.inputs["Subsurface Weight"])
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.0055
            if "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.20)

            if "Anisotropic" in bsdf.inputs:
                nt.links.new(math_node(nt, "MULTIPLY", m_hair, 0.45), bsdf.inputs["Anisotropic"])
            if "Sheen Weight" in bsdf.inputs:
                # Keep Sheen 0.0 on dark vest so white sheen never washes charcoal-brown wool into pale grey!
                sheen_w = math_node(nt, "MULTIPLY", m_skin, 0.04)
                nt.links.new(sheen_w, bsdf.inputs["Sheen Weight"])
            if "Coat Weight" in bsdf.inputs:
                skin_coat = math_node(nt, "MULTIPLY", m_skin, math_node(nt, "ADD", 0.06, math_node(nt, "MULTIPLY", d_tzone, 0.06)))
                coat_w = math_node(nt, "MAXIMUM", math_node(nt, "MULTIPLY", m_eye, 1.0), math_node(nt, "MAXIMUM", math_node(nt, "MULTIPLY", d_nail, 0.45), skin_coat))
                nt.links.new(coat_w, bsdf.inputs["Coat Weight"])
                bsdf.inputs["Coat Roughness"].default_value = 0.28

            # 4. Delicate Zone-Masked Real-Scale Skin Pores (masked strongest on nose/cheeks/forehead d_tzone -> ZERO uniform crumpled clay!)
            vor_pore = nt.nodes.new("ShaderNodeTexVoronoi")
            vor_pore.feature = "F1"
            vor_pore.inputs["Scale"].default_value = 880.0
            nt.links.new(obj_pos, vor_pore.inputs["Vector"])
            n_pore = noise_texture(nt, obj_pos, 260.0, 7.0, 0.66)

            # Soft, natural micro-skin relief (subtle pores on face T-zone; ultra-smooth supple hands & forearms -> ZERO plaster lumps!)
            pore_zone_w = math_node(nt, "ADD", 0.30, math_node(nt, "MULTIPLY", d_tzone, 0.70))
            skin_micro = math_node(
                nt, "MULTIPLY", pore_zone_w,
                math_node(nt, "ADD", math_node(nt, "MULTIPLY", vor_pore.outputs["Distance"], 0.55),
                          math_node(nt, "MULTIPLY", n_pore.outputs["Fac"], 0.45)),
            )
            # Ultra-gentle dorsal vein relief (+0.04) & ZERO clay-groove knuckle cutouts so fingers look supple & smooth in CU3!
            skin_anat = math_node(nt, "MULTIPLY", vein_line, 0.04)
            skin_h = math_node(nt, "ADD", math_node(nt, "ADD", skin_micro, skin_anat), math_node(nt, "ADD", math_node(nt, "MULTIPLY", face_crease, 0.30), math_node(nt, "MULTIPLY", knk_crease, 0.22)))
            h_comb = math_node(
                nt, "ADD",
                math_node(nt, "MULTIPLY", skin_h, m_skin),
                math_node(nt, "MULTIPLY", tweed_pat, math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", m_fab, is_vest_dark), 0.45)),
            )

            norm_in = bsdf.inputs["Normal"]
            base_norm = norm_in.links[0].from_socket if norm_in.is_linked else None
            for node in nt.nodes:
                if node.type == "NORMAL_MAP":
                    nm_w = math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_skin, 0.80),
                                     math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_fab, 1.0), math_node(nt, "MULTIPLY", m_hair, 0.5)))
                    nt.links.new(nm_w, node.inputs["Strength"])
            skin_gate = m_skin
            # (1) v3.5 4K normal map (skin 0.85) -> (2) pore Voronoi F1 bump -> (3) fine wrinkle Noise bump -> (4) macro creases/tweed
            for node in nt.nodes:
                if node.type == "NORMAL_MAP":
                    nm_w2 = math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_skin, 0.85),
                                      math_node(nt, "ADD", math_node(nt, "MULTIPLY", m_fab, 1.0), math_node(nt, "MULTIPLY", m_hair, 0.5)))
                    nt.links.new(nm_w2, node.inputs["Strength"])
            pore_bump = nt.nodes.new("ShaderNodeBump")
            pore_bump.inputs["Strength"].default_value = 0.13
            pore_bump.inputs["Distance"].default_value = 0.0003
            nt.links.new(math_node(nt, "MULTIPLY", vor_pore.outputs["Distance"], math_node(nt, "MULTIPLY", skin_gate, pore_zone_w)), pore_bump.inputs["Height"])
            if base_norm is not None:
                nt.links.new(base_norm, pore_bump.inputs["Normal"])
            n_wr = noise_texture(nt, obj_pos, 120.0, 8.0, 0.60)
            wr_bump = nt.nodes.new("ShaderNodeBump")
            wr_bump.inputs["Strength"].default_value = 0.09
            wr_bump.inputs["Distance"].default_value = 0.0004
            nt.links.new(math_node(nt, "MULTIPLY", n_wr.outputs["Fac"], skin_gate), wr_bump.inputs["Height"])
            nt.links.new(pore_bump.outputs["Normal"], wr_bump.inputs["Normal"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.45
            bump.inputs["Distance"].default_value = 0.0008
            nt.links.new(h_comb, bump.inputs["Height"])
            nt.links.new(wr_bump.outputs["Normal"], bump.inputs["Normal"])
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
    # The old Tripo rigs face +X / left +Y in armature space; the user-supplied v40 FBX (Mixamo skeleton) faces -Y / left +X.
    # Models publish their own anatomical axes as armature custom properties (s04_forward_local / s04_left_local).
    fwd_local = Vector(arm.get("s04_forward_local", (1.0, 0.0, 0.0)))
    left_local = Vector(arm.get("s04_left_local", (0.0, 1.0, 0.0)))
    eng_fwd = (arm.matrix_world.to_3x3() @ fwd_local).normalized()
    eng_left = (arm.matrix_world.to_3x3() @ left_local).normalized()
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

    def _clamp_dir_to_forearm(side: str, desired_dir: Vector, max_bend_deg: float = 22.0) -> Vector:
        """Anatomical wrist guard: prevents unnatural 'broken wrist' kinks by clamping hand direction within max_bend_deg of forearm!"""
        bpy.context.view_layer.update()
        f_pb = arm.pose.bones[f"{side}_Forearm"]
        h_pb = arm.pose.bones[f"{side}_Hand"]
        fore_dir = ((arm.matrix_world @ h_pb.head) - (arm.matrix_world @ f_pb.head)).normalized()
        want = desired_dir.normalized()
        dot_v = max(-1.0, min(1.0, fore_dir.dot(want)))
        ang = math.degrees(math.acos(dot_v))
        if ang <= max_bend_deg or ang < 1e-3:
            return want
        axis = fore_dir.cross(want)
        if axis.length < 1e-5:
            return fore_dir
        return (Quaternion(axis.normalized(), math.radians(max_bend_deg)) @ fore_dir).normalized()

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
        max_wrist_deg: float = 15.8,
    ) -> Vector:
        """Bidirectional physical contact solver + strict anatomical wrist-angle guard (<= 17 deg -> ZERO broken wrists!)."""
        t = wrist_target.copy()
        for _ in range(7):
            _solve_2bone_ik_world(
                arm, f"{side}_Upperarm", f"{side}_Forearm", f"{side}_Hand",
                t, pole_w, forearm_palm_hint=palm_dir, side=side,
            )
            eff_cap = max_wrist_deg
            for _g in range(4):
                safe_fdir = _clamp_dir_to_forearm(side, finger_dir, max_bend_deg=eff_cap)
                _orient_hand_world(arm, side, safe_fdir, palm_dir)
                bpy.context.view_layer.update()
                _fp = arm.pose.bones[f"{side}_Forearm"]
                _hp = arm.pose.bones[f"{side}_Hand"]
                _mp = arm.pose.bones[f"{side}_Mid1"]
                _vf = ((arm.matrix_world @ _hp.head) - (arm.matrix_world @ _fp.head)).normalized()
                _vh = ((arm.matrix_world @ _mp.head) - (arm.matrix_world @ _hp.head)).normalized()
                _bend = math.degrees(math.acos(max(-1.0, min(1.0, _vf.dot(_vh)))))
                if _bend <= max_wrist_deg:
                    break
                eff_cap = max(2.0, eff_cap - (_bend - max_wrist_deg) - 0.4)
            finger_fn()
            bpy.context.view_layer.update()
            mz = _min_hand_mesh_z(mesh_obj, side, include_forearm=False)
            if mz < min_z_surface:
                t.z += (min_z_surface - mz) + 0.0007
            elif settle_down and mz > min_z_surface + 0.0010:
                t.z -= min(0.015, (mz - (min_z_surface + 0.0004)) * 0.85)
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
            finger_fn=_tripod_fingers, min_z_surface=bp_top_z, settle_down=True,
            max_wrist_deg=15.0,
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

        # Place pencil barrel cleanly with 4.2cm of exposed sharpened cedar wood cone & black graphite tip ahead of index finger!
        pinch_pt = 0.44 * idx_tip + 0.24 * mid_side + 0.32 * r_thb_tip + palm_w * 0.003
        if pinch_pt.z < bp_top_z + 0.036:
            pinch_pt.z = bp_top_z + 0.036
        web_pt = 0.52 * r_idx_knuckle + 0.48 * r_thb_mid + radial_w * 0.026 + dorsal_w * 0.010
        shaft_dir = (web_pt - pinch_pt).normalized()
        if preferred_shaft_dir is not None:
            shaft_dir = (shaft_dir * 0.14 + preferred_shaft_dir.normalized() * 0.86).normalized()
        t_paper = (pinch_pt.z - (bp_top_z + 0.0002)) / max(0.35, shaft_dir.z)
        t_paper = max(0.040, min(0.062, t_paper))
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
        # Left elbow rests on the desk below the camera frame, with the left fist under the chin.
        # The right hand rests as a relaxed fist on the paper.
        if abs(F14_POSE["spine00"]) > 1e-4:
            _world_delta_bone(arm, "Spine00", pitch_fwd(F14_POSE["spine00"]))
        _world_delta_bone(arm, "Spine01", pitch_fwd(F14_POSE["spine01"]))
        _world_delta_bone(arm, "Spine02", pitch_fwd(F14_POSE["spine02"]))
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

        # Distinct clenched thoughtful FIST tucked slightly lower under chin tip so lips & chin profile stay cleanly visible!
        chin_under = head_pos + face_fwd * 0.090 - face_up * 0.070
        l_wrist = chin_under - Vector((0.0, 0.0, 0.068 + 0.018)) + face_left * 0.024 - face_fwd * 0.016
        l_elbow_pole = Vector(F14_POSE["pole"])

        def _f14_left_fist() -> None:
            # Stepped 3-knuckle clenched fist profile (slightly scaled 0.90 to match natural head-to-fist proportion!)
            lh_pb = arm.pose.bones.get("L_Hand")
            if lh_pb is not None:
                lh_pb.scale = (0.90, 0.90, 0.90)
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
            finger_dir=(face_up * 0.80 + face_left * 0.34 - face_fwd * 0.24).normalized(),
            palm_dir=(-face_fwd * 0.78 - face_left * 0.56).normalized(),
            finger_fn=_f14_left_fist,
            min_z_surface=DESK_TOP_Z + 0.001, settle_down=False, max_wrist_deg=15.0,
        )

        # Right (far) arm: elbow one shoulder width from the chin-rest elbow, forearm forward and inward.
        bpy.context.view_layer.update()
        _mw = arm.matrix_world
        sh_l_w = _mw @ arm.pose.bones["L_Upperarm"].head
        sh_r_w = _mw @ arm.pose.bones["R_Upperarm"].head
        el_l_w = _mw @ arm.pose.bones["L_Forearm"].head
        len_up_r = ((_mw @ arm.pose.bones["R_Forearm"].head) - sh_r_w).length
        len_fore_r = ((_mw @ arm.pose.bones["R_Hand"].head) - (_mw @ arm.pose.bones["R_Forearm"].head)).length
        lat_w = Vector((sh_r_w.x - sh_l_w.x, sh_r_w.y - sh_l_w.y, 0.0))
        shoulder_w = max(1e-3, lat_w.length)
        lat_w = lat_w / shoulder_w
        fwd_w = Vector((-lat_w.y, lat_w.x, 0.0))   # up x lateral = the engineer's forward (-X in the build)
        r_elbow = Vector((el_l_w.x, el_l_w.y, el_l_w.z)) + lat_w * (F14_RIGHT_ARM["elbow_span"] * shoulder_w)
        d_up = r_elbow - sh_r_w
        reach_up = len_up_r * 0.985
        if d_up.length > reach_up:   # keep the desk-height elbow on the upper-arm sphere: slide toward the shoulder in the horizontal plane
            h_max = math.sqrt(max(0.0, reach_up * reach_up - d_up.z * d_up.z))
            d_h = Vector((d_up.x, d_up.y, 0.0))
            d_h = d_h.normalized() * min(d_h.length, h_max) if d_h.length > 1e-6 else d_h
            r_elbow = sh_r_w + Vector((d_h.x, d_h.y, d_up.z))
        a_f = math.radians(F14_RIGHT_ARM["fore_inward_deg"])
        a_h = math.radians(F14_RIGHT_ARM["hand_inward_deg"])
        fore_dir_r = fwd_w * math.cos(a_f) - lat_w * math.sin(a_f)
        hand_dir_r = fwd_w * math.cos(a_h) - lat_w * math.sin(a_h)
        r_wrist = r_elbow + fore_dir_r * (len_fore_r * 0.97)
        r_wrist.z = bp_top_z + F14_RIGHT_ARM["wrist_above_paper"]
        r_pole = r_elbow.copy()
        # Keep the far sleeve above the desktop while the fist rests on paper.
        r_pole.z += 0.08
        if F14_RIGHT_ARM.get("legacy"):
            r_wrist = Vector((0.23, 0.48, bp_top_z + 0.018))
            r_pole = Vector((0.52, 0.68, DESK_TOP_Z + 0.035))
            hand_dir_r = Vector((-0.94, 0.28, -0.02)).normalized()
        print(
            f"[S04 F14 RIGHT ARM] shoulder_w={shoulder_w:.3f} elbow_des=({r_elbow.x:.3f},{r_elbow.y:.3f},{r_elbow.z:.3f}) "
            f"wrist_des=({r_wrist.x:.3f},{r_wrist.y:.3f},{r_wrist.z:.3f}) len_up={len_up_r:.3f} len_fore={len_fore_r:.3f}",
            flush=True,
        )

        def _f14_right_rest() -> None:
            # Relaxed fist on the paper: the curled fingers support the hand and the thumb rests outside.
            for f, c, sp in (
                ("Index", (82, 92, 72), 2.0),
                ("Mid", (80, 90, 70), 0.5),
                ("Ring", (78, 88, 60), -1.5),
                ("Pinky", (80, 90, 62), -3.0),
            ):
                _curl_finger_local(arm, "R", f, *(angle * F14_RIGHT_ARM["finger_curl"] for angle in c), splay_deg=sp)
            bpy.context.view_layer.update()
            # Pre-bend the thumb before opposition so its tip folds over the outer
            # knuckle instead of pointing down and bearing the hand's weight.
            _pose_thumb_local(arm, "R", (-40.0, -32.0, 42.0), (-40.0, 0.0, 0.0), (-32.0, 0.0, 0.0))
            bpy.context.view_layer.update()
            idx = arm.pose.bones["R_Index2"]
            hand_axes = (arm.matrix_world @ arm.pose.bones["R_Hand"].matrix).to_3x3().normalized()
            radial = (hand_axes @ Vector((1.0, 0.0, 0.0))).normalized()
            idx1 = arm.matrix_world @ arm.pose.bones["R_Index1"].head
            idx2 = arm.matrix_world @ idx.head
            outside = radial * F14_RIGHT_ARM["thumb_radial"]
            _aim_bone_world(arm, "R_Thumb1", idx1 + outside + Vector((0.0, 0.0, 0.015)), child_name="R_Thumb2")
            bpy.context.view_layer.update()
            _aim_bone_world(arm, "R_Thumb2", idx2 + outside + Vector((0.0, 0.0, 0.015)), child_name="R_Thumb3")
            bpy.context.view_layer.update()
            tip_head = arm.matrix_world @ arm.pose.bones["R_Thumb3"].head
            along_fingers = (hand_axes @ Vector((0.0, 1.0, 0.0))).normalized()
            tangent = (-radial * 0.95 + along_fingers * 0.30).normalized()
            _aim_bone_world(arm, "R_Thumb3", tip_head + tangent * 0.08)

        _solve_clamped_arm(
            "R", r_wrist, r_pole,
            finger_dir=(hand_dir_r + Vector((0.0, 0.0, -0.02))).normalized(),
            palm_dir=Quaternion(hand_dir_r.normalized(), math.radians(F14_RIGHT_ARM["palm_roll_deg"])) @ Vector((0.0, 0.0, -1.0)),
            finger_fn=_f14_right_rest,
            min_z_surface=bp_top_z, settle_down=True, max_wrist_deg=15.0,
        )

    elif mode in ("drafting_f15", "ruler_start", "pencil_pickup"):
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

        # Frame 15 (Storyboard F15): UNOBSTRUCTED 3-FINGER TRIPOD GRIP with STRAIGHT anatomical wrists!
        # Lowered elbow poles (+0.045..+0.055) let both forearms glide smoothly into the hands without downward wrist kinks!
        _solve_clamped_arm(
            "L", Vector((0.43 + (0.06 if mode == "ruler_start" else 0.0), 0.30 - (0.01 if mode == "ruler_start" else 0.0), bp_top_z + 0.016)), Vector((0.64, 0.14, DESK_TOP_Z + 0.045)),
            finger_dir=Vector((-0.82, 0.57, -0.04)).normalized(),
            palm_dir=Vector((0.0, 0.0, -1.0)),
            finger_fn=_f15_left_flat,
            min_z_surface=bp_top_z, settle_down=True, max_wrist_deg=15.0,
        )
        if mode == "pencil_pickup":
            # Pinch the horizontal pencil from above before lifting it.
            def _pickup_fingers() -> None:
                for finger, curls, splay in (("Index", (45, 58, 30), 3), ("Mid", (50, 62, 32), 0),
                                              ("Ring", (65, 75, 40), -3), ("Pinky", (70, 82, 45), -5)):
                    _curl_finger_local(arm, "R", finger, *curls, splay_deg=splay)
                _pose_thumb_local(arm, "R", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
                bpy.context.view_layer.update()
                idx = arm.matrix_world @ arm.pose.bones["R_Index3"].tail
                _oppose_thumb_to_target(arm, "R", idx + Vector((0.0, 0.012, 0.004)))
            wrist = Vector((0.35, 0.76, bp_top_z + 0.065))
            for _ in range(3):
                wrist = _solve_clamped_arm("R", wrist, Vector((0.54, 0.76, DESK_TOP_Z + 0.10)),
                                           Vector((-1.0, 0.0, -0.08)), Vector((0.0, 0.0, -1.0)),
                                           _pickup_fingers, bp_top_z, settle_down=False, max_wrist_deg=18.0)
                bpy.context.view_layer.update()
                idx = arm.matrix_world @ arm.pose.bones["R_Index3"].tail
                target = Vector((0.23, 0.76, DESK_TOP_Z + 0.014))
                wrist.x += target.x - idx.x
                wrist.y += target.y - idx.y
        else:
            pencil_pose = _solve_natural_drafting_right(
                wrist_init=Vector((0.18, 0.48, bp_top_z + 0.032)),
                elbow_pole=Vector((0.52, 0.76, DESK_TOP_Z + 0.055)),
                finger_dir=Vector((-0.84, -0.50, -0.20)).normalized(),
                palm_dir=Vector((-0.26, -0.60, -0.76)).normalized(),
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
            # Relaxed, gracefully closed fingers steadying the paper (ZERO wide starfish splay!)
            for f, c, sp in (
                ("Index", (6, 8, 4), 2.0),
                ("Mid", (7, 9, 4), 0.5),
                ("Ring", (9, 11, 5), -1.0),
                ("Pinky", (11, 12, 6), -2.5),
            ):
                _curl_finger_local(arm, "L", f, *c, splay_deg=sp)
                for seg_i in (1, 2, 3):
                    fpb = arm.pose.bones.get(f"L_{f}{seg_i}")
                    if fpb is not None:
                        fpb.scale = (0.86, 0.96, 0.86)
            _flatten_thumb_dorsal(arm, "L")

        # Place left hand cleanly on lower-left paper margin (off STA 0.0!) with straight flat anatomical wrist!
        _solve_clamped_arm(
            "L", Vector((0.43, 0.30, bp_top_z + 0.016)), Vector((0.64, 0.14, DESK_TOP_Z + 0.045)),
            finger_dir=Vector((-0.82, 0.57, -0.04)).normalized(),
            palm_dir=Vector((0.0, 0.0, -1.0)),
            finger_fn=_f16_left_flat,
            min_z_surface=bp_top_z, settle_down=True, max_wrist_deg=15.0,
        )
        # Position drafting right hand & ruler cleanly to right of STA 2184.0 / STA 0.0 so ZERO blueprint labels are clipped!
        pencil_pose = _solve_natural_drafting_right(
            wrist_init=Vector((F16_ARMS["r_wrist"][0], F16_ARMS["r_wrist"][1] - 0.06, bp_top_z + 0.032)),
            elbow_pole=Vector(F16_ARMS["r_pole"]),
            finger_dir=Vector((-0.83, -0.52, -0.20)).normalized(),
            palm_dir=Vector((-0.26, -0.62, -0.74)).normalized(),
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

    # Report exact anti-clipping & anatomical wrist-angle verification!
    mz_l = _min_hand_mesh_z(mesh_obj, "L", include_forearm=False)
    mz_r = _min_hand_mesh_z(mesh_obj, "R", include_forearm=False)
    def _wrist_bend_deg(side: str) -> float:
        f_pb = arm.pose.bones[f"{side}_Forearm"]
        h_pb = arm.pose.bones[f"{side}_Hand"]
        m_pb = arm.pose.bones[f"{side}_Mid1"]
        v_fore = ((arm.matrix_world @ h_pb.head) - (arm.matrix_world @ f_pb.head)).normalized()
        v_hand = ((arm.matrix_world @ m_pb.head) - (arm.matrix_world @ h_pb.head)).normalized()
        return math.degrees(math.acos(max(-1.0, min(1.0, v_fore.dot(v_hand)))))
    wb_l, wb_r = _wrist_bend_deg("L"), _wrist_bend_deg("R")
    print(
        f"[S04 POSE {mode:14s}] f={frame:03d} minZ_L={mz_l:.4f} minZ_R={mz_r:.4f} (desk={DESK_TOP_Z:.3f}) "
        f"[S04 WRIST] L_bend={wb_l:.1f}deg R_bend={wb_r:.1f}deg",
        flush=True,
    )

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
        "Mat_WS_Walnut", (0.020, 0.0060, 0.0035), (0.052, 0.0135, 0.0075),
        roughness=0.24, grain_scale=5.0, bump_strength=0.06, coat=0.30, coat_roughness=0.16,
    )
    mat_desk_top = _make_desk_wood_material()
    mat_floor = _make_wood_material("Mat_WS_Floor", (0.025, 0.011, 0.004), (0.060, 0.026, 0.010), roughness=0.50, grain_scale=3.5, coat=0.12)
    mat_wall_plaster = _make_pbr_solid("Mat_WS_WallPlaster", (0.048, 0.036, 0.026), roughness=0.84, noise_scale=12.0, bump_strength=0.06)
    mat_brass = _make_pbr_solid("Mat_WS_Brass", (0.434, 0.254, 0.048), roughness=0.29, metallic=0.92, noise_scale=42.0, bump_strength=0.03)
    # Dedicated solid dark aged antique brushed brass ruler with engraved dark millimeter ticks (NEVER pale/translucent!)
    mat_brass_ruler = bpy.data.materials.new("Mat_WS_AntiqueBrassRuler")
    mat_brass_ruler.use_nodes = True
    rnt = mat_brass_ruler.node_tree
    rnt.nodes.clear()
    rout = rnt.nodes.new("ShaderNodeOutputMaterial")
    rbsdf = rnt.nodes.new("ShaderNodeBsdfPrincipled")
    rbsdf.inputs["Metallic"].default_value = 0.88
    rbsdf.inputs["Roughness"].default_value = 0.26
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

    # --- 1b. Realistic Architectural Triple Study Window Glass Panes (Warm interior Fresnel reflections!) ---
    # Hidden for f < 36 while camera pulls smoothly through the open window from Scene 3 ocean; enabled f >= 36!
    mat_win_glass = bpy.data.materials.new("Mat_WS_WindowGlass")
    mat_win_glass.use_nodes = True
    gnt = mat_win_glass.node_tree
    gnt.nodes.clear()
    gout = gnt.nodes.new("ShaderNodeOutputMaterial")
    g_transp = gnt.nodes.new("ShaderNodeBsdfTransparent")
    g_transp.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    g_gloss = gnt.nodes.new("ShaderNodeBsdfGlossy")
    g_gloss.inputs["Color"].default_value = (1.0, 0.96, 0.90, 1.0)
    g_gloss.inputs["Roughness"].default_value = 0.02
    # Subtle antique hand-blown window pane waviness so interior lamp & study woodwork reflect authentically!
    g_pos = gnt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    g_wave = noise_texture(gnt, g_pos, 1.8, 3.0, 0.45)
    g_bump = gnt.nodes.new("ShaderNodeBump")
    g_bump.inputs["Strength"].default_value = 0.016
    g_bump.inputs["Distance"].default_value = 0.003
    gnt.links.new(g_wave.outputs["Fac"], g_bump.inputs["Height"])
    gnt.links.new(g_bump.outputs["Normal"], g_gloss.inputs["Normal"])
    # A faint real reflection of the engineer, with clear transmission of the moonlit sea.
    g_fres = gnt.nodes.new("ShaderNodeFresnel")
    g_fres.inputs["IOR"].default_value = 1.5
    gnt.links.new(g_bump.outputs["Normal"], g_fres.inputs["Normal"])
    refl_fac = math_node(gnt, "MAXIMUM", 0.065, math_node(gnt, "MULTIPLY", g_fres.outputs["Fac"], 0.36))
    # Reveal reflections only after the retreat makes the window framing legible.
    refl_gain = gnt.nodes.new("ShaderNodeValue")
    refl_gain.name = "WS_WindowReflectionReveal"
    set_keys(refl_gain.outputs[0], "default_value", ((1, 0.0), (46, 0.0), (72, 1.0), (frames["f_end"], 1.0)))
    refl_fac = math_node(gnt, "MULTIPLY", refl_fac, refl_gain.outputs[0])
    g_mix = gnt.nodes.new("ShaderNodeMixShader")
    gnt.links.new(refl_fac, g_mix.inputs[0])
    gnt.links.new(g_transp.outputs["BSDF"], g_mix.inputs[1])
    gnt.links.new(g_gloss.outputs["BSDF"], g_mix.inputs[2])
    gnt.links.new(g_mix.outputs["Shader"], gout.inputs["Surface"])

    win_glass_objs: list[Any] = []
    for p_idx, (px, pw) in enumerate(((-1.155, 0.66), (0.0, 1.46), (+1.155, 0.66))):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(px, y_win + 0.02, 0.5 * (z_sill + z_head)))
        gp = bpy.context.active_object
        gp.name = f"WS_WindowGlass_{p_idx}"
        gp.scale = (pw, z_head - z_sill, 1.0)
        gp.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        gp.data.materials.append(mat_win_glass)
        gp.visible_shadow = False
        gp.parent = ws_root
        set_keys(gp, "hide_render", ((1, True), (35, True), (36, False), (frames["f_end"], False)))
        win_glass_objs.append(gp)

    # --- 2. Left Wooden Bookshelf (9 o'clock, holding 3 rocket models & Tripo 4K PBR Antique Leather Books!) ---
    shelf_x = -1.18
    _add_box("WS_Shelf_Back", ws_root, (shelf_x - 0.22, 1.08, 1.40), (0.05, 1.18, 2.75), mat_walnut, bevel_w=0.003)
    _add_box("WS_Shelf_SideN", ws_root, (shelf_x, 1.64, 1.40), (0.48, 0.05, 2.75), mat_walnut, bevel_w=0.004)
    _add_box("WS_Shelf_SideS", ws_root, (shelf_x, 0.50, 1.40), (0.48, 0.05, 2.75), mat_walnut, bevel_w=0.004)
    for s_idx, sz in enumerate((0.82, 1.24, 1.88, 2.34)):
        _add_box(f"WS_Shelf_Board_{s_idx}", ws_root, (shelf_x + 0.02, 1.07, sz), (0.46, 1.10, 0.036), mat_walnut, bevel_w=0.004)

    # Load Tripo HD v3.5 4K PBR antique embossed leather books row ONCE, harmonize its leather palette to match
    # the rich aged brown/burgundy/gilt desk books (`workshop_books`), & instance cleanly across left & right shelves!
    book_row_src = load_tripo_asset(
        "shelf_books_row_4k", name="WS_Tripo_BooksRow_Master",
        target_height=0.28, ground_z=True, center_xy=True, tripo_dir=tripo_dir,
    )
    book_row_src["root"].parent = ws_root
    # Harmonize primary red/green/blue book covers into cohesive 1950s aged antique mahogany/oxblood/olive leather + gleaming gold bands!
    for bm_obj in book_row_src["meshes"]:
        for bmat in bm_obj.data.materials:
            if not bmat or not bmat.use_nodes:
                continue
            bnt_bk = bmat.node_tree
            bbsdf_bk = next((n for n in bnt_bk.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bbsdf_bk is None:
                continue
            bc_bk = bbsdf_bk.inputs["Base Color"]
            if bc_bk.is_linked:
                orig_bk = bc_bk.links[0].from_socket
                bnt_bk.links.remove(bc_bk.links[0])
                hsv_bk = bnt_bk.nodes.new("ShaderNodeHueSaturation")
                hsv_bk.inputs["Hue"].default_value = 0.49
                hsv_bk.inputs["Saturation"].default_value = 0.85
                hsv_bk.inputs["Value"].default_value = 0.44
                bnt_bk.links.new(orig_bk, hsv_bk.inputs["Color"])
                aged_bk = mix_colors(bnt_bk, "MULTIPLY", 0.65, hsv_bk.outputs["Color"], (0.62, 0.40, 0.20, 1.0))
                # Subtle antique brown/burgundy/olive leather + 2 refined gilt-tooling bands (NOT striped boxes!)
                bk_gen = bnt_bk.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
                bk_sep = bnt_bk.nodes.new("ShaderNodeSeparateXYZ")
                bnt_bk.links.new(bk_gen, bk_sep.inputs["Vector"])
                gilt_hi = math_node(bnt_bk, "SUBTRACT", 1.0, map_texture(bnt_bk, math_node(bnt_bk, "ABSOLUTE", math_node(bnt_bk, "SUBTRACT", bk_sep.outputs["Z"], 0.80), 0.0), 0.012, 0.022))
                gilt_lo = math_node(bnt_bk, "SUBTRACT", 1.0, map_texture(bnt_bk, math_node(bnt_bk, "ABSOLUTE", math_node(bnt_bk, "SUBTRACT", bk_sep.outputs["Z"], 0.22), 0.0), 0.012, 0.022))
                is_gilt = math_node(bnt_bk, "MAXIMUM", gilt_hi, gilt_lo)
                aged_gilt = mix_colors(bnt_bk, "MIX", math_node(bnt_bk, "MULTIPLY", is_gilt, 0.82), aged_bk, (0.82, 0.60, 0.18, 1.0))
                bnt_bk.links.new(aged_gilt, bc_bk)
                bnt_bk.links.new(math_node(bnt_bk, "MULTIPLY", is_gilt, 0.85), bbsdf_bk.inputs["Metallic"])
            bbsdf_bk.inputs["Roughness"].default_value = 0.36
            if "Coat Weight" in bbsdf_bk.inputs:
                bbsdf_bk.inputs["Coat Weight"].default_value = 0.25
                bbsdf_bk.inputs["Coat Roughness"].default_value = 0.28
            for nd_bk in bnt_bk.nodes:
                if nd_bk.type == "NORMAL_MAP":
                    nd_bk.inputs["Strength"].default_value = 1.45
    # Auto-detect book row width axis vs depth axis so gold-embossed spines ALWAYS face cleanly into the study room!
    bpy.context.view_layer.update()
    br_pts = [
        book_row_src["root"].matrix_world.inverted() @ (m.matrix_world @ v.co)
        for m in book_row_src["meshes"]
        for v in m.data.vertices
    ]
    br_dx = (max(p.x for p in br_pts) - min(p.x for p in br_pts)) if br_pts else 0.44
    br_dy = (max(p.y for p in br_pts) - min(p.y for p in br_pts)) if br_pts else 0.20
    row_is_x = br_dx >= br_dy
    row_len = max(br_dx, br_dy)
    print(f"[S04 BOOKS4K] row_dims=({br_dx:.3f},{br_dy:.3f}) row_is_x={row_is_x} row_len={row_len:.3f}", flush=True)

    def _spawn_book_row(
        name: str,
        loc: tuple[float, float, float],
        rot_z_deg: float,
        scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> Any:
        inst_root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(inst_root)
        inst_root.parent = ws_root
        inst_root.location = loc
        inst_root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        inst_root.scale = scale_xyz
        for mi, src_m in enumerate(book_row_src["meshes"]):
            dup = bpy.data.objects.new(f"{name}_M{mi}", src_m.data)
            bpy.context.scene.collection.objects.link(dup)
            dup.parent = inst_root
            dup.matrix_local = src_m.matrix_local.copy()
        return inst_root

    # Hide master template out of frame after cloning lightweight shared-mesh instances
    book_row_src["root"].location = (0.0, 0.0, -50.0)
    book_row_src["root"].hide_render = True
    for sm in book_row_src["meshes"]:
        sm.hide_render = True

    # Pass 17/18 visual verification proved: prop_shelf_books_row_4k.glb has row length along Y (row_is_x=False)
    # with ALL 9 colorful crimson/forest/navy/tan gold-embossed leather spines facing +X at rot_z = 0.0!
    # Place forward near shelf front edge (shelf_x + 0.09) so warm shelf accent light illuminates every gold-tooled spine!
    left_rot = 90.0 if row_is_x else 0.0
    # v40 bookshelf pass: the rocket-model shelf (board z=1.24) carries ONLY the three rockets - no books at all, so a spine can
    # never poke through a fuselage. Natural leather books stand tightly packed on the lower shelf (board z=0.82, behind the lamp
    # and under the rocket shelf) and on the top shelf (board z=1.88). Rows are spread edge-to-edge over the usable shelf width
    # (y = 0.525..1.615) with slightly different depths / yaw so no two spine planes are coplanar (no z-fighting on the gilt tooling).
    _spawn_book_row("WS_LeftBooks_Lo_A", (shelf_x + 0.090, 0.745, 0.838), left_rot + 0.8, (1.05, 1.06, 1.04))
    _spawn_book_row("WS_LeftBooks_Lo_C", (shelf_x + 0.080, 1.065, 0.838), left_rot - 1.1, (1.07, 1.04, 0.96))
    _spawn_book_row("WS_LeftBooks_Lo_B", (shelf_x + 0.094, 1.385, 0.838), left_rot + 0.5, (1.05, -1.04, 0.98))
    _spawn_book_row("WS_LeftBooks_Hi_A", (shelf_x + 0.090, 0.745, 1.898), left_rot, (1.05, -1.04, 0.98))
    _spawn_book_row("WS_LeftBooks_Hi_C", (shelf_x + 0.080, 1.065, 1.898), left_rot - 1.0, (1.07, -1.04, 1.02))
    _spawn_book_row("WS_LeftBooks_Hi_B", (shelf_x + 0.094, 1.385, 1.898), left_rot + 0.6, (1.05, 1.06, 1.04))

    # --- 2b. Right Study Wall Architecture (wainscoting, right mahogany bookshelf with 4K leather books & framed lunar chart!) ---
    _add_box("WS_RightWall_BookcaseBack", ws_root, (1.84, 1.48, 1.45), (0.58, 0.10, 2.65), mat_walnut, bevel_w=0.004)
    _add_box("WS_RightWall_BookcaseSideL", ws_root, (1.56, 1.38, 1.45), (0.05, 0.34, 2.65), mat_walnut, bevel_w=0.004)
    right_rot = 0.0 if row_is_x else -90.0
    for r_idx, rsz in enumerate((0.92, 1.30, 1.68, 2.06)):
        _add_box(f"WS_RightShelf_Board_{r_idx}", ws_root, (1.84, 1.38, rsz), (0.54, 0.32, 0.035), mat_walnut, bevel_w=0.003)
        flip_s = -1.0 if (r_idx % 2 == 1) else 1.0
        _spawn_book_row(
            f"WS_RightBooks4K_{r_idx}", (1.83, 1.31, rsz + 0.018),
            right_rot,
            (1.02, flip_s * 1.02, 0.96 + (r_idx % 2) * 0.06),
        )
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
    bp.rotation_euler.z = BP_YAW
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

    # Three smaller, irregularly staggered accessory drawings, all physically below the hero sheet.
    # Duplicate its plane/UV mesh so the paper and aged-ink shader stay consistent; no geometry is added to the desk.
    # These images are Scene 4-only external production inputs, not global planetary textures.
    accessory_sheets = (
        ("Antenna", "s04_accessory_antenna.png", (-0.25, 0.32), (0.55, 0.55), 83.0, 0.00025),
        ("Instrument", "s04_accessory_instrument_mount.png", (-0.23, 0.71), (0.50, 0.50), 98.0, 0.00055),
        ("Cover", "s04_accessory_fairing.png", (0.06, 0.99), (0.48, 0.48), 91.0, 0.00085),
    )
    if tripo_dir is None:
        raise RuntimeError("Scene 4 accessory drawings require the tripo_blender asset directory")
    for name, filename, xy, size, angle, dz in accessory_sheets:
        path = tripo_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing Scene 4 accessory drawing: {path}")
        sheet = bpy.data.objects.new(f"WS_AccessorySheet_{name}", bp.data.copy())
        bpy.context.scene.collection.objects.link(sheet)
        sheet.data.materials.clear()
        sheet.data.materials.append(_make_blueprint_material(previs_root, path)["material"])
        sheet.parent = ws_root
        sheet.location = (xy[0], xy[1], DESK_TOP_Z + dz)
        sheet.scale = (size[0], size[1], 1.0)
        sheet.rotation_euler.z = math.radians(angle)

    # --- 5. Tripo Study Props: Green Banker's Lamp (+ Glowing Bulb!), 3 Shelf Rocket Models, Leather Books, Chair ---
    lamp_loc = (-0.70, 0.62, DESK_TOP_Z)
    lamp = load_tripo_asset("bankers_lamp", name="WS_Bankers_Lamp", target_height=0.38, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
    _enhance_bankers_lamp_material(lamp)
    # Prevent green glass lamp shade from bouncing olive-green diffuse/glossy tint onto the engineer's hair crown!
    for lm_obj in lamp["meshes"]:
        lm_obj.visible_diffuse = False
        lm_obj.visible_glossy = False
    lamp["root"].parent = ws_root
    lamp["root"].location = lamp_loc
    lamp["root"].rotation_euler = (0.0, 0.0, math.radians(-38.0))

    # Visible warm glowing tungsten bulb nestled under emerald glass shade (hidden from distant window glass glossy dot!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.024, location=(lamp_loc[0] + 0.02, lamp_loc[1] - 0.01, DESK_TOP_Z + 0.275))
    bulb = bpy.context.active_object
    bulb.name = "WS_Lamp_GlowingBulb"
    bulb.visible_glossy = False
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

    books = load_tripo_asset("workshop_books", name="WS_Desk_Books", target_height=0.08, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
    books["root"].parent = ws_root
    # The two slightly staggered books in the original model sit on the right rear corner,
    # entirely on the desk and outside the hero paper's F17 frame.
    books["root"].location = (0.42, 1.146, DESK_TOP_Z)
    books["root"].rotation_euler = (0.0, 0.0, math.radians(-90.0))

    chair = load_tripo_asset("workshop_chair", name="WS_Engineer_Chair", target_height=0.94, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
    chair["root"].parent = ws_root
    chair["root"].location = (0.76, 0.40, 0.0)
    chair["root"].rotation_euler = (0.0, 0.0, math.radians(164.0))

    # --- 6. Hero Tripo 4K PBR Mug & Pencil + Forma Brass Instruments + Compass Crystal Lens ---
    forma_dir = (previs_root or Path(__file__).resolve().parent.parent) / "assets" / "forma_s04"
    # Tripo HD v3.5 4K PBR hand-thrown vintage ceramic coffee mug (handle rotated cleanly in profile + coffee visible in F14 & F16!)
    mug_info = load_tripo_asset(
        "vintage_mug_4k", name="WS_Tripo_Mug4K",
        target_height=0.104, ground_z=True, center_xy=True, tripo_dir=tripo_dir,
    )
    mug_obj = mug_info["root"]
    mug_obj.parent = ws_root
    mug_obj.location = (-0.72, 0.44, DESK_TOP_Z)
    mug_obj.rotation_euler = (0.0, 0.0, math.radians(-18.0))
    for mm in mug_info["meshes"]:
        for mmat in mm.data.materials:
            if mmat and mmat.use_nodes:
                mbsdf = next((n for n in mmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if mbsdf is not None and "Coat Weight" in mbsdf.inputs:
                    mbsdf.inputs["Coat Weight"].default_value = 0.62
                    mbsdf.inputs["Coat Roughness"].default_value = 0.14
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.036, depth=0.003, location=(-0.72, 0.44, DESK_TOP_Z + 0.095))
    coffee = bpy.context.active_object
    coffee.name = "WS_Mug_Coffee"
    coffee.data.materials.append(mat_coffee)
    coffee.parent = ws_root

    # Slide rule & brass compass kept strictly left of X=-0.56 -> ZERO stray white tip ever enters Frame 17 (X_min=-0.52)!
    _import_forma_glb(
        forma_dir / "s04_slide_rule.glb", "WS_Forma_SlideRule", ws_root,
        (-0.68, 0.40, DESK_TOP_Z), rot_deg=(0.0, 0.0, 72.0), scale=1.10, material=mat_ivory,
    )
    # qa_v40_3: the simple Forma drafting compass (-0.64, 0.28) is gone; the Tripo compass and the seven other desk props take its place
    desk_props = _build_desk_props(ws_root, tripo_dir)
    _import_forma_glb(
        forma_dir / "s04_brass_compass_case.glb", "WS_Forma_CompassCase", ws_root,
        (-0.25, 0.70, DESK_TOP_Z), rot_deg=(0.0, 0.0, 18.0), scale=1.12, material=mat_brass,
    )
    # Detailed Vintage Compass Rose Dial + Magnetic Needle + Gleaming Convex Crystal Glass Dome!
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.032, depth=0.002, location=(-0.25, 0.70, DESK_TOP_Z + 0.011))
    cdial = bpy.context.active_object
    cdial.name = "WS_Compass_Dial"
    cdial.parent = ws_root
    mat_cdial = bpy.data.materials.new("Mat_WS_CompassDial")
    mat_cdial.use_nodes = True
    dnt = mat_cdial.node_tree
    dnt.nodes.clear()
    dout = dnt.nodes.new("ShaderNodeOutputMaterial")
    dbsdf = dnt.nodes.new("ShaderNodeBsdfPrincipled")
    dbsdf.inputs["Roughness"].default_value = 0.35
    dobj = dnt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    dsep = dnt.nodes.new("ShaderNodeSeparateXYZ")
    dnt.links.new(dobj, dsep.inputs["Vector"])
    dr = math_node(dnt, "SQRT", math_node(dnt, "ADD", math_node(dnt, "MULTIPLY", dsep.outputs["X"], dsep.outputs["X"]), math_node(dnt, "MULTIPLY", dsep.outputs["Y"], dsep.outputs["Y"])), 0.0)
    d_ring = math_node(dnt, "MULTIPLY", map_texture(dnt, dr, 0.023, 0.0245), math_node(dnt, "SUBTRACT", 1.0, map_texture(dnt, dr, 0.029, 0.0305)))
    d_cross = math_node(dnt, "MAXIMUM", math_node(dnt, "LESS_THAN", math_node(dnt, "ABSOLUTE", dsep.outputs["X"], 0.0), 0.0014), math_node(dnt, "LESS_THAN", math_node(dnt, "ABSOLUTE", dsep.outputs["Y"], 0.0), 0.0014))
    d_ink = math_node(dnt, "MAXIMUM", d_ring, math_node(dnt, "MULTIPLY", d_cross, math_node(dnt, "SUBTRACT", 1.0, map_texture(dnt, dr, 0.026, 0.028))))
    d_col = mix_colors(dnt, "MIX", d_ink, (0.76, 0.68, 0.50, 1.0), (0.06, 0.04, 0.03, 1.0))
    dnt.links.new(d_col, dbsdf.inputs["Base Color"])
    dnt.links.new(dbsdf.outputs["BSDF"], dout.inputs["Surface"])
    cdial.data.materials.append(mat_cdial)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.25, 0.70, DESK_TOP_Z + 0.0135))
    cneedle = bpy.context.active_object
    cneedle.name = "WS_Compass_Needle"
    cneedle.scale = (0.044, 0.0032, 0.0012)
    cneedle.rotation_euler = (0.0, 0.0, math.radians(32.0))
    cneedle.data.materials.append(_make_pbr_solid("Mat_WS_CompassNeedle", (0.58, 0.06, 0.04), roughness=0.22, metallic=0.82))
    cneedle.parent = ws_root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.033, location=(-0.25, 0.70, DESK_TOP_Z + 0.013))
    cglass = bpy.context.active_object
    cglass.name = "WS_Compass_CrystalGlass"
    cglass.scale = (1.0, 1.0, 0.16)
    set_smooth_shading(cglass, True)
    cglass.visible_shadow = False
    cglass.parent = ws_root
    mat_cglass = bpy.data.materials.new("Mat_WS_CompassCrystal")
    mat_cglass.use_nodes = True
    cgnt = mat_cglass.node_tree
    cgnt.nodes.clear()
    cgout = cgnt.nodes.new("ShaderNodeOutputMaterial")
    cg_fres = cgnt.nodes.new("ShaderNodeFresnel")
    cg_fres.inputs["IOR"].default_value = 1.54
    cg_t = cgnt.nodes.new("ShaderNodeBsdfTransparent")
    cg_g = cgnt.nodes.new("ShaderNodeBsdfGlossy")
    cg_g.inputs["Roughness"].default_value = 0.010
    cg_m = cgnt.nodes.new("ShaderNodeMixShader")
    cgnt.links.new(math_node(cgnt, "MAXIMUM", 0.16, math_node(cgnt, "MULTIPLY", cg_fres.outputs["Fac"], 0.72)), cg_m.inputs[0])
    cgnt.links.new(cg_t.outputs["BSDF"], cg_m.inputs[1])
    cgnt.links.new(cg_g.outputs["BSDF"], cg_m.inputs[2])
    cgnt.links.new(cg_m.outputs["Shader"], cgout.inputs["Surface"])
    cglass.data.materials.append(mat_cglass)

    ruler_obj = _import_forma_glb(
        forma_dir / "s04_brass_ruler.glb", "WS_Forma_BrassRuler", ws_root,
        (0.20, 0.44, DESK_TOP_Z + 0.004), rot_deg=(0.0, 0.0, -10.0), scale=1.34, material=mat_brass_ruler,
    )

    # Tripo HD v3.5 4K PBR drafting pencil v3 (text-to-model without engraving: one component, straight shaft, no protrusions):
    # auto-aligned so the sharpened graphite tip = local (0,0,0) & shaft = +Z (18.5 cm)!
    penc_info = load_tripo_asset(
        "drafting_pencil_v3_4k", name="WS_Tripo_Pencil4K_Load",
        target_height=None, ground_z=False, center_xy=False, tripo_dir=tripo_dir,
    )
    pencil_obj = penc_info["root"]
    pencil_obj.name = "WS_Tripo_Pencil4K"
    pencil_obj.parent = ws_root
    bpy.context.view_layer.update()
    # Normalize every mesh vertex directly into exact canonical pencil space: tip at (0,0,0), shaft along +Z (0.185 m), slender barrel.
    # The barrel diameter is measured on the OUTER shape: 2 x the 95th-percentile radius around the mid-section axis. The old rule
    # (2 x MEAN radius) is wrong for Tripo meshes that also carry inner-shell vertices: for v3 the mean is ~0.6 of the outer radius, so it
    # would have scaled the visible barrel to ~14 mm instead of 8 mm.
    all_pverts: list[Vector] = []
    for pm in penc_info["meshes"]:
        mw = pencil_obj.matrix_world.inverted() @ pm.matrix_world
        for v in pm.data.vertices:
            all_pverts.append(mw @ v.co)
    if all_pverts:
        mins = Vector((min(p.x for p in all_pverts), min(p.y for p in all_pverts), min(p.z for p in all_pverts)))
        maxs = Vector((max(p.x for p in all_pverts), max(p.y for p in all_pverts), max(p.z for p in all_pverts)))
        ext = maxs - mins
        if ext.x >= ext.y and ext.x >= ext.z:
            rot_align = Euler((0.0, math.radians(-90.0), 0.0), "XYZ").to_matrix().to_4x4()
        elif ext.y >= ext.x and ext.y >= ext.z:
            rot_align = Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        else:
            rot_align = Matrix.Identity(4)
        p_rot = [rot_align @ p for p in all_pverts]
        z_lo = min(p.z for p in p_rot)
        z_hi = max(p.z for p in p_rot)
        z_len = max(1e-5, z_hi - z_lo)
        cx_mid = 0.5 * (min(p.x for p in p_rot) + max(p.x for p in p_rot))
        cy_mid = 0.5 * (min(p.y for p in p_rot) + max(p.y for p in p_rot))
        r_lo = [math.hypot(p.x - cx_mid, p.y - cy_mid) for p in p_rot if p.z <= z_lo + 0.10 * z_len]
        r_hi = [math.hypot(p.x - cx_mid, p.y - cy_mid) for p in p_rot if p.z >= z_hi - 0.10 * z_len]
        mean_lo = sum(r_lo) / max(1, len(r_lo))
        mean_hi = sum(r_hi) / max(1, len(r_hi))
        # the sharpened (smaller-radius) end becomes the tip at z = 0
        flip_z = Matrix.Rotation(math.pi, 4, "X") if (mean_hi < mean_lo) else Matrix.Identity(4)
        p_rot2 = [flip_z @ p for p in p_rot]
        z_min2 = min(p.z for p in p_rot2)
        z_max2 = max(p.z for p in p_rot2)
        mid_sel = [p for p in p_rot2 if (z_min2 + 0.25 * z_len) <= p.z <= (z_min2 + 0.75 * z_len)]
        if mid_sel:
            # axis = bounding-box centre of the mid-section (robust against an off-axis tip or eraser end)
            cx2 = 0.5 * (min(p.x for p in mid_sel) + max(p.x for p in mid_sel))
            cy2 = 0.5 * (min(p.y for p in mid_sel) + max(p.y for p in mid_sel))
            r_sorted = sorted(math.hypot(p.x - cx2, p.y - cy2) for p in mid_sel)
            r_p95 = r_sorted[min(len(r_sorted) - 1, int(0.95 * len(r_sorted)))]
            barrel_diam = 2.0 * r_p95
        else:
            cx2 = 0.5 * (min(p.x for p in p_rot2) + max(p.x for p in p_rot2))
            cy2 = 0.5 * (min(p.y for p in p_rot2) + max(p.y for p in p_rot2))
            barrel_diam = z_len * 0.10
        sz_target = PENCIL_LENGTH_M / max(1e-5, z_max2 - z_min2)
        sxy_target = PENCIL_BARREL_DIAM_M / max(1e-5, barrel_diam)
        norm_mat = (
            Matrix.Diagonal((sxy_target, sxy_target, sz_target, 1.0))
            @ Matrix.Translation((-cx2, -cy2, -z_min2))
            @ flip_z
            @ rot_align
        )
        for pm in penc_info["meshes"]:
            mw = pencil_obj.matrix_world.inverted() @ pm.matrix_world
            full_m = norm_mat @ mw
            pm.matrix_local = Matrix.Identity(4)
            pm.data.transform(full_m)
            pm.data.update()
        print(
            f"[S04 PENCIL4K] aligned tip=(0,0,0) len={PENCIL_LENGTH_M:.3f}m outer diam (2 x p95 radius)={PENCIL_BARREL_DIAM_M * 1000.0:.1f}mm "
            f"(model barrel 2 x p95={barrel_diam:.4f}, scale xy={sxy_target:.4f} z={sz_target:.4f}; r_lo={mean_lo:.4f} r_hi={mean_hi:.4f} flipped={mean_hi < mean_lo})",
            flush=True,
        )

    f_14 = frames["f14"]
    f_15 = frames["f15"]
    f_16 = frames["f16"]
    f_17 = frames["f17"]
    f_end = frames["f_end"]

    # --- 7. Engineer: user-supplied Tripo Studio FBX v40 [S04_CHARACTER=v40, default] / old Tripo 4K GLB [=tripo] / MPFB 2 [=mpfb] ---
    char_mode = os.environ.get("S04_CHARACTER", "v40").strip().lower()
    er: Any = None
    v40_info: dict[str, Any] | None = None
    p15_info: dict[str, Any] = {}
    p16_info: dict[str, Any] = {}
    # Full Moon direction in Workshop local space (+Y = MOON_AZIMUTH, el = +7.6 deg, distant at 480m!)
    moon_local_target = Vector((0.0, 480.0 * math.cos(math.radians(7.6)), 1.62 + 480.0 * math.sin(math.radians(7.6))))
    if char_mode == "mpfb":
        from .s04_character import PoseContext, build_engineer, place_engineer, pose_engineer_frame

        er = build_engineer(parent=ws_root)
        place_engineer(er, location=(0.64, 0.44, 0.0), yaw_deg=254.0)
        pctx = PoseContext(
            desk_z=DESK_TOP_Z, bp_top_z=BP_CENTER[2] + 0.001,
            moon_dir=Vector((-0.78, 0.56, 0.25)),
            look15=Vector((0.12, 0.46, BP_CENTER[2] + 0.001)), look16=Vector((0.12, 0.44, BP_CENTER[2] + 0.001)),
        )
        pose_engineer_frame(er, mode="contemplating", frame=[1, f_14 + 8], ctx=pctx)
        p15_info = pose_engineer_frame(er, mode="drafting_f15", frame=f_15, ctx=pctx)
        p16_info = pose_engineer_frame(er, mode="drafting_f16", frame=f_16, ctx=pctx)
        pose_engineer_frame(er, mode="retract_f17", frame=[f_17 - 12, f_end], ctx=pctx)
        # keep the window glass free of ANY engineer reflection (incl. the eyeballs: their EyeCatch-lit corneas showed up as
        # two tiny white dots in the F14 glass). Camera-ray catchlights on the cornea are unaffected by visible_glossy.
        for m_eng in list(er.meshes) + list(er.hair):
            m_eng.visible_glossy = False
        base_z_eng = float(er.rig.location.z)
        set_keys(er.rig, "location", (
            (1, (0.64, 0.44, base_z_eng)),
            (f_16 + 8, (0.64, 0.44, base_z_eng)),
            (f_17 - 12, (0.88, 0.44, base_z_eng)),
            (f_end, (0.88, 0.44, base_z_eng)),
        ))
        # hair is only needed while the engineer is in frame (saves RAM/time on the F18 pad shots)
        for h in er.hair:
            set_keys(h, "hide_render", ((1, False), (S04_HAIR_OFF_FRAME - 1, False), (S04_HAIR_OFF_FRAME, True), (f_end, True)))
        eng = {"root": er.rig, "armature": er.rig, "meshes": list(er.meshes)}
        expr_info = {"mesh_obj": er.body, "corneas": [er.eyes], "eyes": []}
        shader_info = {}
        arm = er.rig
        mesh_obj = er.body
    elif char_mode == "v40":
        from .s04_von_braun_v40 import build_v40_engineer

        v40_info = build_v40_engineer(
            ws_root=ws_root,
            tripo_dir=tripo_dir,
            frames=frames,
            pose_fn=_pose_engineer_frame,
            moon_local_target=moon_local_target,
        )
        eng = v40_info["eng"]
        arm = v40_info["armature"]
        mesh_obj = v40_info["body"]
        expr_info = v40_info["expr_info"]
        shader_info = v40_info["shader_info"]
        p15_info = v40_info["p15"]
        p16_info = v40_info["p16"]
    else:
        eng = load_tripo_asset(os.environ.get("S04_VB_ASSET", "von_braun_v35_4k"), name="WS_Engineer_VonBraun4K", target_height=None, ground_z=False, center_xy=True, tripo_dir=tripo_dir)
        _normalize_skinned_height(eng, 1.78)
        expr_info = _build_von_braun_region_masks_and_expressions(eng)
        shader_info = _calibrate_von_braun_cinema_shader(eng)

        # Keep engineer's body hidden from window glass glossy reflection to eliminate ghost overlay on Moon/Sea
        for m_eng in eng["meshes"]:
            if m_eng.name.startswith("WS_Engineer_Eye") or m_eng.name.startswith("WS_Engineer_Cornea"):
                continue
            m_eng.visible_glossy = False
        eng["root"].parent = ws_root
        eng["root"].rotation_euler = (0.0, 0.0, math.radians(164.0))
        eng["root"].location = (0.64, 0.44, 0.0)
        bpy.context.view_layer.update()

        # Animate procedural facial expressions, 3D eyeball gaze & glabellar frown crease shadows!
        if expr_info:
            set_keys(expr_info["sk_dream"], "value", ((1, 1.0), (f_14 + 10, 1.0), (f_15 - 12, 0.0), (f_end, 0.0)))
            set_keys(expr_info["sk_focus"], "value", ((1, 0.0), (f_14 + 12, 0.0), (f_15 - 6, 1.0), (f_16 + 16, 1.0), (f_17 - 10, 0.35), (f_end, 0.35)))
            # Living 3D eyeball gaze (engineer faces +X_local, camera is on +Y_local left-front side!):
            #   F14: looking up toward Moon (-4 deg pitch, +10 deg yaw)
            #   F15/F16: looking cleanly down at blueprint (+8.5 deg pitch, +18 deg yaw) so vivid sapphire iris, dark limbal ring & black pupil sit DEAD-CENTER in CU5 & kf_15!
            for eobj in expr_info.get("eyes", ()):
                set_keys(eobj, "rotation_euler", (
                    (1, (0.0, math.radians(-4.0), math.radians(+10.0))),
                    (f_14 + 8, (0.0, math.radians(-4.0), math.radians(+10.0))),
                    (f_15 - 4, (0.0, math.radians(+8.5), math.radians(+18.0))),
                    (f_16 + 16, (0.0, math.radians(+8.5), math.radians(+18.0))),
                    (f_end, (0.0, math.radians(0.0), 0.0)),
                ))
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

    # Left hand reaches, moves the ruler, and holds it stationary while the right hand draws.
    axis_xy = Vector((tip16.x - tip15.x, tip16.y - tip15.y, 0.0)).normalized()
    normal_xy = Vector((-axis_xy.y, axis_xy.x, 0.0))
    mid = (tip15 + tip16) * 0.5
    # Ruler width is 0.038 * 1.34 m; leave the graphite 0.5 mm outside its long edge.
    ruler_set = (mid.x + normal_xy.x * 0.02596, mid.y + normal_xy.y * 0.02596, bp_top_z + 0.0002)
    ruler_start = (ruler_set[0] + axis_xy.x * 0.06, ruler_set[1] + axis_xy.y * 0.06, ruler_set[2])
    ruler_rot = Euler((0.0, 0.0, math.atan2(-axis_xy.x, axis_xy.y) + math.pi))
    for f in (1, 120):
        _key_prop(ruler_obj, f, ruler_start, ruler_rot)
    for f in (140, f_15, f_16, 280):
        _key_prop(ruler_obj, f, ruler_set, ruler_rot)
    _key_prop(ruler_obj, 300, (0.44, 0.30, DESK_TOP_Z + 0.0003), Euler((0.0, 0.0, 0.0)))
    _key_prop(ruler_obj, f_end, (0.44, 0.30, DESK_TOP_Z + 0.0003), Euler((0.0, 0.0, 0.0)))

    # Bring the stroke closer to the shoulder along the existing fixed edge,
    # leaving the left-hand ruler contact and the line direction unchanged.
    writing_shift = axis_xy * 0.025
    tip15 += writing_shift - axis_xy * 0.012
    tip16 += writing_shift
    # Start at the verified near endpoint, then travel four times farther
    # away from the ruler-holding hand along the same edge.
    safe_far = tip15.copy()
    safe_near = (safe_far + axis_xy * 0.012).lerp(tip16, 0.26)
    tip15, tip16 = safe_near, safe_near + 4.0 * (safe_far - safe_near)

    # F14 rest of the pencil: qa_v40_3 moved it from (0.44, 0.80) (now under the right elbow / forearm that rests one shoulder width from the
    # chin-rest elbow) to the far side of the brass ruler, lying along +X (tip at the left end, behind the compass, clear of the books).
    pencil_rest_f14 = (0.18, 0.76, DESK_TOP_Z + 0.008)
    # The long-axis roll puts the held hand above the horizontal pencil.
    pencil_rest_rot_f14 = (Euler((math.radians(90.0), 0.0, math.radians(90.0))).to_quaternion() @ Quaternion((0.0, 0.0, 1.0), math.radians(150.0))).to_euler()
    # Arrive a little above the page, then settle onto the line instead of
    # freezing the entire body and pencil from f160 through f172.
    tip_landing = tip15 - axis_xy * 0.002 + Vector((0.0, 0.0, 0.004))
    _key_prop(pencil_obj, 1, pencil_rest_f14, pencil_rest_rot_f14)
    _key_prop(pencil_obj, 140, pencil_rest_f14, pencil_rest_rot_f14)
    # Use one rotation path rather than interpolating the Euler components
    # independently, which can flip the pencil during the pickup.
    q_rest, q_write = pencil_rest_rot_f14.to_quaternion(), rot15.to_quaternion()
    previous_euler = pencil_rest_rot_f14.copy()
    for f in range(141, 160):
        t = (f - 140) / 20.0
        u = t * t * (3.0 - 2.0 * t)
        pickup_tip = Vector(pencil_rest_f14).lerp(tip_landing, u)
        pickup_tip.z += 0.035 * math.sin(math.pi * t)
        previous_euler = q_rest.slerp(q_write, u).to_euler("XYZ", previous_euler)
        _key_prop(pencil_obj, f, pickup_tip, previous_euler)
    rot15 = q_write.to_euler("XYZ", previous_euler)
    _key_prop(pencil_obj, 160, tip_landing, rot15)
    # Align above the ruler while the shoulder camera finishes its turn.
    # The pencil keeps approaching the page instead of holding still.
    tip_aim = tip_landing + axis_xy * 0.001 + Vector((0.0, 0.0, -0.001))
    _key_prop(pencil_obj, f_15, tip_aim, rot15)
    # A single reverse stroke starts while the camera is still moving.  The
    # start and extended end remain along the same ruler edge.
    _key_prop(pencil_obj, 216, tip15, rot15)
    _key_prop(pencil_obj, 246, tip16, rot16)
    q15, q16 = rot15.to_quaternion(), rot16.to_quaternion()
    for f in range(217, 246):
        x = float(f - 216)
        # Four-frame acceleration/deceleration and an even middle keep the
        # single motion legible without abrupt starts or extended holds.
        t = x * x / 208.0 if x < 4.0 else ((x - 2.0) / 26.0 if x <= 26.0 else 1.0 - (30.0 - x) ** 2 / 208.0)
        _key_prop(pencil_obj, f, tip15.lerp(tip16, t), q15.slerp(q16, t).to_euler())
    # Lift just after the stroke and carry the pencil clear of the ruler.
    _key_prop(pencil_obj, 250, tip16 + Vector((0.0, 0.0, 0.065)), rot16)
    for f in (280, 300):
        _key_prop(pencil_obj, f, (0.42, 0.54, DESK_TOP_Z + 0.08), rot16)
    for f in (f_17 - 12, f_end):
        _key_prop(pencil_obj, f, (0.70, 0.60, DESK_TOP_Z + 0.14), rot16)
    for obj in (ruler_obj, pencil_obj):
        if obj.animation_data and obj.animation_data.action:
            for curve in obj.animation_data.action.fcurves:
                for key in curve.keyframe_points:
                    key.handle_left_type = key.handle_right_type = "AUTO_CLAMPED"

    if char_mode == "v40" and arm is not None:
        scene = bpy.context.scene
        # Bake each held hand from the actual tool trajectory. The grip offset comes from the solved
        # contact pose, so independent Euler/arm interpolation cannot make a prop slide away in between.
        def hand_matrix(side: str) -> Matrix:
            return arm.matrix_world @ arm.pose.bones[f"{side}_Hand"].matrix

        def grip_data(side: str, obj: Any, frame: int) -> tuple[Matrix, dict[str, tuple[Any, Any]]]:
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            offset = obj.matrix_world.inverted() @ hand_matrix(side)
            fingers = {
                pb.name: (pb.rotation_quaternion.copy(), pb.scale.copy())
                for pb in arm.pose.bones
                if pb.name.startswith(tuple(f"{side}_{n}" for n in ("Index", "Mid", "Ring", "Pinky", "Thumb")))
            }
            return offset, fingers

        left_offset, left_fingers = grip_data("L", ruler_obj, 140)
        pickup_offset, pickup_fingers = grip_data("R", pencil_obj, 140)
        # At f160 the tip is deliberately still above/before the line; use
        # the calibrated writing pose at f172 for the rigid grip offset.
        right_offset, right_fingers = grip_data("R", pencil_obj, f_15)
        calibrated_hand = pencil_obj.matrix_world @ right_offset
        calibrated_hand.translation += ws_root.matrix_world.to_3x3().normalized() @ (writing_shift - axis_xy * 0.012 + tip_aim - safe_far)
        right_offset = pencil_obj.matrix_world.inverted() @ calibrated_hand

        # During ruler parking, track a contact point while keeping the pressing
        # palm level; copying the ruler's yaw into the wrist twists it severely.
        scene.frame_set(140)
        bpy.context.view_layer.update()
        left_hand = hand_matrix("L")
        left_hold_q = left_hand.to_quaternion()
        ruler_meshes = [o for o in [ruler_obj, *ruler_obj.children_recursive] if o.type == "MESH"]
        contact_candidates = []
        for finger in ("Index", "Mid", "Ring", "Pinky", "Thumb"):
            pb = arm.pose.bones.get(f"L_{finger}3")
            if pb is None:
                continue
            for local_point in (pb.head, pb.tail):
                point = arm.matrix_world @ local_point
                for mesh in ruler_meshes:
                    hit, co, _normal, _face = mesh.closest_point_on_mesh(mesh.matrix_world.inverted() @ point)
                    if hit:
                        contact_candidates.append(((mesh.matrix_world @ co - point).length, point.copy()))
        if not contact_candidates:
            raise RuntimeError("Cannot find ruler contact for the left hand")
        contact_w = min(contact_candidates, key=lambda item: item[0])[1]
        contact_ruler_local = ruler_obj.matrix_world.inverted() @ contact_w
        contact_hand_local = left_hand.inverted() @ contact_w

        # Turn the chest gently toward the sheet after the chin is released,
        # then add a small weight shift while writing. Solve tool contacts
        # afterwards so the ruler and grips remain physically anchored.
        lower_spine = arm.pose.bones.get("Spine01")
        spine = arm.pose.bones.get("Spine02")
        right_clavicle = arm.pose.bones.get("R_Clavicle")
        if lower_spine is not None and spine is not None and right_clavicle is not None:
            chest_poses = []
            for f in range(100, f_17 - 11):
                scene.frame_set(f)
                chest_poses.append((f, lower_spine.rotation_quaternion.copy(), spine.rotation_quaternion.copy(), right_clavicle.rotation_quaternion.copy()))
            for f, lower_base, base, clavicle_base in chest_poses:
                scene.frame_set(f)
                lower_spine.rotation_quaternion = lower_base
                weight = 0.0
                if f_15 <= f <= f_16:
                    t = (f - f_15) / float(f_16 - f_15)
                    weight = math.radians(0.7) * math.sin(math.pi * t) * math.sin(2.0 * math.pi * t)
                spine.rotation_quaternion = base @ Quaternion((1.0, 0.0, 0.0), weight)
                right_clavicle.rotation_quaternion = clavicle_base
                turn = min(1.0, max(0.0, (f - 100) / 40.0), max(0.0, (316 - f) / 36.0))
                turn = turn * turn * (3.0 - 2.0 * turn)
                world_up = (ws_root.matrix_world.to_3x3().normalized() @ Vector((0.0, 0.0, 1.0))).normalized()
                # Shift the chest, not the pelvis, toward the work as the
                # longer stroke develops. Tool-contact IK is solved below.
                lean = min(1.0, max(0.0, (f - 200) / 46.0), max(0.0, (280 - f) / 30.0))
                lean = lean * lean * (3.0 - 2.0 * lean)
                world_left = (ws_root.matrix_world.to_3x3().normalized() @ Vector((0.0, -1.0, 0.0))).normalized()
                _world_delta_bone(arm, "Spine01", Quaternion(world_left, math.radians(12.0) * lean))
                # Ease the extra shoulder opening away after the stroke so
                # the held pencil remains in front of the torso at rest.
                settle = min(1.0, max(0.0, (f - 256) / 24.0))
                settle = settle * settle * (3.0 - 2.0 * settle)
                opening = min(1.0, max(0.0, (f - 160) / 20.0))
                opening = opening * opening * (3.0 - 2.0 * opening)
                opening *= 1.0 - settle
                _world_delta_bone(arm, "Spine02", Quaternion(world_up, math.radians(5.0 + 15.0 * opening) * turn))
                _world_delta_bone(arm, "R_Clavicle", Quaternion(world_up, math.radians(6.0 * opening) * turn))
                spine.keyframe_insert("rotation_quaternion", frame=f)
                lower_spine.keyframe_insert("rotation_quaternion", frame=f)
                right_clavicle.keyframe_insert("rotation_quaternion", frame=f)

        def bake_grip(side: str, obj: Any, offset: Matrix, fingers: dict[str, tuple[Any, Any]], first: int, last: int) -> None:
            # Capture the unmodified elbow guide once. Sampling it after each
            # inserted key feeds the previous correction back into the next
            # frame and can accumulate an unintended forearm twist.
            poles = {}
            for f in range(first, last + 1):
                scene.frame_set(f)
                bpy.context.view_layer.update()
                poles[f] = (arm.matrix_world @ arm.pose.bones[f"{side}_Forearm"].head).copy()
            for f in range(first, last + 1):
                scene.frame_set(f)
                bpy.context.view_layer.update()
                moving_offset = offset
                if side == "R" and f < 160:
                    t = (f - 140) / 20.0
                    u = t * t * (3.0 - 2.0 * t)
                    p0, q0, s0 = pickup_offset.decompose()
                    p1, q1, s1 = offset.decompose()
                    moving_offset = Matrix.LocRotScale(p0.lerp(p1, u), q0.slerp(q1, u), s0.lerp(s1, u))
                target = obj.matrix_world @ moving_offset
                if side == "L" and f > 280:
                    contact = obj.matrix_world @ contact_ruler_local
                    target = left_hold_q.to_matrix().to_4x4()
                    target.translation = contact - left_hand.to_3x3() @ contact_hand_local
                pole = poles[f].copy()
                # Favor the outside of the torso while the tools are held.
                # Ramp the guide in and out so the elbow cannot jump at pickup.
                if side == "L":
                    influence = min(1.0, max(0.0, (f - 120) / 20.0), max(0.0, (300 - f) / 20.0))
                    pole += ws_root.matrix_world.to_3x3().normalized() @ Vector((0.0, 0.0, 0.10 * influence))
                elif side == "R":
                    influence = min(1.0, max(0.0, (f - 150) / 22.0), max(0.0, (280 - f) / 24.0))
                    pole += ws_root.matrix_world.to_3x3().normalized() @ Vector((0.0, 0.20 * influence, 0.0))
                _solve_2bone_ik_world(arm, f"{side}_Upperarm", f"{side}_Forearm", f"{side}_Hand", target.translation, pole)
                bpy.context.view_layer.update()
                current = hand_matrix(side).to_quaternion()
                _world_delta_bone(arm, f"{side}_Hand", target.to_quaternion() @ current.inverted())
                for name, (rotation, scale) in fingers.items():
                    pb = arm.pose.bones[name]
                    if side == "R" and f < 160:
                        r0, s0 = pickup_fingers[name]
                        pb.rotation_quaternion, pb.scale = r0.slerp(rotation, u), s0.lerp(scale, u)
                    else:
                        pb.rotation_quaternion, pb.scale = rotation, scale
                for name in (f"{side}_Upperarm", f"{side}_Forearm", f"{side}_Hand", *fingers):
                    pb = arm.pose.bones[name]
                    pb.keyframe_insert("rotation_quaternion", frame=f)
                    pb.keyframe_insert("scale", frame=f)
            print(f"[S04 GRIP BAKE] {side} f={first}..{last} bound to {obj.name}", flush=True)

        bake_grip("L", ruler_obj, left_offset, left_fingers, 120, 300)
        bake_grip("R", pencil_obj, right_offset, right_fingers, 140, f_17 - 12)

        # Keep the reaching fingertips just above the paper until the pickup.
        reach = []
        for f in range(121, 140):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            h = hand_matrix("R")
            elbow = arm.matrix_world @ arm.pose.bones["R_Forearm"].head
            reach.append((f, h.translation.copy(), h.to_quaternion(), elbow.copy()))
        for f, wrist, orientation, elbow in reach:
            scene.frame_set(f)
            wrist.z += 0.006 * math.sin(math.pi * (f - 120) / 20.0)
            _solve_2bone_ik_world(arm, "R_Upperarm", "R_Forearm", "R_Hand", wrist, elbow)
            bpy.context.view_layer.update()
            _world_delta_bone(arm, "R_Hand", orientation @ hand_matrix("R").to_quaternion().inverted())
            for name in ("R_Upperarm", "R_Forearm", "R_Hand"):
                arm.pose.bones[name].keyframe_insert("rotation_quaternion", frame=f)

        local_to_world = ws_root.matrix_world.to_3x3().normalized()
        # Guide the free hand from the chin into open space in front of the
        # torso, then towards the ruler. Interpolate one continuous wrist and
        # elbow path instead of lifting each already-interpolated elbow into
        # the chest, which reverses the bend plane and spins the hand.
        anchors = []
        for f in (100, 120):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            anchors.append((hand_matrix("L").copy(), (arm.matrix_world @ arm.pose.bones["L_Forearm"].head).copy()))
        (start_hand, start_elbow), (end_hand, end_elbow) = anchors
        for f in range(101, 120):
            scene.frame_set(f)
            t = (f - 100) / 20.0
            u = t * t * (3.0 - 2.0 * t)
            arc = math.sin(math.pi * t)
            open_arc = arc * arc
            onset = min(t / 0.20, 1.0)
            onset = math.sin(math.pi * 0.5 * onset) ** 2
            tail = max(0.0, min(1.0, (0.60 - t) / 0.40))
            tail = tail * tail * (3.0 - 2.0 * tail)
            wrist = start_hand.translation.lerp(end_hand.translation, u)
            wrist += local_to_world @ Vector((-0.14 * open_arc - 0.06 * onset * tail, -0.04 * open_arc, 0.0))
            orientation = start_hand.to_quaternion().slerp(end_hand.to_quaternion(), u)
            pole = start_elbow.lerp(end_elbow, u)
            pole += local_to_world @ Vector((-0.075 * arc, -0.065 * arc, 0.045 * arc))
            _solve_2bone_ik_world(arm, "L_Upperarm", "L_Forearm", "L_Hand", wrist, pole)
            bpy.context.view_layer.update()
            _world_delta_bone(arm, "L_Hand", orientation @ hand_matrix("L").to_quaternion().inverted())
            bpy.context.view_layer.update()
            h = arm.matrix_world @ arm.pose.bones["L_Hand"].head
            fore = arm.matrix_world @ arm.pose.bones["L_Forearm"].head
            mid = arm.matrix_world @ arm.pose.bones["L_Mid1"].head
            fore_dir, hand_dir = (h - fore).normalized(), (mid - h).normalized()
            bend = hand_dir.angle(fore_dir)
            if bend > math.radians(20.0):
                correction = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(hand_dir.rotation_difference(fore_dir), (bend - math.radians(20.0)) / bend)
                _world_delta_bone(arm, "L_Hand", correction)
            for name in ("L_Upperarm", "L_Forearm", "L_Hand"):
                arm.pose.bones[name].keyframe_insert("rotation_quaternion", frame=f)

        # Once the ruler is released, lift the hand over the desktop before the
        # body moves back. Sample the existing endpoints before adding the arc.
        scene.frame_set(300)
        bpy.context.view_layer.update()
        release = hand_matrix("L").copy()
        scene.frame_set(f_17 - 12)
        bpy.context.view_layer.update()
        withdrawn = hand_matrix("L").copy()
        withdrawn.translation += local_to_world @ Vector((-0.14, -0.10, 0.0))
        release_q, withdrawn_q = release.to_quaternion(), withdrawn.to_quaternion()
        release_poles = {}
        for f in range(301, f_17 - 11):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            release_poles[f] = (arm.matrix_world @ arm.pose.bones["L_Forearm"].head).copy()
        for f in range(301, f_17 - 11):
            scene.frame_set(f)
            t = (f - 300) / float(f_17 - 12 - 300)
            u = t * t * (3.0 - 2.0 * t)
            wrist = release.translation.lerp(withdrawn.translation, u)
            wrist.z += 0.08 * math.sin(math.pi * t)
            pole = release_poles[f].copy()
            pole.z += 0.08 * math.sin(math.pi * t)
            _solve_2bone_ik_world(arm, "L_Upperarm", "L_Forearm", "L_Hand", wrist, pole)
            bpy.context.view_layer.update()
            q = release_q.slerp(withdrawn_q, u)
            _world_delta_bone(arm, "L_Hand", q @ hand_matrix("L").to_quaternion().inverted())
            bpy.context.view_layer.update()
            h = arm.matrix_world @ arm.pose.bones["L_Hand"].head
            fore = arm.matrix_world @ arm.pose.bones["L_Forearm"].head
            mid = arm.matrix_world @ arm.pose.bones["L_Mid1"].head
            fore_dir, hand_dir = (h - fore).normalized(), (mid - h).normalized()
            bend = hand_dir.angle(fore_dir)
            if bend > math.radians(25.0):
                correction = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(hand_dir.rotation_difference(fore_dir), (bend - math.radians(25.0)) / bend)
                _world_delta_bone(arm, "L_Hand", correction)
            for name in ("L_Upperarm", "L_Forearm", "L_Hand"):
                arm.pose.bones[name].keyframe_insert("rotation_quaternion", frame=f)
        final_left = {name: arm.pose.bones[name].rotation_quaternion.copy()
                      for name in ("L_Upperarm", "L_Forearm", "L_Hand")}
        scene.frame_set(f_end)
        for name, rotation in final_left.items():
            arm.pose.bones[name].rotation_quaternion = rotation
            arm.pose.bones[name].keyframe_insert("rotation_quaternion", frame=f_end)

        # Equivalent quaternions q and -q describe the same keyed pose but
        # component-wise F-curve interpolation between them can spin 360°.
        # Unwrap the right hand's keyed rotation before evaluating subframes.
        action = arm.animation_data.action if arm.animation_data else None
        if action is not None:
            for side in ("R",):
                for part in ("Hand",):
                    path = arm.pose.bones[f"{side}_{part}"].path_from_id("rotation_quaternion")
                    curves = sorted((c for c in action.fcurves if c.data_path == path), key=lambda c: c.array_index)
                    if len(curves) != 4:
                        raise RuntimeError(f"Expected four quaternion curves for {path}")
                    keys = [{round(float(k.co.x), 6): k for k in c.keyframe_points} for c in curves]
                    if not all(set(k) == set(keys[0]) for k in keys[1:]):
                        raise RuntimeError(f"Mismatched quaternion key frames for {path}")
                    previous = None
                    for frame in sorted(keys[0]):
                        points = [k[frame] for k in keys]
                        current = Quaternion(tuple(float(k.co.y) for k in points)).normalized()
                        if previous is not None and previous.dot(current) < 0.0:
                            for point in points:
                                point.co.y *= -1.0
                                point.handle_left.y *= -1.0
                                point.handle_right.y *= -1.0
                            current.negate()
                        previous = current
                    for curve in curves:
                        curve.update()

    # Indoor-only volumetric haze (density keyed to 0 BEFORE the F17->F18 swap so the match-cut/sea/VAB never see it)
    fog_density_node = None
    if er is not None:
        fog_me = bpy.data.meshes.new("WS_AtmosFog_mesh")
        fbm = bmesh.new()
        bmesh.ops.create_cube(fbm, size=1.0)
        fbm.to_mesh(fog_me)
        fbm.free()
        fog_obj = bpy.data.objects.new("WS_AtmosFog", fog_me)
        bpy.context.scene.collection.objects.link(fog_obj)
        fog_obj.parent = ws_root
        fog_obj.location = (0.0, 0.45, 1.30)
        fog_obj.scale = (2.6, 2.4, 2.2)
        fm = bpy.data.materials.new("WS_AtmosFog_Mat")
        fm.use_nodes = True
        fnt = fm.node_tree
        fnt.nodes.clear()
        fo = fnt.nodes.new("ShaderNodeOutputMaterial")
        pv = fnt.nodes.new("ShaderNodeVolumePrincipled")
        pv.inputs["Density"].default_value = 0.005
        pv.inputs["Anisotropy"].default_value = 0.55
        fnt.links.new(pv.outputs[0], fo.inputs["Volume"])
        fog_me.materials.append(fm)
        fog_obj.visible_shadow = False
        fog_obj.visible_glossy = False
        fog_density_node = pv.inputs["Density"]
        set_keys(fog_density_node, "default_value", ((1, 0.0), (f_14 - 10, 0.005), (f_16 + 8, 0.005), (f_17 - 18, 0.0), (f_end, 0.0)))
        set_keys(fog_obj, "hide_render", ((1, False), (f_17 - 17, False), (f_17 - 16, True), (f_end, True)))

    def _collect_descendants(obj: Any) -> None:
        if obj.type in ("MESH", "CURVES", "CURVE") and obj.name not in ws_col.objects:
            ws_col.objects.link(obj)
        for ch in obj.children:
            _collect_descendants(ch)

    _collect_descendants(ws_root)

    focus_target = None
    if er is not None:
        focus_target = bpy.data.objects.new("WS_FocusTarget", None)
        bpy.context.scene.collection.objects.link(focus_target)
        focus_target.parent = er.rig
        focus_target.parent_type = "BONE"
        focus_target.parent_bone = "head"
        bpy.context.view_layer.update()
        focus_target.matrix_world = Matrix.Translation(er.rig.matrix_world @ er.rig.pose.bones["eye.L"].head)

    # --- 8. Sculptural Two-Tone Chiaroscuro Study Lighting (Warm Lamp Key + Crisp Cool Moonlight Rim!) ---
    lights: list[Any] = []
    # 8a. Authentic downward warm golden pool directly from inside the green banker's lamp shade (illuminates mahogany left desk in F16!)
    l_lamp_down = add_light(
        "WS_Light_LampPool", "SPOT",
        (lamp_loc[0] + 0.04, lamp_loc[1] - 0.02, DESK_TOP_Z + 0.27),
        energy=24.0, color=(1.0, 0.66, 0.30),
        target=(-0.22, 0.46, DESK_TOP_Z), size=0.14,
    )
    l_lamp_down.data.spot_size = math.radians(136.0)
    l_lamp_down.data.spot_blend = 0.78
    lights.append(l_lamp_down)

    # 8b. Sculptural warm-tungsten Rembrandt key from banker's lamp (natural skin color separation, ZERO orange monochrome saturation!)
    l_lamp_key = add_light(
        "WS_Light_LampFaceKey", "AREA",
        (lamp_loc[0] + 0.18, lamp_loc[1] - 0.20, DESK_TOP_Z + 0.50),
        energy=8.5, color=(1.0, 0.69, 0.36),
        target=(0.50, 0.44, 1.18), size=0.18,
    )
    lights.append(l_lamp_key)

    # 8c. Soft warm vellum paper bounce illuminating the underside of his chin, jaw, and forearms
    l_bounce = add_light(
        "WS_Light_PaperBounce", "AREA",
        (0.04, 0.50, DESK_TOP_Z + 0.05),
        energy=4.2, color=(1.0, 0.70, 0.42),
        target=(0.50, 0.44, 1.20), size=0.68,
    )
    lights.append(l_bounce)

    # 8d. Bright warm museum accent grazing BOTH the 3 shelf rocket models AND the 4K embossed leather books right below them!
    l_shelf = add_light(
        "WS_Light_ShelfModels", "AREA",
        (-0.44, 0.90, 1.32),
        energy=32.0, color=(1.0, 0.72, 0.34),
        target=(-1.12, 1.02, 1.06), size=0.62,
    )
    lights.append(l_shelf)

    # 8e. Restrained silvery-blue moonlight from triple window (soft desaturated moon tint -> NEVER turns warm forearm skin plaster-grey via complementary cancellation!)
    l_moon_win = add_light(
        "WS_Light_WindowMoon", "AREA",
        (0.05, 1.52, 1.94),
        energy=62.0, color=(0.74, 0.84, 1.0),
        target=(0.44, 0.46, 1.14), size=1.10,
    )
    if hasattr(l_moon_win.data, "spread"):
        l_moon_win.data.spread = math.radians(74.0)
    lights.append(l_moon_win)

    # 8f. Crisp neutral-silver moonlight rim spotlight carving engineer's 3D hair waves (ZERO olive-green blue+yellow tint!)
    l_hair_rim = add_light(
        "WS_Light_HairRim", "SPOT",
        (0.22, 1.54, 1.96),
        energy=88.0, color=(0.76, 0.85, 1.0),
        target=(0.52, 0.44, 1.32), size=0.14,
    )
    l_hair_rim.data.spot_size = math.radians(46.0)
    l_hair_rim.data.spot_blend = 0.52
    lights.append(l_hair_rim)

    # 8g. Subtle warm interior fill grazing carved walnut pilasters, framed lunar chart & right bookcase!
    l_room_warm = add_light(
        "WS_Light_RoomFill", "AREA",
        (-0.20, -0.35, 1.65),
        energy=7.0, color=(0.62, 0.70, 0.95),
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

    # 8i. Soft gentle warm-neutral T-zone skin sheen (ZERO cold white glare bleaching right forearm in kf_15/kf_16!)
    l_skin_sheen = add_light(
        "WS_Light_SkinSheen", "AREA",
        (-0.18, 0.72, 1.56),
        energy=2.2, color=(1.0, 0.88, 0.76),
        target=(0.50, 0.44, 1.24), size=0.45,
    )
    if hasattr(l_skin_sheen.data, "spread"):
        l_skin_sheen.data.spread = math.radians(90.0)
    lights.append(l_skin_sheen)

    # Subtle desk-level warm eye catchlight fill so engineer's open eyes & iris catch a living pinpoint glint in F15/CU2!
    l_eye_catch = add_light(
        "WS_Light_EyeCatch", "AREA",
        (0.06, 0.36, DESK_TOP_Z + 0.14),
        energy=1.6, color=(1.0, 0.84, 0.58),
        target=(0.50, 0.44, 1.18), size=0.14,
    )
    l_eye_catch.data.use_shadow = False
    lights.append(l_eye_catch)

    # Cool rim on the drafting hands (Civ6 ref3 finger SSS edge); receivers = engineer body only
    l_hand_rim = None
    modern_char = er is not None or v40_info is not None
    hand_rim_body = er.body if er is not None else mesh_obj
    if modern_char:
        l_hand_rim = add_light(
            "WS_Light_HandRim", "SPOT",
            (0.95, 1.05, DESK_TOP_Z + 0.50),
            energy=90.0, color=(0.58, 0.72, 1.0),
            target=(0.20, 0.50, DESK_TOP_Z), size=0.05,
        )
        l_hand_rim.data.spot_size = math.radians(40.0)
        l_hand_rim.data.spot_blend = 0.6
        lights.append(l_hand_rim)

    for lt in lights:
        lt.parent = ws_root
        lt.light_linking.receiver_collection = ws_col
        # Hide ALL studio fill area lights from glossy window/desk reflections -> ZERO grey square, ZERO bright bar, ZERO desk hotspot!
        lt.visible_camera = False
        lt.visible_glossy = False
    # Dedicated SKIN-ONLY Specular Sheen Light Linking (carves living T-zone pore highlights on forehead/nose/cheeks
    # while being 100.0% physically invisible to window glass -> ZERO reflection artifacts!)
    skin_sheen_col = bpy.data.collections.new("S04_SkinSheen_Receivers")
    bpy.context.scene.collection.children.link(skin_sheen_col)
    if mesh_obj is not None and mesh_obj.name not in skin_sheen_col.objects:
        skin_sheen_col.objects.link(mesh_obj)
    l_skin_sheen.light_linking.receiver_collection = skin_sheen_col
    l_skin_sheen.visible_glossy = True

    if l_hand_rim is not None:
        hand_rim_col = bpy.data.collections.new("S04_HandRim_Receivers")
        bpy.context.scene.collection.children.link(hand_rim_col)
        hand_rim_col.objects.link(hand_rim_body)
        l_hand_rim.light_linking.receiver_collection = hand_rim_col
        set_keys(l_hand_rim.data, "energy", ((1, 50.0), (f_14, 60.0), (f_15, 120.0), (f_16, 105.0), (f_17 - 16, 0.1), (f_17, 0.0), (f_end, 0.0)))

    # Dedicated CORNEA-ONLY Light Linking Collection: l_eye_catch creates a single jewel-like corneal specular catchlight
    # while NEVER illuminating the diffuse sclera (ZERO blown-out glowing white eyes!) and NEVER hitting window glass!
    eye_catch_col = bpy.data.collections.new("S04_EyeCatch_Receivers")
    bpy.context.scene.collection.children.link(eye_catch_col)
    for eo in list(expr_info.get("corneas", ())):
        if eo.name not in eye_catch_col.objects:
            eye_catch_col.objects.link(eo)
    l_eye_catch.light_linking.receiver_collection = eye_catch_col
    l_eye_catch.visible_glossy = True
    l_eye_catch.location = (0.10, 0.08, 1.20)
    l_eye_catch.data.size = 0.024
    l_eye_catch.data.energy = 14.0

    # Calibrated chiaroscuro study lights matching Storyboard F14/F15/F16 (rich warm shadows, ZERO blown-out pink/orange face or white crown!)
    set_keys(l_lamp_down.data, "energy", ((1, 22.0), (f_15, 19.0), (f_16, 20.0), (f_17 - 16, 2.0), (f_17, 0.2), (f_end, 0.2)))
    # face key ~45% lower than Pass-v3 (no blown-out lamp-side cheek) and raised above eye level so cheekbones, orbits,
    # nose bridge and nasolabial folds get sculptural shadows; fills reduced for Civ6 ref1/ref2 chiaroscuro.
    v40_look = v40_info is not None
    if v40_look:
        # F16 (storyboard: warm, mid-bright desk with the lamp pool spilling across the wood) -> lift the pool a little
        set_keys(l_lamp_down.data, "energy", ((1, 22.0), (f_15, 19.0), (f_16, 27.0), (f_17 - 16, 2.0), (f_17, 0.2), (f_end, 0.2)))
    if v40_look:
        # v40 (8K delit albedo): the AgX exposure scan of the cu1 probe (face / hair / vest / sleeve = 0.54 / 0.28 / 0.38 / 0.52 at 0 EV,
        # 0.31 / 0.14 / 0.22 / 0.33 at -1.5 EV) shows the F14 figure ~1 EV too bright against the storyboard (face 0.31, hair 0.16, vest 0.31,
        # sleeve 0.28). The warm lamp key stays the dominant face light; the cool moon / rim and the neutral sheen are cut harder so the
        # skin keeps the storyboard's warm ruddy tone. F15 / F16 keys are unchanged (their face already sits on target).
        set_keys(l_lamp_key.data, "energy", ((1, 2.9), (f_14, 2.9), (f_15, 7.2), (f_16, 8.6), (f_17 - 16, 1.0), (f_17, 0.1), (f_end, 0.1)))
        # first v40 render: tungsten orange (1.0, 0.69, 0.36) on the pale delit albedo gave B/R = 0.25 skin; the storyboard face is a pinker
        # warm mid-tone (rgb 0.44 / 0.29 / 0.23, B/R = 0.53) -> a warm-white key plus a cool moon fill. LampPool / PaperBounce stay tungsten.
        l_lamp_key.data.color = (1.0, 0.78, 0.60)
    else:
        set_keys(l_lamp_key.data, "energy", ((1, 8.5), (f_15, 8.0), (f_16, 9.5), (f_17 - 16, 1.0), (f_17, 0.1), (f_end, 0.1)))
    set_keys(l_bounce.data, "energy", ((1, 1.2), (f_15, 1.3), (f_16, 2.6 if v40_look else 1.6), (f_17 - 16, 0.4), (f_17, 0.1), (f_end, 0.1)))
    set_keys(l_eye_catch.data, "energy", ((1, 12.0), (f_14, 16.0), (f_15, 24.0), (f_16, 6.0), (f_17 - 16, 0.0), (f_end, 0.0)))
    if v40_look:
        set_keys(l_skin_sheen.data, "energy", ((1, 1.6), (f_14, 1.6), (f_15, 2.2), (f_16, 0.6), (f_17 - 16, 0.1), (f_17, 0.0), (f_end, 0.0)))
    else:
        set_keys(l_skin_sheen.data, "energy", ((1, 2.4), (f_15, 2.2), (f_16, 0.6), (f_17 - 16, 0.1), (f_17, 0.0), (f_end, 0.0)))
    set_keys(l_shelf.data, "energy", ((1, 34.0), (f_16, 26.0), (f_17 - 16, 2.0), (f_17, 0.1), (f_end, 0.1)))
    if v40_look:
        set_keys(l_moon_win.data, "energy", ((1, 5.0), (f_14 - 30, 4.2), (f_14, 3.6), (f_15, 5.0), (f_16, 1.6), (f_17 - 16, 1.0), (f_17, 0.2), (f_end, 0.2)))
    else:
        set_keys(l_moon_win.data, "energy", ((1, 14.0), (f_15, 5.5), (f_16, 1.6), (f_17 - 16, 1.0), (f_17, 0.2), (f_end, 0.2)))
    if v40_look:
        # silver rim that carves the waves without turning the dark grey-brown hair into a pale cap (kf_16 read as a swim cap at 300-420 W)
        set_keys(l_hair_rim.data, "energy", ((1, 40.0), (f_14, 44.0), (f_15, 135.0), (f_16, 80.0), (f_17 - 16, 1.0), (f_17, 0.0), (f_end, 0.0)))
    elif modern_char:
        set_keys(l_hair_rim.data, "energy", ((1, 300.0), (f_15, 420.0), (f_16, 300.0), (f_17 - 16, 1.0), (f_17, 0.0), (f_end, 0.0)))
    else:
        set_keys(l_hair_rim.data, "energy", ((1, 2.8), (f_15, 2.8), (f_16, 1.4), (f_17 - 16, 0.1), (f_17, 0.0), (f_end, 0.0)))
    set_keys(l_room_warm.data, "energy", ((1, 1.2), (f_16, 0.8), (f_17 - 16, 1.0), (f_17, 0.0), (f_end, 0.0)))

    set_keys(bp_mat_info["dawn_wash"], "default_value", (
        (1, 0.0), (f_16, 0.0), (f_17 - 24, 0.20), (f_17, 0.72), (f_17 + 8, 0.90), (f_end, 0.90),
    ))
    set_keys(bp_mat_info["base_emit"], "default_value", (
        (1, 0.008), (f_16, 0.010), (f_17 - 16, 0.04), (f_17, 0.08), (f_end, 0.08),
    ))
    set_keys(l_dawn_bp.data, "energy", (
        (1, 0.0), (f_16, 0.0), (f_17 - 24, 20.0), (f_17, 68.0), (f_end, 68.0),
    ))

    # 8j. qa_v40_3 desk fill + prop glint kicker (see DESK_FILL_*): own receiver collections, a QA gain node on each light (1.0 in production)
    def _link_meshes(obj: Any, col: Any) -> None:
        if obj.type in ("MESH", "CURVES", "CURVE") and obj.name not in col.objects:
            col.objects.link(obj)
        for ch in obj.children:
            _link_meshes(ch, col)

    def _gain_node_light(lobj: Any, node_name: str) -> None:
        lobj.data.use_nodes = True
        lnt = lobj.data.node_tree
        lnt.nodes.clear()
        emi = lnt.nodes.new("ShaderNodeEmission")
        emi.name = node_name
        lout = lnt.nodes.new("ShaderNodeOutputLight")
        lnt.links.new(emi.outputs["Emission"], lout.inputs["Surface"])

    fill_col = bpy.data.collections.new("S04_DeskFill_Receivers")
    bpy.context.scene.collection.children.link(fill_col)
    for nm in ("WS_Desk_Top", "WS_Forma_SlideRule"):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            _link_meshes(ob, fill_col)
    _link_meshes(mug_obj, fill_col)
    for root in desk_props.values():
        _link_meshes(root, fill_col)
    l_desk_fill = add_light(
        "WS_Light_DeskFill", "AREA", DESK_FILL_POS, energy=DESK_FILL_ENERGY, color=DESK_FILL_COLOR,
        target=DESK_FILL_TARGET, size=DESK_FILL_SIZE[0],
    )
    l_desk_fill.data.shape = "RECTANGLE"
    l_desk_fill.data.size_y = DESK_FILL_SIZE[1]
    l_desk_fill.data.spread = math.radians(DESK_FILL_SPREAD_DEG)
    l_desk_fill.parent = ws_root
    l_desk_fill.light_linking.receiver_collection = fill_col
    l_desk_fill.visible_camera = False
    l_desk_fill.visible_glossy = False
    _gain_node_light(l_desk_fill, "DESK_FILL_GAIN")
    set_keys(l_desk_fill.data, "energy", ((1, DESK_FILL_ENERGY), (f_16 + 8, DESK_FILL_ENERGY), (f_17 - 16, 0.0), (f_end, 0.0)))
    lights.append(l_desk_fill)

    glint_col = bpy.data.collections.new("S04_DeskGlint_Receivers")
    bpy.context.scene.collection.children.link(glint_col)
    for nm in DESK_GLINT_PROPS:
        if nm in desk_props:
            _link_meshes(desk_props[nm], glint_col)
    l_desk_glint = add_light(
        "WS_Light_DeskGlint", "AREA", DESK_GLINT_POS, energy=DESK_GLINT_ENERGY, color=DESK_GLINT_COLOR,
        target=DESK_GLINT_TARGET, size=DESK_GLINT_SIZE,
    )
    l_desk_glint.parent = ws_root
    l_desk_glint.light_linking.receiver_collection = glint_col
    l_desk_glint.visible_camera = False
    l_desk_glint.visible_glossy = True
    _gain_node_light(l_desk_glint, "DESK_GLINT_GAIN")
    set_keys(l_desk_glint.data, "energy", ((1, DESK_GLINT_ENERGY), (f_16 + 8, DESK_GLINT_ENERGY), (f_17 - 16, 0.0), (f_end, 0.0)))
    lights.append(l_desk_glint)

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
        "desk_props": desk_props,
        "pencil": pencil_obj,
        "lights": lights,
        "focus_target": focus_target,
        "character": er,
    }
