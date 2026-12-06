#!/usr/bin/env python3
"""Scene 07 (Block C Continuous, Frames 25-27): LM Lunar Descent -> Flag Planting Pair -> Gold Visor Closeup Pivot."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..blender_common import (
    add_light,
    apply_mirror_gold_visor,
    build_earth_planet,
    build_starfield_world,
    create_camera,
    keyframe_camera,
    load_tripo_asset,
    pose_tripo_biped,
    set_smooth_shading,
    smooth_all_fcurves,
)
from ..spec import SCENE_BY_ID, resolve_texture


def _build_lunar_surface(bpy: Any, previs_root: Path | None) -> Any:
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=96, y_subdivisions=96, size=240.0, location=(0.0, 0.0, 0.0))
    surf = bpy.context.active_object
    surf.name = "Lunar_Regolith"
    # Procedural lunar craters keeping central landing & flag patch gently sloped
    craters = [(22.0, 28.0, 14.0, 2.2), (-26.0, 32.0, 18.0, 2.8), (38.0, -15.0, 16.0, 2.0), (-15.0, -24.0, 10.0, 1.4)]
    for v in surf.data.vertices:
        z = 0.14 * math.sin(v.co.x * 0.18) * math.cos(v.co.y * 0.16)
        for cx, cy, rad, dep in craters:
            d = math.hypot(v.co.x - cx, v.co.y - cy)
            if d < rad * 1.4:
                u = d / rad
                if u < 1.0:
                    z -= dep * (1.0 - u * u)
                else:
                    rim = max(0.0, 1.0 - (u - 1.0) / 0.4)
                    z += dep * 0.28 * rim * rim
        v.co.z = z
    set_smooth_shading(surf, True)

    # 100% procedural multi-octave lunar regolith PBR shader (zero square-texture tiling artifacts!)
    mat = bpy.data.materials.new("Mat_Lunar_Regolith")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    tc = nodes.new("ShaderNodeTexCoord")

    dust_macro = nodes.new("ShaderNodeTexNoise")
    dust_macro.inputs["Scale"].default_value = 0.08
    dust_macro.inputs["Detail"].default_value = 10.0
    dust_macro.inputs["Roughness"].default_value = 0.68
    links.new(tc.outputs["Object"], dust_macro.inputs["Vector"])

    dust_fine = nodes.new("ShaderNodeTexNoise")
    dust_fine.inputs["Scale"].default_value = 2.8
    dust_fine.inputs["Detail"].default_value = 12.0
    dust_fine.inputs["Roughness"].default_value = 0.78
    links.new(tc.outputs["Object"], dust_fine.inputs["Vector"])

    craters_micro = nodes.new("ShaderNodeTexVoronoi")
    craters_micro.inputs["Scale"].default_value = 0.45
    links.new(tc.outputs["Object"], craters_micro.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.20, 0.205, 0.215, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.48, 0.49, 0.51, 1.0)
    links.new(dust_macro.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump_mix = nodes.new("ShaderNodeMix")
    bump_mix.data_type = "FLOAT"
    bump_mix.inputs[0].default_value = 0.35
    links.new(dust_fine.outputs["Fac"], bump_mix.inputs[2])
    links.new(craters_micro.outputs["Distance"], bump_mix.inputs[3])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.62
    bump.inputs["Distance"].default_value = 0.12
    links.new(bump_mix.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.96
    surf.data.materials.append(mat)
    return surf


def _build_international_flag(bpy: Any, location: tuple[float, float, float], previs_root: Path | None) -> Any:
    root = bpy.data.objects.new("International_Flag", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = location

    # Telescoping aluminum flagpole + top crossbar
    mat_pole = bpy.data.materials.new("Mat_FlagPole")
    mat_pole.use_nodes = True
    bsdf_p = mat_pole.node_tree.nodes.get("Principled BSDF")
    bsdf_p.inputs["Base Color"].default_value = (0.82, 0.84, 0.88, 1.0)
    bsdf_p.inputs["Metallic"].default_value = 0.92
    bsdf_p.inputs["Roughness"].default_value = 0.25

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.018, depth=2.35, location=(0.0, 0.0, 1.17))
    pole = bpy.context.active_object
    pole.data.materials.append(mat_pole)
    pole.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.012, depth=1.25, location=(0.62, 0.0, 2.30))
    bar = bpy.context.active_object
    bar.rotation_euler = (0.0, math.radians(90.0), 0.0)
    bar.data.materials.append(mat_pole)
    bar.parent = root

    # Subdivided flag cloth with subtle vacuum ripple + crisp 2K international blue+gold emblem
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=16, y_subdivisions=10, size=1.0, location=(0.62, 0.0, 1.90))
    cloth = bpy.context.active_object
    cloth.name = "International_Flag_Cloth"
    cloth.scale = (1.22, 0.78, 1.0)
    cloth.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    for v in cloth.data.vertices:
        v.co.z += 0.035 * math.sin((v.co.x + 0.5) * 7.5) * (v.co.x + 0.5)
    set_smooth_shading(cloth, True)

    mat_f = bpy.data.materials.new("Mat_Flag_2K")
    mat_f.use_nodes = True
    nt = mat_f.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    fp = resolve_texture("flag_2d", previs_root)
    if fp:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(fp), check_existing=True)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.08, 0.22, 0.55, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.65
    cloth.data.materials.append(mat_f)
    cloth.parent = root
    return root


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s07_lunar_landing_visor"]
    f0 = 1
    f_end = spec.num_frames  # 180 frames (7.5s)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    build_starfield_world(scene, milky_way_strength=0.14, sky_blend=0.0, previs_root=previs_root)
    _build_lunar_surface(bpy, previs_root)

    # Small glowing blue Earth hanging in the black lunar sky (also reflects cleanly inside the gold visor!)
    earth = build_earth_planet("LunarSky_Earth", location=(-24.0, 95.0, 44.0), radius=9.5, previs_root=previs_root)
    # Second Earth reflection target behind camera so Frame 27 mirror gold visor catches bright Earth & horizon!
    build_earth_planet("VisorReflect_Earth", location=(12.0, -32.0, 14.0), radius=5.2, previs_root=previs_root)

    # Lunar crater boulders (Wave 3)
    for key, loc, h in (
        ("lunar_boulder_a", (-5.5, 6.0, -0.08), 1.4),
        ("lunar_boulder_b", (8.5, 9.0, -0.08), 1.8),
        ("lunar_boulder_c", (12.0, -3.5, -0.05), 1.2),
    ):
        b = load_tripo_asset(key, name=f"Moon_{key}", target_height=h, tripo_dir=tripo_dir)
        b["root"].location = loc

    # Gold-Foil Lunar Module descending & landing smoothly in Frame 25 -> settled in Frame 26!
    lm = load_tripo_asset("apollo_lm", name="Moon_ApolloLM", target_height=6.8, ground_z=True, tripo_dir=tripo_dir)
    lm["root"].location = (-4.0, 10.0, 5.2)
    lm["root"].keyframe_insert("location", frame=_f(0.00))
    lm["root"].location = (-4.0, 10.0, 1.6)
    lm["root"].keyframe_insert("location", frame=_f(0.22))  # Frame 25: hovering descent + dust!
    lm["root"].location = (-4.0, 10.0, 0.0)
    lm["root"].keyframe_insert("location", frame=_f(0.38))  # Touchdown!
    lm["root"].location = (-4.0, 10.0, 0.0)
    lm["root"].keyframe_insert("location", frame=_f(1.00))
    smooth_all_fcurves(lm["root"])

    # Golden thruster light under LM fading off after touchdown
    lm_glow = add_light("LM_DescentGlow", "POINT", (-4.0, 10.0, 1.2), energy=22000.0, color=(1.0, 0.72, 0.28), size=1.8)
    lm_glow.data.energy = 24000.0
    lm_glow.data.keyframe_insert("energy", frame=_f(0.22))
    lm_glow.data.energy = 0.0
    lm_glow.data.keyframe_insert("energy", frame=_f(0.42))

    # International Exploration Flag + Female & Male Apollo Astronaut pair (facing camera -Y via rot_z ≈ -90!)
    _build_international_flag(bpy, (4.2, 0.5, 0.0), previs_root)

    astro_f = load_tripo_asset("astro_female", name="Moon_AstroFemale", target_height=1.74, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_f)
    astro_f["root"].location = (3.45, 0.35, 0.0)
    astro_f["root"].rotation_euler = (0.0, 0.0, math.radians(-78.0))  # facing camera-front 3/4 (+X -> -Y)!
    if astro_f["armature"]:
        pose_tripo_biped(astro_f["armature"], {
            "L_Upperarm": (-50.0, 0.0, -32.0), "R_Upperarm": (42.0, 0.0, 52.0),
            "L_Forearm": (0.0, -35.0, -15.0), "R_Forearm": (0.0, -52.0, 20.0),
            "Head": (0.0, -6.0, -8.0),
        })

    astro_m = load_tripo_asset("astro_male", name="Moon_AstroMale", target_height=1.84, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_m)
    astro_m["root"].location = (5.05, 0.95, 0.0)
    astro_m["root"].rotation_euler = (0.0, 0.0, math.radians(-112.0))
    if astro_m["armature"]:
        pose_tripo_biped(astro_m["armature"], {
            "L_Upperarm": (-44.0, 0.0, -48.0), "R_Upperarm": (56.0, 0.0, 18.0),
            "L_Forearm": (0.0, -46.0, -18.0), "R_Forearm": (0.0, -25.0, 12.0),
            "Head": (0.0, -4.0, 10.0),
        })

    # Harsh unfiltered crisp lunar sunlight (dramatic dark crater shadows + brilliant white suits)
    add_light("Sun_LunarHarsh", "SUN", (45.0, -35.0, 26.0), energy=6.8, color=(1.0, 0.97, 0.92), target=(0.0, 4.0, 0.0), angle_deg=0.53)
    add_light("Fill_RegolithBounce", "AREA", (4.0, -4.0, 0.8), energy=22.0, color=(0.76, 0.82, 0.94), target=(3.5, 0.4, 1.4), size=4.0)

    # Exact front visor target on astro_f helmet (now facing camera -Y -> full mirror gold visor closeup!)
    visor_target = (3.48, 0.24, 1.54)

    # Continuous one-camera: LM Descent (25) -> Flag Planting Pair (26) -> Gold Visor Extreme Closeup Pivot (27)!
    cam = create_camera("Cam_S07", lens=30.0)
    keyframe_camera(cam, _f(0.00), (6.0, -6.5, 4.2), (-4.0, 10.0, 4.5), lens=28.0)
    keyframe_camera(cam, _f(0.22), (4.5, -4.5, 2.4), (-3.5, 10.0, 3.0), lens=28.0)    # Frame 25: LM descent + Earth sky
    keyframe_camera(cam, _f(0.58), (3.8, -4.8, 1.45), (3.4, 2.5, 1.45), lens=34.0)    # Frame 26: Flag pair + LM left
    keyframe_camera(cam, _f(0.94), (3.62, -0.34, 1.55), visor_target, lens=82.0)       # Frame 27: Direct front mirror gold visor pivot!
    keyframe_camera(cam, _f(1.00), (3.60, -0.28, 1.55), visor_target, lens=88.0)
    smooth_all_fcurves(cam)

    return {"camera": cam, "lm": lm, "astro_female": astro_f, "astro_male": astro_m, "earth": earth}
