#!/usr/bin/env python3
"""Scene 08 (Block C Finale, Frames 28-32):
AURORA 3-Panel Window Pullout -> Flypast Orbit -> Rear 36m Reveal -> Mars Approach -> Dear Mars Bookend Finale.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..blender_common import (
    add_light,
    apply_mirror_gold_visor,
    build_mars_planet,
    build_starfield_world,
    build_title_overlay,
    create_camera,
    enable_compositor_bloom,
    keyframe_camera,
    load_tripo_asset,
    pose_tripo_biped,
    set_smooth_shading,
    smooth_all_fcurves,
    transfer_mars_astronaut_rig,
)
from ..spec import SCENE_BY_ID


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s08_aurora_mars_finale"]
    f0 = 1
    f_end = spec.num_frames  # 204 frames (8.5s)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    build_starfield_world(scene, milky_way_strength=0.28, sky_blend=0.0, previs_root=previs_root)
    enable_compositor_bloom(scene, threshold=1.8, size=7, mix=-0.32)

    # Load donor Apollo Male momentarily to transfer 78-bone rig onto Mars Future astronaut (0 credits!), then hide donor
    donor_male = load_tripo_asset("astro_male", name="Donor_ApolloMale", target_height=1.82, tripo_dir=tripo_dir)
    astro_mars = load_tripo_asset("astro_mars", name="AURORA_Pilot_MarsSuit", target_height=1.82, tripo_dir=tripo_dir)
    transfer_mars_astronaut_rig(astro_mars, donor_male)
    apply_mirror_gold_visor(astro_mars)
    for obj in donor_male["objects"]:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.objects.remove(donor_male["root"], do_unlink=True)

    # Pose Mars pilot seated calmly gazing forward (+X -> rotated +90 deg to face +Y out AURORA's 3-panel window!)
    if astro_mars["armature"]:
        pose_tripo_biped(astro_mars["armature"], {
            "L_Thigh": (0.0, -78.0, 0.0), "R_Thigh": (0.0, -78.0, 0.0),
            "L_Calf": (0.0, 76.0, 0.0), "R_Calf": (0.0, 76.0, 0.0),
            "L_Upperarm": (-52.0, 0.0, -38.0), "R_Upperarm": (52.0, 0.0, 38.0),
            "L_Forearm": (0.0, -45.0, -16.0), "R_Forearm": (0.0, -45.0, 16.0),
            "Head": (0.0, 4.0, -8.0),
        })

    # Forward AURORA 3-panel cockpit detail (Frame 28 closeup) + Full 36m AURORA (Frames 29-32)
    cockpit = load_tripo_asset("aurora_cockpit", name="AURORA_CockpitDetail", target_length=7.5, ground_z=False, tripo_dir=tripo_dir)
    aurora = load_tripo_asset("aurora_36m", name="AURORA_36m_Finale", target_length=36.0, ground_z=False, tripo_dir=tripo_dir)

    ship_group = bpy.data.objects.new("AURORA_MasterGroup", None)
    bpy.context.scene.collection.objects.link(ship_group)
    aurora["root"].parent = ship_group
    aurora["root"].location = (0.0, 0.0, 0.0)

    cockpit["root"].parent = ship_group
    cockpit["root"].location = (0.0, 15.2, 0.2)
    astro_mars["root"].parent = ship_group
    astro_mars["root"].location = (0.0, 16.6, -1.02)
    astro_mars["root"].rotation_euler = (0.0, 0.0, math.radians(78.0))

    # Rear engine glow (3 glowing blue-white fusion plumes)
    mat_glow = bpy.data.materials.new("Mat_AURORA_FinalePlume")
    mat_glow.use_nodes = True
    nt = mat_glow.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.42, 0.82, 1.0, 1.0)
    em.inputs["Strength"].default_value = 18.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    for dx, dz in ((-1.4, -0.4), (0.0, 0.6), (1.4, -0.4)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.85, location=(dx, -17.8, dz))
        g = bpy.context.active_object
        set_smooth_shading(g, True)
        g.scale = (0.9, 2.4, 0.9)
        g.data.materials.append(mat_glow)
        g.parent = ship_group

    # Bright cyan/amber cockpit lighting + sunlit exterior hull key on camera side (+X/+Y)!
    cockpit_light_c = add_light("Cockpit_Cyan", "POINT", (0.9, 17.6, 0.4), energy=220.0, color=(0.24, 0.86, 1.0), size=0.5)
    cockpit_light_c.parent = ship_group
    cockpit_light_a = add_light("Cockpit_Amber", "POINT", (-0.8, 17.2, 0.1), energy=150.0, color=(1.0, 0.64, 0.22), size=0.45)
    cockpit_light_a.parent = ship_group

    # Animate AURORA cruising steadily forward toward giant Mars!
    ship_group.rotation_euler = (math.radians(6.0), math.radians(-8.0), math.radians(-18.0))
    ship_group.location = (0.0, 0.0, 0.0)
    ship_group.keyframe_insert("location", frame=_f(0.00))
    ship_group.location = (6.0, 18.0, 2.0)
    ship_group.keyframe_insert("location", frame=_f(0.32))
    ship_group.location = (22.0, 68.0, 6.0)
    ship_group.keyframe_insert("location", frame=_f(0.78))
    ship_group.location = (20.0, 108.0, 2.0)  # Frame 32: smaller bottom-left mirroring Frame 04!
    ship_group.keyframe_insert("location", frame=_f(1.00))
    smooth_all_fcurves(ship_group)

    # Giant red Mars dead ahead (matching Frame 04 exact symmetry in Frame 32!)
    mars = build_mars_planet("Mars_Finale", location=(42.0, 195.0, 18.0), radius=34.0, previs_root=previs_root)

    # Sun positioned on camera-right (+X) so AURORA's canopy & hull gleam brightly in Frames 28 & 29!
    add_light("Sun_FinaleKey", "SUN", (75.0, 20.0, 42.0), energy=6.5, color=(1.0, 0.94, 0.85), target=(15.0, 40.0, 4.0), angle_deg=0.6)
    add_light("Mars_RedRim", "AREA", (36.0, 145.0, 14.0), energy=1500.0, color=(1.0, 0.44, 0.18), target=(12.0, 40.0, 3.0), size=28.0)

    # Continuous Block C finale camera (Frames 28 -> 29 -> 30 -> 31 -> 32!)
    cam = create_camera("Cam_S08", lens=45.0)
    # Frame 28: Pullout cleanly outside sunlit 3-panel trapezoidal canopy window!
    keyframe_camera(cam, _f(0.00), (2.2, 20.4, 0.55), (0.0, 16.0, 0.30), lens=48.0)
    keyframe_camera(cam, _f(0.10), (5.8, 22.8, 1.15), (0.4, 15.8, 0.35), lens=38.0)
    # Frame 29: Sunlit 36m AURORA flies diagonally up-right past camera while camera orbits flank!
    keyframe_camera(cam, _f(0.32), (24.0, 10.0, 5.2), (8.0, 22.0, 2.4), lens=32.0)
    # Frame 30: Camera settles behind AURORA's 3 glowing engines revealing full 36m modular silhouette!
    keyframe_camera(cam, _f(0.56), (4.0, 10.0, 5.5), (16.0, 52.0, 5.0), lens=34.0)
    # Frame 31: Wide zoom-out revealing giant red Mars ahead of AURORA!
    keyframe_camera(cam, _f(0.78), (10.0, 24.0, 8.5), (34.0, 150.0, 14.0), lens=36.0)
    # Frame 32: Exact Frame 04 symmetry — centered giant Mars + tiny AURORA bottom-left + Dear Mars title!
    keyframe_camera(cam, _f(0.95), (26.0, 84.0, 13.5), (42.0, 195.0, 18.0), lens=42.0)
    keyframe_camera(cam, _f(1.00), (26.0, 84.0, 13.5), (42.0, 195.0, 18.0), lens=42.0)
    smooth_all_fcurves(cam)

    # Bookend 'Dear Mars' title (matching Frame 04!)
    title = build_title_overlay(cam, "Dear Mars", distance=5.5, scale=0.46)
    alpha = title["alpha_socket"]
    alpha.default_value = 0.0
    alpha.keyframe_insert("default_value", frame=_f(0.00))
    alpha.default_value = 0.0
    alpha.keyframe_insert("default_value", frame=_f(0.82))
    alpha.default_value = 1.0
    alpha.keyframe_insert("default_value", frame=_f(0.92))
    alpha.default_value = 1.0
    alpha.keyframe_insert("default_value", frame=_f(1.00))

    return {"camera": cam, "aurora": aurora, "cockpit": cockpit, "astro_mars": astro_mars, "mars": mars, "title": title}
