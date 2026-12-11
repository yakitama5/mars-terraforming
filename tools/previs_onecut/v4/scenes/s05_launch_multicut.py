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
    mix_sky.inputs[0].default_value = 0.0
    mix_sky.inputs[0].keyframe_insert("default_value", frame=1)
    mix_sky.inputs[0].keyframe_insert("default_value", frame=60)
    mix_sky.inputs[0].default_value = 0.95
    mix_sky.inputs[0].keyframe_insert("default_value", frame=61)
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
    chair_f["root"].location = (0.40, 0.25, 0.12)
    chair_m = load_tripo_asset("apollo_chair", name="ApolloChair_Male", target_height=1.18, tripo_dir=tripo_dir)
    chair_m["root"].location = (-0.32, -0.35, 0.14)

    # Tripo bipeds face +X -> rot_z=+90 deg faces +Y (straight toward cockpit camera at Y=+1.35!)
    astro_f = load_tripo_asset("s05_astro_female_4k", name="Cockpit_AstroFemale", target_height=1.74, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_f, include_dark_visor=True)
    astro_f["root"].location = (0.40, 0.38, -0.28)
    astro_f["root"].scale = (1.13, 1.13, 1.13)
    astro_f["root"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(82.0))
    if astro_f["armature"]:
        pose_tripo_biped(astro_f["armature"], {
            "L_Thigh": (0.0, -78.0, 0.0), "R_Thigh": (0.0, -78.0, 0.0),
            "L_Calf": (0.0, 74.0, 0.0), "R_Calf": (0.0, 74.0, 0.0),
            "L_Upperarm": (-54.0, 0.0, -40.0), "R_Upperarm": (54.0, 0.0, 40.0),
            "L_Forearm": (0.0, -46.0, -18.0), "R_Forearm": (0.0, -46.0, 18.0),
        })

    astro_m = load_tripo_asset("s05_astro_male_4k", name="Cockpit_AstroMale", target_height=1.84, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_m)
    astro_m["root"].location = (-0.32, 0.05, -0.35)
    astro_m["root"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(98.0))
    if astro_m["armature"]:
        pose_tripo_biped(astro_m["armature"], {
            "L_Thigh": (0.0, -78.0, 0.0), "R_Thigh": (0.0, -78.0, 0.0),
            "L_Calf": (0.0, 74.0, 0.0), "R_Calf": (0.0, 74.0, 0.0),
            "L_Upperarm": (-54.0, 0.0, -38.0), "R_Upperarm": (54.0, 0.0, 38.0),
            "L_Forearm": (0.0, -44.0, -16.0), "R_Forearm": (0.0, -44.0, 16.0),
        })

    # Forma-made triangular frame and inset glow on the right-hand cabin wall.
    from ..s04_workshop import _import_forma_glb
    window_root = bpy.data.objects.new("B1_WindowRoot", None)
    scene.collection.objects.link(window_root)
    forma_dir = (previs_root or Path(__file__).resolve().parent.parent) / "assets" / "forma_s05"
    _import_forma_glb(forma_dir / "cockpit_window.glb", "B1_WindowFrame", window_root,
                      (-0.95, -1.09, 1.32), rot_deg=(90, 0, 0), scale=0.55)
    window_glow = _emissive_mat(bpy, "Mat_WindowIgnition", (1.0, 0.30, 0.03), 0.15)
    nt = window_glow.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.0
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = (0.012, 0.008, 0.009, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (1.0, 0.32, 0.025, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    emission = nt.nodes.get("Emission")
    nt.links.new(ramp.outputs["Color"], emission.inputs["Color"])
    for frame, strength in ((1, 0.15), (18, 0.35), (35, 2.0), (60, 1.2)):
        emission.inputs["Strength"].default_value = strength
        emission.inputs["Strength"].keyframe_insert("default_value", frame=frame)
    _import_forma_glb(forma_dir / "cockpit_window_glow.glb", "B1_WindowIgnition", window_root,
                      (-0.95, -1.11, 1.32), rot_deg=(90, 0, 0), scale=0.55, material=window_glow)

    amber = add_light("Cabin_AmberIgnition", "AREA", (-1.1, 0.85, 1.65), energy=65.0, color=(1.0, 0.54, 0.16), target=(0.0, -0.1, 1.2), size=1.0)
    for frame, power in ((1, 10.0), (18, 20.0), (35, 65.0), (60, 45.0)):
        amber.data.energy = power
        amber.data.keyframe_insert("energy", frame=frame)
    add_light("Cabin_CyanPanel", "AREA", (0.2, 1.15, 1.05), energy=28.0, color=(0.30, 0.84, 1.0), target=(0.0, -0.1, 1.3), size=0.8)

    # =========================================================================
    # SET B2 (X=200): 5x F-1 Engine Bells + Hold-Down Clamps + Golden Plume
    # =========================================================================
    ox2 = 200.0
    mat_flame = _emissive_mat(bpy, "Mat_F1_Flame", (1.0, 0.48, 0.08), 2.0)
    mat_core = _emissive_mat(bpy, "Mat_F1_Core", (1.0, 0.82, 0.52), 3.0)
    for mat in (mat_flame, mat_core):
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        texcoord = nodes.new("ShaderNodeTexCoord")
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 2.5
        wave.inputs["Distortion"].default_value = 3.0
        links.new(texcoord.outputs["Generated"], wave.inputs["Vector"])
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 7.0
        noise.inputs["Detail"].default_value = 4.0
        links.new(texcoord.outputs["Generated"], noise.inputs["Vector"])
        multiply = nodes.new("ShaderNodeMath")
        multiply.operation = "MULTIPLY"
        links.new(wave.outputs["Fac"], multiply.inputs[0])
        links.new(noise.outputs["Fac"], multiply.inputs[1])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.65, 0.09, 0.005, 1.0)
        ramp.color_ramp.elements[1].color = (1.0, 0.75, 0.22, 1.0)
        links.new(multiply.outputs[0], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], nodes.get("Emission").inputs["Color"])
    mat_steam = bpy.data.materials.new("Mat_LaunchSteamVolume")
    mat_steam.use_nodes = True
    nt = mat_steam.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    volume = nt.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = (0.78, 0.72, 0.62, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.40
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.70
    ramp.color_ramp.elements[1].color = (0.20, 0.20, 0.20, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], volume.inputs["Density"])
    nt.links.new(volume.outputs["Volume"], out.inputs["Volume"])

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
        eng = load_tripo_asset("s05_f1_engine_4k", name=f"F1_Bell_{i}", target_height=5.6, ground_z=True, tripo_dir=tripo_dir)
        eng["root"].location = (ox2 + dx, dy, 4.4)
        # Golden shock diamond cone beneath each F-1 bell
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.82, radius2=0.20, depth=8.2, location=(ox2 + dx, dy, 1.3))
        cone = bpy.context.active_object
        cone.name = f"F1_Plume_{i}"
        cone.rotation_euler = (math.radians(180.0), 0.0, 0.0)
        set_smooth_shading(cone, True)
        cone.data.materials.append(mat_core if i == 0 else mat_flame)
        for frame, amount in ((61, 0.04), (67, 0.24), (75, 1.0), (120, 1.0)):
            cone.scale.z = amount
            cone.location.z = 5.4 - 4.1 * amount
            cone.keyframe_insert("scale", frame=frame)
            cone.keyframe_insert("location", frame=frame)

    for mat, full in ((mat_flame, 2.0), (mat_core, 3.0)):
        strength = mat.node_tree.nodes.get("Emission").inputs["Strength"]
        for frame, amount in ((61, 0.03), (67, 0.30), (75, full), (120, full)):
            strength.default_value = amount
            strength.keyframe_insert("default_value", frame=frame)

    # 4 Hold-down clamps snapping outward
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        cl = load_tripo_asset("holddown_clamp", name=f"B2_Clamp_{i}", target_height=4.5, tripo_dir=tripo_dir)
        cl["root"].location = (ox2 + math.cos(ang) * 7.0, math.sin(ang) * 7.0, 1.0)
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

    blast = add_light("F1_IgnitionBlast", "POINT", (ox2, -4.0, 1.8), energy=1800.0, color=(1.0, 0.70, 0.25), size=4.5)
    for frame, power in ((61, 30.0), (67, 450.0), (75, 1800.0), (120, 1800.0)):
        blast.data.energy = power
        blast.data.keyframe_insert("energy", frame=frame)
    b2_sun = add_light("F1_RimSun", "SUN", (ox2 + 40.0, -60.0, 25.0), energy=2.0, color=(1.0, 0.88, 0.72), target=(ox2, 0.0, 6.0), angle_deg=1.5)

    # =========================================================================
    # SET B3 (X=600): Fixed Coastal Cape Panorama — Vertical Rocket Road (9:24 style)
    # =========================================================================
    # Use Scene 4's actual dawn world (camera and glossy reflections), scoped to B3.
    from ..s04_launchpad import build_coastal_launchpad, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z
    from .s04_workshop_to_pad import _build_s04_world
    previous_world = scene.world
    scene.world = bpy.data.worlds.new("S05_B3_S04_Dawn")
    dawn_info = _build_s04_world(scene)
    dawn_world = scene.world
    dawn_info["dawn_mode"].default_value = 1.0
    dawn_info["cirrus_blend"].default_value = 1.0
    dawn_info["dawn_camera_bg"].inputs["Strength"].default_value = 0.62
    dawn_info["dawn_glossy_bg"].inputs["Strength"].default_value = 0.65
    scene.world = previous_world
    # The all-scenes driver reuses one Blender process; never alter another scene's world.
    for handler in list(bpy.app.handlers.frame_change_pre):
        if getattr(handler, "_s05_world_handler", False):
            bpy.app.handlers.frame_change_pre.remove(handler)
    def select_world(current_scene: Any) -> None:
        camera = current_scene.camera
        if camera is None or not camera.get("s05_world_owner", False):
            return
        current_scene.world = dawn_world if 121 <= current_scene.frame_current <= 179 else previous_world
    select_world._s05_world_handler = True
    bpy.app.handlers.frame_change_pre.append(select_world)

    # Reuse the adopted Scene 4 coastline, tower, pad, VAB and dawn lighting.
    # Set visibility per cut: this very large landscape otherwise crosses the other sets.
    before_b3 = set(bpy.data.objects)
    pad = build_coastal_launchpad(tripo_dir=tripo_dir)
    b3_objects = set(bpy.data.objects) - before_b3
    for obj in b3_objects:
        for frame, hidden in ((1, True), (120, True), (121, False), (179, False), (180, True)):
            obj.hide_render = hidden
            obj.keyframe_insert(data_path="hide_render", frame=frame)
    rocket = pad["saturn"]["root"]
    rocket.location = (PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 65.0)
    rocket.keyframe_insert("location", frame=121)
    rocket.location = (PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 185.0)
    rocket.keyframe_insert("location", frame=179)

    # Noise-driven volume for exhaust: tapered column grows with the rocket.
    smoke = bpy.data.materials.new("Mat_B3_ExhaustVolume")
    smoke.use_nodes = True
    nodes = smoke.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    vol = nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.90, 0.91, 0.92, 1.0)
    tex = nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 5.0
    tex.inputs["Detail"].default_value = 3.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.48
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (0.32, 0.32, 0.32, 1.0)
    smoke.node_tree.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    smoke.node_tree.links.new(ramp.outputs["Color"], vol.inputs["Density"])
    smoke.node_tree.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=28.0, radius2=12.0, depth=1.0, location=(PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 30.0))
    plume = bpy.context.active_object
    plume.name = "B3_GrowingExhaustVolume"
    plume.data.materials.append(smoke)
    for frame, height in ((121, 65.0), (179, 185.0)):
        plume.scale.z = height
        plume.location.z = PAD_TOP_Z + height / 2
        plume.keyframe_insert("scale", frame=frame)
        plume.keyframe_insert("location", frame=frame)
    for frame, hidden in ((1, True), (120, True), (121, False), (179, False), (180, True)):
        plume.hide_render = hidden
        plume.keyframe_insert("hide_render", frame=frame)

    for index, (dx, dy) in enumerate(((-55.0, 8.0), (42.0, 15.0), (95.0, 30.0))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0,
                                           location=(PAD_ORIGIN_X + dx, PAD_ORIGIN_Y + dy, PAD_TOP_Z + 9.0))
        cloud = bpy.context.active_object
        cloud.name = f"B3_GroundSteam_{index}"
        cloud.data.materials.append(smoke)
        for frame, scale in ((121, (18.0, 12.0, 9.0)), (179, (62.0, 34.0, 25.0))):
            cloud.scale = scale
            cloud.keyframe_insert("scale", frame=frame)
        for frame, hidden in ((1, True), (120, True), (121, False), (179, False), (180, True)):
            cloud.hide_render = hidden
            cloud.keyframe_insert("hide_render", frame=frame)

    # =========================================================================
    # SET B4 (X=1200): Earth Orbit S-IVB 3rd Stage Separation (CSM + Gold-Foil LM)
    # =========================================================================
    ox4 = 1200.0
    earth_arc = build_earth_planet("B4_EarthArc", location=(ox4 + 45.0, -10.0, -175.0), radius=130.0, previs_root=previs_root)
    earth_arc.rotation_euler = (math.radians(32.0), math.radians(15.0), math.radians(45.0))
    build_moon_planet("B4_DistantMoon", location=(ox4 + 48.0, 160.0, 32.0), radius=4.8, emission_strength=0.85, previs_root=previs_root)

    # Docked CSM + Gold-Foil LM accelerating toward upper-right Moon
    csm = load_tripo_asset("apollo_csm", name="B4_ApolloCSM", target_length=11.0, ground_z=False, tripo_dir=tripo_dir)
    lm = load_tripo_asset("apollo_lm", name="B4_ApolloLM", target_length=6.8, ground_z=False, tripo_dir=tripo_dir)
    stack = bpy.data.objects.new("B4_CSM_LM_Stack", None)
    bpy.context.scene.collection.objects.link(stack)
    csm["root"].parent = stack
    csm["root"].location = (0.0, -3.5, 0.0)
    lm["root"].parent = stack
    lm["root"].location = (0.0, 3.5, 0.0)
    _import_forma_glb(forma_dir / "sps_plume.glb", "B4_SPSPlume", csm["root"],
                      (0.0, -9.0, 0.0), rot_deg=(90, 0, 0),
                      material=_emissive_mat(bpy, "Mat_B4_SPSPlume", (0.30, 0.65, 1.0), 1.4))
    stack.rotation_euler = (math.radians(18.0), math.radians(-12.0), math.radians(142.0))
    stack.location = (ox4 + 2.0, 16.0, 3.0)
    stack.keyframe_insert("location", frame=180)
    stack.location = (ox4 + 9.0, 26.0, 7.5)
    stack.keyframe_insert("location", frame=240)

    # Spent S-IVB stage drifting away bottom-left!
    sivb = load_tripo_asset("sivb_stage", name="B4_SIVB_Spent", target_length=14.0, ground_z=False, tripo_dir=tripo_dir)
    sivb["root"].location = (ox4 + 8.0, 35.0, -3.0)
    sivb["root"].rotation_euler = (math.radians(15.0), math.radians(-8.0), math.radians(-40.0))
    sivb["root"].keyframe_insert("location", frame=180)
    sivb["root"].keyframe_insert("rotation_euler", frame=180)
    sivb["root"].location = (ox4 + 12.0, 37.0, -4.5)
    sivb["root"].rotation_euler = (math.radians(32.0), math.radians(-22.0), math.radians(-55.0))
    sivb["root"].keyframe_insert("location", frame=240)
    sivb["root"].keyframe_insert("rotation_euler", frame=240)

    add_light("B4_ShipFill", "AREA", (ox4 - 25.0, 10.0, 30.0), energy=18000.0, color=(0.68, 0.79, 1.0), target=(ox4, 20.0, 0.0), size=30.0)
    b4_sun = add_light("Sun_B4_Orbit", "SUN", (ox4 + 80.0, -60.0, 50.0), energy=3.0, color=(1.0, 0.96, 0.90), target=(ox4, 20.0, 0.0), angle_deg=0.5)

    for light, start, end in ((b2_sun, 61, 120), (b4_sun, 180, 240)):
        for frame, hidden in ((1, True), (start - 1, True), (start, False), (end, False), (min(240, end + 1), end < 240)):
            light.hide_render = hidden
            light.keyframe_insert("hide_render", frame=frame)

    # =========================================================================
    # Multi-Cut Camera (4 sharp cuts: B1 [1-60], B2 [61-120], B3 [121-180], B4 [181-240])
    # =========================================================================
    cam = create_camera("Cam_S05", lens=28.0, clip_end=25000.0)
    cam["s05_world_owner"] = True
    # Cut B1: Cockpit Pair (Frame 19) — unobstructed low-angle framing female+male gold visors!
    keyframe_camera(cam, 1, (0.05, 2.1, 1.55), (-0.40, -0.10, 1.48), lens=47.0)
    keyframe_camera(cam, 60, (0.08, 2.05, 1.55), (-0.40, -0.10, 1.48), lens=47.0)
    # Cut B2: 5x F-1 Engines Ultra-Low (Frame 20) — clear trench view looking up at all 5 gleaming bells!
    keyframe_camera(cam, 61, (ox2 + 0.5, -14.5, 0.2), (ox2, 0.0, 5.8), lens=24.0)
    keyframe_camera(cam, 120, (ox2 + 0.8, -13.5, 0.7), (ox2, 0.0, 6.2), lens=24.0)
    # Cut B3: Fixed Coastal Rocket Road Panorama (Frame 21)
    keyframe_camera(cam, 121, (800.0, -600.0, 85.0), (800.0, 0.0, 190.0), lens=20.0)
    keyframe_camera(cam, 179, (800.0, -600.0, 85.0), (800.0, 0.0, 190.0), lens=20.0)
    # Cut B4: Earth Orbit Stage Separation (Frame 22)
    keyframe_camera(cam, 180, (ox4 - 40.0, 45.0, 15.0), (ox4 + 2.0, 18.0, 2.5), lens=32.0)
    keyframe_camera(cam, 240, (ox4 - 35.0, 49.0, 16.0), (ox4 + 6.0, 22.0, 5.5), lens=34.0)
    _set_constant_interpolation(cam)

    return {"camera": cam, "csm": csm, "lm": lm, "sivb": sivb}
