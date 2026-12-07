#!/usr/bin/env python3
"""Scene 03 (Block A, Frames 11-13, 37.5-51.5s, 336 frames / 14.0s):
Seamless continuation from Scene 2's savanna pursuit -> unhurried Dusk Full Moon emergence
(Frame 11, f=76) -> serene NASA LRO 4K Full Moon midnight close-up (Frame 12, f=184) ->
calm slow animated Blender Ocean Modifier moonlit sea pullback (Frame 13, f=316..336,
handoff to Scene 4 Frame 14 triple window).
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

import bpy
from mathutils import Quaternion, Vector

from ..blender_common import add_light
from ..s02_performers import PURSUIT_LAYOUT, runner_track
from ..s02_skies import mix_colors, render_window, set_keys, vector_node
from ..s02_terrain import direction, height, map_texture, math_node, noise_texture, ramp_texture, smoothstep, stage, track
from ..s03_moon_ocean import build_foreground_moon_cirrus, build_moonlit_ocean, build_nasa_lro_moon
from ..spec import SCENE_BY_ID, resolve_tripo_dir
from .s02_mars_sun_savanna import build_scene as build_scene2

S02_END_FRAME = SCENE_BY_ID["s02_mars_sun_savanna"].num_frames  # 636

# Calmer cinematic 14.0s (336f @ 24fps) beat table (user pacing pass: slower nightfall,
# gentler overall camera glide, and slower pullback from Full Moon to moonlit ocean).
S03_F_SUN_GONE = 44           # 1.83s: Scene 2 solar disc & aureole fully vanished
S03_F_STARS_START = 46        # 1.92s: Pinprick stars begin strictly after Sun vanishes
S03_F_MOON_START = 48         # 2.00s: Full Moon emerges strictly after Sun vanishes (ZERO overlap)
S03_F_11 = 76                 # 3.17s: Frame 11 hero dusk savanna + Full Moon (2.4x slower nightfall)
S03_F_ZOOM_START = 100        # 4.17s: Telephoto zoom starts smoothly after pan leads
S03_F_PAN_END = 136           # 5.67s: Pan locks dead-center onto Full Moon (2.50s pan)
S03_SAVANNA_HIDE_FRAME = 148  # 6.17s: Savanna completely below camera FOV once locked onto Moon
S03_SAVANNA_EXTEND = 160      # Continue Scene 2 savanna & running actors cleanly through s03 f=161
S03_F_12 = 184                # 7.67s: Frame 12 hero Full Moon closeup (3.50s zoom)
S03_F_WIDEN_START = 188       # 7.83s: Brief calm breath at F12 peak before slow pullback
S03_F_PITCH_START = 212       # 8.83s: Slow downward pitch unveiling the ocean begins
S03_F_WIDEN_END = 292         # 12.17s: Slow widen 138mm -> 45mm (4.33s vs 2.33s = 1.86x slower)
S03_F_13 = 316                # 13.17s: Frame 13 hero moonlit ocean pullback
S03_F_END = SCENE_BY_ID["s03_hunt_moon_sea"].num_frames  # 336 frames (14.0s)

# World horizontal azimuth for the Full Moon & Midnight Ocean corridor.
# At Frame 11 (cam_az=82.5 deg), MOON_AZIMUTH=106.0 deg places the Full Moon at +23.5 deg
# (upper-right quadrant, x~78%) while Mammoth (az~65 deg) sits left and all 3 Hunters (az~92-102 deg)
# run clearly separated across center-right! Then camera pans +23.5 deg right to lock dead-center on Moon (F12-13).
MOON_AZIMUTH = math.radians(106.0)


def _bearing_vec(azimuth: float, elevation_deg: float) -> Vector:
    el = math.radians(elevation_deg)
    return Vector((math.sin(azimuth) * math.cos(el), math.cos(azimuth) * math.cos(el), math.sin(el))).normalized()


def _shift_all_actions(delta_frames: float) -> None:
    """Shift every Blender 4.5 Action FCurve (including layered channelbags) by delta_frames."""
    for action in bpy.data.actions:
        shifted_any = False
        if hasattr(action, "layers") and action.layers:
            for layer in action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            for kp in fc.keyframe_points:
                                kp.co.x += delta_frames
                                kp.handle_left.x += delta_frames
                                kp.handle_right.x += delta_frames
                            fc.update()
                            shifted_any = True
        if not shifted_any and hasattr(action, "fcurves"):
            for fc in action.fcurves:
                for kp in fc.keyframe_points:
                    kp.co.x += delta_frames
                    kp.handle_left.x += delta_frames
                    kp.handle_right.x += delta_frames
                fc.update()


def _offset_grass_clock(offset_frames: float) -> None:
    """Offset Geometry Nodes Scene Time in Scene 2 grass modifiers so s03 frame 1 == s02 frame 636."""
    for ng in bpy.data.node_groups:
        if ng.type != "GEOMETRY":
            continue
        for node in list(ng.nodes):
            if node.bl_idname == "GeometryNodeInputSceneTime":
                out_sock = node.outputs["Frame"]
                links = list(out_sock.links)
                if not links:
                    continue
                add = ng.nodes.new("ShaderNodeMath")
                add.operation = "ADD"
                add.inputs[1].default_value = offset_frames
                ng.links.new(out_sock, add.inputs[0])
                for lk in links:
                    ng.links.new(add.outputs[0], lk.to_socket)


def _build_night_sky_blend(scene: Any, previs_root: Path | None) -> dict[str, Any]:
    """Wrap Scene 2's world shader so it transitions seamlessly from Scene 2 daylight (f=1)
    -> deep royal-indigo starry dusk with warm amber low right-horizon ribbon (f=32, Frame 11)
    -> velvety deep midnight navy sky with crisp pinprick stars & diagonal silver cirrus (f=72..192, Frames 12-13).
    """
    tree = scene.world.node_tree
    output = next(n for n in tree.nodes if n.type == "OUTPUT_WORLD" and n.is_active_output)
    s02_surface = output.inputs["Surface"].links[0].from_socket

    # Fade out Scene 2's world solar disc & aureole cleanly by f=18 BEFORE Moon emerges at f=20
    # so Sun and Moon NEVER coexist even for a single intermediate frame!
    s02_sun_bearing = next((n for n in tree.nodes if n.label == "Fixed world bearing of the Sun"), None)
    if s02_sun_bearing is not None:
        for node in list(tree.nodes):
            if node.type == "BACKGROUND" and node.inputs["Strength"].is_linked:
                # Identify Scene 2's solar Background node (whose Color input comes from the solar glow chain)
                col_src = node.inputs["Color"].links[0].from_node if node.inputs["Color"].is_linked else None
                if col_src is not None and col_src.type == "VECT_MATH" and col_src.operation == "ADD":
                    str_in = node.inputs["Strength"]
                    orig_str = str_in.links[0].from_socket
                    tree.links.remove(str_in.links[0])
                    sun_fade = tree.nodes.new("ShaderNodeValue")
                    sun_fade.label = "S03_S02Sun_FadeOut"
                    set_keys(sun_fade.outputs[0], "default_value", (
                        (1, 1.0), (14, 0.78), (28, 0.42), (38, 0.12), (S03_F_SUN_GONE, 0.0), (S03_F_END, 0.0),
                    ))
                    tree.links.new(math_node(tree, "MULTIPLY", orig_str, sun_fade.outputs[0]), str_in)
                    print(f"[S03 SKY] Patched Scene 2 solar disc + aureole fade-out by f={S03_F_SUN_GONE}", flush=True)
                    break

    ray = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    sky_ray = vector_node(tree, "NORMALIZE", ray, (0.0, 0.0, 0.0))
    lp = tree.nodes.new("ShaderNodeLightPath")
    is_cam = lp.outputs["Is Camera Ray"]
    is_glossy = lp.outputs["Is Glossy Ray"]

    zenith = vector_node(tree, "DOT_PRODUCT", sky_ray, (0.0, 0.0, 1.0))
    moon_fwd = Vector((math.sin(MOON_AZIMUTH), math.cos(MOON_AZIMUTH), 0.0)).normalized()
    moon_right = Vector((math.cos(MOON_AZIMUTH), -math.sin(MOON_AZIMUTH), 0.0)).normalized()
    along_moon = vector_node(tree, "DOT_PRODUCT", sky_ray, tuple(moon_fwd))
    side_moon = vector_node(tree, "DOT_PRODUCT", sky_ray, tuple(moon_right))

    # --- 1. Dusk sky (Frame 11): rich luminous royal cobalt-indigo (matching Storyboard F11!)
    #        transitioning smoothly down into a glowing golden-amber sunset ribbon above right ridges! ---
    z_band = map_texture(tree, zenith, 0.02, 0.58)
    dusk_base = ramp_texture(tree, z_band, (
        (0.00, (0.065, 0.062, 0.145)),
        (0.16, (0.020, 0.052, 0.165)),
        (0.45, (0.0055, 0.020, 0.085)),
        (1.00, (0.0012, 0.0055, 0.028)),
    ), "B_SPLINE")
    low_horizon = math_node(tree, "POWER", math_node(tree, "SUBTRACT", 1.0, map_texture(tree, zenith, 0.03, 0.25)), 2.2)
    right_bias = map_texture(tree, side_moon, -0.50, 0.10)
    amber_band = math_node(tree, "MULTIPLY", low_horizon, math_node(tree, "ADD", 0.20, math_node(tree, "MULTIPLY", right_bias, 0.80)))
    core_ribbon = math_node(tree, "POWER", amber_band, 1.8)
    dusk_color = mix_colors(tree, "ADD", 1.0, dusk_base,
                            vector_node(tree, "SCALE", (0.78, 0.32, 0.065), math_node(tree, "MULTIPLY", amber_band, 0.55)))
    dusk_color = mix_colors(tree, "ADD", 1.0, dusk_color,
                            vector_node(tree, "SCALE", (1.15, 0.48, 0.10), math_node(tree, "MULTIPLY", core_ribbon, 0.80)))

    # --- 2. Pure Midnight Sky (Frames 12-13): velvety deep midnight navy under AgX! ---
    night_z = map_texture(tree, zenith, -0.04, 0.62)
    midnight_base = ramp_texture(tree, night_z, (
        (0.00, (0.0022, 0.0075, 0.022)),
        (0.16, (0.0014, 0.0052, 0.0165)),
        (0.46, (0.0006, 0.0026, 0.0095)),
        (1.00, (0.00025, 0.0012, 0.0048)),
    ), "B_SPLINE")

    moon_bearing_node = tree.nodes.new("ShaderNodeCombineXYZ")
    moon_bearing_node.label = "S03_World_MoonBearing"
    for sock, val in zip(moon_bearing_node.inputs, _bearing_vec(MOON_AZIMUTH, 10.5)):
        sock.default_value = val
    dist_moon = vector_node(tree, "DISTANCE", sky_ray, moon_bearing_node.outputs[0])
    # Soft deep blue-silver lunar sky scatter around the Moon (subtle enough to preserve dark midnight corners!)
    moon_scatter = math_node(tree, "EXPONENT", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", dist_moon, dist_moon), -7.5), 0.0)
    midnight_color = mix_colors(tree, "ADD", 1.0, midnight_base, vector_node(tree, "SCALE", (0.006, 0.018, 0.048), moon_scatter))

    # --- 3. Sculptural diagonal silver-lit cirrus wisps (continuous across Frame 11 -> 12 -> 13!) ---
    u_sky = side_moon
    v_sky = math_node(tree, "SUBTRACT", zenith, 0.14)
    c_rot = math.cos(math.radians(-22.0))
    s_rot = math.sin(math.radians(-22.0))
    ru = math_node(tree, "ADD", math_node(tree, "MULTIPLY", u_sky, c_rot), math_node(tree, "MULTIPLY", v_sky, -s_rot))
    rv = math_node(tree, "ADD", math_node(tree, "MULTIPLY", u_sky, s_rot), math_node(tree, "MULTIPLY", v_sky, c_rot))
    c_vec = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(math_node(tree, "MULTIPLY", ru, 1.35), c_vec.inputs["X"])
    tree.links.new(math_node(tree, "MULTIPLY", rv, 6.20), c_vec.inputs["Y"])
    tree.links.new(math_node(tree, "MULTIPLY", along_moon, 0.85), c_vec.inputs["Z"])

    n_cir1 = noise_texture(tree, c_vec.outputs["Vector"], 2.9, 7.0, 0.66)
    n_cir1.inputs["Distortion"].default_value = 1.65
    n_cir2 = noise_texture(tree, c_vec.outputs["Vector"], 7.6, 5.0, 0.62)
    # Lighter, softer painterly cirrus streaks (less dense rain-like streaks at dusk, luminous near Moon!)
    cir_wisp = math_node(tree, "MULTIPLY",
                         map_texture(tree, n_cir1.outputs["Fac"], 0.52, 0.84),
                         map_texture(tree, n_cir2.outputs["Fac"], 0.36, 0.80))
    above_horizon = math_node(tree, "MULTIPLY",
                              map_texture(tree, zenith, 0.025, 0.11),
                              math_node(tree, "SUBTRACT", 1.0, map_texture(tree, zenith, 0.45, 0.78)))
    cir_density = math_node(tree, "MULTIPLY", cir_wisp, above_horizon)
    cir_light = math_node(tree, "ADD", 0.14, math_node(tree, "MULTIPLY", moon_scatter, 1.35))
    cir_contrib = vector_node(tree, "SCALE", (0.14, 0.23, 0.40), math_node(tree, "MULTIPLY", cir_density, cir_light))

    # --- 4. Dual-layer crisp pinprick stars (slightly richer starfield in dark midnight sky!) ---
    def _star_layer(scale: float, keep_thresh: float, r_in: float, r_out: float, intensity: float) -> Any:
        vor = tree.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = scale
        tree.links.new(sky_ray, vor.inputs["Vector"])
        sep_c = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(vor.outputs["Color"], sep_c.inputs["Color"])
        keep = math_node(tree, "LESS_THAN", sep_c.outputs["Red"], keep_thresh)
        dot = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, vor.outputs["Distance"], r_in, r_out))
        return math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", keep, dot), intensity)

    stars_bright = _star_layer(54.0, 0.22, 0.015, 0.058, 4.5)
    stars_fine = _star_layer(118.0, 0.26, 0.018, 0.062, 2.2)
    stars_raw = math_node(tree, "ADD", stars_bright, stars_fine)
    star_env = math_node(tree, "MULTIPLY", map_texture(tree, zenith, 0.05, 0.16), map_texture(tree, dist_moon, 0.075, 0.17))
    star_clear = math_node(tree, "SUBTRACT", 1.0, math_node(tree, "MULTIPLY", cir_density, 0.85))
    # Delay star appearance strictly until f >= 20 so ZERO stars ever appear in daytime blue sky!
    star_gain = tree.nodes.new("ShaderNodeValue")
    star_gain.label = "S03_Star_Gain"
    star_gain.outputs[0].default_value = 0.0
    star_val = math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", stars_raw, star_env), star_clear), star_gain.outputs[0])
    star_rgb = vector_node(tree, "SCALE", (0.86, 0.92, 1.0), star_val)

    # Blend dusk (0) -> midnight (1)
    midnight_fac = tree.nodes.new("ShaderNodeValue")
    midnight_fac.label = "S03_Midnight_Factor"
    midnight_fac.outputs[0].default_value = 0.0

    night_sky_col = mix_colors(tree, "MIX", midnight_fac.outputs[0], dusk_color, midnight_color)
    night_sky_col = mix_colors(tree, "ADD", 1.0, night_sky_col, cir_contrib)
    night_sky_col = mix_colors(tree, "ADD", 1.0, night_sky_col, star_rgb)

    bg_cam = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(night_sky_col, bg_cam.inputs["Color"])
    bg_cam.inputs["Strength"].default_value = 1.0

    # Dedicated glossy-ray midnight sky reflection dome (dark midnight navy, crisp subtle wave reflections!)
    bg_glossy = tree.nodes.new("ShaderNodeBackground")
    glossy_col = mix_colors(tree, "ADD", 1.0,
                            vector_node(tree, "SCALE", midnight_color, 1.15),
                            vector_node(tree, "SCALE", cir_contrib, 0.55))
    tree.links.new(glossy_col, bg_glossy.inputs["Color"])
    bg_glossy.inputs["Strength"].default_value = 1.0

    # Ambient diffuse world lighting for dusk/night (deep cool indigo dome for authentic twilight shadow valleys!)
    bg_amb = tree.nodes.new("ShaderNodeBackground")
    amb_col = mix_colors(tree, "MIX", midnight_fac.outputs[0], (0.025, 0.050, 0.15, 1.0), (0.010, 0.028, 0.072, 1.0))
    tree.links.new(amb_col, bg_amb.inputs["Color"])
    amb_str = tree.nodes.new("ShaderNodeValue")
    amb_str.label = "S03_Night_AmbStrength"
    amb_str.outputs[0].default_value = 0.22
    tree.links.new(amb_str.outputs[0], bg_amb.inputs["Strength"])

    # Route: Glossy rays -> rich indigo-silver ocean sky reflection; Diffuse -> subtle ambient; Camera -> exact sky!
    non_cam_shader = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(is_glossy, non_cam_shader.inputs[0])
    tree.links.new(bg_amb.outputs["Background"], non_cam_shader.inputs[1])
    tree.links.new(bg_glossy.outputs["Background"], non_cam_shader.inputs[2])

    night_shader = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(is_cam, night_shader.inputs[0])
    tree.links.new(non_cam_shader.outputs["Shader"], night_shader.inputs[1])
    tree.links.new(bg_cam.outputs["Background"], night_shader.inputs[2])

    # Master blend from Scene 2 daylight world (0.0 at f=1) -> Scene 3 dusk/midnight world (1.0 by f=24!)
    dusk_fac = tree.nodes.new("ShaderNodeValue")
    dusk_fac.label = "S03_Dusk_Factor"
    dusk_fac.outputs[0].default_value = 0.0

    final_mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(dusk_fac.outputs[0], final_mix.inputs[0])
    tree.links.new(s02_surface, final_mix.inputs[1])
    tree.links.new(night_shader.outputs["Shader"], final_mix.inputs[2])
    tree.links.new(final_mix.outputs["Shader"], output.inputs["Surface"])

    return {
        "dusk_fac": dusk_fac.outputs[0],
        "midnight_fac": midnight_fac.outputs[0],
        "star_gain": star_gain.outputs[0],
        "amb_strength": amb_str.outputs[0],
        "moon_bearing_node": moon_bearing_node,
    }


def _fade_s02_daytime_material_emissions() -> None:
    """Smoothly fade Scene 2's hardcoded daytime distance_haze Emission nodes (on mountain ridges,
    acacia trees, savanna floor) and hardcoded daytime self-emission (on grass tips, acacia canopies,
    mammoth/runner volumetric dust plumes, daytime cumulus clouds) from 1.0 at f=1 -> dusk twilight!
    Prevents glowing pale-blue 'snow peaks', glowing white 'mushroom trees', glowing white dust,
    and overly bright daytime grass — keeping the EXACT SAME Scene 2 terrain & trees seamlessly lit!
    """
    def _scale_socket(nt: Any, sock: Any, keys: tuple[tuple[int, float], ...]) -> None:
        gain = nt.nodes.new("ShaderNodeValue")
        set_keys(gain.outputs[0], "default_value", keys)
        if sock.is_linked:
            src = sock.links[0].from_socket
            nt.links.remove(sock.links[0])
            mul = math_node(nt, "MULTIPLY", src, gain.outputs[0])
            nt.links.new(mul, sock)
        else:
            base = float(sock.default_value)
            if base > 1e-6:
                mul = math_node(nt, "MULTIPLY", base, gain.outputs[0])
                nt.links.new(mul, sock)

    patched_haze = 0
    patched_vol = 0
    patched_bsdf = 0
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.name.startswith("Mat_S03_"):
            continue
        nt = mat.node_tree
        name_l = mat.name.lower()
        is_cloud = mat.name.startswith(("Low cumulus", "Cumulus"))

        for node in list(nt.nodes):
            # 1. Scene 2 distance_haze ShaderNodeEmission (mountain ridges, distant acacias, basin floor)
            if node.type == "EMISSION":
                # Smoothly darken & shift pale daytime aerial haze into deep royal twilight indigo!
                c1 = tuple(node.inputs["Color"].default_value)
                set_keys(node.inputs["Color"], "default_value", (
                    (1, c1),
                    (34, (c1[0] * 0.45, c1[1] * 0.40, c1[2] * 0.55, 1.0)),
                    (62, (0.025, 0.042, 0.115, 1.0)),
                    (84, (0.012, 0.026, 0.082, 1.0)),
                    (140, (0.004, 0.010, 0.036, 1.0)),
                ))
                _scale_socket(nt, node.inputs["Strength"], ((1, 1.0), (34, 0.60), (62, 0.24), (84, 0.14), (140, 0.04)))
                patched_haze += 1

            # 2. Scene 2 Volumetric dust plumes & daytime clouds (match bl_idname cleanly in Blender 4.5!)
            elif node.bl_idname == "ShaderNodeVolumePrincipled":
                if is_cloud:
                    # Keep 100% identical to scene2_last.png at f=1..2, then dissolve smoothly into dusk!
                    _scale_socket(nt, node.inputs["Density"], ((1, 1.0), (2, 1.0), (24, 0.72), (48, 0.25), (S03_F_11, 0.0)))
                    _scale_socket(nt, node.inputs["Emission Strength"], ((1, 1.0), (2, 1.0), (24, 0.50), (48, 0.10), (S03_F_11, 0.0)))
                else:
                    # Mammoth & hunter dust plumes: kill bright white daytime self-emission cleanly for dusk!
                    _scale_socket(nt, node.inputs["Emission Strength"], ((1, 1.0), (34, 0.35), (62, 0.06), (80, 0.02), (140, 0.0)))
                    em_col = node.inputs["Emission Color"]
                    ec1 = tuple(em_col.default_value)
                    set_keys(em_col, "default_value", ((1, ec1), (S03_F_11, (0.75, 0.28, 0.06, 1.0))))
                patched_vol += 1

            # 3. Scene 2 Principled BSDF self-emission (grass seed glow, acacia canopy glow, actor warm scatter)
            elif node.type == "BSDF_PRINCIPLED":
                es = node.inputs.get("Emission Strength")
                if es is not None and (es.is_linked or float(es.default_value) > 1e-6):
                    if "grass" in name_l or "blade" in name_l or "straw" in name_l or "seed" in name_l or "oat" in name_l:
                        _scale_socket(nt, es, ((1, 1.0), (34, 0.55), (66, 0.15), (84, 0.10), (140, 0.0)))
                    else:
                        _scale_socket(nt, es, ((1, 1.0), (34, 0.50), (66, 0.12), (84, 0.06), (140, 0.0)))
                    patched_bsdf += 1

    print(f"[S03 DUSK MATS] Patched haze={patched_haze}, volumes={patched_vol}, bsdf_emit={patched_bsdf}", flush=True)


def _relight_savanna_to_dusk(scene: Any) -> None:
    """Keep exact Scene 2 evaluated light values at f=1, then transition smoothly over f=1..36 into
    rich golden-rim / royal-indigo-shadow dusk at Frame 11 (f=32) and fade out by f=72.
    """
    scene.frame_set(1)
    bpy.context.view_layer.update()

    # Patch Scene 2's hardcoded daytime haze/dust/grass emissions so mountains, trees, grass, and dust
    # darken seamlessly together in dusk light (ZERO snow-peak mountains, ZERO mushroom trees, ZERO glowing dust!)
    _fade_s02_daytime_material_emissions()

    # Once daytime cumulus clouds have dissolved to Density=0.0 at S03_F_11, skip volume raymarching
    for obj in bpy.data.objects:
        if obj.type == "VOLUME" and obj.name.startswith(("Basin cloud", "Cloud ")):
            set_keys(obj, "hide_render", ((1, False), (S03_F_11 + 1, False), (S03_F_11 + 2, True)))

    for obj in list(bpy.data.objects):
        if obj.type != "LIGHT" or obj.name.startswith("S03_"):
            continue
        ld = obj.data
        e1 = float(ld.energy)
        if e1 <= 1e-5:
            continue
        c1 = tuple(ld.color)
        ld.energy = e1
        ld.color = c1
        ld.keyframe_insert("energy", frame=1)
        ld.keyframe_insert("color", frame=1)

        name_l = obj.name.lower()
        if "dust" in name_l:
            # Subtle warm backlit amber dust (NEVER glowing white!)
            e_dusk = e1 * 0.16
            c_dusk = (1.0, 0.44, 0.12)
            set_keys(ld, "energy", ((1, e1), (34, e1 * 0.52), (62, e1 * 0.24), (S03_F_11, e_dusk), (118, e_dusk * 0.25), (S03_SAVANNA_HIDE_FRAME, 0.0)))
            set_keys(ld, "color", ((1, c1), (S03_F_11, c_dusk)))
        elif "rim" in name_l or "rake" in name_l:
            # Keep strong warm golden sunset rimlight on mammoth fur & hunters (prevents pitch-black silhouettes!)
            e_dusk = e1 * 0.52
            c_dusk = (1.0, 0.56, 0.18)
            set_keys(ld, "energy", ((1, e1), (34, e1 * 0.72), (56, e1 * 0.58), (S03_F_11, e_dusk), (118, e_dusk * 0.25), (S03_SAVANNA_HIDE_FRAME, 0.0)))
            set_keys(ld, "color", ((1, c1), (S03_F_11, c_dusk)))
        elif "seed" in name_l:
            # Lower grass seed-head light further (-1.2 stops) so meadow matches dusk sky while tips glint gold!
            e_dusk = e1 * 0.14
            c_dusk = (1.0, 0.48, 0.13)
            set_keys(ld, "energy", ((1, e1), (28, e1 * 0.55), (52, e1 * 0.24), (S03_F_11, e_dusk), (118, e_dusk * 0.2), (S03_SAVANNA_HIDE_FRAME, 0.0)))
            set_keys(ld, "color", ((1, c1), (S03_F_11, c_dusk)))
        elif "cloud" in name_l:
            set_keys(ld, "energy", ((1, e1), (38, e1 * 0.35), (66, e1 * 0.08), (88, 0.0)))
        elif "sky" in name_l or "shade" in name_l or "cool" in name_l or "softbox" in name_l or "gullies" in name_l:
            e_dusk = e1 * (0.08 if ("gullies" in name_l or "cliff" in name_l) else 0.14)
            c_dusk = (0.12, 0.26, 0.85)
            set_keys(ld, "energy", ((1, e1), (38, e1 * 0.48), (S03_F_11, e_dusk), (138, 0.0)))
            set_keys(ld, "color", ((1, c1), (S03_F_11, c_dusk)))
        else:
            # Drop broad daytime sunlight, grass sidelight, and cliff floods sharply (-1.5 stops!) for authentic dusk!
            e_dusk = e1 * (0.04 if ("cliff" in name_l or "ridge" in name_l or "sandstone" in name_l) else 0.055)
            c_dusk = (1.0, 0.46, 0.13)
            set_keys(ld, "energy", ((1, e1), (34, e1 * 0.52), (56, e1 * 0.18), (S03_F_11, e_dusk), (118, e_dusk * 0.2), (S03_SAVANNA_HIDE_FRAME, 0.0)))
            set_keys(ld, "color", ((1, c1), (S03_F_11, c_dusk)))

    # Low grazing golden-amber twilight rim light (restrained so meadow stays moody dusk!)
    dusk_rim_dir = _bearing_vec(MOON_AZIMUTH + math.radians(10.0), 5.2)
    dusk_rim = add_light(
        "S03_Dusk_RakingGold", "SUN", dusk_rim_dir * 800.0,
        energy=0.0, color=(1.0, 0.46, 0.11), target=(0.0, 0.0, 0.0), angle_deg=1.8,
    )
    set_keys(dusk_rim.data, "energy", ((1, 0.0), (34, 0.35), (62, 0.80), (S03_F_11, 0.92), (118, 0.20), (S03_SAVANNA_HIDE_FRAME, 0.0)))

    # Dedicated actor-linked warm dusk rim/side key so mammoth shaggy coat, tusks & 3 hunters read
    # warmly under twilight sky (matching Storyboard Frame 11 instead of pure black silhouettes!)
    actor_col = bpy.data.collections.get("Mammoth and hunters • light receivers")
    if actor_col is not None:
        actor_dusk_key = add_light(
            "S03_Dusk_ActorWarmKey", "SUN", _bearing_vec(MOON_AZIMUTH + math.radians(18.0), 14.0) * 800.0,
            energy=0.0, color=(1.0, 0.60, 0.24), target=(0.0, 0.0, 0.0), angle_deg=6.0,
        )
        actor_dusk_key.light_linking.receiver_collection = actor_col
        set_keys(actor_dusk_key.data, "energy", ((1, 0.0), (34, 0.9), (56, 2.2), (S03_F_11, 3.0), (118, 0.6), (S03_SAVANNA_HIDE_FRAME, 0.0)))

    # Cool royal-indigo twilight dome fill for authentic blue shadows across grass troughs & distant ridges
    dusk_indigo = add_light(
        "S03_Dusk_IndigoFill", "SUN", direction(-0.45, -0.35, 0.82) * 800.0,
        energy=0.0, color=(0.10, 0.24, 0.85), target=(0.0, 0.0, 0.0), angle_deg=45.0,
    )
    set_keys(dusk_indigo.data, "energy", ((1, 0.0), (34, 0.08), (S03_F_11, 0.18), (124, 0.06), (S03_SAVANNA_HIDE_FRAME, 0.0)))


def _adjust_compositor_for_night(scene: Any) -> None:
    """Keep Scene 2's EXACT evaluated compositor values at f=1, then cleanly release Scene 2's
    daylight exposure boost, warm morning tint, and foreground blur as Scene 3 shifts into dusk & midnight.
    """
    scene.frame_set(1)
    bpy.context.view_layer.update()

    nt = scene.node_tree
    if nt is None:
        return
    comp = next((n for n in nt.nodes if n.type == "COMPOSITE"), None)
    if comp is None or not comp.inputs["Image"].is_linked:
        return

    for node in nt.nodes:
        if node.label == "Daylight exposure and color":
            sat = node.inputs["Saturation"]
            val = node.inputs["Value"]
            s1, v1 = float(sat.default_value), float(val.default_value)
            set_keys(sat, "default_value", ((1, s1), (S03_F_11, 0.92), (128, 1.0), (S03_F_END, 1.0)))
            set_keys(val, "default_value", ((1, v1), (S03_F_11, 0.86), (128, 1.0), (S03_F_END, 1.0)))
        elif node.label == "Sunlight catches dust and straw during the pursuit":
            fac = node.inputs["Fac"]
            val1 = float(fac.default_value)
            set_keys(fac, "default_value", ((1, val1), (56, val1 * 0.40), (96, 0.0)))
        elif node.label == "Cool open shade and neutral gold highlights":
            fac = node.inputs["Fac"]
            val1 = float(fac.default_value)
            set_keys(fac, "default_value", ((1, val1), (64, val1 * 0.30), (112, 0.0)))
        elif node.label == "Lateral travel in the near grass":
            # In Blender 4.5.17 LTS, Scene 2's DBlur (Samples=12 -> 4096 taps) smears foreground grass
            # at f=1 AND spins CPU compositor for ~250s/frame at 1080p. Mute it cleanly (Cycles real
            # motion_blur_shutter remains active for natural foreground motion!).
            node.mute = True
            amt = node.inputs["Amount"]
            set_keys(amt, "default_value", ((1, 0.0), (S03_F_END, 0.0)))
        elif node.type == "MIX_RGB" and node.blend_type == "ADD" and node.inputs[2].is_linked:
            src = node.inputs[2].links[0].from_node
            if src.label == "Subtle warm diffusion on daylight highlights":
                fac = node.inputs[0]
                val1 = float(fac.default_value)
                set_keys(fac, "default_value", ((1, val1), (64, val1 * 0.4), (112, 0.0)))

    # Delicate silver-blue moonlight FOG_GLOW bloom (strictly 0.0 at f=1!)
    incoming = comp.inputs["Image"].links[0].from_socket
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.label = "S03_Moonlight_HaloBloom"
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.inputs["Threshold"].default_value = 0.72
    glare.inputs["Size"].default_value = 0.52
    glare.inputs["Tint"].default_value = (0.74, 0.86, 1.0, 1.0)
    nt.links.new(incoming, glare.inputs["Image"])

    bloom_mix = nt.nodes.new("CompositorNodeMixRGB")
    bloom_mix.blend_type = "ADD"
    bloom_mix.label = "S03_Moonlight_BloomMix"
    set_keys(bloom_mix.inputs[0], "default_value", ((1, 0.0), (S03_F_SUN_GONE, 0.04), (S03_F_11, 0.24), (S03_F_12, 0.38), (S03_F_END, 0.32)))
    nt.links.new(incoming, bloom_mix.inputs[1])
    nt.links.new(glare.outputs["Glare"], bloom_mix.inputs[2])
    nt.links.new(bloom_mix.outputs[0], comp.inputs["Image"])


def _s02_cam_end_state(scene: Any, cam: Any) -> dict[str, Any]:
    """Read exact camera state at s03 frame 0 (== s02 frame 635) and frame 1 (== s02 frame 636),
    including DOF parameters so Cycles motion blur & focus match Scene 2 frame 636 identically!
    """
    scene.frame_set(0)
    bpy.context.view_layer.update()
    p0 = cam.location.copy()
    q0 = cam.rotation_quaternion.copy()
    l0 = float(cam.data.lens)

    scene.frame_set(1)
    bpy.context.view_layer.update()
    p1 = cam.location.copy()
    q1 = cam.rotation_quaternion.copy()
    l1 = float(cam.data.lens)
    dof_use = bool(cam.data.dof.use_dof)
    dof_dist = float(cam.data.dof.focus_distance)
    dof_fstop = float(cam.data.dof.aperture_fstop)

    return {
        "p0": p0, "q0": q0, "l0": l0,
        "p1": p1, "q1": q1, "l1": l1,
        "vel": p1 - p0,
        "dof_use": dof_use,
        "dof_dist": dof_dist,
        "dof_fstop": dof_fstop,
    }


def _purge_dead_predecessor_objects(scene: Any, cam: Any) -> int:
    """Remove Scene 1 (Mars, AURORA, Title) and expired Scene 2 objects/lights that remain
    permanently hidden or zero-energy across all of Scene 3 (f=1..192), freeing ~3-4 GB RAM
    without altering a single visible pixel of Scene 3!
    """
    check_frames = (1, 24, 48, S03_F_11, 108, 136, S03_SAVANNA_HIDE_FRAME)
    ever_visible: set[str] = {cam.name}
    for f in check_frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type in ("MESH", "VOLUME", "CURVE"):
                if not o.hide_render:
                    ever_visible.add(o.name)
            elif o.type == "LIGHT":
                if not o.hide_render and float(o.data.energy) > 1e-5:
                    ever_visible.add(o.name)
            else:
                # Keep all armatures, empties, cameras, etc.
                ever_visible.add(o.name)
    # Also keep any object referenced by a modifier or constraint (e.g. grass templates)
    for o in bpy.data.objects:
        for mod in o.modifiers:
            if getattr(mod, "object", None) is not None:
                ever_visible.add(mod.object.name)
            if mod.type == "NODES" and mod.node_group is not None:
                for node in mod.node_group.nodes:
                    for inp in node.inputs:
                        val = getattr(inp, "default_value", None)
                        if isinstance(val, bpy.types.Object):
                            ever_visible.add(val.name)
                        elif isinstance(val, bpy.types.Collection):
                            for co in val.all_objects:
                                ever_visible.add(co.name)
        for con in o.constraints:
            if getattr(con, "target", None) is not None:
                ever_visible.add(con.target.name)

    removed = 0
    for o in list(bpy.data.objects):
        if o.name not in ever_visible and o.type in ("MESH", "VOLUME", "CURVE", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
            removed += 1
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[S03 PURGE] Removed {removed} permanently-hidden Scene 1/2 objects/lights", flush=True)
    return removed


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    archive = resolve_tripo_dir(tripo_dir)
    spec = SCENE_BY_ID["s03_hunt_moon_sea"]
    f0 = 1
    f_end = spec.num_frames  # 192 frames (8.0s)

    # 1. Load pre-shifted Scene 2 cache if provided, otherwise build & shift Scene 2 cleanly
    base_cache = os.environ.get("S03_BASE_BLEND_CACHE", "").strip()
    cache_path = Path(base_cache) if base_cache else None
    if cache_path is not None and cache_path.is_file():
        print(f"[S03 CACHE] Loading pre-shifted Scene 2 base from {cache_path}", flush=True)
        bpy.ops.wm.open_mainfile(filepath=str(cache_path))
        scene = bpy.context.scene
        cam = scene.camera
    else:
        s02 = build_scene2(scene, tripo_dir=archive, previs_root=previs_root, extend_frames=S03_SAVANNA_EXTEND)
        cam = s02["camera"]
        shift = float(1 - S02_END_FRAME)
        _shift_all_actions(shift)
        _offset_grass_clock(float(S02_END_FRAME - 1))
        if cache_path is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(cache_path))
            print(f"[S03 CACHE] Saved pre-shifted Scene 2 base -> {cache_path}", flush=True)

    scene.frame_start = f0
    scene.frame_end = f_end

    # Evaluate exact Scene 2 state at f=1 BEFORE adding hide_render keys so already-hidden objects stay hidden!
    scene.frame_set(1)
    bpy.context.view_layer.update()

    # Purge permanently-hidden Scene 1 (8K Mars/AURORA) and expired pre-f=1 Scene 2 dust/clast objects to free RAM!
    _purge_dead_predecessor_objects(scene, cam)

    # Hide savanna terrain, grass, actors, and daytime volumes once camera locks onto Full Moon (f >= 72)
    savanna_objs = [
        o for o in bpy.data.objects
        if o is not cam and o.type in ("MESH", "VOLUME", "CURVE") and not o.hide_render
    ]
    for obj in savanna_objs:
        if obj.animation_data and obj.animation_data.action:
            set_keys(obj, "hide_render", ((S03_SAVANNA_HIDE_FRAME, True),))
        else:
            # Keep visible through f=81, then hide cleanly at f=82
            set_keys(obj, "hide_render", ((1, False), (S03_SAVANNA_HIDE_FRAME - 1, False), (S03_SAVANNA_HIDE_FRAME, True)))

    # Read exact Scene 2 endpoint camera state (f=0 and f=1 + DOF) before taking over camera animation
    c_end = _s02_cam_end_state(scene, cam)
    cam_p1, cam_q1, cam_l1 = c_end["p1"], c_end["q1"], c_end["l1"]
    print(
        f"[S03 HANDOFF] cam_p1={tuple(round(c,3) for c in cam_p1)} lens={cam_l1:.2f} "
        f"dof=({c_end['dof_use']},{c_end['dof_dist']:.1f},{c_end['dof_fstop']:.1f})",
        flush=True,
    )

    # Clear camera's old Scene 2 keyframes and re-anchor exact f=0 & f=1 state (preserving motion blur & DOF!)
    if cam.animation_data:
        cam.animation_data_clear()
    if cam.data.animation_data:
        cam.data.animation_data_clear()
    cam.data.clip_start = 0.08
    cam.data.clip_end = 25000.0
    cam.data.dof.use_dof = c_end["dof_use"]
    set_keys(cam.data.dof, "focus_distance", ((0, c_end["dof_dist"]), (1, c_end["dof_dist"]), (S03_F_11, 18.0), (160, 480.0)))
    set_keys(cam.data.dof, "aperture_fstop", ((0, c_end["dof_fstop"]), (1, c_end["dof_fstop"]), (S03_F_11, 22.0), (136, 128.0)))

    # 3. Relight savanna to dramatic dusk & wrap world sky into dusk -> velvety midnight
    _relight_savanna_to_dusk(scene)
    sky = _build_night_sky_blend(scene, previs_root)
    _adjust_compositor_for_night(scene)

    # Gradual, perceptually smooth dusk transition across f=1..76 (3.17s — 2.4x slower nightfall!).
    # Stars strictly delayed until f >= S03_F_STARS_START (46) after Sun vanishes at f=44!
    set_keys(sky["dusk_fac"], "default_value", (
        (1, 0.0), (10, 0.16), (20, 0.36), (30, 0.54), (40, 0.70), (50, 0.84), (60, 0.93), (68, 0.98), (S03_F_11, 1.0), (f_end, 1.0),
    ))
    set_keys(sky["midnight_fac"], "default_value", ((1, 0.0), (68, 0.0), (88, 0.10), (124, 0.80), (S03_SAVANNA_HIDE_FRAME, 1.0), (f_end, 1.0)))
    set_keys(sky["star_gain"], "default_value", ((1, 0.0), (S03_F_STARS_START - 1, 0.0), (58, 0.42), (S03_F_11, 1.0), (f_end, 1.0)))
    set_keys(sky["amb_strength"], "default_value", ((1, 0.55), (34, 0.34), (S03_F_11, 0.18), (S03_SAVANNA_HIDE_FRAME, 0.16), (f_end, 0.18)))

    # 4. Build NASA LRO 4K Full Moon + foreground silver cirrus veil + properly centered Ocean Modifier sea
    D_MOON = 480.0
    # Angular diameter 5.40 deg (R = D * sin(2.70 deg) = 22.61m):
    # At lens=23.2mm (F11): 11.4% frame height; at lens=138mm (F12): 65% height; at lens=45mm (F13): 22.2% height!
    R_MOON = D_MOON * math.sin(math.radians(2.70))
    moon = build_nasa_lro_moon(radius=R_MOON, azimuth_rad=MOON_AZIMUTH, previs_root=previs_root)
    cirrus = build_foreground_moon_cirrus(moon_root=moon["root"], radius=R_MOON, azimuth_rad=MOON_AZIMUTH, previs_root=previs_root)

    OCEAN_ORIGIN = Vector((cam_p1.x, cam_p1.y, 240.0))
    ocean = build_moonlit_ocean(
        center=(OCEAN_ORIGIN.x, OCEAN_ORIGIN.y, OCEAN_ORIGIN.z),
        azimuth_rad=MOON_AZIMUTH,
        start_frame=176,
        end_frame=f_end,
    )

    # Animate Moon emergence strictly AFTER Scene 2 solar disc vanishes at f=44 (f=48..76 -> ZERO Sun+Moon overlap!)
    render_window(moon["moon"], S03_F_MOON_START)
    render_window(moon["halo"], S03_F_MOON_START)
    set_keys(moon["visibility"], "default_value", ((S03_F_MOON_START, 0.0), (56, 0.14), (64, 0.42), (72, 0.84), (S03_F_11, 1.0), (f_end, 1.0)))
    set_keys(moon["emit_strength"], "default_value", ((S03_F_MOON_START, 0.22), (S03_F_11, 0.62), (S03_F_12, 0.56), (S03_F_13, 0.58), (f_end, 0.58)))
    set_keys(moon["halo_gain"], "default_value", ((S03_F_MOON_START, 0.0), (56, 0.04), (64, 0.16), (S03_F_11, 0.32), (S03_F_12, 0.32), (S03_F_13, 0.30), (f_end, 0.30)))

    # Delicate diagonal foreground silver cirrus drifting across lower moon limb during Frames 12-13
    render_window(cirrus["object"], 132)
    set_keys(cirrus["gain"], "default_value", ((132, 0.0), (164, 0.22), (S03_F_12, 0.28), (S03_F_13, 0.22), (f_end, 0.20)))
    loc_in = cirrus["mapping"].inputs["Location"]
    set_keys(loc_in, "default_value", ((132, (0.0, 0.0, 0.0)), (f_end, (0.20, 0.04, 0.0))))

    # Dark midnight-navy ocean with focused sparkling silver moonlight road & readable steel-indigo wave crests!
    set_keys(ocean["glint_light"].data, "energy", ((1, 0.0), (216, 0.0), (272, 1.25), (S03_F_13, 1.78), (f_end, 1.82)))
    set_keys(ocean["sky_fill"].data, "energy", ((1, 0.0), (216, 0.0), (272, 0.22), (S03_F_13, 0.34), (f_end, 0.36)))
    for side_l in ocean["side_fills"]:
        set_keys(side_l.data, "energy", ((1, 0.0), (216, 0.0), (272, 0.14), (S03_F_13, 0.20), (f_end, 0.21)))

    # 5. Continuous One-Camera Trajectory (f=0..1 exact S02 end -> f=76 F11 -> f=184 F12 -> f=316..336 F13)
    fwd_moon_horiz = Vector((math.sin(MOON_AZIMUTH), math.cos(MOON_AZIMUTH), 0.0)).normalized()

    # Anchor f=0 exact Scene 2 frame 635 camera state so Cycles motion blur at f=1 matches Scene 2 identically!
    cam.location = c_end["p0"]
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = c_end["q0"]
    cam.data.lens = c_end["l0"]
    cam.keyframe_insert("location", frame=0)
    cam.keyframe_insert("rotation_quaternion", frame=0)
    cam.data.keyframe_insert("lens", frame=0)

    for f in range(f0, f_end + 1):
        s2_frame = S02_END_FRAME + (f - 1)
        group_along = sum(runner_track(s2_frame, *h)[0] for h in PURSUIT_LAYOUT) / len(PURSUIT_LAYOUT)
        mammoth_along = runner_track(s2_frame, 0.0, 0.0)[0]
        mid_along = 0.5 * (mammoth_along + group_along)

        # Exact continuation of Scene 2's end rail
        p_track_x, p_track_y = track(group_along - 0.03, -10.2)
        p_s2_cont = stage(p_track_x, p_track_y, height(p_track_x, p_track_y) + 2.14)

        # Frame 11 (f=76) epic wide dusk composition:
        # Mammoth (az ~65 deg) sits LEFT (x ~27%), ALL 3 Hunters (az ~92..102 deg) run separated across
        # CENTER-RIGHT (x ~58..74%, rear hunter closest foreground right!), and Full Moon (az=106 deg)
        # gleams in the UPPER-RIGHT sky (x ~78%, y ~20%)!
        p11_x, p11_y = track(mid_along - 3.6, -12.0)
        p_f11 = stage(p11_x, p11_y, height(p11_x, p11_y) + 2.72)
        t_to_11 = smoothstep(1.0, float(S03_F_11), float(f))
        pos_savanna = p_s2_cont.lerp(p_f11, t_to_11)

        # Frame 12 (f=184) & Frame 13 (f=316..336) camera positions above the centered Ocean Modifier corridor
        t_to_12 = smoothstep(84.0, float(S03_F_12), float(f))
        t_12_to_13 = smoothstep(float(S03_F_12), float(S03_F_13), float(f))
        t_13_tail = smoothstep(float(S03_F_13), float(f_end), float(f))

        pos_f12 = OCEAN_ORIGIN + fwd_moon_horiz * 24.0 + Vector((0.0, 0.0, 26.0))
        pos_f13 = OCEAN_ORIGIN - fwd_moon_horiz * (12.0 + 6.0 * t_13_tail) + Vector((0.0, 0.0, 11.2 - 0.8 * t_13_tail))
        pos_night = pos_f12.lerp(pos_f13, t_12_to_13)

        cam_pos = pos_savanna.lerp(pos_night, t_to_12)
        if f == 1:
            cam_pos = cam_p1

        # Celestial elevation glides gently: 19.5 deg (f=1) -> 16.5 deg (F11) -> 10.5 deg (F12) -> 7.6 deg (F13)
        t_el_12 = smoothstep(float(S03_F_11), float(S03_F_12), float(f))
        moon_el = (
            19.5 * (1.0 - t_to_11)
            + 16.5 * t_to_11 * (1.0 - t_el_12)
            + 10.5 * t_el_12 * (1.0 - t_12_to_13)
            + 7.6 * t_12_to_13
        )
        moon_dir = _bearing_vec(MOON_AZIMUTH, moon_el)
        moon_pos = cam_pos + moon_dir * D_MOON
        moon["root"].location = moon_pos
        moon["root"].keyframe_insert("location", frame=f)

        for sock, val in zip(sky["moon_bearing_node"].inputs, moon_dir):
            sock.default_value = val
            sock.keyframe_insert("default_value", frame=f)

        # Smooth camera orientation with PAN-BEFORE-ZOOM (F11->F12) and WIDEN-BEFORE-PITCH (F12->F13)
        # so the Moon NEVER clips or crowds ANY screen edge across ALL 336 frames (>= 9% action-safe margin)!
        look_11_dir = _bearing_vec(math.radians(82.5), 4.0)
        q_f11 = look_11_dir.to_track_quat("-Z", "Y")
        q_f12 = moon_dir.to_track_quat("-Z", "Y")
        look_13_dir = _bearing_vec(MOON_AZIMUTH, 2.35 - 0.15 * t_13_tail)
        q_f13 = look_13_dir.to_track_quat("-Z", "Y")

        if f <= S03_F_11:
            q_cam = cam_q1.slerp(q_f11, t_to_11)
            lens = cam_l1 + (23.2 - cam_l1) * t_to_11
        elif f <= S03_F_12:
            # Pan dead-center onto Moon FIRST (f=76..136, 2.50s), then zoom telephoto smoothly (f=100..184, 3.50s)!
            t_pan = smoothstep(float(S03_F_11), float(S03_F_PAN_END), float(f))
            t_zoom = smoothstep(float(S03_F_ZOOM_START), float(S03_F_12), float(f)) ** 1.35
            q_cam = q_f11.slerp(q_f12, t_pan)
            lens = 23.2 + (138.0 - 23.2) * t_zoom
        else:
            # Widen focal length SLOWLY FIRST (f=188..292, 4.33s), then pitch gently down to ocean (f=212..316, 4.33s)!
            t_widen = smoothstep(float(S03_F_WIDEN_START), float(S03_F_WIDEN_END), float(f))
            t_pitch = smoothstep(float(S03_F_PITCH_START), float(S03_F_13), float(f))
            q_cam = q_f12.slerp(q_f13, t_pitch)
            lens = 138.0 + (45.0 - 138.0) * t_widen - 1.5 * t_13_tail
        if f == 1:
            q_cam = cam_q1

        cam.location = cam_pos
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = q_cam
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)

    # Mathematical Action-Safe Proof: verify Moon full disc (with +/- R_MOON limb) stays inside
    # action-safe bounds (>= 7% margin from every frame edge) across ALL frames f=56..f_end!
    min_margin = 1.0
    worst_frame = -1
    for f in range(S03_F_MOON_START + 8, f_end + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        cam_inv = cam.matrix_world.inverted()
        m_local = cam_inv @ moon["root"].matrix_world.translation
        depth = max(1e-3, -m_local.z)
        fl = float(cam.data.lens)
        half_w = (float(cam.data.sensor_width) * 0.5) / fl
        half_h = half_w * (9.0 / 16.0)
        ndc_x = (m_local.x / depth) / half_w  # -1..+1
        ndc_y = (m_local.y / depth) / half_h  # -1..+1
        rad_x = (R_MOON / depth) / half_w
        rad_y = (R_MOON / depth) / half_h
        margin = min(1.0 - (abs(ndc_x) + rad_x), 1.0 - (abs(ndc_y) + rad_y)) * 0.5
        if margin < min_margin:
            min_margin = margin
            worst_frame = f
    print(f"[S03 ACTION-SAFE] Moon min_edge_margin={min_margin*100:.2f}% at f={worst_frame} (target >= 7.0%)", flush=True)

    # Exact Scene 2 shutter at f=1 (0.145), cleaner crisp shutter for Full Moon & Ocean
    set_keys(scene.render, "motion_blur_shutter", ((0, 0.145), (1, 0.145), (S03_F_11, 0.11), (S03_SAVANNA_HIDE_FRAME, 0.04), (S03_F_12, 0.02), (f_end, 0.04)))

    # Record exact Scene 3 end-state camera metadata (for Scene 4 Frame 14 triple-window handoff)
    scene.frame_set(f_end)
    bpy.context.view_layer.update()
    end_meta = {
        "scene_id": "s03_hunt_moon_sea",
        "end_frame": f_end,
        "camera_location": [round(c, 4) for c in cam.location],
        "camera_rotation_quat_wxyz": [round(c, 6) for c in cam.rotation_quaternion],
        "camera_lens_mm": round(float(cam.data.lens), 3),
        "camera_sensor_width_mm": round(float(cam.data.sensor_width), 3),
        "moon_azimuth_deg": round(math.degrees(MOON_AZIMUTH), 3),
        "moon_elevation_deg": 7.6,
        "moon_angular_diameter_deg": 5.4,
        "ocean_level_z": float(OCEAN_ORIGIN.z),
    }
    print("[S03 ENDPOINT]", json.dumps(end_meta), flush=True)

    scene.frame_set(1)
    return {"camera": cam, "moon": moon, "ocean": ocean, "endpoint": end_meta}
