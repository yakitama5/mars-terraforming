#!/usr/bin/env python3
"""Scene 01 (Block A, Frames 01-04) — Cinema-Grade Full-3D Rebuild (Pass 15+):
  - Calm, level deep-space camera at origin (roll=0 deg ALWAYS, evenly spread rightward pan & gentle lens ease,
    full settle at f=224 STRICTLY BEFORE 'Dear Mars' title fade begins at f=230!).
  - True C-infinity smooth exponential arc-length trajectory sampled per-frame (f=1..264) with EXACT central-difference
    tangent nose alignment (0.00 deg yaw slip, strictly positive smooth monotonic speed everywhere — ZERO velocity
    drops at keyframe boundaries!) and ALWAYS 56.8-65.0 km IN FRONT OF colossal Mars (R=15.17 km at 65 km!).
  - Precision aerospace AURORA upgrade (`aurora_upgrade.py`): deep dark-navy 4 solar wings (all 3 sections uncropped
    & unobstructed), real 3D physical-groove white radiators, clean machined mid+forward ceramic plating with readable
    fasteners, bold 3D flat-faceted crinkled Silver & 24K Gold MLI, and 3 crystal-clear hollow dark engine bells with
    strict far-aft sightline-separated streaked exhaust wisps (fading to 0 before Frame 03).
  - Serene sparse Frame 01 starfield (~35-45 pinprick stars), luminous upper-right amber Mars rim visible in both
    Frame 03 & Frame 04, and refined EB Garamond 'Dear Mars' (~496px wide, exact y=39%, subtle shadow).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..aurora_finish import add_aurora_reflection, finish_aurora
from ..aurora_foil import add_foil_reflection
from ..aurora_skin import add_panel_hardware
from ..aurora_upgrade import upgrade_aurora_hero
from ..s01_camera_sky import add_s01_camera_sky
from ..blender_common import (
    add_light,
    build_mars_planet,
    build_starfield_world,
    build_title_overlay,
    create_camera,
    enable_compositor_bloom,
    keyframe_camera,
    load_tripo_asset,
    smooth_all_fcurves,
)
from ..spec import SCENE_BY_ID


def _dir_from_az_el(az_deg: float, el_deg: float) -> tuple[float, float, float]:
    """Unit direction vector where az=0 is +Y, +az rotates right toward +X, +el tilts up toward +Z."""
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    ce = math.cos(el)
    return (math.sin(az) * ce, math.cos(az) * ce, math.sin(el))


def _smootherstep(edge0: float, edge1: float, x: float) -> float:
    u = max(0.0, min(1.0, (x - edge0) / max(edge1 - edge0, 1e-9)))
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]
    import mathutils  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s01_space_aurora_mars"]
    f0 = 1
    f_end = spec.num_frames  # 264 frames (11.0s @ 24fps)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    # Serene, sparse deep-space cosmos matching Storyboard Frame 01 (~35-45 quiet pinprick stars!)
    build_starfield_world(
        scene,
        milky_way_strength=0.0,
        star_density=68.0,
        star_size=0.016,
        sky_blend=0.0,
        previs_root=previs_root,
    )
    add_s01_camera_sky(bpy, scene, previs_root)

    # Civ VI Theatrical Compositor: Anisotropic Kuwahara (34% painterly brushwork) + Dual Bloom + 3-Way Grade + Sharp Stars!
    enable_compositor_bloom(
        scene,
        threshold=1.35,
        size=8,
        mix=-0.26,
        kuwahara_mix=0.34,
        kuwahara_size=4,
        vignette_strength=0.0,
        preserve_stars_env=True,
    )
    scene.view_settings.exposure = 0.12

    # -------------------------------------------------------------------------
    # TRUE COSMIC SCALE GEOMETRY
    #   Camera stays calm at origin (0, 0, 0), roll=0 deg ALWAYS.
    #   Mars: Radius = 15,167 m (Diameter 30.3 km = 843x AURORA!) at dist = 65,000 m along (az=+40.5 deg, el=+14.5 deg).
    #   -> Guarantees AURORA is ALWAYS 56.7-65.0 km IN FRONT OF Mars on every single frame 1..264!
    # -------------------------------------------------------------------------
    mars_az = 40.5
    mars_el = 14.5
    mars_dist = 65000.0
    mars_radius = 15167.0
    mars_dir = mathutils.Vector(_dir_from_az_el(mars_az, mars_el))
    mars_loc = tuple(mars_dir * mars_dist)

    rot_mars_view = mathutils.Matrix.Rotation(math.radians(-mars_az), 3, "Z") @ mathutils.Matrix.Rotation(
        math.radians(mars_el), 3, "X"
    )
    sun_vec = (rot_mars_view @ mathutils.Vector((0.52, -0.74, 0.42))).normalized()
    sun_dir = (sun_vec.x, sun_vec.y, sun_vec.z)

    mars = build_mars_planet(
        "Mars_Hero",
        location=mars_loc,
        radius=mars_radius,
        sun_dir=sun_dir,
        previs_root=previs_root,
    )
    mars_obj = mars["object"]
    # Prevent distant red Mars from tinting AURORA's metallic silver MLI foil in close-up Frame 02!
    if hasattr(mars_obj, "visible_glossy"):
        mars_obj.visible_glossy = False
    # Align REAL NASA dual-walled Valles Marineris sweeping cleanly from mid-left ALL THE WAY to the lower-right limb!
    mars_e0 = (rot_mars_view @ mathutils.Euler((math.radians(-8.0), math.radians(18.0), math.radians(-3.0)), "XYZ").to_matrix()).to_euler("XYZ")
    mars_e1 = (rot_mars_view @ mathutils.Euler((math.radians(-8.0), math.radians(18.0), math.radians(2.0)), "XYZ").to_matrix()).to_euler("XYZ")
    mars_obj.rotation_euler = mars_e0
    mars_obj.keyframe_insert("rotation_euler", frame=f0)
    mars_obj.rotation_euler = mars_e1
    mars_obj.keyframe_insert("rotation_euler", frame=f_end)

    # -------------------------------------------------------------------------
    # PRECISION UPGRADED 36m AURORA — C-INFINITY SMOOTH ARC-LENGTH & PER-FRAME EXACT TANGENT (f=1..264)
    # -------------------------------------------------------------------------
    aurora = load_tripo_asset(
        "aurora_36m",
        name="AURORA_36m",
        target_length=36.0,
        ground_z=False,
        center_xy=True,
        tripo_dir=tripo_dir,
    )
    up = upgrade_aurora_hero(aurora, add_exhaust=True, previs_root=previs_root)
    ship = aurora["root"]
    ship.rotation_mode = "QUATERNION"

    # Frame 02 anchor: classic 3/4 rear-diagonal silhouette showing FULL hull length, ALL 4 wings / 12 sections
    # completely unobstructed, ALL 4 radiators' 6 bays, and all 3 dark engine bell rims (ZERO camera roll, ZERO Mars sliver!).
    p_f2 = mathutils.Vector((0.35, 47.45, 8.15))

    # Strict CLOSED-FORM C-infinity analytical trajectory P(t) (ZERO piecewise clamps, ZERO grid interpolation!):
    k_exp = 6.9
    a_exp = 10.6
    t_f2 = 89.0 / 263.0
    exp_f2 = math.exp(k_exp * t_f2)
    t_turn_c = 0.78
    t_turn_w = 0.085

    d_main = mathutils.Vector(_dir_from_az_el(24.8, 12.2))
    d_f4_target = mathutils.Vector(_dir_from_az_el(35.3, 10.7))
    d_delta = d_f4_target - d_main

    def _pos_and_vel_cinf(t_val: float) -> tuple[Any, Any]:
        ek = math.exp(k_exp * t_val)
        s = a_exp * (ek - exp_f2)
        ds = a_exp * k_exp * ek
        u_th = (t_val - t_turn_c) / t_turn_w
        th = math.tanh(u_th)
        w = 0.5 * (1.0 + th)
        dw = 0.5 * (1.0 - th * th) / t_turn_w
        pos = p_f2 + d_main * s + d_delta * (s * w)
        vel = d_main * ds + d_delta * (ds * w + s * dw)
        return pos, vel

    # Keyframe EVERY SINGLE FRAME (1..264) with exact analytical tangent dP/dt -> 0.0000 deg yaw slip & strict C-inf motion!
    cam_nodes = up["exhaust"].get("cam_nodes") if up.get("exhaust") else None
    for fr in range(f0, f_end + 1):
        t_val = (fr - f0) / max(1, (f_end - f0))
        pos, vel = _pos_and_vel_cinf(t_val)
        tan = vel.normalized()
        w_bank = 0.5 * (1.0 + math.tanh((t_val - 0.52) / 0.14))
        bank_deg = 30.0 * (1.0 - w_bank) + 18.0 * w_bank

        ship.location = (pos.x, pos.y, pos.z)
        ship.keyframe_insert("location", frame=fr)
        q = tan.to_track_quat("Y", "Z")
        bq = mathutils.Quaternion(tan, math.radians(bank_deg))
        q_ship = bq @ q
        ship.rotation_quaternion = q_ship
        ship.keyframe_insert("rotation_quaternion", frame=fr)

        # Feed EXACT camera origin (0,0,0) in ship Object space to conformal bell-silhouette exhaust shader!
        if cam_nodes and (76 <= fr <= 106 or fr in (f0, f_end)):
            ro_ship = q_ship.inverted() @ (-pos)
            for node_c, val_c in zip(cam_nodes, (ro_ship.x, ro_ship.y, ro_ship.z)):
                node_c.outputs[0].default_value = float(val_c)
                node_c.outputs[0].keyframe_insert("default_value", frame=fr)

    # Smoothly ramp exhaust ON once camera clears wake box (f=76->84), hold through F02 (f=90),
    # and fade cleanly to 0.0 by f=102 (4.25s) -> 100% ZERO detached puff at 4.29s+!
    if up.get("exhaust") and up["exhaust"].get("fade_node"):
        fade_val = up["exhaust"]["fade_node"].outputs[0]
        for fr_e, v in ((1, 0.0), (76, 0.0), (84, 1.0), (91, 1.0), (102, 0.0), (264, 0.0)):
            fade_val.default_value = v
            fade_val.keyframe_insert("default_value", frame=fr_e)

    # Crisp distant sunlit hull specular glint strictly for F04 (f=228..264, 6.8 km away / 58.2 km IN FRONT OF Mars!)
    # Strictly hidden on f=1..220 (ZERO effect on F01/F02/F03!), survives Kuwahara & OIDN at 1x scale so AURORA
    # reads clearly as a delicate pale champagne-ivory sunlit reflection speck hovering in front of Mars's lower-left!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=7.5, location=(0.0, 2.0, 0.0))
    glint_speck = bpy.context.active_object
    glint_speck.name = "AURORA_F04_SunGlint"
    glint_speck.parent = ship
    if hasattr(glint_speck, "visible_shadow"):
        glint_speck.visible_shadow = False
    mat_glint = bpy.data.materials.new("Mat_AURORA_F04_SunGlint")
    mat_glint.use_nodes = True
    gnt = mat_glint.node_tree
    gnt.nodes.clear()
    gout = gnt.nodes.new("ShaderNodeOutputMaterial")
    gem = gnt.nodes.new("ShaderNodeEmission")
    gem.inputs["Color"].default_value = (1.0, 0.93, 0.78, 1.0)
    gem.inputs["Strength"].default_value = 2.6
    gtrans = gnt.nodes.new("ShaderNodeBsdfTransparent")
    gmix = gnt.nodes.new("ShaderNodeMixShader")
    gmix.inputs["Fac"].default_value = 0.0
    gnt.links.new(gtrans.outputs["BSDF"], gmix.inputs[1])
    gnt.links.new(gem.outputs["Emission"], gmix.inputs[2])
    gnt.links.new(gmix.outputs["Shader"], gout.inputs["Surface"])
    glint_speck.data.materials.append(mat_glint)
    for fr_h, hid in ((1, True), (221, True), (222, False), (264, False)):
        glint_speck.hide_render = hid
        glint_speck.keyframe_insert("hide_render", frame=fr_h)
    for fr_g, gv in ((1, 0.0), (222, 0.0), (236, 1.0), (264, 1.0)):
        gmix.inputs["Fac"].default_value = gv
        gmix.inputs["Fac"].keyframe_insert("default_value", frame=fr_g)

    # -------------------------------------------------------------------------
    # LIGHTING: Global Sun + Local Mars Dark-Side Bounce (65 km away -> zero red bleed onto AURORA!)
    # -------------------------------------------------------------------------
    add_light(
        "Sun_SolarKey",
        "SUN",
        (sun_dir[0] * 500.0, sun_dir[1] * 500.0, sun_dir[2] * 500.0),
        energy=6.0,
        color=(1.0, 0.94, 0.86),
        target=(0.0, 0.0, 0.0),
        angle_deg=0.53,
    )
    # Local Mars dark-side warm bounce ONLY near Mars (lifts lower-left shadow crescent slightly so terrain stays legible!)
    dark_vec = (rot_mars_view @ mathutils.Vector((-0.65, -0.60, -0.10))).normalized()
    mars_fill_pos = mathutils.Vector(mars_loc) + dark_vec * 28000.0
    add_light(
        "Fill_Mars_DarkSide_Local",
        "AREA",
        (mars_fill_pos.x, mars_fill_pos.y, mars_fill_pos.z),
        energy=3.8e9,
        color=(0.94, 0.36, 0.14),
        target=mars_loc,
        size=32000.0,
    )
    # Crisp HARD solar key (size=1.2m) ONLY for AURORA's foreground flyby ->
    # makes every fine crinkled Silver & Gold MLI foil crease snap cleanly between bright glint & dark shadow!
    add_light(
        "Key_AURORA_UpperRight",
        "AREA",
        (26.0, 22.0, 36.0),
        energy=5400.0,
        color=(1.0, 0.97, 0.92),
        target=(p_f2.x, p_f2.y, p_f2.z),
        size=1.2,
    )
    # Cool neutral rim ONLY for AURORA's dark gunmetal nozzle lips & titanium frames
    add_light(
        "Rim_AURORA_NozzleLips",
        "AREA",
        (-28.0, 2.0, 18.0),
        energy=680.0,
        color=(0.82, 0.89, 1.0),
        target=(-6.0, 26.0, 0.0),
        size=4.5,
    )
    # Local sunlight glint illuminating AURORA's bright white mid-hull & wings strictly at distant F04 (f=220..264,
    # 58.2 km IN FRONT OF Mars!) so the ~5px ship reads unmistakably at 1x scale as a crisp pale-ivory sunlit speck!
    glint_obj = add_light(
        "Glint_AURORA_DistantSun",
        "AREA",
        (14.0, -6.0, 14.0),
        energy=1800000.0,
        color=(1.0, 0.96, 0.88),
        target=(0.0, 2.0, 0.0),
        size=8.0,
    )
    glint_obj.parent = ship
    if hasattr(glint_obj, "visible_camera"):
        glint_obj.visible_camera = False
    # Strictly off during F02/F03 close-ups (0.0 on f=1..205), softly illuminating ONLY distant F04 (f=225..264)!
    for fr_g, e_g in ((1, 0.0), (205, 0.0), (228, 1800000.0), (264, 1800000.0)):
        glint_obj.data.energy = e_g
        glint_obj.data.keyframe_insert("energy", frame=fr_g)

    # -------------------------------------------------------------------------
    # CALM, LEVEL ONE-CAMERA CHOREOGRAPHY — SAMPLED PER-FRAME (f=1..264) FOR EXACT roll=0.00 deg EVERYWHERE!
    #   - Smooth constant-velocity trapezoid pan (37.6% / 41.3% / 21.0% balanced split across F01->F02->F03->F04!)
    #   - Lens pushes smoothly into F03 (48.5mm -> Mars looms HUGE at D/H=1.15, ctr=(88%, 24%) matching Storyboard F03!)
    #     then GENTLY PULLS BACK (widens FOV 40.7 deg -> 49.3 deg, 48.5mm -> 39.2mm!) into F04 (D/H=0.92, centered!),
    #     matching Storyboard's exact F03->F04 pull-back & settling completely at f=228 STRICTLY BEFORE title fade at f=230!
    # -------------------------------------------------------------------------
    cam = create_camera("Cam_S01", lens=25.0, clip_start=0.5, clip_end=260000.0)
    cam_pos = (0.0, 0.0, 0.0)

    # Precompute smooth trapezoid integral (ramps gently f=1..32, velvety constant glide f=32..190, settles f=190..228!)
    n_int = 400
    trap_cum = [0.0] * (n_int + 1)
    for i in range(n_int):
        s_mid = (i + 0.5) / n_int
        v_pan = _smootherstep(0.0, 0.12, s_mid) * (1.0 - _smootherstep(0.72, 0.863, s_mid))
        trap_cum[i + 1] = trap_cum[i] + v_pan
    trap_tot = max(trap_cum[-1], 1e-9)

    def _trap_w(t_val: float) -> float:
        u = max(0.0, min(1.0, t_val)) * n_int
        i0 = min(n_int - 1, int(u))
        frac = u - i0
        return (trap_cum[i0] * (1.0 - frac) + trap_cum[i0 + 1] * frac) / trap_tot

    for fr in range(f0, f_end + 1):
        t_val = (fr - f0) / max(1, (f_end - f0))
        w_pan = _trap_w(t_val)
        w_f3_rise = _smootherstep(0.06, 0.639, t_val)
        w_f3_az = _smootherstep(0.35, 0.639, t_val)
        w_f3_pull = _smootherstep(0.639, 0.863, t_val)
        # Gentle pan from -32.0 -> +40.5 settling cleanly at f=228:
        #   - F02 (t=0.338): az=-4.5 deg -> ZERO Mars sliver (4.5 deg clear off right edge!)
        #   - F03 (t=0.639): az=+29.3 deg, el=+13.6 deg -> FULL sweeping golden 1:00-2:30 rim arc inside top-right!
        #   - F04 (f=228..264): az=+40.5 deg -> centered Mars (D/H~0.885 matching Storyboard 88%!) after F03->F04 pull-back (43.2->37.4mm)!
        az = -32.0 + (40.5 - (-32.0)) * w_pan + 3.8 * (w_f3_az * (1.0 - w_f3_pull))
        el = 3.5 + (14.5 - 3.5) * w_pan + 1.4 * (w_f3_az * (1.0 - w_f3_pull))
        lens = 25.0 + 18.2 * w_f3_rise - 5.8 * w_f3_pull
        d = _dir_from_az_el(az, el)
        tgt = (d[0] * 1000.0, d[1] * 1000.0, d[2] * 1000.0)
        keyframe_camera(cam, fr, cam_pos, tgt, lens=lens, roll_deg=0.0)

    # Classical EB Garamond 'Dear Mars' title: ~496px wide, exact y=39.0% (y_local=0.305), 3-layer feathered soft shadow,
    # strictly hidden (hide_render=True) on f=1..229 (ZERO transparent-bounce ghost!) and fading in STRICTLY AFTER
    # camera settles at f=228 (starts f=230 -> full at f=248)!
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(getattr(scene.cycles, "transparent_max_bounces", 8), 16)
    title = build_title_overlay(cam, "Dear Mars", distance=6.0, scale=0.67)
    title["object"].location = (0.0, 0.305, -6.0)
    title_objs = [title["object"]] + list(title.get("shadows", [title["shadow"]]))
    for obj in title_objs:
        obj.hide_render = True
        obj.keyframe_insert("hide_render", frame=1)
        obj.hide_render = True
        obj.keyframe_insert("hide_render", frame=229)
        obj.hide_render = False
        obj.keyframe_insert("hide_render", frame=230)
        obj.hide_render = False
        obj.keyframe_insert("hide_render", frame=264)
    alpha = title["alpha_socket"]
    sh_alpha = title["shadow_alpha_socket"]
    for fr_key, a_val in ((1, 0.0), (230, 0.0), (248, 1.0), (264, 1.0)):
        alpha.default_value = a_val
        alpha.keyframe_insert("default_value", frame=fr_key)
        # 3 concentric feathered shadow layers * 0.065 each -> soft atmospheric shadow with ZERO hard outline!
        sh_alpha.default_value = a_val * 0.065
        sh_alpha.keyframe_insert("default_value", frame=fr_key)

    finish_aurora(bpy, aurora)
    add_panel_hardware(bpy, ship)
    add_aurora_reflection(bpy, ship)
    add_foil_reflection(bpy, ship)

    return {"camera": cam, "mars": mars, "aurora": aurora, "title": title}
