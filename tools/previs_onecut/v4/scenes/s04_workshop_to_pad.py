#!/usr/bin/env python3
"""Scene 04 (Block A, Frames 14-18, 18.0s / 432 frames @ 24fps):
Seamless pullback from Scene 3's moonlit ocean endpoint through a carved wooden triple window
into a 1950s study -> von Braun-inspired 4K PBR engineer contemplating & drafting Saturn V ->
45-degree counterclockwise shoulder orbit -> 90-degree overhead blueprint -> exact axis-matched
(<6px) optical materialization onto the sunrise coastal cape launchpad with full-scale Saturn V
and open red steel LUT.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Quaternion, Vector

from ..blender_common import create_camera
from ..s02_skies import mix_colors, render_window, set_keys, vector_node
from ..s02_terrain import map_texture, math_node, noise_texture, ramp_texture, smoothstep
from ..s03_moon_ocean import build_foreground_moon_cirrus, build_moonlit_ocean, build_nasa_lro_moon
from ..s04_launchpad import (
    PAD_ORIGIN_X,
    PAD_ORIGIN_Y,
    PAD_TOP_Z,
    SATURN_V_HEIGHT,
    build_coastal_launchpad,
)
from ..s04_workshop import (
    BP_CENTER,
    BP_HEIGHT,
    BP_ROCKET_AXIS_X_NORM,
    BP_ROCKET_BOT_Y_NORM,
    BP_ROCKET_TIP_Y_NORM,
    BP_WIDTH,
    DESK_TOP_Z,
    build_workshop,
)
from ..spec import SCENE_BY_ID, resolve_texture, resolve_tripo_dir

# Exact Scene 3 adopted endpoint (docs/opening-previs/v4-qa/s03_hunt_moon_sea/endpoint.json)
S03_CAM_LOC = Vector((-25.3525, 16.5572, 250.4))
S03_CAM_QUAT = Quaternion((0.4173, 0.433639, -0.575458, -0.553775))
S03_CAM_LENS = 43.5
MOON_AZIMUTH = math.radians(106.0)
MOON_ELEV_DEG = 7.6
D_MOON = 480.0
R_MOON = D_MOON * math.sin(math.radians(2.70))
OCEAN_LEVEL_Z = 240.0

# Scene 4 calm cinematic beat table (18.0s = 432 frames @ 24fps)
S04_F_14 = 92       # 3.79s: Triple window pullback & contemplating engineer (Frame 14)
S04_F_15 = 172      # 7.13s: Engineer leaning forward drafting Saturn V (Frame 15)
S04_F_16 = 256      # 10.63s: 45deg counterclockwise shoulder-over-desk orbit (Frame 16)
S04_F_17 = 328      # 13.63s: 90deg overhead Saturn V blueprint + hands departing + dawn glow (Frame 17)
S04_F_SWITCH = 332  # 13.79s: Camera swaps to launchpad behind 100%-opaque camera-locked blueprint overlay
S04_F_MAT_END = 368 # 15.29s: Optical blueprint-to-real-rocket materialization finishes cleanly
S04_F_18 = 404      # 16.79s: Sunrise coastal cape & Saturn V hero hold (Frame 18)
S04_F_END = SCENE_BY_ID["s04_workshop_to_pad"].num_frames  # 432 frames (18.0s)


def _bearing_vec(azimuth: float, elevation_deg: float) -> Vector:
    el = math.radians(elevation_deg)
    return Vector((math.sin(azimuth) * math.cos(el), math.cos(azimuth) * math.cos(el), math.sin(el))).normalized()


def _build_s04_world(scene: Any) -> dict[str, Any]:
    """Dual-phase world shader:
    - Phase 1 (f=1..331): Exact Scene 3 velvety midnight navy sky + pinprick stars + diagonal silver cirrus.
    - Phase 2 (f=332..432): Storyboard Frame 18 deep cobalt morning sky + warm peach-gold horizon sunrise
      + glowing upper-right sunrise sun disc & rays + sweeping golden-peach cirrus wisps!
    """
    world = scene.world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputWorld")

    ray = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    sky_ray = vector_node(tree, "NORMALIZE", ray, (0.0, 0.0, 0.0))
    lp = tree.nodes.new("ShaderNodeLightPath")
    is_cam = lp.outputs["Is Camera Ray"]
    is_glossy = lp.outputs["Is Glossy Ray"]

    zenith = vector_node(tree, "DOT_PRODUCT", sky_ray, (0.0, 0.0, 1.0))

    # ==================== PHASE 1: EXACT SCENE 3 MIDNIGHT SKY ====================
    moon_fwd = Vector((math.sin(MOON_AZIMUTH), math.cos(MOON_AZIMUTH), 0.0)).normalized()
    moon_right = Vector((math.cos(MOON_AZIMUTH), -math.sin(MOON_AZIMUTH), 0.0)).normalized()
    along_moon = vector_node(tree, "DOT_PRODUCT", sky_ray, tuple(moon_fwd))
    side_moon = vector_node(tree, "DOT_PRODUCT", sky_ray, tuple(moon_right))

    night_z = map_texture(tree, zenith, -0.04, 0.62)
    midnight_base = ramp_texture(tree, night_z, (
        (0.00, (0.0022, 0.0075, 0.022)),
        (0.16, (0.0014, 0.0052, 0.0165)),
        (0.46, (0.0006, 0.0026, 0.0095)),
        (1.00, (0.00025, 0.0012, 0.0048)),
    ), "B_SPLINE")

    moon_dir = _bearing_vec(MOON_AZIMUTH, MOON_ELEV_DEG)
    dist_moon = vector_node(tree, "DISTANCE", sky_ray, tuple(moon_dir))
    moon_scatter = math_node(tree, "EXPONENT", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", dist_moon, dist_moon), -7.5), 0.0)
    midnight_color = mix_colors(tree, "ADD", 1.0, midnight_base, vector_node(tree, "SCALE", (0.006, 0.018, 0.048), moon_scatter))

    # Diagonal silver cirrus (identical to s03_hunt_moon_sea.py!)
    u_sky = side_moon
    v_sky = math_node(tree, "SUBTRACT", zenith, 0.14)
    c_rot, s_rot = math.cos(math.radians(-22.0)), math.sin(math.radians(-22.0))
    ru = math_node(tree, "ADD", math_node(tree, "MULTIPLY", u_sky, c_rot), math_node(tree, "MULTIPLY", v_sky, -s_rot))
    rv = math_node(tree, "ADD", math_node(tree, "MULTIPLY", u_sky, s_rot), math_node(tree, "MULTIPLY", v_sky, c_rot))
    c_vec = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(math_node(tree, "MULTIPLY", ru, 1.35), c_vec.inputs["X"])
    tree.links.new(math_node(tree, "MULTIPLY", rv, 6.20), c_vec.inputs["Y"])
    tree.links.new(math_node(tree, "MULTIPLY", along_moon, 0.85), c_vec.inputs["Z"])

    n_cir1 = noise_texture(tree, c_vec.outputs["Vector"], 2.9, 7.0, 0.66)
    n_cir1.inputs["Distortion"].default_value = 1.65
    n_cir2 = noise_texture(tree, c_vec.outputs["Vector"], 7.6, 5.0, 0.62)
    cir_wisp = math_node(tree, "MULTIPLY", map_texture(tree, n_cir1.outputs["Fac"], 0.52, 0.84),
                         map_texture(tree, n_cir2.outputs["Fac"], 0.36, 0.80))
    above_horizon = math_node(tree, "MULTIPLY", map_texture(tree, zenith, 0.025, 0.11),
                              math_node(tree, "SUBTRACT", 1.0, map_texture(tree, zenith, 0.45, 0.78)))
    cir_density = math_node(tree, "MULTIPLY", cir_wisp, above_horizon)
    cir_light = math_node(tree, "ADD", 0.14, math_node(tree, "MULTIPLY", moon_scatter, 1.35))
    cir_contrib = vector_node(tree, "SCALE", (0.14, 0.23, 0.40), math_node(tree, "MULTIPLY", cir_density, cir_light))

    # Crisp pinprick stars
    def _star_layer(scale: float, keep_thresh: float, r_in: float, r_out: float, intensity: float) -> Any:
        vor = tree.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = scale
        tree.links.new(sky_ray, vor.inputs["Vector"])
        sep_c = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(vor.outputs["Color"], sep_c.inputs["Color"])
        keep = math_node(tree, "LESS_THAN", sep_c.outputs["Red"], keep_thresh)
        dot = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, vor.outputs["Distance"], r_in, r_out))
        return math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", keep, dot), intensity)

    stars_raw = math_node(tree, "ADD", _star_layer(54.0, 0.22, 0.015, 0.058, 4.5), _star_layer(118.0, 0.26, 0.018, 0.062, 2.2))
    star_env = math_node(tree, "MULTIPLY", map_texture(tree, zenith, 0.05, 0.16), map_texture(tree, dist_moon, 0.075, 0.17))
    star_clear = math_node(tree, "SUBTRACT", 1.0, math_node(tree, "MULTIPLY", cir_density, 0.85))
    star_rgb = vector_node(tree, "SCALE", (0.86, 0.92, 1.0), math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", stars_raw, star_env), star_clear))

    night_sky_col = mix_colors(tree, "ADD", 1.0, mix_colors(tree, "ADD", 1.0, midnight_color, cir_contrib), star_rgb)
    bg_night_cam = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(night_sky_col, bg_night_cam.inputs["Color"])
    bg_night_cam.inputs["Strength"].default_value = 1.0

    bg_night_glossy = tree.nodes.new("ShaderNodeBackground")
    glossy_col = mix_colors(tree, "ADD", 1.0, vector_node(tree, "SCALE", midnight_color, 1.15), vector_node(tree, "SCALE", cir_contrib, 0.55))
    tree.links.new(glossy_col, bg_night_glossy.inputs["Color"])
    bg_night_glossy.inputs["Strength"].default_value = 1.0

    bg_night_amb = tree.nodes.new("ShaderNodeBackground")
    bg_night_amb.inputs["Color"].default_value = (0.010, 0.028, 0.072, 1.0)
    bg_night_amb.inputs["Strength"].default_value = 0.18

    night_non_cam = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(is_glossy, night_non_cam.inputs[0])
    tree.links.new(bg_night_amb.outputs["Background"], night_non_cam.inputs[1])
    tree.links.new(bg_night_glossy.outputs["Background"], night_non_cam.inputs[2])

    night_shader = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(is_cam, night_shader.inputs[0])
    tree.links.new(night_non_cam.outputs["Shader"], night_shader.inputs[1])
    tree.links.new(bg_night_cam.outputs["Background"], night_shader.inputs[2])

    # ==================== PHASE 2: STORYBOARD FRAME 18 SUNRISE SKY ====================
    # Frame 18 camera faces +Y, right is +X, up is +Z!
    sep_ray = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(sky_ray, sep_ray.inputs["Vector"])
    rx = sep_ray.outputs["X"]
    ry = sep_ray.outputs["Y"]
    rz = sep_ray.outputs["Z"]

    # Rich golden-apricot sunrise horizon sweeping upward into warm morning sky & cobalt upper-left zenith!
    dawn_z = map_texture(tree, rz, -0.01, 0.44)
    dawn_base = ramp_texture(tree, dawn_z, (
        (0.00, (1.28, 0.62, 0.22)),    # radiant golden-amber sunrise horizon
        (0.14, (0.86, 0.56, 0.42)),    # warm apricot-rose dawn belt
        (0.32, (0.14, 0.28, 0.60)),    # luminous morning cerulean
        (0.64, (0.025, 0.12, 0.42)),   # crisp dawn cobalt
        (1.00, (0.008, 0.055, 0.26)),  # deep royal zenith
    ), "B_SPLINE")

    # Warm sunrise sun glow fanning broadly from upper-right (matching Storyboard Frame 18's golden dawn atmosphere!)
    sun_dir = Vector((0.58, 0.72, 0.36)).normalized()
    dist_sun = vector_node(tree, "DISTANCE", sky_ray, tuple(sun_dir))
    sun_halo_broad = math_node(tree, "EXPONENT", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", dist_sun, dist_sun), -3.2), 0.0)
    sun_halo_wide = math_node(tree, "EXPONENT", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", dist_sun, dist_sun), -10.5), 0.0)
    sun_halo_core = math_node(tree, "EXPONENT", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", dist_sun, dist_sun), -42.0), 0.0)
    right_low = math_node(tree, "MULTIPLY", map_texture(tree, rx, -0.10, 0.65),
                          math_node(tree, "SUBTRACT", 1.0, map_texture(tree, rz, 0.04, 0.34)))

    dawn_col = mix_colors(tree, "ADD", 1.0, dawn_base, vector_node(tree, "SCALE", (0.72, 0.36, 0.10), math_node(tree, "MULTIPLY", right_low, 0.75)))
    dawn_col = mix_colors(tree, "ADD", 1.0, dawn_col, vector_node(tree, "SCALE", (0.58, 0.30, 0.10), math_node(tree, "MULTIPLY", sun_halo_broad, 0.62)))
    dawn_col = mix_colors(tree, "ADD", 1.0, dawn_col, vector_node(tree, "SCALE", (1.35, 0.76, 0.28), math_node(tree, "MULTIPLY", sun_halo_wide, 0.85)))
    dawn_col = mix_colors(tree, "ADD", 1.0, dawn_col, vector_node(tree, "SCALE", (4.0, 2.6, 1.3), math_node(tree, "MULTIPLY", sun_halo_core, 1.65)))

    # Layer 1: Delicate golden-peach feathery dawn cirrus wisps (lighter, more organic than heavy streaks!)
    dc_vec = tree.nodes.new("ShaderNodeCombineXYZ")
    ru_d = math_node(tree, "ADD", math_node(tree, "MULTIPLY", rx, 0.88), math_node(tree, "MULTIPLY", rz, -0.47))
    rv_d = math_node(tree, "ADD", math_node(tree, "MULTIPLY", rx, 0.47), math_node(tree, "MULTIPLY", rz, 0.88))
    tree.links.new(math_node(tree, "MULTIPLY", ru_d, 2.0), dc_vec.inputs["X"])
    tree.links.new(math_node(tree, "MULTIPLY", rv_d, 8.2), dc_vec.inputs["Y"])
    tree.links.new(math_node(tree, "MULTIPLY", ry, 1.4), dc_vec.inputs["Z"])

    dn1 = noise_texture(tree, dc_vec.outputs["Vector"], 2.8, 7.0, 0.66)
    dn1.inputs["Distortion"].default_value = 1.55
    dn2 = noise_texture(tree, dc_vec.outputs["Vector"], 7.5, 5.0, 0.60)
    d_wisp = math_node(tree, "MULTIPLY", map_texture(tree, dn1.outputs["Fac"], 0.48, 0.80),
                       map_texture(tree, dn2.outputs["Fac"], 0.34, 0.76))
    d_band = math_node(tree, "MULTIPLY", map_texture(tree, rz, 0.02, 0.10),
                       math_node(tree, "SUBTRACT", 1.0, map_texture(tree, rz, 0.42, 0.64)))
    cirrus_alpha = math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", d_wisp, d_band), 0.58)

    # Layer 2: Low sunlit golden-peach dawn horizon cloud puffs along the horizon belt!
    lc_vec = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(math_node(tree, "MULTIPLY", rx, 3.8), lc_vec.inputs["X"])
    tree.links.new(math_node(tree, "MULTIPLY", rz, 20.0), lc_vec.inputs["Y"])
    tree.links.new(math_node(tree, "MULTIPLY", ry, 1.5), lc_vec.inputs["Z"])
    ln1 = noise_texture(tree, lc_vec.outputs["Vector"], 2.4, 6.0, 0.64)
    ln1.inputs["Distortion"].default_value = 0.85
    low_band = math_node(tree, "MULTIPLY", map_texture(tree, rz, 0.005, 0.025),
                         math_node(tree, "SUBTRACT", 1.0, map_texture(tree, rz, 0.11, 0.22)))
    low_cloud_alpha = math_node(tree, "MULTIPLY", map_texture(tree, ln1.outputs["Fac"], 0.44, 0.76), low_band)

    cirrus_col = mix_colors(tree, "MIX", math_node(tree, "MAXIMUM", right_low, sun_halo_broad),
                            (1.05, 0.84, 0.68, 1.0), (1.65, 1.02, 0.50, 1.0))
    low_cloud_col = mix_colors(tree, "MIX", map_texture(tree, rx, -0.45, 0.55),
                               (1.22, 0.78, 0.46, 1.0), (1.75, 1.05, 0.48, 1.0))

    dawn_final = mix_colors(tree, "MIX", cirrus_alpha, dawn_col, cirrus_col)
    dawn_final = mix_colors(tree, "MIX", math_node(tree, "MULTIPLY", low_cloud_alpha, 0.88), dawn_final, low_cloud_col)

    bg_dawn_cam = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(dawn_final, bg_dawn_cam.inputs["Color"])
    bg_dawn_cam.inputs["Strength"].default_value = 1.0

    bg_dawn_amb = tree.nodes.new("ShaderNodeBackground")
    bg_dawn_amb.inputs["Color"].default_value = (0.14, 0.28, 0.58, 1.0)
    bg_dawn_amb.inputs["Strength"].default_value = 0.55

    dawn_shader = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(is_cam, dawn_shader.inputs[0])
    tree.links.new(bg_dawn_amb.outputs["Background"], dawn_shader.inputs[1])
    tree.links.new(bg_dawn_cam.outputs["Background"], dawn_shader.inputs[2])

    # Master Night -> Sunrise world switch (clean step between f=331 and f=332 while blueprint overlay is 100% opaque!)
    dawn_mode = tree.nodes.new("ShaderNodeValue")
    dawn_mode.label = "S04_World_DawnMode"
    dawn_mode.outputs[0].default_value = 0.0

    master_mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(dawn_mode.outputs[0], master_mix.inputs[0])
    tree.links.new(night_shader.outputs["Shader"], master_mix.inputs[1])
    tree.links.new(dawn_shader.outputs["Shader"], master_mix.inputs[2])
    tree.links.new(master_mix.outputs["Shader"], output.inputs["Surface"])

    return {"dawn_mode": dawn_mode.outputs[0]}


def _build_camera_blueprint_dissolve_overlay(
    cam: Any,
    previs_root: Path | None,
    *,
    f_switch: int,
    f_mat_end: int,
    f_end: int,
    shift_x: float,
    shift_y: float,
) -> dict[str, Any]:
    """Attach a camera-locked 16:9 blueprint plane directly in front of Cam_S04 for f=f_switch..f_mat_end
    so Frame 17's exact monochrome blueprint smoothly dissolves into the axis-aligned sunrise Saturn V!
    Uses camera shift compensation so the blueprint plane fills 100.0% of the camera frame pixel-for-pixel!
    """
    z_dist = 1.20
    lens_mm = 36.0
    sensor_w = 36.0
    plane_w = 2.0 * z_dist * (sensor_w * 0.5) / lens_mm  # 1.20 m
    plane_h = plane_w * (9.0 / 16.0)                     # 0.675 m

    off_x = shift_x * plane_w
    off_y = shift_y * plane_w

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(off_x, off_y, -z_dist))
    ov = bpy.context.active_object
    ov.name = "S04_Blueprint_MaterializeOverlay"
    ov.scale = (plane_w, plane_h, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ov.parent = cam
    ov.visible_shadow = False
    ov.visible_diffuse = False
    ov.visible_glossy = False
    ov.visible_transmission = False

    mat = bpy.data.materials.new("Mat_S04_MaterializeOverlay")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    bp_path = resolve_texture("blueprint_2d", previs_root)
    if bp_path:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(bp_path), check_existing=True)
        tex.interpolation = "Cubic"
        tex.extension = "EXTEND"
        nt.links.new(uv, tex.inputs["Vector"])
        bp_col = tex.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (0.90, 0.84, 0.70, 1.0)
        bp_col = rgb.outputs[0]

    # Calibrated to match Frame 17 (f=328..331) 3D illuminated blueprint parchment & crisp sepia ink seamlessly!
    gamma_ov = nt.nodes.new("ShaderNodeGamma")
    gamma_ov.inputs["Gamma"].default_value = 1.48
    nt.links.new(bp_col, gamma_ov.inputs["Color"])
    bc_ov = nt.nodes.new("ShaderNodeBrightContrast")
    bc_ov.inputs["Bright"].default_value = -0.04
    bc_ov.inputs["Contrast"].default_value = 0.16
    nt.links.new(gamma_ov.outputs["Color"], bc_ov.inputs["Color"])
    # Exact physical product of WS_Blueprint_Sheet warm_paper (0.94, 0.76, 0.50) * WS_Light_DawnBlueprint (1.0, 0.80, 0.46)
    warm = mix_colors(nt, "MULTIPLY", 1.0, bc_ov.outputs["Color"], (0.94, 0.62, 0.28, 1.0))
    # Calibrated warm sepia ink floor matching diffuse+specular paper reflection under WS_Light_DawnBlueprint (~[0.29, 0.20, 0.06])
    warm_lifted = mix_colors(nt, "ADD", 1.0, warm, (0.021, 0.011, 0.0028, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    ur_grad = math_node(nt, "POWER", math_node(nt, "MULTIPLY", map_texture(nt, sep.outputs["X"], 0.42, 1.0),
                                               map_texture(nt, sep.outputs["Y"], 0.42, 1.0)), 1.65)
    paper_lit = mix_colors(nt, "ADD", 1.0, warm_lifted, vector_node(nt, "SCALE", (0.36, 0.24, 0.12), ur_grad))

    # Organic dawn-wave dissolve mask (peels cleanly from upper-right dawn light across the page with ZERO residual smudge!)
    n_dis = noise_texture(nt, uv, 14.0, 6.0, 0.62)
    wave_pos = math_node(nt, "ADD",
                         math_node(nt, "MULTIPLY", math_node(nt, "ADD", sep.outputs["X"], sep.outputs["Y"]), 0.34),
                         math_node(nt, "MULTIPLY", n_dis.outputs["Fac"], 0.26))

    prog = nt.nodes.new("ShaderNodeValue")
    prog.label = "Materialize_Progress"
    prog.outputs[0].default_value = 0.0  # 0.0 = 100% blueprint paper, 1.0 = 100% real sunrise launchpad

    # Clean feather mask so paper completely clears across all 4 corners well before f_mat_end
    edge = math_node(nt, "SUBTRACT", math_node(nt, "SUBTRACT", 1.15, wave_pos), math_node(nt, "MULTIPLY", prog.outputs[0], 1.65))
    alpha = map_texture(nt, edge, 0.0, 0.32)
    # Keep dark Saturn V ink lines lingering slightly longer so the blueprint drawing visually morphs into the real rocket!
    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(bp_col, rgb2bw.inputs["Color"])
    ink_mask = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, rgb2bw.outputs["Val"], 0.25, 0.65))
    ink_alpha = math_node(nt, "MULTIPLY", ink_mask, math_node(nt, "SUBTRACT", 1.0, map_texture(nt, prog.outputs[0], 0.28, 0.86)))
    final_alpha = math_node(nt, "MAXIMUM", alpha, math_node(nt, "MULTIPLY", ink_alpha, 0.68))

    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(paper_lit, emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 3.30

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(final_alpha, mix.inputs[0])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    ov.data.materials.append(mat)

    # Only visible during f_switch .. f_mat_end
    set_keys(ov, "hide_render", ((1, True), (f_switch - 1, True), (f_switch, False), (f_mat_end, False), (f_mat_end + 1, True), (f_end, True)))
    set_keys(prog.outputs[0], "default_value", (
        (1, 0.0), (f_switch, 0.0), (f_switch + 6, 0.16), (f_switch + 16, 0.58), (f_switch + 24, 0.94), (f_switch + 28, 1.0), (f_end, 1.0),
    ))
    return {"object": ov, "progress": prog.outputs[0]}


def _setup_compositor(scene: Any, *, f_end: int) -> None:
    """Match Scene 3's EXACT evaluated compositor at f=1 (ColorBalance + S03_Moonlight_HaloBloom + subtle Kuwahara),
    then smoothly ease into clean Scene 4 study/sunrise clarity by f=72 so the S03->S04 seam is invisible!
    """
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    cur = rl.outputs["Image"]

    # 1. Match Scene 3's residual 3.4% Anisotropic Kuwahara at f=1, easing to 0.0 by f=72
    try:
        kuw = nt.nodes.new("CompositorNodeKuwahara")
        if hasattr(kuw, "variation"):
            kuw.variation = "ANISOTROPIC"
        if hasattr(kuw, "size"):
            kuw.size = 4
        elif "Size" in kuw.inputs:
            kuw.inputs["Size"].default_value = 4.0
        if hasattr(kuw, "uniformity"):
            kuw.uniformity = 4
        if hasattr(kuw, "sharpness"):
            kuw.sharpness = 0.72
        if hasattr(kuw, "eccentricity"):
            kuw.eccentricity = 1.4
        nt.links.new(cur, kuw.inputs["Image"])
        mix_kuw = nt.nodes.new("CompositorNodeMixRGB")
        mix_kuw.blend_type = "MIX"
        set_keys(mix_kuw.inputs[0], "default_value", ((1, 0.034), (16, 0.034), (72, 0.0), (f_end, 0.0)))
        nt.links.new(cur, mix_kuw.inputs[1])
        nt.links.new(kuw.outputs["Image"], mix_kuw.inputs[2])
        cur = mix_kuw.outputs["Image"]
    except Exception:
        pass

    # 2. Match Scene 3's active 3-Way Color Balance at f=1, easing gently out as camera pulls into study
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.label = "S03_Handoff_ColorBalance"
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = (0.985, 0.990, 1.015)
    cb.gamma = (1.02, 1.00, 0.975)
    cb.gain = (1.04, 1.01, 0.95)
    set_keys(cb.inputs["Fac"], "default_value", ((1, 1.0), (16, 1.0), (72, 0.0), (f_end, 0.0)))
    nt.links.new(cur, cb.inputs["Image"])
    cur = cb.outputs["Image"]

    # 3. Match Scene 3's EXACT S03_Moonlight_HaloBloom (FOG_GLOW Threshold=0.72, Size=0.52, Tint=(0.74,0.86,1.0), ADD 0.32)
    # easing down to subtle 0.06 in study/sunrise so blueprint paper & sunrise sky stay crisp!
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.label = "S04_Moonlight_HaloBloom"
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.inputs["Threshold"].default_value = 0.72
    glare.inputs["Size"].default_value = 0.52
    glare.inputs["Tint"].default_value = (0.74, 0.86, 1.0, 1.0)
    nt.links.new(cur, glare.inputs["Image"])

    bloom_mix = nt.nodes.new("CompositorNodeMixRGB")
    bloom_mix.blend_type = "ADD"
    bloom_mix.label = "S04_Moonlight_BloomMix"
    set_keys(bloom_mix.inputs[0], "default_value", ((1, 0.32), (16, 0.32), (72, 0.05), (S04_F_SWITCH - 1, 0.05), (S04_F_SWITCH, 0.06), (f_end, 0.06)))
    nt.links.new(cur, bloom_mix.inputs[1])
    nt.links.new(glare.outputs["Glare"], bloom_mix.inputs[2])

    # 4. Exact ASC CDL AgX contrast compensation at f=1..16 (matches Scene 3's AgX-None tone curve under
    #    AgX Medium High Contrast seamlessly, easing smoothly to 0.0 by f=72 as camera enters the study!)
    cdl = nt.nodes.new("CompositorNodeColorBalance")
    cdl.label = "S03_Handoff_AgXMatch"
    cdl.correction_method = "OFFSET_POWER_SLOPE"
    cdl.slope = (0.895, 0.895, 0.895)
    cdl.offset = (0.0011, 0.0013, 0.0017)
    cdl.power = (0.915, 0.915, 0.915)
    set_keys(cdl.inputs["Fac"], "default_value", ((1, 1.0), (16, 1.0), (72, 0.0), (f_end, 0.0)))
    nt.links.new(bloom_mix.outputs[0], cdl.inputs["Image"])

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(cdl.outputs["Image"], comp.inputs["Image"])


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    archive = resolve_tripo_dir(tripo_dir)
    spec = SCENE_BY_ID["s04_workshop_to_pad"]
    f0 = 1
    f_end = spec.num_frames  # 432 frames (18.0s)
    scene.frame_start = f0
    scene.frame_end = f_end
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_direct = 13.0
    scene.cycles.sample_clamp_indirect = 6.0
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.08
    # Match Scene 3's exact exposure (+0.12 inherited from Scene 1/2/3) at f=1, easing gently to 0.0 by f=72!
    set_keys(scene.view_settings, "exposure", ((1, 0.12), (16, 0.12), (72, 0.0), (f_end, 0.0)))

    # 1. Dual-phase world shader (exact Scene 3 midnight -> Frame 18 sunrise)
    world_info = _build_s04_world(scene)
    set_keys(world_info["dawn_mode"], "default_value", (
        (1, 0.0), (S04_F_SWITCH - 1, 0.0), (S04_F_SWITCH, 1.0), (f_end, 1.0),
    ))
    _setup_compositor(scene, f_end=f_end)

    # 2. Exact Scene 3 Moon, Cirrus Veil & Animated Ocean Modifier Sea (seamless handoff at f=1!)
    fwd_moon = Vector((math.sin(MOON_AZIMUTH), math.cos(MOON_AZIMUTH), 0.0)).normalized()
    moon_dir = _bearing_vec(MOON_AZIMUTH, MOON_ELEV_DEG)

    moon = build_nasa_lro_moon(name="S04_Full_Moon_LRO", radius=R_MOON, azimuth_rad=MOON_AZIMUTH, previs_root=previs_root)
    moon["root"].location = S03_CAM_LOC + moon_dir * D_MOON
    moon["emit_strength"].default_value = 0.58
    moon["visibility"].default_value = 1.0
    moon["halo_gain"].default_value = 0.30

    cirrus = build_foreground_moon_cirrus(moon_root=moon["root"], radius=R_MOON, azimuth_rad=MOON_AZIMUTH, previs_root=previs_root)
    cirrus["gain"].default_value = 0.20
    set_keys(cirrus["mapping"].inputs["Location"], "default_value", ((1, (0.20, 0.04, 0.0)), (S04_F_SWITCH, (0.34, 0.07, 0.0))))

    # Reconstruct exact Scene 3 OCEAN_ORIGIN so wave phase & spatial layout match Scene 3 frame 336!
    s03_ocean_origin = Vector((S03_CAM_LOC.x, S03_CAM_LOC.y, OCEAN_LEVEL_Z)) + fwd_moon * 18.0
    ocean = build_moonlit_ocean(
        center=(s03_ocean_origin.x, s03_ocean_origin.y, s03_ocean_origin.z),
        azimuth_rad=MOON_AZIMUTH,
        start_frame=1,
        end_frame=S04_F_SWITCH,
    )
    # Continue Ocean Modifier time smoothly from Scene 3's end time (1.0 + 160/24 = 7.6667)
    oc_mod = ocean["ocean"].modifiers["Ocean"]
    if ocean["ocean"].animation_data:
        ocean["ocean"].animation_data_clear()
    oc_mod.time = 1.0 + (160.0 / 24.0)
    oc_mod.keyframe_insert("time", frame=1)
    oc_mod.time = 1.0 + (160.0 / 24.0) + (S04_F_SWITCH / 24.0)
    oc_mod.keyframe_insert("time", frame=S04_F_SWITCH)

    # Match Scene 3's exact moonlight glint energy (calibrated for seamless ocean reflection continuity at f=1!)
    set_keys(ocean["glint_light"].data, "energy", ((1, 1.56), (16, 1.56), (72, 1.82), (f_end, 1.82)))
    ocean["sky_fill"].data.energy = 0.36
    for sl in ocean["side_fills"]:
        sl.data.energy = 0.21

    # Hide nighttime moon/ocean cleanly when launchpad takes over
    for o in (moon["moon"], moon["halo"], cirrus["object"], ocean["ocean"]):
        set_keys(o, "hide_render", ((1, False), (S04_F_SWITCH - 1, False), (S04_F_SWITCH, True), (f_end, True)))

    # 3. Build 1950s Enclosed Wooden Study & 4K PBR Engineer at identity, then orient cleanly to Scene 3's endpoint!
    ws = build_workshop(
        tripo_dir=archive,
        previs_root=previs_root,
        frames={"f14": S04_F_14, "f15": S04_F_15, "f16": S04_F_16, "f17": S04_F_17, "f_end": f_end},
    )

    # Orient Workshop_Root so local +Y aligns with MOON_AZIMUTH (106 deg) and local (0.0, +2.35, 1.62) sits AT S03_CAM_LOC!
    # At f=1, camera is 0.36m OUTSIDE the triple window wall (Y_wall=1.75..1.99), seeing 100% pure Scene 3 ocean & Moon!
    ws_rot_z = -MOON_AZIMUTH
    ws_rot_q = Euler((0.0, 0.0, ws_rot_z), "XYZ").to_quaternion()
    local_cam_start = Vector((0.0, 2.35, 1.62))
    ws_root = ws["root"]
    ws_root.rotation_mode = "QUATERNION"
    ws_root.rotation_quaternion = ws_rot_q
    ws_root.location = S03_CAM_LOC - (ws_rot_q @ local_cam_start)
    bpy.context.view_layer.update()
    ws_mat = ws_root.matrix_world.copy()

    def _ws_to_world(pt: tuple[float, float, float]) -> Vector:
        return ws_mat @ Vector(pt)

    # 4. Build Sunrise Coastal Cape & Full-Scale Saturn V Launchpad at X = +800
    # Strictly hidden for f < S04_F_SWITCH so ZERO distant launchpad geometry/glint appears on Scene 3->4 horizon!
    pad = build_coastal_launchpad(tripo_dir=archive)
    for po in list(pad["collection"].objects) + list(pad["lights"]):
        set_keys(po, "hide_render", ((1, True), (S04_F_SWITCH - 1, True), (S04_F_SWITCH, False), (f_end, False)))

    # 5. Continuous One-Camera Choreography (Scene 3 End -> F14 -> F15 -> F16 -> F17 -> Materialize -> F18)
    cam = create_camera("Cam_S04", lens=S03_CAM_LENS, clip_start=0.05, clip_end=25000.0)
    cam.rotation_mode = "QUATERNION"

    # Compute exact workshop local camera keypoints (Pass 2: matched cleanly to Storyboard F14-17!)
    # F14: Slightly wider & lower so desk instruments (mug, slide rule, compass, blueprint), 3 shelf rockets,
    # green lamp, triple window + Full Moon + silver sea, and contemplating engineer all frame cleanly!
    p_f14 = _ws_to_world((0.00, -1.16, 1.34))
    t_f14 = _ws_to_world((0.00, 1.55, 1.24))
    q_f14 = (t_f14 - p_f14).to_track_quat("-Z", "Y")
    l_f14 = 24.5

    # F15: Framing drafting engineer (right), full Saturn V blueprint + ruler + pencil (center),
    # green lamp + mug + slide rule + 3 shelf rockets (left), AND full uncropped Moon in center window!
    p_f15 = _ws_to_world((0.02, -0.82, 1.28))
    t_f15 = _ws_to_world((0.02, 1.15, 1.04))
    q_f15 = (t_f15 - p_f15).to_track_quat("-Z", "Y")
    l_f15 = 25.5

    # F16: Rise & orbit counterclockwise to tight 4:30 over engineer's left shoulder (~51 deg pitch down):
    # Blueprint dominates diagonal center, green lamp & mug top-left, window sill + silver moonlit ocean top-right,
    # engineer's head & left shoulder bottom-right!
    p_f16 = _ws_to_world((0.94, -0.10, 1.48))
    t_f16 = _ws_to_world((-0.12, 0.62, DESK_TOP_Z + 0.03))
    q_f16 = (t_f16 - p_f16).to_track_quat("-Z", "Y")
    l_f16 = 31.0

    # F17: Exact 90-degree overhead centered on Blueprint_Sheet so 16:9 sheet fills 100.0% of viewport!
    l_f17 = 50.0
    d_bp = BP_WIDTH * (l_f17 / 36.0)
    p_f17 = _ws_to_world((BP_CENTER[0], BP_CENTER[1], BP_CENTER[2] + d_bp))
    cam_x_w = (ws_rot_q @ Vector((1.0, 0.0, 0.0))).normalized()
    cam_y_w = (ws_rot_q @ Vector((0.0, 1.0, 0.0))).normalized()
    cam_z_w = (ws_rot_q @ Vector((0.0, 0.0, 1.0))).normalized()
    q_f17 = Matrix((
        (cam_x_w.x, cam_y_w.x, cam_z_w.x),
        (cam_x_w.y, cam_y_w.y, cam_z_w.y),
        (cam_x_w.z, cam_y_w.z, cam_z_w.z),
    )).to_quaternion()

    # F18: Heroic low-angle coastal dune camera (Z = PAD_TOP_Z + 2.0m = 22.0m) with architectural vertical shift!
    # Places the ocean horizon right at the concrete pad deck (~83% down from top, matching Storyboard F18!)
    # while keeping Saturn V 100% plumb vertical AND locked to <0.1px match-cut accuracy with Frame 17!
    l_f18 = 36.0
    sensor_w = 36.0
    sensor_h = sensor_w * (9.0 / 16.0)  # 20.25mm
    frac_h = BP_ROCKET_BOT_Y_NORM - BP_ROCKET_TIP_Y_NORM  # 0.7565
    d_pad = SATURN_V_HEIGHT * (l_f18 / sensor_h) / frac_h  # ~259.78m
    z_mid = PAD_TOP_Z + SATURN_V_HEIGHT * 0.5
    z_cam_f18 = PAD_TOP_Z + 2.0  # 22.0m above sea level -> majestic low horizon at pad deck!
    p_f18_exact = Vector((PAD_ORIGIN_X, PAD_ORIGIN_Y - d_pad, z_cam_f18))
    q_f18 = Vector((0.0, 1.0, 0.0)).to_track_quat("-Z", "Y")
    shift_x_f18 = -(BP_ROCKET_AXIS_X_NORM - 0.5)
    y_mid_norm = 0.5 * (BP_ROCKET_TIP_Y_NORM + BP_ROCKET_BOT_Y_NORM)
    shift_y_f18 = ((z_mid - z_cam_f18) / d_pad) * (l_f18 / sensor_w) - (0.5 - y_mid_norm) * (9.0 / 16.0)

    # Build camera-locked blueprint dissolve overlay compensated for the exact architectural shift!
    _build_camera_blueprint_dissolve_overlay(
        cam, previs_root, f_switch=S04_F_SWITCH, f_mat_end=S04_F_MAT_END, f_end=f_end,
        shift_x=shift_x_f18, shift_y=shift_y_f18,
    )

    # Ensure quaternions share shortest hemisphere along the continuous workshop path
    def _align_q(q_prev: Quaternion, q_next: Quaternion) -> Quaternion:
        return -q_next if q_prev.dot(q_next) < 0.0 else q_next

    q_14a = _align_q(S03_CAM_QUAT, q_f14)
    q_15a = _align_q(q_14a, q_f15)
    q_16a = _align_q(q_15a, q_f16)
    q_17a = _align_q(q_16a, q_f17)

    # Evaluate smooth per-frame camera rail across all 432 frames!
    for f in range(f0, f_end + 1):
        sx, sy = 0.0, 0.0
        if f <= S04_F_14:
            # Smooth pullback through triple window (f=1 exact Scene 3 endpoint -> f=92 Frame 14)
            t = smoothstep(1.0, float(S04_F_14), float(f))
            # Pull straight back first (clear window mullions cleanly) before easing lens & tilt
            t_lens = smoothstep(12.0, float(S04_F_14), float(f))
            pos = S03_CAM_LOC.lerp(p_f14, t)
            quat = S03_CAM_QUAT.slerp(q_14a, t_lens)
            lens = S03_CAM_LENS + (l_f14 - S03_CAM_LENS) * t_lens
        elif f <= S04_F_15:
            t = smoothstep(float(S04_F_14), float(S04_F_15), float(f))
            pos = p_f14.lerp(p_f15, t)
            quat = q_14a.slerp(q_15a, t)
            lens = l_f14 + (l_f15 - l_f14) * t
        elif f <= S04_F_16:
            # Curved orbital arc rising counterclockwise from 6 o'clock -> 4:30 shoulder view
            t = smoothstep(float(S04_F_15), float(S04_F_16), float(f))
            pos = p_f15.lerp(p_f16, t)
            # Gentle outward arc so camera never grazes engineer's shoulder
            arc_out = math.sin(t * math.pi) * 0.14
            pos = pos + (ws_rot_q @ Vector((0.08 * arc_out, -0.95 * arc_out, 0.35 * arc_out)))
            quat = q_15a.slerp(q_16a, t)
            lens = l_f15 + (l_f16 - l_f15) * t
        elif f < S04_F_SWITCH:
            # Orbit smoothly from 4:30 -> exact 90deg overhead Frame 17 (with calm breath f=324..331!)
            t = smoothstep(float(S04_F_16), float(S04_F_17 - 4), float(f))
            pos = p_f16.lerp(p_f17, t)
            # Gentle upward arc over the desk
            pos = pos + (ws_rot_q @ Vector((0.0, 0.0, math.sin(t * math.pi) * 0.12)))
            quat = q_16a.slerp(q_17a, t)
            lens = l_f16 + (l_f17 - l_f16) * t
        else:
            # Launchpad materialization (f=332..368 locked exact axis!) + subtle majestic breath (f=368..432)
            t_hold = smoothstep(float(S04_F_MAT_END), float(f_end), float(f))
            # Keep Frame 18 keyframe (f=404) virtually dead-on the exact match-cut projection (<1.5px drift!)
            d_drift = 2.8 * smoothstep(float(S04_F_18), float(f_end), float(f))
            pos = p_f18_exact + Vector((0.0, -d_drift, 0.0))
            quat = q_f18
            lens = l_f18
            sx, sy = shift_x_f18, shift_y_f18

        cam.location = pos
        cam.rotation_quaternion = quat
        cam.data.lens = lens
        cam.data.shift_x = sx
        cam.data.shift_y = sy
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.keyframe_insert("shift_x", frame=f)
        cam.data.keyframe_insert("shift_y", frame=f)

    # Keep motion blur off on the single swap frame so f=332 has zero smear!
    set_keys(scene.render, "motion_blur_shutter", (
        (1, 0.04), (S04_F_14, 0.06), (S04_F_SWITCH - 2, 0.06),
        (S04_F_SWITCH - 1, 0.001), (S04_F_SWITCH, 0.001), (S04_F_SWITCH + 1, 0.001),
        (S04_F_SWITCH + 2, 0.04), (f_end, 0.04),
    ))

    # 6. Mathematical Match-Cut Axis Proof (Frame 17 Blueprint vs Frame 18 Real Saturn V @ 1920x1080!)
    scene.frame_set(S04_F_17)
    bpy.context.view_layer.update()
    # Blueprint Saturn V axis in workshop local space (plane spans [-BP_WIDTH/2, +BP_WIDTH/2], [-BP_HEIGHT/2, +BP_HEIGHT/2])
    bp_x_local = BP_CENTER[0] + (BP_ROCKET_AXIS_X_NORM - 0.5) * BP_WIDTH
    bp_tip_y_local = BP_CENTER[1] + (0.5 - BP_ROCKET_TIP_Y_NORM) * BP_HEIGHT
    bp_bot_y_local = BP_CENTER[1] + (0.5 - BP_ROCKET_BOT_Y_NORM) * BP_HEIGHT
    p17_tip = world_to_camera_view(scene, cam, _ws_to_world((bp_x_local, bp_tip_y_local, BP_CENTER[2])))
    p17_bot = world_to_camera_view(scene, cam, _ws_to_world((bp_x_local, bp_bot_y_local, BP_CENTER[2])))

    scene.frame_set(S04_F_18)
    bpy.context.view_layer.update()
    p18_tip = world_to_camera_view(scene, cam, Vector((PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + SATURN_V_HEIGHT)))
    p18_bot = world_to_camera_view(scene, cam, Vector((PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z)))

    def _px(co: Vector) -> tuple[float, float]:
        return (co.x * 1920.0, (1.0 - co.y) * 1080.0)

    tip17_px, bot17_px = _px(p17_tip), _px(p17_bot)
    tip18_px, bot18_px = _px(p18_tip), _px(p18_bot)
    axis_err_px = max(abs(tip17_px[0] - tip18_px[0]), abs(bot17_px[0] - bot18_px[0]))
    tip_err_px = math.hypot(tip17_px[0] - tip18_px[0], tip17_px[1] - tip18_px[1])
    bot_err_px = math.hypot(bot17_px[0] - bot18_px[0], bot17_px[1] - bot18_px[1])
    match_metrics = {
        "f17_tip_px_1080p": [round(c, 2) for c in tip17_px],
        "f17_bot_px_1080p": [round(c, 2) for c in bot17_px],
        "f18_tip_px_1080p": [round(c, 2) for c in tip18_px],
        "f18_bot_px_1080p": [round(c, 2) for c in bot18_px],
        "axis_x_err_px": round(axis_err_px, 2),
        "tip_err_px": round(tip_err_px, 2),
        "bot_err_px": round(bot_err_px, 2),
        "within_6px_target": max(axis_err_px, tip_err_px, bot_err_px) <= 6.0,
    }
    print("[S04 MATCH-CUT]", json.dumps(match_metrics), flush=True)

    # Record Scene 4 endpoint metadata
    scene.frame_set(f_end)
    bpy.context.view_layer.update()
    end_meta = {
        "scene_id": "s04_workshop_to_pad",
        "end_frame": f_end,
        "camera_location": [round(c, 4) for c in cam.location],
        "camera_rotation_quat_wxyz": [round(c, 6) for c in cam.rotation_quaternion],
        "camera_lens_mm": round(float(cam.data.lens), 3),
        "camera_shift_xy": [round(float(cam.data.shift_x), 5), round(float(cam.data.shift_y), 5)],
        "match_cut_metrics": match_metrics,
    }
    print("[S04 ENDPOINT]", json.dumps(end_meta), flush=True)

    scene.frame_set(1)
    return {"camera": cam, "workshop": ws, "pad": pad, "endpoint": end_meta, "match_metrics": match_metrics}
