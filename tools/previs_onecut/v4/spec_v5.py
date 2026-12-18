#!/usr/bin/env python3
"""Scene split and 31-frame keyframe map for Dear Mars OP storyboard v5.

storyboard-v5 (docs/opening-previs/storyboard-v5/) replaces v4 frames 18-26 with
eight new beats and renumbers v4 27-32 to 26-31. The v4 timeline in ``spec.py``
stays unchanged because the adopted Scene 1-4 renders are built from it.

Scene split adopted on 2026-12-18 (docs/opening-previs/decisions.md):
  s01-s03  frames 01-13  identical to v4
  s04      frames 14-18  14-17 keep the adopted v4 render, only 18 is remade
  s05      frames 19-22  assembly -> 5-count -> ignition -> whiteout, continuous from 18
  s06      frames 23-25  lunar surface, entered through the launch whiteout
  s07      frames 26-31  visor zoom-in/zoom-out pivot -> AURORA -> Mars -> Dear Mars

Times after s04 are provisional estimates from the storyboard README and are not
constraints; durations are decided in preview renders.
"""

from __future__ import annotations

from .spec import FPS, KEYFRAMES_32, SCENE_BY_ID, KeyframeSpec, SceneSpec

__all__ = ["FPS", "SCENES_V5", "SCENE_V5_BY_ID", "KEYFRAMES_31", "TOTAL_DURATION_S_V5", "V4_FRAME_FOR_V5"]

_S04_V4 = SCENE_BY_ID["s04_workshop_to_pad"]
_S04_END = _S04_V4.end_s
S05_DURATION = 12.0  # 19 assembly 3s + 20 countdown 5s + 21 ignition 2s + 22 whiteout 2s
S06_DURATION = 8.0  # 23 regolith 2.5s + 24 flag shadow 2.5s + 25 pull-out 3s
S07_DURATION = 11.0  # 26 visor 2s + 27-30 1.5s each + 31 finale 3s
TOTAL_DURATION_S_V5 = _S04_END + S05_DURATION + S06_DURATION + S07_DURATION

SCENES_V5: tuple[SceneSpec, ...] = (
    SCENE_BY_ID["s01_space_aurora_mars"],
    SCENE_BY_ID["s02_mars_sun_savanna"],
    SCENE_BY_ID["s03_hunt_moon_sea"],
    SceneSpec(
        scene_id="s04_workshop_to_pad",
        block="A",
        title="Window Pullback -> 1950s Workshop -> Blueprint 45deg Orbit -> Overhead -> Blueprint Materializes on Pad",
        start_s=_S04_V4.start_s,
        end_s=_S04_END,
        storyboard_frames=(14, 15, 16, 17, 18),
        continuous_from_prev=True,
        transition_in="continuous",
        transition_out="continuous",
    ),
    SceneSpec(
        scene_id="s05_assembly_countdown_ignition",
        block="A",
        title="Rocket Assembly Wide -> 5-Count Orbit Approach -> Locked-off Ignition Tilt -> Nozzle Whiteout",
        start_s=_S04_END,
        end_s=_S04_END + S05_DURATION,
        storyboard_frames=(19, 20, 21, 22),
        continuous_from_prev=True,
        transition_in="continuous",
        transition_out="whiteout",
    ),
    SceneSpec(
        scene_id="s06_lunar_surface",
        block="C",
        title="Silent Regolith -> Flag Shadow -> Pull-out to Astronaut, LM and Earth",
        start_s=_S04_END + S05_DURATION,
        end_s=_S04_END + S05_DURATION + S06_DURATION,
        storyboard_frames=(23, 24, 25),
        continuous_from_prev=False,
        transition_in="whiteout",
        transition_out="continuous",
    ),
    SceneSpec(
        scene_id="s07_visor_aurora_finale",
        block="C",
        title="Visor Zoom-in -> Zoom-out to AURORA Window -> Flypast -> Rear Reveal -> Toward Mars -> Dear Mars",
        start_s=_S04_END + S05_DURATION + S06_DURATION,
        end_s=TOTAL_DURATION_S_V5,
        storyboard_frames=(26, 27, 28, 29, 30, 31),
        continuous_from_prev=True,
        transition_in="continuous",
        transition_out="fade_out",
    ),
)

