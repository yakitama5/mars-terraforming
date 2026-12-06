#!/usr/bin/env python3
"""Scene 05 (Block B Intentional Multi-Cut Launch Climax, Frames 19-22):
Cut B1 (19): Cockpit Pair (Female + Male, Gold Visors Closed)
Cut B2 (20): 5x F-1 Engine Bells + Hold-Down Clamps + Golden Shock Diamonds
Cut B3 (21): Coastal Cape Rocket Road (Fixed Panorama, 70% Clear Morning Sky)
Cut B4 (22): Earth Orbit S-IVB 3rd Stage Separation (CSM + Docked Gold-Foil LM)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..blender_common import (
    add_light,
    apply_mirror_gold_visor,
    build_earth_planet,
    build_moon_planet,
    build_starfield_world,
    create_camera,
    enable_compositor_bloom,
    keyframe_camera,
    load_tripo_asset,
    pose_tripo_biped,
    set_smooth_shading,
    smooth_all_fcurves,
)
from ..spec import SCENE_BY_ID


def _emissive_mat(bpy: Any, name: str, color: tuple[float, float, float], strength: float) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _solid_mat(bpy: Any, name: str, color: tuple[float, float, float], roughness: float = 0.6, metallic: float = 0.0) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _set_constant_interpolation(obj: Any) -> None:
    """Ensure hard cuts between Block B shots stay instantaneous (zero camera whip)."""
    for data_block in (obj, getattr(obj, "data", None)):
        ad = getattr(data_block, "animation_data", None)
        if not ad or not ad.action:
            continue
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s05_launch_multicut"]
    f0 = 1
    f_end = spec.num_frames  # 240 frames (10.0s -> 4 cuts x 2.5s = 60 frames each)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    enable_compositor_bloom(scene, threshold=1.8, size=7, mix=-0.25)

    # World switches per cut: morning sky for B1-B3 -> deep space for B4 (Frame 22)!
    world_info = build_starfield_world(
        scene,
        milky_way_strength=0.18,
        sky_blend=0.95,
        sky_horizon_color=(0.76, 0.85, 0.96),
        sky_zenith_color=(0.14, 0.36, 0.78),
        previs_root=previs_root,
    )
    mix_sky = world_info["mix_sky"]
    mix_sky.inputs[0].default_value = 0.95
    mix_sky.inputs[0].keyframe_insert("default_value", frame=1)
    mix_sky.inputs[0].default_value = 0.95
    mix_sky.inputs[0].keyframe_insert("default_value", frame=179)
    mix_sky.inputs[0].default_value = 0.0
    mix_sky.inputs[0].keyframe_insert("default_value", frame=180)  # Cut B4: deep space!

    # =========================================================================
    # SET B1 (X=0): Apollo Cockpit Interior — Female foreground + Male background
    # =========================================================================
    mat_cabin = _solid_mat(bpy, "Mat_ApolloCabin", (0.14, 0.16, 0.19), roughness=0.45, metallic=0.65)
    # Open curved rear/side bulkhead behind astronauts (never blocks front camera!)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, -1.25, 1.35))
    bulkhead = bpy.context.active_object
    bulkhead.scale = (2.1, 0.12, 1.45)
    bulkhead.data.materials.append(mat_cabin)

    # Lower instrument console beneath camera line-of-sight with glowing cyan/amber gauges
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, 0.92, 0.62))
    panel = bpy.context.active_object
    panel.name = "Apollo_Panel"
    panel.scale = (1.35, 0.28, 0.24)
    panel.rotation_euler = (math.radians(-22.0), 0.0, 0.0)
    panel.data.materials.append(mat_cabin)

    for idx, (lx, lz, col) in enumerate(((-0.45, 0.88, (0.2, 0.9, 1.0)), (0.0, 0.90, (1.0, 0.65, 0.18)), (0.45, 0.88, (0.3, 1.0, 0.45)))):
        bpy.ops.mesh.primitive_plane_add(size=0.22, location=(lx, 0.72, lz))
        g = bpy.context.active_object
        g.name = f"Gauge_{idx}"
        g.rotation_euler = (math.radians(65.0), 0.0, 0.0)
        g.data.materials.append(_emissive_mat(bpy, f"Mat_Gauge_{idx}", col, 6.0))

    chair_f = load_tripo_asset("apollo_chair", name="ApolloChair_Female", target_height=1.15, tripo_dir=tripo_dir)
    chair_f["root"].location = (-0.42, -0.25, 0.12)
    chair_m = load_tripo_asset("apollo_chair", name="ApolloChair_Male", target_height=1.18, tripo_dir=tripo_dir)
    chair_m["root"].location = (0.46, -0.05, 0.14)

    # Tripo bipeds face +X -> rot_z=+90 deg faces +Y (straight toward cockpit camera at Y=+1.35!)
    astro_f = load_tripo_asset("astro_female", name="Cockpit_AstroFemale", target_height=1.74, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_f)
    astro_f["root"].location = (-0.42, -0.12, -0.18)
    astro_f["root"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(82.0))
    if astro_f["armature"]:
        pose_tripo_biped(astro_f["armature"], {
            "L_Thigh": (0.0, -78.0, 0.0), "R_Thigh": (0.0, -78.0, 0.0),
            "L_Calf": (0.0, 74.0, 0.0), "R_Calf": (0.0, 74.0, 0.0),
            "L_Upperarm": (-54.0, 0.0, -40.0), "R_Upperarm": (54.0, 0.0, 40.0),
            "L_Forearm": (0.0, -46.0, -18.0), "R_Forearm": (0.0, -46.0, 18.0),
        })

    astro_m = load_tripo_asset("astro_male", name="Cockpit_AstroMale", target_height=1.84, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_m)
    astro_m["root"].location = (0.46, 0.06, -0.14)
    astro_m["root"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(98.0))
    if astro_m["armature"]:
        pose_tripo_biped(astro_m["armature"], {
            "L_Thigh": (0.0, -78.0, 0.0), "R_Thigh": (0.0, -78.0, 0.0),
            "L_Calf": (0.0, 74.0, 0.0), "R_Calf": (0.0, 74.0, 0.0),
            "L_Upperarm": (-54.0, 0.0, -38.0), "R_Upperarm": (54.0, 0.0, 38.0),
            "L_Forearm": (0.0, -44.0, -16.0), "R_Forearm": (0.0, -44.0, 16.0),
        })

    add_light("Cabin_AmberIgnition", "AREA", (-1.1, 0.85, 1.65), energy=220.0, color=(1.0, 0.54, 0.16), target=(0.0, -0.1, 1.2), size=1.0)
    add_light("Cabin_CyanPanel", "AREA", (0.2, 1.15, 1.05), energy=95.0, color=(0.30, 0.84, 1.0), target=(0.0, -0.1, 1.3), size=0.8)

    # =========================================================================
    # SET B2 (X=200): 5x F-1 Engine Bells + Hold-Down Clamps + Golden Plume
    # =========================================================================
    ox2 = 200.0
    mat_flame = _emissive_mat(bpy, "Mat_F1_Flame", (1.0, 0.68, 0.18), 32.0)
    mat_core = _emissive_mat(bpy, "Mat_F1_Core", (1.0, 0.96, 0.82), 55.0)
    mat_steam = _solid_mat(bpy, "Mat_LaunchSteam", (0.92, 0.90, 0.86), roughness=0.95)

    # Concrete flame trench floor
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(ox2, 0.0, -4.0))
    trench = bpy.context.active_object
    trench.scale = (20.0, 20.0, 1.0)
    trench.data.materials.append(_solid_mat(bpy, "Mat_TrenchConcrete", (0.28, 0.27, 0.25), roughness=0.92))

    # Saturn V aft thrust skirt above the 5 F-1 bells
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=5.4, depth=8.0, location=(ox2, 0.0, 13.5))
    skirt = bpy.context.active_object
    skirt.data.materials.append(_solid_mat(bpy, "Mat_S1C_Skirt", (0.84, 0.84, 0.82), roughness=0.42, metallic=0.25))

    # 5 F-1 engines in exact Saturn V cross arrangement (center + 4 corners)
    f1_offsets = [(0.0, 0.0), (3.4, 3.4), (-3.4, 3.4), (3.4, -3.4), (-3.4, -3.4)]
    for i, (dx, dy) in enumerate(f1_offsets):
        eng = load_tripo_asset("f1_engine", name=f"F1_Bell_{i}", target_height=5.6, ground_z=True, tripo_dir=tripo_dir)
        eng["root"].location = (ox2 + dx, dy, 4.4)
        # Golden shock diamond cone beneath each F-1 bell
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=1.45, radius2=0.25, depth=8.2, location=(ox2 + dx, dy, 0.3))
        cone = bpy.context.active_object
        cone.name = f"F1_Plume_{i}"
        cone.rotation_euler = (math.radians(180.0), 0.0, 0.0)
        set_smooth_shading(cone, True)
        cone.data.materials.append(mat_core if i == 0 else mat_flame)

    # 4 Hold-down clamps snapping outward
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        cl = load_tripo_asset("holddown_clamp", name=f"B2_Clamp_{i}", target_height=4.5, tripo_dir=tripo_dir)
        cl["root"].location = (ox2 + math.cos(ang) * 7.8, math.sin(ang) * 7.8, 1.0)
        cl["root"].rotation_euler = (0.0, 0.0, ang + math.pi)
        cl["root"].keyframe_insert("rotation_euler", frame=61)
        cl["root"].rotation_euler = (0.0, math.radians(-22.0), ang + math.pi)
        cl["root"].keyframe_insert("rotation_euler", frame=115)

    # Billowing steam ONLY on sides & rear of trench (NEVER blocking camera at Y=-14!)
    for sx, sy, sz, sr in (
        (-11.0, 3.0, -0.5, 4.2), (11.0, 3.0, -0.5, 4.2),
        (-9.0, 9.0, 0.8, 5.2), (9.0, 9.0, 0.8, 5.2),
        (0.0, 12.5, 1.4, 5.8), (-13.0, -2.0, -1.2, 3.8), (13.0, -2.0, -1.2, 3.8),
    ):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=sr, location=(ox2 + sx, sy, sz))
        st = bpy.context.active_object
        set_smooth_shading(st, True)
        st.data.materials.append(mat_steam)

    add_light("F1_IgnitionBlast", "POINT", (ox2, -4.0, 1.8), energy=140000.0, color=(1.0, 0.70, 0.25), size=4.5)
    add_light("F1_RimSun", "SUN", (ox2 + 40.0, -60.0, 25.0), energy=4.5, color=(1.0, 0.88, 0.72), target=(ox2, 0.0, 6.0), angle_deg=1.5)

    # =========================================================================
    # SET B3 (X=600): Fixed Coastal Cape Panorama — Vertical Rocket Road (9:24 style)
    # =========================================================================
    ox3 = 600.0
    bpy.ops.mesh.primitive_plane_add(size=1800.0, location=(ox3, 450.0, 0.0))
    sea3 = bpy.context.active_object
    sea3.data.materials.append(_solid_mat(bpy, "Mat_B3_Sea", (0.04, 0.17, 0.38), roughness=0.10))

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=180.0, depth=1.5, location=(ox3 - 90.0, 120.0, 0.1))
    cape3 = bpy.context.active_object
    cape3.data.materials.append(_solid_mat(bpy, "Mat_B3_Cape", (0.20, 0.26, 0.12), roughness=0.92))

    # Distant VAB left
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(ox3 - 135.0, 140.0, 24.0))
    vab3 = bpy.context.active_object
    vab3.scale = (24.0, 18.0, 24.0)
    vab3.data.materials.append(_solid_mat(bpy, "Mat_B3_VAB", (0.85, 0.86, 0.88), roughness=0.6))

    # Climbing Saturn V + towering vertical white exhaust pillar ("Rocket Road")
    sat3 = load_tripo_asset("saturn_v", name="B3_SaturnV_Climb", target_height=55.0, tripo_dir=tripo_dir)
    sat3["root"].location = (ox3 + 20.0, 160.0, 160.0)
    sat3["root"].keyframe_insert("location", frame=121)
    sat3["root"].location = (ox3 + 20.0, 160.0, 290.0)
    sat3["root"].keyframe_insert("location", frame=179)

    # Vertical white smoke pillar rising cleanly into bright blue morning sky
    for k in range(18):
        z = 8.0 + k * 15.0
        r = 16.0 - k * 0.45
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=max(4.0, r), location=(ox3 + 20.0 + math.sin(k) * 2.5, 160.0, z))
        p = bpy.context.active_object
        set_smooth_shading(p, True)
        p.data.materials.append(mat_steam)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=11.0, location=(ox3 + 20.0, 160.0, 200.0))
    flare3 = bpy.context.active_object
    flare3.data.materials.append(mat_core)
    flare3.keyframe_insert("location", frame=121)
    flare3.location = (ox3 + 20.0, 160.0, 285.0)
    flare3.keyframe_insert("location", frame=179)

    add_light("Sun_B3_Morning", "SUN", (ox3 + 300.0, -180.0, 220.0), energy=6.5, color=(1.0, 0.94, 0.85), target=(ox3, 160.0, 100.0), angle_deg=1.0)
    add_light("Sea_FlameBounce", "POINT", (ox3 + 20.0, 150.0, 80.0), energy=400000.0, color=(1.0, 0.62, 0.22), size=15.0)

    # =========================================================================
    # SET B4 (X=1200): Earth Orbit S-IVB 3rd Stage Separation (CSM + Gold-Foil LM)
    # =========================================================================
    ox4 = 1200.0
    earth_arc = build_earth_planet("B4_EarthArc", location=(ox4 - 10.0, 95.0, -76.0), radius=72.0, previs_root=previs_root)
    earth_arc.rotation_euler = (math.radians(32.0), math.radians(15.0), math.radians(45.0))
    build_moon_planet("B4_DistantMoon", location=(ox4 + 48.0, 160.0, 32.0), radius=4.8, emission_strength=0.85, previs_root=previs_root)

    # Docked CSM + Gold-Foil LM accelerating toward upper-right Moon
    csm = load_tripo_asset("apollo_csm", name="B4_ApolloCSM", target_length=11.0, ground_z=False, tripo_dir=tripo_dir)
    lm = load_tripo_asset("apollo_lm", name="B4_ApolloLM", target_length=6.8, ground_z=False, tripo_dir=tripo_dir)
    stack = bpy.data.objects.new("B4_CSM_LM_Stack", None)
    bpy.context.scene.collection.objects.link(stack)
    csm["root"].parent = stack
    csm["root"].location = (0.0, -4.0, 0.0)
    lm["root"].parent = stack
    lm["root"].location = (0.0, 4.5, 0.0)
    stack.rotation_euler = (math.radians(18.0), math.radians(-12.0), math.radians(-38.0))
    stack.location = (ox4 + 2.0, 16.0, 3.0)
    stack.keyframe_insert("location", frame=180)
    stack.location = (ox4 + 9.0, 26.0, 7.5)
    stack.keyframe_insert("location", frame=240)

    # Spent S-IVB stage drifting away bottom-left!
    sivb = load_tripo_asset("sivb_stage", name="B4_SIVB_Spent", target_length=14.0, ground_z=False, tripo_dir=tripo_dir)
    sivb["root"].location = (ox4 - 5.0, 12.0, -2.5)
    sivb["root"].rotation_euler = (math.radians(15.0), math.radians(-8.0), math.radians(-40.0))
    sivb["root"].keyframe_insert("location", frame=180)
    sivb["root"].keyframe_insert("rotation_euler", frame=180)
    sivb["root"].location = (ox4 - 16.0, 6.0, -10.5)
    sivb["root"].rotation_euler = (math.radians(32.0), math.radians(-22.0), math.radians(-55.0))
    sivb["root"].keyframe_insert("location", frame=240)
    sivb["root"].keyframe_insert("rotation_euler", frame=240)

    add_light("Sun_B4_Orbit", "SUN", (ox4 + 80.0, -60.0, 50.0), energy=6.5, color=(1.0, 0.96, 0.90), target=(ox4, 20.0, 0.0), angle_deg=0.5)

    # =========================================================================
    # Multi-Cut Camera (4 sharp cuts: B1 [1-60], B2 [61-120], B3 [121-180], B4 [181-240])
    # =========================================================================
    cam = create_camera("Cam_S05", lens=28.0)
    # Cut B1: Cockpit Pair (Frame 19) — unobstructed low-angle framing female+male gold visors!
    keyframe_camera(cam, 1, (-0.16, 1.38, 1.24), (0.02, -0.05, 1.34), lens=28.0)
    keyframe_camera(cam, 60, (-0.12, 1.34, 1.26), (0.04, -0.05, 1.35), lens=28.0)
    # Cut B2: 5x F-1 Engines Ultra-Low (Frame 20) — clear trench view looking up at all 5 gleaming bells!
    keyframe_camera(cam, 61, (ox2 + 0.5, -14.5, 0.2), (ox2, 0.0, 5.8), lens=24.0)
    keyframe_camera(cam, 120, (ox2 + 0.8, -13.5, 0.7), (ox2, 0.0, 6.2), lens=24.0)
    # Cut B3: Fixed Coastal Rocket Road Panorama (Frame 21)
    keyframe_camera(cam, 121, (ox3, -240.0, 28.0), (ox3, 160.0, 140.0), lens=28.0)
    keyframe_camera(cam, 179, (ox3, -240.0, 28.0), (ox3, 160.0, 155.0), lens=28.0)
    # Cut B4: Earth Orbit Stage Separation (Frame 22)
    keyframe_camera(cam, 180, (ox4 - 4.0, -14.0, 2.0), (ox4 + 2.0, 18.0, 2.5), lens=32.0)
    keyframe_camera(cam, 240, (ox4 - 2.0, -10.0, 3.5), (ox4 + 6.0, 22.0, 5.5), lens=34.0)
    _set_constant_interpolation(cam)

    return {"camera": cam, "csm": csm, "lm": lm, "sivb": sivb}
