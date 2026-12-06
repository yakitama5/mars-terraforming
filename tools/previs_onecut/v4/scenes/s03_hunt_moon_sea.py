#!/usr/bin/env python3
"""Scene 03 (Block A, Frames 11-13): Savanna Dusk Sun->Full Moon -> Moon Closeup -> Moonlit Ocean Pullback."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..blender_common import (
    add_light,
    apply_mammoth_eyes,
    attach_glb_action,
    build_moon_planet,
    build_starfield_world,
    create_camera,
    keyframe_camera,
    load_tripo_asset,
    set_smooth_shading,
    smooth_all_fcurves,
)
from ..spec import SCENE_BY_ID


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s03_hunt_moon_sea"]
    f0 = 1
    f_end = spec.num_frames  # 192 frames (8.0s)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    # World transitions from warm dusk savanna sky (Frame 11) -> deep night sky (Frames 12-13)
    world_info = build_starfield_world(
        scene,
        milky_way_strength=0.18,
        sky_blend=0.85,
        sky_horizon_color=(0.72, 0.34, 0.14),
        sky_zenith_color=(0.06, 0.10, 0.24),
        previs_root=previs_root,
    )
    mix_sky = world_info["mix_sky"]
    mix_sky.inputs[0].default_value = 0.85
    mix_sky.inputs[0].keyframe_insert("default_value", frame=_f(0.00))
    mix_sky.inputs[0].default_value = 0.45
    mix_sky.inputs[0].keyframe_insert("default_value", frame=_f(0.18))
    mix_sky.inputs[0].default_value = 0.05
    mix_sky.inputs[0].keyframe_insert("default_value", frame=_f(0.45))  # Pure deep night by Frame 12!

    # Foreground savanna strip (Frame 11) + vast shimmering moonlit night ocean ahead (Frame 13)
    bpy.ops.mesh.primitive_plane_add(size=600.0, location=(0.0, 260.0, -0.2))
    ocean = bpy.context.active_object
    ocean.name = "Moonlit_Ocean"
    mat_sea = bpy.data.materials.new("Mat_Night_Ocean")
    mat_sea.use_nodes = True
    nt = mat_sea.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.020, 0.045, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.10
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    ocean.data.materials.append(mat_sea)

    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(-12.0, -4.0, 0.0))
    savanna_edge = bpy.context.active_object
    savanna_edge.name = "Savanna_Dusk_Plain"
    mat_s = bpy.data.materials.new("Mat_Savanna_Dusk")
    mat_s.use_nodes = True
    mat_s.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.24, 0.16, 0.07, 1.0)
    mat_s.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.92
    savanna_edge.data.materials.append(mat_s)

    # Silhouetted running mammoth & hunters continuing across Frame 11 dusk (grounded!)
    mammoth = load_tripo_asset("mammoth", name="Mammoth_Dusk", target_height=3.6, tripo_dir=tripo_dir)
    apply_mammoth_eyes(mammoth)
    if mammoth["armature"]:
        attach_glb_action(mammoth["armature"], "anim_mammoth_run", cyclic=True, strip_location=True, tripo_dir=tripo_dir)
    mammoth["root"].rotation_euler = (0.0, 0.0, math.radians(180.0))
    mammoth["root"].location = (-10.0, 0.0, 0.0)
    mammoth["root"].keyframe_insert("location", frame=_f(0.0))
    mammoth["root"].location = (-26.0, 0.0, 0.0)
    mammoth["root"].keyframe_insert("location", frame=_f(0.35))

    for idx, (hk, ck, ox) in enumerate((("hunter_a", "anim_hunter_a_run", 6.0), ("hunter_b", "anim_hunter_b_run", 8.5), ("hunter_c", "anim_hunter_c_run", 11.0))):
        h = load_tripo_asset(hk, name=f"Dusk_{hk}", target_height=1.76, tripo_dir=tripo_dir)
        if h["armature"]:
            attach_glb_action(h["armature"], ck, cyclic=True, frame_offset=idx * 4.0, strip_location=True, tripo_dir=tripo_dir)
        h["root"].rotation_euler = (0.0, 0.0, math.radians(180.0))
        h["root"].location = (-10.0 + ox, (-1.2 if idx == 0 else (1.2 if idx == 1 else 0.0)), 0.0)
        h["root"].keyframe_insert("location", frame=_f(0.0))
        h["root"].location = (-26.0 + ox, (-1.2 if idx == 0 else (1.2 if idx == 1 else 0.0)), 0.0)
        h["root"].keyframe_insert("location", frame=_f(0.35))

    # Full luminous silver cratered Moon (100% spherical procedural, zero black borders!)
    moon = build_moon_planet("Full_Moon", location=(0.0, 240.0, 42.0), radius=19.0, emission_strength=0.95, previs_root=previs_root)

    # Strong grazing moonlight for silver ocean shimmer + front-side lunar key so craters pop in full moon relief
    add_light("Moon_SeaGlint", "SUN", (0.0, 240.0, 42.0), energy=3.2, color=(0.78, 0.86, 1.0), target=(0.0, 80.0, 0.0), angle_deg=2.0)
    add_light("Moon_FaceFill", "SUN", (-30.0, 0.0, 50.0), energy=1.6, color=(0.90, 0.94, 1.0), target=(0.0, 240.0, 42.0), angle_deg=1.0)
    dusk_sun = add_light("Dusk_Sun", "SUN", (10.0, 120.0, 24.0), energy=3.5, color=(1.0, 0.54, 0.20), target=(-12.0, 0.0, 0.0), angle_deg=3.0)
    dusk_sun.data.energy = 3.5
    dusk_sun.data.keyframe_insert("energy", frame=_f(0.00))
    dusk_sun.data.energy = 0.0
    dusk_sun.data.keyframe_insert("energy", frame=_f(0.35))

    # Continuous camera (Frames 11 -> 12 -> 13)
    cam = create_camera("Cam_S03", lens=32.0)
    # Frame 11: Wide dusk pursuit, sun->moon glowing upper-right
    keyframe_camera(cam, _f(0.00), (-12.0, -18.5, 4.2), (-6.0, 40.0, 7.0), lens=32.0)
    keyframe_camera(cam, _f(0.16), (-14.0, -16.0, 4.8), (-4.0, 80.0, 14.0), lens=36.0)
    # Frame 12: Tilt up & zoom in to pure silver cratered full moon closeup!
    keyframe_camera(cam, _f(0.54), (0.0, 155.0, 42.0), (0.0, 240.0, 42.0), lens=72.0)
    # Frame 13: Pull back smoothly keeping Moon centered while silver moonlit ocean fills lower half!
    keyframe_camera(cam, _f(0.94), (0.0, 52.0, 12.0), (0.0, 240.0, 28.0), lens=35.0)
    keyframe_camera(cam, _f(1.00), (0.0, 44.0, 10.5), (0.0, 240.0, 26.0), lens=35.0)
    smooth_all_fcurves(cam)

    return {"camera": cam, "moon": moon, "ocean": ocean}
