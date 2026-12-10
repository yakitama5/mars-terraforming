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
import os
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
    paper_aging_color,
    paper_tint_rgb,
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
# f=332 overlay paper: qa_v40_2 constant (0.64, 0.40, 0.17) x the shared BP_PAPER_TINT (paper_tint_rgb) x the shared UV aging. The per-channel
# trim (1.10, 1.065, 1.045) was calibrated on Colab (qa_v40_3 trial) so the emissive overlay equals the lit 3D sheet at f=331 (paper medians within 1 level),
# and the additive "lift" of qa_v40_2 (0.012, 0.006, 0.0018), which floated the ink to luma 0.159 against the 3D sheet's 0.062, is gone:
# f=331 -> f=332 SSIM 0.9785 -> 0.9900 (review.md 11-3).
S04_OVERLAY_PAPER_TRIM = (1.10, 1.065, 1.045)
S04_OVERLAY_PAPER_BASE = (0.64 * S04_OVERLAY_PAPER_TRIM[0], 0.40 * S04_OVERLAY_PAPER_TRIM[1], 0.17 * S04_OVERLAY_PAPER_TRIM[2])
S04_OVERLAY_LIFT = (0.0, 0.0, 0.0, 1.0)
S04_F_MAT_END = 382 # 15.88s: Organic 2.08s two-stage dawn-bloom & ink-to-structure materialization complete
S04_F_18 = 404      # 16.79s: Sunrise coastal cape & Saturn V hero hold (Frame 18)
S04_F_END = SCENE_BY_ID["s04_workshop_to_pad"].num_frames  # 432 frames (18.0s)

# F14 framing for the "elbow on the desk" chin-rest (qa_v40_2): the pose (root dz -0.085 + forward lean, s04_von_braun_v40) lowers
# the head by ~12 cm and moves it ~13 cm toward the window, so the arrival aim is turned ~3 deg toward the shelf side. The re-aim is
# blended in only AFTER frame 16 (weight 0 up to f=16, smoothstep to 1 at f=92): the Scene 3 -> Scene 4 connection (f=1..16)
# is exactly the previous rail. Position, lens and the F15 / F16 / F17 / F18 keys are untouched.
F14_AIM_SHIFT = (-0.13, 0.0, 0.0)   # Workshop-local metres added to the F14 aim target (+X = engineer side, +Y = window)
F14_REAIM_START = 16


# Scene 3 hero-ocean frame (see s03_moon_ocean.build_moonlit_ocean): local +Y = moon bearing, local X = screen right; the Scene 3
# camera sits at local (x_center_offset, 65 - 18) = (427.5, 47) and 250.4 - 240.0 = 10.4 m above the sea plane.
S04_SEA_CAM_X = 427.5
S04_SEA_CAM_Y = 47.0
S04_SEA_CAM_H = 10.4
# Night-sea material design values (user spec 2026-12-09): deep navy #020818, roughness 0.032, Fresnel IOR 1.333
S04_SEA_BASE_LINEAR = (0.00061, 0.00242, 0.00913, 1.0)  # sRGB #020818 -> scene-linear
S04_SEA_ROUGHNESS = 0.032


def _install_night_sea_geometry(ocean_obj: Any, oc_mod: Any, *, f_seam: int = 16, f_full: int = 72, f_switch: int = S04_F_SWITCH) -> Any:
    """Scene-4-only calm night-sea wave field, cross-faded in over the Scene 3 swell (zero pops).

    A second Ocean modifier (geometry_mode=DISPLACE) rides on the Scene 3 grid with the user's night-sea settings:
    Resolution 14, Spatial Size 52 m, Wind 7 m/s, Alignment 0.72, Smallest Wave 0.012 m, Choppiness 0.85.
    The Scene 3 modifier (Resolution 12 / 95 m / wind 15) keeps its field untouched and is faded out by amplitude
    (wave_scale / choppiness are animatable; resolution / spatial_size / wind are not, so they can never jump).
    f <= f_seam: pure Scene 3 sea; f_seam..f_full: smooth hand-over; f >= f_full: Scene 4 night sea only.
    """
    night = ocean_obj.modifiers.new(name="OceanNight", type="OCEAN")
    night.geometry_mode = "DISPLACE"
    night.resolution = 14
    night.viewport_resolution = 6
    night.spatial_size = 52
    night.wind_velocity = 7.0
    night.wave_alignment = 0.72
    night.wave_direction = oc_mod.wave_direction
    night.wave_scale_min = 0.012
    night.damping = 0.40
    night.depth = 200.0
    night.random_seed = 11
    night.use_foam = False
    night.use_normals = False
    keys_a = {"wave_scale": (1.15, 0.0), "choppiness": (1.65, 0.0)}
    keys_b = {"wave_scale": (0.0, 0.40), "choppiness": (0.0, 0.85)}
    for owner, table in ((oc_mod, keys_a), (night, keys_b)):
        for prop, (v0, v1) in table.items():
            for kf_f, v in ((1, v0), (f_seam, v0), (f_full, v1), (f_switch, v1)):
                setattr(owner, prop, v)
                owner.keyframe_insert(prop, frame=kf_f)
    # same clock as the Scene 3 modifier so both fields advect together
    for kf_f in (1, f_switch):
        bpy.context.scene.frame_set(kf_f)
        night.time = oc_mod.time
        night.keyframe_insert("time", frame=kf_f)
    return night