SCENE_V5_BY_ID: dict[str, SceneSpec] = {s.scene_id: s for s in SCENES_V5}

# v5 frame number -> v4 frame number for frames that keep their v4 storyboard image.
V4_FRAME_FOR_V5: dict[int, int] = {**{n: n for n in range(1, 18)}, **{n: n + 1 for n in range(26, 32)}}

_V4_BY_NUM = {k.frame_num: k for k in KEYFRAMES_32}

_NAMES: dict[int, str] = {
    1: "starfield", 2: "aurora_enters", 3: "approach_to_mars", 4: "dear_mars_title",
    5: "mars_ignites_pullback", 6: "sun_emerges_blue_sky", 7: "descent_into_valley",
    8: "under_the_mammoth", 9: "orbit_into_chase", 10: "wide_pursuit", 11: "hunt_at_dusk",
    12: "full_moon", 13: "moonlit_ocean", 14: "workshop_reveal", 15: "drafting_saturn_v",
    16: "camera_rises_orbits_left", 17: "blueprint_overhead", 18: "blueprint_materialization",
    19: "rocket_assembly_wide", 20: "countdown_orbit_approach", 21: "ignition_liftoff",
    22: "nozzles_overhead_whiteout", 23: "lunar_regolith", 24: "lunar_flag_shadow",
    25: "lunar_pullout_reveal", 26: "visor_closeup", 27: "window_pullout", 28: "aurora_flypast",
    29: "aurora_reveal", 30: "toward_mars", 31: "finale_dear_mars",
}

# Provisional local times for frames whose scene changed; centred on each frame's share of the scene.
_NEW_LOCAL_T: dict[int, tuple[str, float, str]] = {
    18: ("s04_workshop_to_pad", _V4_BY_NUM[18].local_t, "18 Blueprint Materialization"),
    19: ("s05_assembly_countdown_ignition", 1.5 / 12.0, "19 Rocket Assembly Wide"),
    20: ("s05_assembly_countdown_ignition", 5.5 / 12.0, "20 Countdown Orbit Approach"),
    21: ("s05_assembly_countdown_ignition", 9.0 / 12.0, "21 Ignition Liftoff"),
    22: ("s05_assembly_countdown_ignition", 11.0 / 12.0, "22 Nozzles Overhead Whiteout"),
    23: ("s06_lunar_surface", 1.25 / 8.0, "23 Lunar Regolith"),
    24: ("s06_lunar_surface", 3.75 / 8.0, "24 Flag Shadow"),
    25: ("s06_lunar_surface", 6.5 / 8.0, "25 Lunar Pull-out Reveal"),
    26: ("s07_visor_aurora_finale", 1.0 / 11.0, "26 Visor Zoom-in"),
    27: ("s07_visor_aurora_finale", 2.75 / 11.0, "27 Visor Zoom-out to AURORA Window"),
    28: ("s07_visor_aurora_finale", 4.25 / 11.0, "28 AURORA Flypast"),
    29: ("s07_visor_aurora_finale", 5.75 / 11.0, "29 AURORA Rear Reveal"),
    30: ("s07_visor_aurora_finale", 7.25 / 11.0, "30 Toward Mars"),
    31: ("s07_visor_aurora_finale", 9.5 / 11.0, "31 Finale Dear Mars"),
}


def _part(n: int) -> int:
    return 1 if n <= 10 else 2 if n <= 17 else 3 if n <= 25 else 4


def _keyframe(n: int) -> KeyframeSpec:
    rel = f"frames/{n:02d}_{_NAMES[n]}.jpg"  # relative to docs/opening-previs/storyboard-v5/
    if n in _NEW_LOCAL_T:
        scene_id, local_t, label = _NEW_LOCAL_T[n]
    else:
        v4 = _V4_BY_NUM[V4_FRAME_FOR_V5[n]]
        scene_id, local_t, label = v4.scene_id, v4.local_t, f"{n:02d}{v4.label[2:]}"
    return KeyframeSpec(n, scene_id, SCENE_V5_BY_ID[scene_id].block, _part(n), local_t, label, rel)


KEYFRAMES_31: tuple[KeyframeSpec, ...] = tuple(_keyframe(n) for n in range(1, 32))
