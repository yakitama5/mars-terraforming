#!/usr/bin/env python3
"""Scene 04 (Block A, Frames 14-18): Window Pullback -> 1950s Workshop -> Blueprint 45deg Shoulder Orbit -> Overhead -> Coastal Launchpad."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..blender_common import (
    add_light,
    build_moon_planet,
    build_starfield_world,
    create_camera,
    keyframe_camera,
    load_tripo_asset,
    pose_tripo_biped,
    set_smooth_shading,
    smooth_all_fcurves,
)
from ..spec import SCENE_BY_ID, resolve_texture


def _solid_mat(bpy: Any, name: str, color: tuple[float, float, float], roughness: float = 0.65, metallic: float = 0.0) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _build_workshop_room(bpy: Any, previs_root: Path | None) -> dict[str, Any]:
    """Build 1950s wooden study with center window (12 o'clock) framing Moon & ocean, and drafting desk."""
    col_objs = []
    mat_wood_dark = _solid_mat(bpy, "Mat_Workshop_Wood", (0.14, 0.08, 0.04), roughness=0.58)
    mat_wall = _solid_mat(bpy, "Mat_Workshop_Wall", (0.12, 0.11, 0.10), roughness=0.82)
    mat_desk = _solid_mat(bpy, "Mat_Desk_Oak", (0.22, 0.13, 0.06), roughness=0.48)

    # Back wall with window opening at Y=+2.2 (X in [-1.1, +1.1], Z in [0.95, 2.45])
    wall_parts = [
        ("Wall_Left", (-2.6, 2.2, 1.8), (1.5, 0.14, 1.8)),
        ("Wall_Right", (2.6, 2.2, 1.8), (1.5, 0.14, 1.8)),
        ("Wall_Below", (0.0, 2.2, 0.475), (1.1, 0.14, 0.475)),
        ("Wall_Above", (0.0, 2.2, 3.05), (1.1, 0.14, 0.60)),
        ("Floor_Wood", (0.0, 0.0, 0.0), (4.5, 4.0, 0.05)),
    ]
    for wname, loc, scl in wall_parts:
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=loc)
        o = bpy.context.active_object
        o.name = wname
        o.scale = scl
        o.data.materials.append(mat_wood_dark if "Floor" in wname else mat_wall)
        col_objs.append(o)

    # Window mullions (wooden cross frame)
    for mname, loc, scl in (
        ("Win_Sill", (0.0, 2.15, 0.96), (1.18, 0.18, 0.04)),
        ("Win_Top", (0.0, 2.15, 2.44), (1.18, 0.16, 0.04)),
        ("Win_MidV", (0.0, 2.18, 1.70), (0.03, 0.05, 0.74)),
        ("Win_MidH", (0.0, 2.18, 1.70), (1.10, 0.05, 0.025)),
    ):
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=loc)
        o = bpy.context.active_object
        o.name = mname
        o.scale = scl
        o.data.materials.append(mat_wood_dark)
        col_objs.append(o)

    # Drafting desk (centered at 0, 0.55, top surface at Z=0.78)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, 0.55, 0.74))
    desk = bpy.context.active_object
    desk.name = "Drafting_Desk"
    desk.scale = (1.15, 0.58, 0.04)
    desk.data.materials.append(mat_desk)
    col_objs.append(desk)

    # Monochrome NASA Saturn V Blueprint sheet lying flat on desk — VERTICAL Saturn V matching Frame 18 axis!
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.12, 0.55, 0.785))
    bp = bpy.context.active_object
    bp.name = "Blueprint_Sheet"
    bp.scale = (0.52, 0.74, 1.0)
    bp.rotation_euler = (0.0, 0.0, 0.0)  # Rocket stands vertically in Frame 17 matching Frame 18 pad!
    mat_bp = bpy.data.materials.new("Mat_SaturnV_Blueprint")
    mat_bp.use_nodes = True
    nt = mat_bp.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bp_path = resolve_texture("blueprint_2d", previs_root)
    if bp_path:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(bp_path), check_existing=True)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.92, 0.90, 0.84, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    bp.data.materials.append(mat_bp)
    col_objs.append(bp)

    return {"objects": col_objs, "desk": desk, "blueprint": bp}