def _install_night_sea_shader(mat: Any, *, f_seam: int = 16, f_full: int = 72) -> None:
    """Scene-4-only window-sea shader (F14/F15). Scene 3 look is kept for f<=f_seam, then blended to f_full.

    Layers: (1) 3 horizontal micro-ripple normal layers in sea-local space (physical, visible in the near field);
    (2) a stylised silver glitter field built in ANGLE space (x = tan(bearing off the moon), y = depression angle below the
    horizon) so the lines keep a ~2-6 px spacing all the way to the horizon instead of collapsing into sub-pixel noise;
    it is independent of the camera orientation and is weighted into a moon road that widens toward the viewer.
    Deep navy #020818, Roughness 0.032, Fresnel IOR 1.333, no clear coat.
    """
    nt = mat.node_tree
    old_bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    haze_mix = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
    if old_bsdf is None or haze_mix is None:
        return
    cam_dist = nt.nodes.new("ShaderNodeCameraData").outputs["View Distance"]
    dist_t = map_texture(nt, cam_dist, 90.0, 900.0)
    tc = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc, sep.inputs["Vector"])
    ox, oy = sep.outputs["X"], sep.outputs["Y"]

    def layer(sx: float, sy: float, sz: float, detail: float, rough: float) -> Any:
        m = nt.nodes.new("ShaderNodeVectorMath")
        m.operation = "MULTIPLY"
        m.inputs[1].default_value = (sx, sy, sz)
        nt.links.new(tc, m.inputs[0])
        return noise_texture(nt, m.outputs["Vector"], 1.0, detail, rough).outputs["Fac"]

    # (1) three horizontal micro-ripple layers (long crests along screen-X, short wavelength toward the horizon)
    rip_a = layer(0.060, 0.42, 0.20, 4.0, 0.58)   # ~2.4 m along the view axis
    rip_b = layer(0.30, 1.90, 0.60, 4.0, 0.60)    # ~0.5 m
    rip_c = layer(1.10, 7.50, 2.20, 3.0, 0.60)    # ~0.13 m
    w_b = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", dist_t, 0.45))
    w_c = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", dist_t, 0.80))
    height = math_node(
        nt, "ADD", math_node(nt, "MULTIPLY", rip_a, 0.50),
        math_node(nt, "ADD", math_node(nt, "MULTIPLY", rip_b, math_node(nt, "MULTIPLY", w_b, 0.36)), math_node(nt, "MULTIPLY", rip_c, math_node(nt, "MULTIPLY", w_c, 0.22))),
    )
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.30
    nt.links.new(height, bump.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b2.inputs["Base Color"].default_value = S04_SEA_BASE_LINEAR
    b2.inputs["IOR"].default_value = 1.333
    b2.inputs["Specular IOR Level"].default_value = 0.5
    b2.inputs["Roughness"].default_value = S04_SEA_ROUGHNESS
    if "Coat Weight" in b2.inputs:
        b2.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(bump.outputs["Normal"], b2.inputs["Normal"])

    # (2) angle-space silver ripple field + moon road.
    #     Rows of fine horizontal crests are laid out in a perspective-compressed row coordinate v = sqrt(depression angle):
    #     ~2 px spacing just under the horizon growing to ~6 px at the window sill; every row gets its own random dash pattern.
    dy = math_node(nt, "MAXIMUM", math_node(nt, "SUBTRACT", oy, S04_SEA_CAM_Y), 8.0)
    q = math_node(nt, "DIVIDE", math_node(nt, "SUBTRACT", ox, S04_SEA_CAM_X), dy)
    th = math_node(nt, "DIVIDE", S04_SEA_CAM_H, dy)  # depression angle below the horizon (rad)
    row_v = math_node(nt, "POWER", th, 0.5)
    clock = nt.nodes.new("ShaderNodeValue")
    set_keys(clock.outputs[0], "default_value", ((1, 0.0), (S04_F_SWITCH, 5.0)))

    def noise_xyz(x: Any, y: Any, z: Any, detail: float = 2.0, rough: float = 0.5) -> Any:
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        for sock, val in zip(("X", "Y", "Z"), (x, y, z)):
            if isinstance(val, (int, float)):
                comb.inputs[sock].default_value = float(val)
            else:
                nt.links.new(val, comb.inputs[sock])
        return noise_texture(nt, comb.outputs["Vector"], 1.0, detail, rough).outputs["Fac"]

    def ripple_rows(n_rows: float, wob_q: float, wob_amp: float, dash_q: float, seed: float, crest: tuple[float, float], dash_thr: tuple[float, float]) -> Any:
        wob = noise_xyz(math_node(nt, "MULTIPLY", q, wob_q), math_node(nt, "MULTIPLY", row_v, n_rows * 0.04), seed, 2.0, 0.5)
        phase = math_node(nt, "ADD", math_node(nt, "MULTIPLY", row_v, n_rows), math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", wob, 0.5), wob_amp))
        row_id = math_node(nt, "FLOOR", phase, 0.0)
        wave = math_node(nt, "SINE", math_node(nt, "MULTIPLY", phase, 2.0 * math.pi), 0.0)
        crest_w = map_texture(nt, math_node(nt, "ADD", math_node(nt, "MULTIPLY", wave, 0.5), 0.5), crest[0], crest[1])
        z_row = math_node(nt, "ADD", math_node(nt, "MULTIPLY", row_id, 3.7), math_node(nt, "ADD", math_node(nt, "MULTIPLY", clock.outputs[0], 0.7), seed))
        dash_w = map_texture(nt, noise_xyz(math_node(nt, "MULTIPLY", q, dash_q), 0.0, z_row, 2.0, 0.5), dash_thr[0], dash_thr[1])
        return math_node(nt, "MULTIPLY", crest_w, dash_w)

    # thin crest lines (narrow sine peak), long dashes (low q frequency) and only a gentle row wobble -> fine horizontal silver
    # threads on dark navy instead of patchy glass
    rows_a = ripple_rows(34.0, 3.0, 0.50, 12.0, 3.1, (0.74, 0.97), (0.44, 0.58))    # long swell lines (~12 px at the sill)
    rows_b = ripple_rows(62.0, 4.5, 0.60, 20.0, 7.3, (0.78, 0.98), (0.46, 0.60))    # ~7 px chop lines
    rows_c = ripple_rows(104.0, 6.0, 0.70, 32.0, 11.9, (0.82, 0.99), (0.47, 0.61))  # fine silver sparkle dashes
    ripple = math_node(
        nt, "MINIMUM",
        math_node(nt, "ADD", math_node(nt, "MULTIPLY", rows_a, 0.70), math_node(nt, "ADD", math_node(nt, "MULTIPLY", rows_b, 0.85), math_node(nt, "MULTIPLY", rows_c, 0.70))),
        1.0,
    )
    sig_q = math_node(nt, "ADD", 0.012, math_node(nt, "MULTIPLY", th, 0.34))
    qs = math_node(nt, "DIVIDE", q, sig_q)
    road = math_node(nt, "EXPONENT", math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", qs, qs), -1.0), 0.0)
    qs_w = math_node(nt, "DIVIDE", qs, 2.8)
    road_wide = math_node(nt, "EXPONENT", math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", qs_w, qs_w), -1.0), 0.0)
    alias_fade = map_texture(nt, th, 0.0030, 0.0120)  # rows fade into a smooth haze before they turn sub-pixel at the horizon
    amp = math_node(nt, "ADD", 0.075, math_node(nt, "ADD", math_node(nt, "MULTIPLY", road_wide, 0.34), math_node(nt, "MULTIPLY", road, 1.25)))
    glint_w = math_node(nt, "MINIMUM", math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", ripple, alias_fade), amp), 1.0)
    navy_glow = (0.0035, 0.0125, 0.045, 1.0)
    silver = mix_colors(nt, "MIX", road, (0.50, 0.66, 0.98, 1.0), (0.86, 0.92, 1.0, 1.0))
    # swell shading: Fresnel on the wave normal (geometric ocean slopes + micro bump) lifts the grazing faces of the swell to a mid navy,
    # so the water reads as rolling forms between the silver dashes instead of flat black (storyboard F14 sea: mid navy base, lum ~0.09)
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.333
    nt.links.new(bump.outputs["Normal"], fres.inputs["Normal"])
    if "Emission Color" in b2.inputs:
        nt.links.new(mix_colors(nt, "MIX", glint_w, navy_glow, silver), b2.inputs["Emission Color"])
        nt.links.new(
            math_node(nt, "ADD", 0.10, math_node(nt, "ADD", math_node(nt, "MULTIPLY", fres.outputs["Fac"], 0.95), math_node(nt, "MULTIPLY", glint_w, 3.0))),
            b2.inputs["Emission Strength"],
        )

    blend = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(old_bsdf.outputs["BSDF"], blend.inputs[1])
    nt.links.new(b2.outputs["BSDF"], blend.inputs[2])
    nt.links.new(blend.outputs["Shader"], haze_mix.inputs[1])
    set_keys(blend.inputs["Fac"], "default_value", ((1, 0.0), (f_seam, 0.0), (f_full, 1.0), (432, 1.0)))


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
    # Two cirrus looks on the SAME noise field (so streak positions never move, only their strength changes):
    #   "s03" = Scene 3's current lighter/softer painterly cirrus (what the last Scene 3 frame really shows) -> f <= 16 hand-over;
    #   "s04" = the bolder storyboard-F14 window cirrus (the praised F14/F15 look) -> f >= 72.
    # S04_Cirrus_Blend (keyed in build_scene: 0 for f<=16, 1 for f>=72) cross-fades the two so the Scene 3 -> Scene 4 seam is
    # continuous (the bold look alone dropped the seam SSIM to 0.82) without touching a single pixel of the later F14+ sky.
    def _cirrus_look(a1: float, a2: float, b1: float, b2: float, z1: tuple[float, float], z2: tuple[float, float],
                     light0: float, light_gain: float, tint: tuple[float, float, float]) -> tuple[Any, Any]:
        wisp = math_node(tree, "MULTIPLY", map_texture(tree, n_cir1.outputs["Fac"], a1, a2),
                         map_texture(tree, n_cir2.outputs["Fac"], b1, b2))
        above = math_node(tree, "MULTIPLY", map_texture(tree, zenith, z1[0], z1[1]),
                          math_node(tree, "SUBTRACT", 1.0, map_texture(tree, zenith, z2[0], z2[1])))
        dens = math_node(tree, "MULTIPLY", wisp, above)
        light = math_node(tree, "ADD", light0, math_node(tree, "MULTIPLY", moon_scatter, light_gain))
        return dens, vector_node(tree, "SCALE", tint, math_node(tree, "MULTIPLY", dens, light))

    dens_s03, contrib_s03 = _cirrus_look(0.52, 0.84, 0.36, 0.80, (0.025, 0.11), (0.45, 0.78), 0.14, 1.35, (0.14, 0.23, 0.40))
    dens_s04, contrib_s04 = _cirrus_look(0.44, 0.78, 0.30, 0.76, (0.020, 0.10), (0.48, 0.80), 0.24, 1.85, (0.20, 0.32, 0.54))
    cirrus_blend = tree.nodes.new("ShaderNodeValue")
    cirrus_blend.label = "S04_Cirrus_Blend"
    cirrus_blend.outputs[0].default_value = 1.0
    cir_density = math_node(tree, "ADD", dens_s03, math_node(tree, "MULTIPLY", math_node(tree, "SUBTRACT", dens_s04, dens_s03), cirrus_blend.outputs[0]))
    cir_contrib = mix_colors(tree, "MIX", cirrus_blend.outputs[0], contrib_s03, contrib_s04)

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

    # ==================== PHASE 2: STORYBOARD FRAME 18 GOLDEN SUNRISE SKY ====================
    # Frame 18 camera faces +Y, right is +X, up is +Z!
    sep_ray = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(sky_ray, sep_ray.inputs["Vector"])
    rx = sep_ray.outputs["X"]
    ry = sep_ray.outputs["Y"]
    rz = sep_ray.outputs["Z"]

    # Continuous smooth Rayleigh/Mie sunrise sky gradient: crisp deep morning royal blue aloft + warm golden dawn horizon!
    dawn_z = map_texture(tree, rz, -0.01, 0.56)
    dawn_base = ramp_texture(tree, dawn_z, (
        (0.00, (1.24, 0.52, 0.16)),    # crisp warm golden horizon
        (0.08, (0.58, 0.38, 0.28)),    # smooth atmospheric apricot-to-cerulean transition (ZERO hard step!)
        (0.20, (0.08, 0.25, 0.66)),    # vivid morning cerulean blue
        (0.46, (0.012, 0.10, 0.48)),   # deep royal cobalt blue (matches Storyboard F18!)
        (1.00, (0.003, 0.026, 0.22)),  # deep morning zenith blue
    ), "B_SPLINE")

    # Radiant upper-right sunrise burst & subtle diagonal sun-rays (matching Storyboard F18!)
    sun_dir = Vector((0.62, 0.68, 0.38)).normalized()
    dist_sun = vector_node(tree, "DISTANCE", sky_ray, tuple(sun_dir))
    sun_halo_wide = math_node(tree, "EXPONENT", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", dist_sun, dist_sun), -10.5), 0.0)
    sun_halo_core = math_node(tree, "EXPONENT", math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", dist_sun, dist_sun), -42.0), 0.0)
    right_low = math_node(tree, "MULTIPLY", map_texture(tree, rx, 0.08, 0.72),
                          math_node(tree, "SUBTRACT", 1.0, map_texture(tree, rz, 0.04, 0.30)))

    dawn_col = mix_colors(tree, "ADD", 1.0, dawn_base, vector_node(tree, "SCALE", (0.58, 0.26, 0.08), math_node(tree, "MULTIPLY", right_low, 0.52)))
    dawn_col = mix_colors(tree, "ADD", 1.0, dawn_col, vector_node(tree, "SCALE", (1.35, 0.68, 0.22), math_node(tree, "MULTIPLY", sun_halo_wide, 0.85)))
    dawn_col = mix_colors(tree, "ADD", 1.0, dawn_col, vector_node(tree, "SCALE", (4.2, 2.3, 0.88), math_node(tree, "MULTIPLY", sun_halo_core, 1.65)))

    # Photorealistic perspective-projected backlit sunrise clouds + wispy high cirrus (matching Storyboard F18!)
    z_persp = math_node(tree, "ADD", math_node(tree, "MAXIMUM", rz, 0.018), 0.14)
    cu = math_node(tree, "DIVIDE", rx, z_persp)
    cv = math_node(tree, "DIVIDE", ry, z_persp)

    # Diagonal wind-swept coordinates for Layer 1: dramatic self-shadowed golden-lit stratocumulus streets across sky!
    u_rot = math_node(tree, "ADD", math_node(tree, "MULTIPLY", cu, 0.62), math_node(tree, "MULTIPLY", cv, 0.32))
    v_rot = math_node(tree, "SUBTRACT", math_node(tree, "MULTIPLY", cv, 0.52), math_node(tree, "MULTIPLY", cu, 0.26))
    c_pos0 = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(u_rot, c_pos0.inputs["X"])
    tree.links.new(v_rot, c_pos0.inputs["Y"])
    tree.links.new(math_node(tree, "MULTIPLY", rz, 1.2), c_pos0.inputs["Z"])

    # Sun-offset sample (shifted toward upper-right sunrise sun) for crisp 3D backlit silver/gold lining + cool cloud shadow!
    c_pos_sun = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(math_node(tree, "ADD", u_rot, 0.19), c_pos_sun.inputs["X"])
    tree.links.new(math_node(tree, "ADD", v_rot, 0.08), c_pos_sun.inputs["Y"])
    tree.links.new(math_node(tree, "MULTIPLY", rz, 1.2), c_pos_sun.inputs["Z"])

    n_cum0 = noise_texture(tree, c_pos0.outputs["Vector"], 0.95, 9.0, 0.68)
    n_cum0.inputs["Distortion"].default_value = 0.62
    n_cum_hi = noise_texture(tree, c_pos0.outputs["Vector"], 3.2, 6.0, 0.68)
    n_cum_sun = noise_texture(tree, c_pos_sun.outputs["Vector"], 0.95, 7.0, 0.66)
    n_cum_sun.inputs["Distortion"].default_value = 0.62

    raw_d0 = math_node(tree, "ADD", math_node(tree, "MULTIPLY", n_cum0.outputs["Fac"], 0.72), math_node(tree, "MULTIPLY", n_cum_hi.outputs["Fac"], 0.28))
    # Lower-sky backlit golden-apricot sunrise cloud streets (fills y300-520 with rich volumetric texture — ZERO flat peach band!)
    cum_band = math_node(
        tree, "MULTIPLY",
        map_texture(tree, rz, 0.008, 0.042),
        math_node(tree, "SUBTRACT", 1.0, map_texture(tree, rz, 0.26, 0.48)),
    )
    cum_alpha = math_node(tree, "MULTIPLY", map_texture(tree, raw_d0, 0.44, 0.72), math_node(tree, "MULTIPLY", cum_band, 0.86))

    # Rich backlit sunrise cloud shading: glowing golden-amber undersides & rims + atmospheric periwinkle cloud cores!
    sun_edge = map_texture(tree, math_node(tree, "SUBTRACT", n_cum0.outputs["Fac"], n_cum_sun.outputs["Fac"]), -0.10, 0.13)
    low_rim = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, rz, 0.04, 0.26))
    lit_fac = map_texture(
        tree,
        math_node(tree, "ADD", math_node(tree, "MULTIPLY", sun_edge, 0.65), math_node(tree, "MULTIPLY", math_node(tree, "MAXIMUM", low_rim, math_node(tree, "MAXIMUM", right_low, sun_halo_wide)), 0.56)),
        0.12, 0.88,
    )
    cum_col = mix_colors(tree, "MIX", lit_fac, (0.18, 0.28, 0.54, 1.0), (1.68, 0.82, 0.28, 1.0))
    cum_col = mix_colors(tree, "MIX", math_node(tree, "MULTIPLY", sun_halo_wide, lit_fac), cum_col, (2.10, 1.38, 0.68, 1.0))
    dawn_with_cum = mix_colors(tree, "MIX", cum_alpha, dawn_col, cum_col)

    # Layer 2: Sweeping backlit golden-white high-altitude cirrus fanning dramatically across upper blue sky!
    c_pos1 = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(math_node(tree, "MULTIPLY", cu, 0.48), c_pos1.inputs["X"])
    tree.links.new(math_node(tree, "MULTIPLY", cv, 0.24), c_pos1.inputs["Y"])
    tree.links.new(math_node(tree, "MULTIPLY", rz, 2.0), c_pos1.inputs["Z"])
    cn1 = noise_texture(tree, c_pos1.outputs["Vector"], 1.75, 8.0, 0.68)
    cn1.inputs["Distortion"].default_value = 1.05
    cir_band = math_node(
        tree, "MULTIPLY",
        map_texture(tree, rz, 0.08, 0.18),
        math_node(tree, "SUBTRACT", 1.0, map_texture(tree, rz, 0.46, 0.72)),
    )
    cir_alpha = math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", map_texture(tree, cn1.outputs["Fac"], 0.48, 0.76), cir_band), 0.62)
    cir_col = mix_colors(tree, "MIX", math_node(tree, "MAXIMUM", right_low, sun_halo_wide), (1.10, 0.88, 0.76, 1.0), (1.78, 1.12, 0.52, 1.0))
    dawn_final = mix_colors(tree, "MIX", cir_alpha, dawn_with_cum, cir_col)

    bg_dawn_cam = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(dawn_final, bg_dawn_cam.inputs["Color"])
    bg_dawn_cam.inputs["Strength"].default_value = 1.0

    # Let sunrise sky, glowing sun disc & apricot-rimmed clouds reflect crisply onto the physical F18 Atlantic Ocean!
    bg_dawn_glossy = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(dawn_final, bg_dawn_glossy.inputs["Color"])
    bg_dawn_glossy.inputs["Strength"].default_value = 0.88

    bg_dawn_amb = tree.nodes.new("ShaderNodeBackground")
    bg_dawn_amb.inputs["Color"].default_value = (0.06, 0.15, 0.44, 1.0)
    bg_dawn_amb.inputs["Strength"].default_value = 0.24

    dawn_non_cam = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(is_glossy, dawn_non_cam.inputs[0])
    tree.links.new(bg_dawn_amb.outputs["Background"], dawn_non_cam.inputs[1])
    tree.links.new(bg_dawn_glossy.outputs["Background"], dawn_non_cam.inputs[2])

    dawn_shader = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(is_cam, dawn_shader.inputs[0])
    tree.links.new(dawn_non_cam.outputs["Shader"], dawn_shader.inputs[1])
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

    return {"dawn_mode": dawn_mode.outputs[0], "cirrus_blend": cirrus_blend.outputs[0]}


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
    gamma_ov.inputs["Gamma"].default_value = 1.85
    nt.links.new(bp_col, gamma_ov.inputs["Color"])
    bc_ov = nt.nodes.new("ShaderNodeBrightContrast")
    bc_ov.name = "OV_BC"   # (OV_* node names: s04_stills_qa.py look-dev variants, S04_QA_LOOK)
    bc_ov.inputs["Bright"].default_value = -0.05
    bc_ov.inputs["Contrast"].default_value = 0.22
    nt.links.new(gamma_ov.outputs["Color"], bc_ov.inputs["Color"])
    # qa_v40_3: the same duller / aged paper as the 3D sheet (BP_PAPER_TINT + the UV-space mottling of paper_aging_color) so f=331 -> f=332 stays a match cut;
    # S04_OVERLAY_PAPER_TRIM is the per-channel trim that makes the emissive overlay equal the lit 3D sheet (calibrated with the Colab trials).
    warm = mix_colors(nt, "MULTIPLY", 1.0, bc_ov.outputs["Color"], paper_tint_rgb(S04_OVERLAY_PAPER_BASE))
    warm.node.name = "OV_TINT"
    warm = mix_colors(nt, "MULTIPLY", 1.0, warm, paper_aging_color(nt, uv))
    warm_lifted = mix_colors(nt, "ADD", 1.0, warm, S04_OVERLAY_LIFT)
    warm_lifted.node.name = "OV_LIFT"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    ur_grad = math_node(nt, "POWER", math_node(nt, "MULTIPLY", map_texture(nt, sep.outputs["X"], 0.40, 1.0),
                                               map_texture(nt, sep.outputs["Y"], 0.40, 1.0)), 1.65)
    grad_vec = vector_node(nt, "SCALE", (0.30, 0.19, 0.09), ur_grad)
    grad_vec.node.name = "OV_GRAD"
    paper_base = mix_colors(nt, "ADD", 1.0, warm_lifted, grad_vec)

    # Fine fibrous cotton drafting paper grain melt (NO blotchy cloud overlay or premature bottom ground leak at f=344!)
    n_dis = noise_texture(nt, uv, 36.0, 8.0, 0.74)
    n_fine = noise_texture(nt, uv, 140.0, 6.0, 0.78)
    dx_axis = math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", sep.outputs["X"], BP_ROCKET_AXIS_X_NORM), 0.0)
    fiber_pattern = math_node(
        nt, "ADD",
        math_node(nt, "MULTIPLY", n_dis.outputs["Fac"], 0.32),
        math_node(nt, "MULTIPLY", n_fine.outputs["Fac"], 0.20),
    )
    # Dissolve slightly faster in upper sky (high Y) than lower ground so bottom paper melts gracefully after sky!
    sky_first = math_node(nt, "MULTIPLY", sep.outputs["Y"], 0.24)
    wave_pos = math_node(
        nt, "ADD",
        math_node(nt, "ADD", math_node(nt, "MULTIPLY", dx_axis, 0.26), sky_first),
        fiber_pattern,
    )

    prog = nt.nodes.new("ShaderNodeValue")
    prog.label = "Materialize_Progress"
    prog.outputs[0].default_value = 0.0  # 0.0 = 100% blueprint paper, 1.0 = 100% real sunrise launchpad

    # Clean, dust-free 4-stage blueprint-to-3D materialization:
    #   f=344 (prog=0.30): upper/outer fibrous paper peels smoothly revealing sunrise sky while rocket drawing stays solid
    #   f=351 (prog=0.54): ZERO background ghosts or dusty pad smudge; ONLY crisp Saturn V ink contours morph cleanly into 3D aluminum
    #   f=358 (prog=0.84): crisp 96%+ materialized 3D Saturn V & launchpad (ZERO semi-transparent ghost rocket!)
    edge = math_node(nt, "SUBTRACT", math_node(nt, "SUBTRACT", 1.12, wave_pos), math_node(nt, "MULTIPLY", prog.outputs[0], 2.05))
    paper_alpha = map_texture(nt, edge, 0.0, 0.34)
    frontier = math_node(nt, "MULTIPLY", paper_alpha, math_node(nt, "SUBTRACT", 1.0, paper_alpha))
    paper_lit = mix_colors(nt, "ADD", 1.0, paper_base, vector_node(nt, "SCALE", (0.45, 0.26, 0.08), math_node(nt, "MULTIPLY", frontier, 1.0)))

    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(bp_col, rgb2bw.inputs["Color"])
    ink_mask = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, rgb2bw.outputs["Val"], 0.28, 0.68))
    y_in_rocket = math_node(
        nt, "MULTIPLY",
        map_texture(nt, sep.outputs["Y"], 0.145, 0.165),
        math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep.outputs["Y"], 0.905, 0.930)),
    )
    rocket_zone = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, map_texture(nt, dx_axis, 0.030, 0.044)), y_in_rocket)
    # Outer cross-sections & text clear cleanly by prog=0.38 (ZERO floating diagram ghosts in sky at f=351!)
    ink_fade_outer = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, prog.outputs[0], 0.18, 0.38))
    # Rocket ink lines stay crisp through f=351 and finish dissolving briskly by f=358 (ZERO prolonged ghosting!)
    ink_fade_rocket = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, prog.outputs[0], 0.50, 0.80))
    ink_fade = math_node(nt, "ADD",
                         math_node(nt, "MULTIPLY", ink_fade_outer, math_node(nt, "SUBTRACT", 1.0, rocket_zone)),
                         math_node(nt, "MULTIPLY", ink_fade_rocket, rocket_zone))
    ink_glow_col = mix_colors(nt, "MIX", math_node(nt, "MULTIPLY", ink_mask, map_texture(nt, prog.outputs[0], 0.34, 0.62)),
                              paper_lit, (0.36, 0.22, 0.08, 1.0))
    ink_alpha = math_node(nt, "MULTIPLY", ink_mask, ink_fade)
    final_alpha = math_node(nt, "MAXIMUM", paper_alpha, math_node(nt, "MULTIPLY", ink_alpha, 0.96))

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.name = "OV_EMIT"
    nt.links.new(ink_glow_col, emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 3.18

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(final_alpha, mix.inputs[0])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    ov.data.materials.append(mat)

    set_keys(ov, "hide_render", ((1, True), (f_switch - 1, True), (f_switch, False), (f_mat_end, False), (f_mat_end + 1, True), (f_end, True)))
    set_keys(prog.outputs[0], "default_value", (
        (1, 0.0), (f_switch, 0.0), (f_switch + 12, 0.30), (f_switch + 19, 0.56), (f_switch + 26, 0.86), (f_mat_end, 1.0), (f_end, 1.0),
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
    scene.cycles.sample_clamp_direct = 7.0
    scene.cycles.sample_clamp_indirect = 2.5
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.08
    # Match Scene 3's exact exposure (+0.12 inherited from Scene 1/2/3) at f=1, easing gently to 0.0 by f=72!
    set_keys(scene.view_settings, "exposure", ((1, 0.12), (16, 0.12), (72, 0.0), (f_end, 0.0)))

    # 1. Dual-phase world shader (exact Scene 3 midnight -> Frame 18 sunrise)
    world_info = _build_s04_world(scene)
    set_keys(world_info["dawn_mode"], "default_value", (
        (1, 0.0), (S04_F_SWITCH - 1, 0.0), (S04_F_SWITCH, 1.0), (f_end, 1.0),
    ))
    # Scene 3's real (lighter) cirrus through the f=1..16 hand-over, the bolder F14 window cirrus from f=72 (same ramp as the sea)
    set_keys(world_info["cirrus_blend"], "default_value", ((1, 0.0), (16, 0.0), (72, 1.0), (f_end, 1.0)))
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
    # Night-sea look (v40 pass): the Scene 3 swell is cross-faded (f=16..72) into the calm Scene-4 wave field by a second
    # Ocean modifier (see _install_night_sea_geometry); the Scene 3 modifier keeps resolution 12 / spatial_size 95 / wind 15.
    _install_night_sea_geometry(ocean["ocean"], oc_mod, f_seam=16, f_full=72)

    # Sharp full-moon "sun" (0.40 deg, strength 10) only on the water; diffuse sky/side fills pulled right down.
    # f<=16 glint = Scene 3's real end value (1.82; the old 1.56 left the hand-over sea 9 % too dark once the cirrus reflection matched).
    set_keys(ocean["glint_light"].data, "energy", ((1, 1.82), (16, 1.82), (72, 7.5), (f_end, 7.5)))
    set_keys(ocean["glint_light"].data, "angle", ((1, math.radians(1.55)), (16, math.radians(1.55)), (72, math.radians(0.40)), (f_end, math.radians(0.40))))
    set_keys(ocean["sky_fill"].data, "energy", ((1, 0.36), (16, 0.36), (72, 0.10), (f_end, 0.10)))
    for sl in ocean["side_fills"]:
        set_keys(sl.data, "energy", ((1, 0.21), (16, 0.21), (72, 0.05), (f_end, 0.05)))
    oc_mat = ocean["ocean"].data.materials[0] if ocean["ocean"].data.materials else None
    if oc_mat and oc_mat.use_nodes:
        for nd in oc_mat.node_tree.nodes:
            if nd.type == "BUMP":
                set_keys(nd.inputs["Strength"], "default_value", ((1, 0.72), (24, 0.72), (72, 1.15), (S04_F_SWITCH, 1.15)))
            elif nd.type == "BSDF_PRINCIPLED":
                if "Coat Weight" in nd.inputs:
                    set_keys(nd.inputs["Coat Weight"], "default_value", ((1, 0.42), (24, 0.42), (72, 0.50), (S04_F_SWITCH, 0.50)))
                if "Coat Roughness" in nd.inputs:
                    set_keys(nd.inputs["Coat Roughness"], "default_value", ((1, 0.045), (24, 0.045), (72, 0.052), (S04_F_SWITCH, 0.052)))

    if oc_mat and oc_mat.use_nodes:
        _install_night_sea_shader(oc_mat, f_seam=16, f_full=72)

    # Render-time only: the ocean grid (389k tris), the LRO moon (36k) and its halo (9k) are "emissive" by node graph, so Cycles builds
    # a light tree over ~430k emitters ("Computing tree": ~49 s of every ~80 s still). Their glow is only ever *seen* through the
    # window, never needed as a sampled light (the room is lit by the explicit workshop lights) -> let BSDF hits find it instead
    # (unbiased, same expectation). S04_EMISSION_SAMPLING=auto restores Cycles' default for A/B checks.
    if os.environ.get("S04_EMISSION_SAMPLING", "none").lower() != "auto":
        for o in (moon["moon"], moon["halo"], ocean["ocean"]):
            for slot in o.material_slots:
                if slot.material is not None:
                    slot.material.cycles.emission_sampling = "NONE"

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

    # Physical shallow depth of field on the engineer (F14-F16 only). Switched OFF well before the F17 overhead so the
    # F17 -> F18 match-cut (SSIM >= 0.98) and the whole pad sequence stay tack sharp.
    _focus = ws.get("focus_target")
    if _focus is not None:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_object = _focus
        set_keys(cam.data.dof, "aperture_fstop", ((1, 64.0), (S04_F_14 - 20, 16.0), (S04_F_14, 3.6), (S04_F_16, 3.2), (S04_F_17 - 40, 4.5)))
        set_keys(cam.data.dof, "use_dof", ((1, True), (S04_F_17 - 40, True), (S04_F_17 - 39, False), (f_end, False)))

    # Compute exact workshop local camera keypoints (Stills Pass 9: exact Storyboard F14, tighter F15, high vertical-sheet F16!)
    # F14: Intimate study framing — engineer in dignified UPRIGHT LEFT PROFILE gazing UP at Full Moon,
    # grounded left elbow on mahogany desk, triple window center, 3 rockets + lamp + mug handle left!
    p_f14 = _ws_to_world((-0.10, -0.94, 1.24))
    t_f14 = _ws_to_world((0.00, 1.55, 1.18))
    q_f14 = (t_f14 - p_f14).to_track_quat("-Z", "Y")
    t_f14_re = _ws_to_world((0.00 + F14_AIM_SHIFT[0], 1.55 + F14_AIM_SHIFT[1], 1.18 + F14_AIM_SHIFT[2]))
    q_f14_re = (t_f14_re - p_f14).to_track_quat("-Z", "Y")
    l_f14 = 25.5

    # F15: Heroic Medium Close-Up matching Storyboard F15 — glowing emerald banker's lamp & shelf edge left,
    # prominent sculpted face + furrowed brow right, unobstructed 48deg tripod grip & vertical brass ruler!
    p_f15 = _ws_to_world((-0.08, -0.58, 1.19))
    t_f15 = _ws_to_world((0.02, 1.05, 1.00))
    q_f15 = (t_f15 - p_f15).to_track_quat("-Z", "Y")
    l_f15 = 28.0

    # F16: Refined Over-the-Right-Shoulder 45-degree Hero Orbit matching Storyboard F16:
    # Engineer's wavy hair & right shoulder frame ~20% right foreground (clean & uncrowded!), blueprint fills center diagonally
    # (ALL labels, title block & sharpened drafting pencil tip crisp!), green lamp + coffee mug + slide rule + compass frame upper-left!
    p_f16 = _ws_to_world((0.58, -0.10, 1.62))
    t_f16 = _ws_to_world((-0.18, 0.50, DESK_TOP_Z + 0.02))
    q_f16 = (t_f16 - p_f16).to_track_quat("-Z", "Y")
    l_f16 = 27.5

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

    # F18: Elevated Coastal Horizon Hero Camera (Z = 34.0m) with EXACT architectural vertical perspective-control shift!
    # Opens up the sweeping golden dunes, bold S-curve asphalt road, curved sandy beach & breaking white surf below
    # the launchpad (matching Storyboard F18!) while keeping Saturn V 100% plumb vertical AND locked to 0.00px match-cut!
    l_f18 = 36.0
    sensor_w = 36.0
    sensor_h = sensor_w * (9.0 / 16.0)  # 20.25mm
    frac_h = BP_ROCKET_BOT_Y_NORM - BP_ROCKET_TIP_Y_NORM  # 0.7565
    d_pad = SATURN_V_HEIGHT * (l_f18 / sensor_h) / frac_h  # ~259.78m
    z_mid = PAD_TOP_Z + SATURN_V_HEIGHT * 0.5
    z_cam_f18 = PAD_TOP_Z + 19.0  # 39.0m elevation -> reveals sweeping dunes, curving S-road, curved beach & breaking waves!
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

    q_14a = _align_q(S03_CAM_QUAT, q_f14)         # previous arrival aim: used as is up to f=16
    q_14r = _align_q(q_14a, q_f14_re)             # re-aimed arrival (elbow-on-desk chin-rest composition)
    q_15a = _align_q(q_14r, q_f15)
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
            w_re = smoothstep(float(F14_REAIM_START), float(S04_F_14), float(f))   # exactly 0 for f <= 16
            if w_re > 0.0:
                quat = quat.slerp(S03_CAM_QUAT.slerp(q_14r, t_lens), w_re)
            lens = S03_CAM_LENS + (l_f14 - S03_CAM_LENS) * t_lens
        elif f <= S04_F_15:
            t = smoothstep(float(S04_F_14), float(S04_F_15), float(f))
            pos = p_f14.lerp(p_f15, t)
            quat = q_14r.slerp(q_15a, t)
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
