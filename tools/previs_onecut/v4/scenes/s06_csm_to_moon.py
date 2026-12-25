#!/usr/bin/env python3
"""Scene 06 (Block C Continuous Start, Frames 23-24): CSM+LM Push-In -> Zoom-Out Revealing Cratered Moon."""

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
    smooth_all_fcurves,
)
from ..spec import SCENE_BY_ID


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s06_csm_to_moon"]
    f0 = 1
    f_end = spec.num_frames  # 144 frames (6.0s)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    build_starfield_world(scene, milky_way_strength=0.25, sky_blend=0.0, previs_root=previs_root)

    # Identical docked CSM + Gold-Foil LM from Frame 22
    csm = load_tripo_asset("apollo_csm", name="S06_ApolloCSM", target_length=11.0, ground_z=False, tripo_dir=tripo_dir)
    lm = load_tripo_asset("apollo_lm", name="S06_ApolloLM", target_length=6.8, ground_z=False, tripo_dir=tripo_dir)
    stack = bpy.data.objects.new("S06_CSM_LM_Stack", None)
    bpy.context.scene.collection.objects.link(stack)
    csm["root"].parent = stack
    csm["root"].location = (0.0, -4.0, 0.0)
    lm["root"].parent = stack
    lm["root"].location = (0.0, 4.5, 0.0)
    stack.rotation_euler = (math.radians(10.0), math.radians(-10.0), math.radians(-35.0))
    stack.location = (0.0, 0.0, 0.0)
    stack.keyframe_insert("location", frame=f0)
    stack.location = (18.0, 24.0, 2.0)
    stack.keyframe_insert("location", frame=f_end)
    smooth_all_fcurves(stack)

    # Massive sunlit cratered Moon positioned foreground-right (revealed during Frame 24 zoom-out!)
    moon = build_moon_planet("S06_HeroMoon", location=(82.0, 88.0, -14.0), radius=34.0, emission_strength=0.42, previs_root=previs_root)

    add_light("Sun_DeepSpace", "SUN", (-50.0, -40.0, 35.0), energy=6.5, color=(1.0, 0.96, 0.90), target=(20.0, 20.0, 0.0), angle_deg=0.5)

    cam = create_camera("Cam_S06", lens=36.0)
    # Frame 23: Pure deep space push-in on CSM + Gold-Foil LM (Moon still off-frame right!)
    keyframe_camera(cam, _f(0.00), (-14.0, -18.0, 2.5), (-1.0, 1.0, 0.0), lens=44.0)
    keyframe_camera(cam, _f(0.30), (-6.0, -8.5, 1.2), (4.0, 6.5, 0.6), lens=58.0)
    # Frame 24: Smooth continuous zoom-out revealing giant sunlit cratered Moon ahead right!
    keyframe_camera(cam, _f(0.88), (-24.0, -30.0, 8.0), (34.0, 42.0, -3.0), lens=26.0)
    keyframe_camera(cam, _f(1.00), (-28.0, -34.0, 9.0), (38.0, 46.0, -4.0), lens=25.0)
    smooth_all_fcurves(cam)

    return {"camera": cam, "stack": stack, "moon": moon}