def _build_coastal_launchpad(bpy: Any, tripo_dir: Path | None) -> dict[str, Any]:
    """Build sunrise coastal cape launchpad (Frame 18) centered at X=400, Y=0, Z=0 for instant switch."""
    ox = 400.0
    objs = []

    # Coastal ground + curved beach + blue morning sea
    bpy.ops.mesh.primitive_plane_add(size=1200.0, location=(ox, 420.0, -0.5))
    sea = bpy.context.active_object
    sea.name = "Pad_Sea"
    sea.data.materials.append(_solid_mat(bpy, "Mat_Pad_Sea", (0.04, 0.16, 0.34), roughness=0.12))
    objs.append(sea)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=160.0, depth=1.2, location=(ox, -60.0, -0.4))
    cape = bpy.context.active_object
    cape.name = "Pad_Cape"
    cape.data.materials.append(_solid_mat(bpy, "Mat_Pad_Grass", (0.20, 0.25, 0.12), roughness=0.92))
    objs.append(cape)

    # Concrete launch pad & flame trench
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(ox, 0.0, 2.5))
    pad = bpy.context.active_object
    pad.name = "Pad_Concrete"
    pad.scale = (24.0, 24.0, 2.5)
    pad.data.materials.append(_solid_mat(bpy, "Mat_Concrete", (0.36, 0.35, 0.33), roughness=0.88))
    objs.append(pad)

    # Open red steel lattice umbilical tower beside Saturn V (4 corner columns + cross-beams + swing arms!)
    mat_red = _solid_mat(bpy, "Mat_RedTower", (0.62, 0.11, 0.07), roughness=0.45, metallic=0.58)
    tx, ty = ox - 14.5, 4.0
    for dx in (-3.6, 3.6):
        for dy in (-3.6, 3.6):
            bpy.ops.mesh.primitive_cube_add(size=2.0, location=(tx + dx, ty + dy, 58.0))
            col = bpy.context.active_object
            col.scale = (0.45, 0.45, 53.0)
            col.data.materials.append(mat_red)
            objs.append(col)
    for lvl in range(10, 112, 12):
        for dy in (-3.6, 3.6):
            bpy.ops.mesh.primitive_cube_add(size=2.0, location=(tx, ty + dy, float(lvl)))
            beam = bpy.context.active_object
            beam.scale = (3.8, 0.35, 0.35)
            beam.data.materials.append(mat_red)
            objs.append(beam)
        for dx in (-3.6, 3.6):
            bpy.ops.mesh.primitive_cube_add(size=2.0, location=(tx + dx, ty, float(lvl)))
            beam = bpy.context.active_object
            beam.scale = (0.35, 3.8, 0.35)
            beam.data.materials.append(mat_red)
            objs.append(beam)
        if lvl in (34, 58, 82, 94):
            bpy.ops.mesh.primitive_cube_add(size=2.0, location=(tx + 8.0, ty - 2.0, float(lvl)))
            arm = bpy.context.active_object
            arm.scale = (6.0, 0.4, 0.4)
            arm.data.materials.append(mat_red)
            objs.append(arm)

    # Distant white VAB building far left (shared cape landmark for Frames 18 & 21!)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(ox - 110.0, 85.0, 24.0))
    vab = bpy.context.active_object
    vab.name = "Pad_VAB"
    vab.scale = (22.0, 18.0, 24.0)
    vab.data.materials.append(_solid_mat(bpy, "Mat_VAB", (0.82, 0.83, 0.85), roughness=0.6))
    objs.append(vab)

    # Full-scale 110m Saturn V on pad (reusing detailed Tripo Saturn V!)
    saturn_pad = load_tripo_asset("saturn_v", name="SaturnV_FullPad", target_height=110.0, ground_z=True, center_xy=True, tripo_dir=tripo_dir)
    saturn_pad["root"].location = (ox, 0.0, 5.0)
    objs.append(saturn_pad["root"])

    # 4 Hold-down clamps around base
    for i in range(4):
        ang = i * (math.pi * 0.5) + math.pi * 0.25
        cl = load_tripo_asset("holddown_clamp", name=f"Pad_Clamp_{i}", target_height=4.8, tripo_dir=tripo_dir)
        cl["root"].location = (ox + math.cos(ang) * 7.2, math.sin(ang) * 7.2, 5.0)
        cl["root"].rotation_euler = (0.0, 0.0, ang + math.pi)
        objs.append(cl["root"])

    return {"objects": objs, "saturn": saturn_pad, "origin_x": ox}


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s04_workshop_to_pad"]
    f0 = 1
    f_end = spec.num_frames  # 288 frames (12.0s)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    # Night sky outside workshop (Frames 14-17) transitioning to warm sunrise sky for Frame 18!
    world_info = build_starfield_world(
        scene,
        milky_way_strength=0.12,
        sky_blend=0.05,
        sky_horizon_color=(0.98, 0.68, 0.42),
        sky_zenith_color=(0.18, 0.42, 0.78),
        previs_root=previs_root,
    )
    mix_sky = world_info["mix_sky"]
    mix_sky.inputs[0].default_value = 0.05
    mix_sky.inputs[0].keyframe_insert("default_value", frame=_f(0.00))
    mix_sky.inputs[0].default_value = 0.08
    mix_sky.inputs[0].keyframe_insert("default_value", frame=_f(0.74))
    mix_sky.inputs[0].default_value = 1.0
    mix_sky.inputs[0].keyframe_insert("default_value", frame=_f(0.86))

    # Moon & night ocean visible straight through the 12 o'clock workshop window!
    build_moon_planet("Window_Moon", location=(0.0, 120.0, 26.0), radius=9.5, emission_strength=0.75, previs_root=previs_root)
    bpy.ops.mesh.primitive_plane_add(size=400.0, location=(0.0, 140.0, -4.0))
    sea_w = bpy.context.active_object
    sea_w.name = "Window_Ocean"
    sea_w.data.materials.append(_solid_mat(bpy, "Mat_WinSea", (0.01, 0.025, 0.055), roughness=0.09))

    # Build 1950s workshop room & desk
    _build_workshop_room(bpy, previs_root)

    # Left side of desk (9 o'clock): Green Banker's Lamp + 3 Rocket Models + Leather Books
    lamp = load_tripo_asset("bankers_lamp", name="Bankers_Lamp", target_height=0.38, tripo_dir=tripo_dir)
    lamp["root"].location = (-0.82, 0.72, 0.78)
    lamp["root"].rotation_euler = (0.0, 0.0, math.radians(-25.0))

    r1 = load_tripo_asset("model_rocket_1", name="RocketModel_1", target_height=0.28, tripo_dir=tripo_dir)
    r1["root"].location = (-0.65, 0.96, 0.78)
    r2 = load_tripo_asset("model_rocket_2", name="RocketModel_2", target_height=0.38, tripo_dir=tripo_dir)
    r2["root"].location = (-0.46, 0.98, 0.78)
    r3 = load_tripo_asset("saturn_v", name="RocketModel_3_SaturnV", target_height=0.52, tripo_dir=tripo_dir)
    r3["root"].location = (-0.24, 1.00, 0.78)

    books = load_tripo_asset("workshop_books", name="Workshop_Books", target_height=0.14, tripo_dir=tripo_dir)
    books["root"].location = (-0.86, 0.35, 0.78)
    books["root"].rotation_euler = (0.0, 0.0, math.radians(18.0))

    # Right side of desk (3 o'clock): Chair + von Braun–inspired European Engineer facing -X (9 o'clock desk/blueprint!)
    chair = load_tripo_asset("workshop_chair", name="Workshop_Chair", target_height=0.92, tripo_dir=tripo_dir)
    chair["root"].location = (1.06, 0.55, 0.0)
    chair["root"].rotation_euler = (0.0, 0.0, math.radians(-90.0))

    eng = load_tripo_asset("von_braun", name="Engineer_VonBraun", target_height=1.78, tripo_dir=tripo_dir)
    eng["root"].location = (0.94, 0.55, -0.30)  # seated hip elevation beside desk
    eng["root"].rotation_euler = (0.0, 0.0, math.radians(180.0))  # Tripo +X forward -> -X facing desk!
    if eng["armature"]:
        pose_tripo_biped(eng["armature"], {
            "L_Thigh": (0.0, -82.0, 0.0),
            "R_Thigh": (0.0, -82.0, 0.0),
            "L_Calf": (0.0, 82.0, 0.0),
            "R_Calf": (0.0, 82.0, 0.0),
            "Spine01": (0.0, 14.0, 0.0),
            "Spine02": (0.0, 14.0, 0.0),
            "Head": (0.0, 16.0, 12.0),
            "L_Upperarm": (-54.0, 0.0, -34.0),
            "R_Upperarm": (54.0, 0.0, 34.0),
            "L_Forearm": (0.0, -48.0, -18.0),
            "R_Forearm": (0.0, -48.0, 18.0),
        })

    # Warm banker's lamp pool + cool blue moonlight through window
    add_light("Lamp_WarmPool", "POINT", (-0.72, 0.68, 1.06), energy=45.0, color=(1.0, 0.72, 0.34), size=0.15)
    add_light("Moon_WindowFill", "AREA", (0.0, 2.4, 1.85), energy=35.0, color=(0.55, 0.72, 1.0), target=(0.2, 0.5, 0.8), size=1.4)

    # Sunrise coastal launchpad set at X=+400 (Frame 18 axis-matched materialize!)
    pad_info = _build_coastal_launchpad(bpy, tripo_dir)
    ox = pad_info["origin_x"]
    add_light("Sun_LaunchDawn", "SUN", (ox + 120.0, -90.0, 55.0), energy=6.0, color=(1.0, 0.82, 0.62), target=(ox, 0.0, 40.0), angle_deg=1.2)

    # Continuous camera (Frames 14 -> 15 -> 16 [45deg shoulder orbit] -> 17 [90deg overhead] -> 18 [Saturn V Pad])
    cam = create_camera("Cam_S04", lens=32.0)
    keyframe_camera(cam, _f(0.00), (0.0, -1.65, 1.52), (0.0, 2.2, 1.55), lens=30.0)
    keyframe_camera(cam, _f(0.12), (0.0, -1.35, 1.48), (0.05, 1.2, 1.35), lens=32.0)       # Frame 14: Workshop + Window Moon
    keyframe_camera(cam, _f(0.34), (0.18, -0.82, 1.38), (0.22, 0.55, 0.92), lens=35.0)     # Frame 15: Engineer drafting
    keyframe_camera(cam, _f(0.56), (1.02, -0.35, 1.82), (0.12, 0.55, 0.785), lens=36.0)    # Frame 16: 45deg shoulder orbit
    keyframe_camera(cam, _f(0.76), (0.12, 0.55, 1.85), (0.12, 0.55, 0.785), lens=44.0)     # Frame 17: 90deg vertical Saturn V overhead!
    # Frame 18: Pulled back cleanly so ENTIRE 110m Saturn V + open red lattice tower + sea fit on exact vertical axis!
    keyframe_camera(cam, _f(0.84), (ox, -205.0, 56.0), (ox, 0.0, 58.0), lens=34.0)
    keyframe_camera(cam, _f(0.96), (ox, -210.0, 55.0), (ox, 0.0, 58.0), lens=34.0)
    keyframe_camera(cam, _f(1.00), (ox, -212.0, 55.0), (ox, 0.0, 58.0), lens=34.0)
    smooth_all_fcurves(cam)

    # Keep the Frame 17->18 transition crisp right between _f(0.78) and _f(0.84)
    return {"camera": cam, "engineer": eng, "pad": pad_info}
