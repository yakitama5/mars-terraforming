#!/usr/bin/env python3
"""Master timeline, 3-block camera structure, and 32-frame specification for Dear Mars OP v4.

Pure Python (zero bpy imports) so local macOS scripts and Colab Blender 4.5 LTS
share the exact same timeline, frame indices, and asset references.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .s02_timing import DURATION as S02_DURATION
from .s02_timing import SIDE_VIEW, screen_frame

FPS = 24
_S02_EXTRA_TIME = S02_DURATION - 13.0
S03_DURATION = 14.0
_S03_EXTRA_TIME = S03_DURATION - 8.0
S04_DURATION = 18.0
_S04_EXTRA_TIME = S04_DURATION - 12.0
TOTAL_DURATION_S = 76.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME
TOTAL_FRAMES = int(round(TOTAL_DURATION_S * FPS))

BlockId = Literal["A", "B", "C"]


@dataclass(frozen=True)
class SceneSpec:
    scene_id: str
    block: BlockId
    title: str
    start_s: float
    end_s: float
    storyboard_frames: tuple[int, ...]
    continuous_from_prev: bool
    transition_in: str  # "none", "continuous", "hard_cut", "fade_in"
    transition_out: str  # "continuous", "hard_cut", "fade_out"

    @property
    def duration_s(self) -> float:
        return self.end_s - self.start_s

    @property
    def start_frame(self) -> int:
        return int(round(self.start_s * FPS)) + 1

    @property
    def end_frame(self) -> int:
        return int(round(self.end_s * FPS))

    @property
    def num_frames(self) -> int:
        return self.end_frame - self.start_frame + 1


@dataclass(frozen=True)
class KeyframeSpec:
    frame_num: int  # 1..32 matching storyboard-v4
    scene_id: str
    block: BlockId
    part: int  # 1, 2, or 3
    local_t: float  # 0.0 .. 1.0 normalized time inside scene_id
    label: str
    storyboard_relpath: str


SCENES: tuple[SceneSpec, ...] = (
    # Block A: Strict Continuous One-Camera (storyboard frames 01–18)
    SceneSpec(
        scene_id="s01_space_aurora_mars",
        block="A",
        title="Starfield -> AURORA 36m Flyby -> Mars & Dear Mars Title",
        start_s=0.0,
        end_s=11.0,
        storyboard_frames=(1, 2, 3, 4),
        continuous_from_prev=False,
        transition_in="fade_in",
        transition_out="continuous",
    ),
    SceneSpec(
        scene_id="s02_mars_sun_savanna",
        block="A",
        title="Mars Ignition -> Bright Sun Descent -> Mammoth Under-Legs -> 3 Hunters Chase",
        start_s=11.0,
        end_s=11.0 + S02_DURATION,
        storyboard_frames=(5, 6, 7, 8, 9, 10),
        continuous_from_prev=True,
        transition_in="continuous",
        transition_out="continuous",
    ),
    SceneSpec(
        scene_id="s03_hunt_moon_sea",
        block="A",
        title="Savanna Dusk Sun->Full Moon -> Moon Closeup -> Moonlit Ocean Pullback",
        start_s=24.0 + _S02_EXTRA_TIME,
        end_s=32.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME,
        storyboard_frames=(11, 12, 13),
        continuous_from_prev=True,
        transition_in="continuous",
        transition_out="continuous",
    ),
    SceneSpec(
        scene_id="s04_workshop_to_pad",
        block="A",
        title="Window Pullback -> 1950s Workshop -> Blueprint 45deg Orbit -> Overhead -> Launchpad Materialize",
        start_s=32.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME,
        end_s=44.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        storyboard_frames=(14, 15, 16, 17, 18),
        continuous_from_prev=True,
        transition_in="continuous",
        transition_out="hard_cut",
    ),
    # Block B: Intentional Multi-Cut Launch Climax (storyboard frames 19–22)
    SceneSpec(
        scene_id="s05_launch_multicut",
        block="B",
        title="Multi-Cut Launch: Cockpit Pair // 5x F-1 Engines // Coastal Rocket Road // S-IVB Separation",
        start_s=44.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        end_s=54.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        storyboard_frames=(19, 20, 21, 22),
        continuous_from_prev=False,
        transition_in="hard_cut",
        transition_out="hard_cut",
    ),
    # Block C: Return to Continuous One-Camera (storyboard frames 23–32)
    # Scene 5 の第1段分離から時間を省略し、ドッキング済み CSM+LM へハードカットで入る。
    # Scene 6 の月の引きから時間を省略し、Scene 7 の LM 降下へハードカットで入る。
    SceneSpec(
        scene_id="s06_csm_to_moon",
        block="C",
        title="CSM+LM Deep Space Push-In -> Zoom-Out Revealing Cratered Moon",
        start_s=54.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        end_s=60.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        storyboard_frames=(23, 24),
        continuous_from_prev=False,
        transition_in="hard_cut",
        transition_out="hard_cut",
    ),
    SceneSpec(
        scene_id="s07_lunar_landing_visor",
        block="C",
        title="LM Lunar Descent -> Flag Planting Pair -> Gold Visor Extreme Closeup Pivot",
        start_s=60.0 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        end_s=67.5 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        storyboard_frames=(25, 26, 27),
        continuous_from_prev=False,
        transition_in="hard_cut",
        transition_out="continuous",
    ),
    SceneSpec(
        scene_id="s08_aurora_mars_finale",
        block="C",
        title="AURORA 3-Panel Window Pullout -> Flypast Orbit -> Rear Reveal -> Mars Approach -> Dear Mars Bookend",
        start_s=67.5 + _S02_EXTRA_TIME + _S03_EXTRA_TIME + _S04_EXTRA_TIME,
        end_s=TOTAL_DURATION_S,
        storyboard_frames=(28, 29, 30, 31, 32),
        continuous_from_prev=True,
        transition_in="continuous",
        transition_out="fade_out",
    ),
)

SCENE_BY_ID: dict[str, SceneSpec] = {s.scene_id: s for s in SCENES}

def _s02_progress(motion: int) -> float:
    return (screen_frame(motion) - 1) / (S02_DURATION * FPS - 1)


KEYFRAMES_32: tuple[KeyframeSpec, ...] = (
    # Part 1 (01-10)
    KeyframeSpec(1, "s01_space_aurora_mars", "A", 1, 0.05, "01 Starfield", "part1_frames/frame_01_starfield.png"),
    KeyframeSpec(2, "s01_space_aurora_mars", "A", 1, 0.34, "02 AURORA Entrance", "part1_frames/frame_02_rocket_entrance.png"),
    KeyframeSpec(3, "s01_space_aurora_mars", "A", 1, 0.64, "03 AURORA -> Mars", "part1_frames/frame_03_rocket_to_mars.png"),
    KeyframeSpec(4, "s01_space_aurora_mars", "A", 1, 0.94, "04 Mars & Dear Mars", "part1_frames/frame_04_mars_title.png"),
    KeyframeSpec(5, "s02_mars_sun_savanna", "A", 1, _s02_progress(39), "05 Mars Igniting", "part1_frames/frame_05_mars_igniting_pullback.png"),
    KeyframeSpec(6, "s02_mars_sun_savanna", "A", 1, _s02_progress(69), "06 Sun Dawn Pullback", "part1_frames/frame_06_sun_pullback_dawn.png"),
    KeyframeSpec(7, "s02_mars_sun_savanna", "A", 1, _s02_progress(132), "07 Bright Sun Descent", "part1_frames/frame_07_bright_sun_sky_descent.png"),
    KeyframeSpec(8, "s02_mars_sun_savanna", "A", 1, _s02_progress(328), "08 Mammoth Under-Legs", "part1_frames/frame_08_mammoth_under_legs.png"),
    KeyframeSpec(9, "s02_mars_sun_savanna", "A", 1, _s02_progress(SIDE_VIEW), "09 Orbit 3 Hunters", "part1_frames/frame_09_camera_orbit_hunters_chase.png"),
    KeyframeSpec(10, "s02_mars_sun_savanna", "A", 1, _s02_progress(480), "10 Wide Savanna Hunt", "part1_frames/frame_10_hunt_wide_pursuit.png"),
    # Part 2 (11-21)
    KeyframeSpec(11, "s03_hunt_moon_sea", "A", 2, 75.0 / 335.0, "11 Dusk Sun->Moon", "part2_frames/frame_11_hunt_dusk_sun_to_moon.png"),
    KeyframeSpec(12, "s03_hunt_moon_sea", "A", 2, 183.0 / 335.0, "12 Full Moon Closeup", "part2_frames/frame_12_full_moon_night_closeup.png"),
    KeyframeSpec(13, "s03_hunt_moon_sea", "A", 2, 315.0 / 335.0, "13 Moonlit Ocean", "part2_frames/frame_13_moonlit_ocean_pullback.png"),
    KeyframeSpec(14, "s04_workshop_to_pad", "A", 2, 91.0 / 431.0, "14 Workshop Window", "part2_frames/frame_14_window_pullback_workshop.png"),
    KeyframeSpec(15, "s04_workshop_to_pad", "A", 2, 171.0 / 431.0, "15 Engineer Drafting", "part2_frames/frame_15_engineer_drafting_blueprint.png"),
    KeyframeSpec(16, "s04_workshop_to_pad", "A", 2, 255.0 / 431.0, "16 45deg Shoulder Orbit", "part2_frames/frame_16_camera_rising_over_desk.png"),
    KeyframeSpec(17, "s04_workshop_to_pad", "A", 2, 327.0 / 431.0, "17 Blueprint Overhead", "part2_frames/frame_17_white_blueprint_overhead.png"),
    KeyframeSpec(18, "s04_workshop_to_pad", "A", 2, 403.0 / 431.0, "18 Saturn V on Pad", "part2_frames/frame_18_saturn_v_on_pad.png"),
    KeyframeSpec(19, "s05_launch_multicut", "B", 2, 0.12, "19 Cockpit Pair", "part2_frames/frame_19_launch_capsule_interior.png"),
    KeyframeSpec(20, "s05_launch_multicut", "B", 2, 0.38, "20 5x F-1 Engines", "part2_frames/frame_20_launch_engine_closeup.png"),
    KeyframeSpec(21, "s05_launch_multicut", "B", 2, 0.64, "21 Rocket Road", "part2_frames/frame_21_launch_rocket_road.png"),
    # Part 3 (22-32)
    KeyframeSpec(22, "s05_launch_multicut", "B", 3, 0.88, "22 S-IVB Separation", "part3_frames/frame_22_stage_separation_space.png"),
    KeyframeSpec(23, "s06_csm_to_moon", "C", 3, 0.30, "23 CSM+LM Push-In", "part3_frames/frame_23_space_rocket_pushin.png"),
    KeyframeSpec(24, "s06_csm_to_moon", "C", 3, 0.88, "24 Zoom-Out Moon", "part3_frames/frame_24_zoomout_rocket_moon.png"),
    KeyframeSpec(25, "s07_lunar_landing_visor", "C", 3, 0.22, "25 LM Descent", "part3_frames/frame_25_lunar_landing_descent.png"),
    KeyframeSpec(26, "s07_lunar_landing_visor", "C", 3, 0.58, "26 Lunar Flag Pair", "part3_frames/frame_26_lunar_flag_planting.png"),
    KeyframeSpec(27, "s07_lunar_landing_visor", "C", 3, 0.94, "27 Gold Visor Pivot", "part3_frames/frame_27_visor_extreme_closeup.png"),
    KeyframeSpec(28, "s08_aurora_mars_finale", "C", 3, 0.10, "28 AURORA Window", "part3_frames/frame_28_window_pullout_closeup.png"),
    KeyframeSpec(29, "s08_aurora_mars_finale", "C", 3, 0.32, "29 AURORA Flypast", "part3_frames/frame_29_aurora_flypast.png"),
    KeyframeSpec(30, "s08_aurora_mars_finale", "C", 3, 0.56, "30 AURORA Rear Reveal", "part3_frames/frame_30_aurora_reveal.png"),
    KeyframeSpec(31, "s08_aurora_mars_finale", "C", 3, 0.78, "31 Toward Mars", "part3_frames/frame_31_toward_mars.png"),
    KeyframeSpec(32, "s08_aurora_mars_finale", "C", 3, 0.95, "32 Finale Dear Mars", "part3_frames/frame_32_finale_dearmars_logo.png"),
)

# Canonical Blender-ready Tripo GLB catalog (relative to tripo_blender/ dir)
S05_DETAIL = ('s05_console_main.glb', 's05_panel_breaker.glb', 's05_seat.glb', 's05_window_frame.glb', 's05_ceiling_hatch.glb', 's05_wall_pipes.glb', 's05_control_stick.glb', 's05_rocket_engines_f1.glb', 's05_hold_down_clamp.glb', 's05_tail_service_mast.glb', 's05_launch_tower_section.glb', 's05_water_deluge_manifold.glb')

TRIPO_ASSETS: dict[str, str] = {
    **{n[:-4]: n for n in S05_DETAIL},
    "aurora_36m": "ship_aurora_36m.glb",
    "aurora_cockpit": "ship_aurora_cockpit_detail.glb",
    "mammoth": "char_mammoth.glb",
    "hunter_a": "char_hunter_a.glb",
    "hunter_b": "char_hunter_b.glb",
    "hunter_c": "char_hunter_c.glb",
    "spear": "prop_prehistoric_spear.glb",
    "acacia_a": "env_savanna_acacia_a.glb",
    "acacia_b": "env_savanna_acacia_b.glb",
    "s02_acacia_a_hero": "env_savanna_acacia_a_hero.glb",
    "s02_acacia_b_hero": "env_savanna_acacia_b_hero.glb",
    "s02_sandstone_shelves": "env_s02_sandstone_shelves.glb",
    "von_braun": "char_von_braun.glb",
    "von_braun_4k": "char_von_braun_4k.glb",
    "von_braun_v35_4k": "char_von_braun_v35_4k.glb",
    "saturn_v": "prop_model_rocket_3_saturn_v.glb",
    "f1_engine": "prop_f1_engine_bell.glb",
    "s05_f1_engine_4k": "prop_f1_engine_bell_4k.glb",
    "bankers_lamp": "prop_bankers_lamp.glb",
    "model_rocket_1": "prop_model_rocket_1.glb",
    "model_rocket_2": "prop_model_rocket_2.glb",
    "workshop_chair": "prop_workshop_chair.glb",
    "workshop_books": "prop_workshop_books.glb",
    "drafting_pencil_4k": "prop_drafting_pencil_4k.glb",
    "drafting_pencil_v3_4k": "prop_drafting_pencil_v3_4k.glb",   # Scene 4 pencil (no engraving, no protrusions); v1 above is kept for A/B only
    "saturn_v_lut_v2_open_4k": "prop_saturn_v_lut_v2_open_4k.glb",   # Scene 4 F18 red launch umbilical tower (v2 with the dark inner core removed)
    "shelf_books_row_4k": "prop_shelf_books_row_4k.glb",
    "vintage_mug_4k": "prop_vintage_mug_4k.glb",
    "vab_complex_4k": "prop_vab_complex_4k.glb",
    # Scene 4 desk props (2026-12-10 props team, docs/opening-previs/render-inputs.md): glTF Y-up, real size baked in, origin = XZ bbox centre, base on y=0
    "desk_compass_4k": "prop_drafting_compass_4k.glb",
    "desk_set_squares_4k": "prop_set_squares_4k.glb",
    "desk_protractor_4k": "prop_protractor_4k.glb",
    "desk_technical_pen_4k": "prop_technical_pen_4k.glb",
    "desk_ink_bottle_4k": "prop_ink_bottle_4k.glb",
    "desk_round_spectacles_4k": "prop_round_spectacles_4k.glb",
    "desk_magnifying_glass_4k": "prop_magnifying_glass_4k.glb",
    "desk_pencil_cup_2k": "prop_pencil_cup_2k.glb",
    "holddown_clamp": "prop_holddown_clamp.glb",
    "apollo_chair": "prop_apollo_cockpit_chair.glb",
    "apollo_csm": "ship_apollo_csm.glb",
    "apollo_lm": "ship_apollo_lm.glb",
    "sivb_stage": "prop_sivb_spent_stage.glb",
    "astro_female": "char_astronaut_apollo_female.glb",
    "s05_astro_female_4k": "char_astronaut_apollo_female_4k.glb",
    "s05_astro_male_4k": "char_astronaut_apollo_male_4k.glb",
    "astro_male": "char_astronaut_apollo_male.glb",
    "astro_mars": "char_astronaut_mars_future.glb",
    "lunar_boulder_a": "env_lunar_boulder_a.glb",
    "lunar_boulder_b": "env_lunar_boulder_b.glb",
    "lunar_boulder_c": "env_lunar_boulder_c.glb",
    # Animation clips
    "anim_mammoth_run": "anim_mammoth_run.glb",
    "anim_hunter_a_run": "anim_hunter_a_run.glb",
    "anim_hunter_b_run": "anim_hunter_b_run.glb",
    "anim_hunter_c_run": "anim_hunter_c_run.glb",
}

# Scene 4 hero engineer: user-supplied Tripo Studio FBX (Mixamo-style 65-bone rig, A-pose, faces -Y, 0.9995 m native height).
# Directory layout (relative to tripo_blender/): <dir>/tripo_convert_*.fbx + <dir>/<fbx stem>.fbm/{tripo_rgb_*.jpg 8192^2 sRGB,
# tripo_normal_*.jpg 4096^2 Non-Color, tripo_*_roughness.jpg / tripo_*_metallic.jpg 4096^2 Non-Color}. The FBX only auto-links
# RGB + Normal, so v4/s04_von_braun_v40.py wires all four maps explicitly. The directory is gitignored with the other Tripo assets
# (see docs/opening-previs/render-inputs.md for the SHA-256 table).
TRIPO_ASSET_DIRS: dict[str, str] = {
    "von_braun_v40": "char_von_braun_v40",
}

# Scene 2 ships its matching mesh and animation with the shot's own code bundle.
S02_MAMMOTH_ASSETS = (
    "assets/s02_mammoth/char_mammoth_s02_anatomical.glb",
    "assets/s02_mammoth/anim_mammoth_s02_anatomical_run.glb",
)

# Scene 4 ships its lightweight Forma v0.4.2 desk instrument GLBs with the code bundle (the simple Forma drafting compass was replaced by the Tripo
# prop_drafting_compass_4k.glb in qa_v40_3 and is no longer bundled).
S04_FORMA_ASSETS = (
    "assets/forma_s04/s04_ceramic_mug.glb",
    "assets/forma_s04/s04_slide_rule.glb",
    "assets/forma_s04/s04_brass_compass_case.glb",
    "assets/forma_s04/s04_brass_ruler.glb",
    "assets/forma_s04/s04_drafting_pencil.glb",
)

# 2D Planetary, Cosmos & Production Textures (relative to tools/previs_onecut/)
TEXTURE_ASSETS: dict[str, str] = {
    "mars_albedo": "assets/planets/mars_viking_albedo_4k.jpg",
    "mars_normal": "assets/planets/mars_mola_normal_2k.png",
    "earth_day": "assets/planets/earth_blue_marble_day_2k.jpg",
    "earth_clouds": "assets/planets/earth_blue_marble_clouds_2k.png",
    "earth_night": "assets/planets/earth_black_marble_night_2k.jpg",
    "moon_albedo": "assets/planets/moon.jpg",
    "milky_way": "assets/cosmos/eso0932a_milky_way.jpg",
    "blueprint_2d": "assets/textures_v4/tex_saturn_v_blueprint_clean.png",
    "flag_2d": "assets/textures_v4/tex_international_flag_clean.png",
    "mli_fold_normal": "assets/textures_v4/mli_fold_normal.png",
    "mli_fold_roughness": "assets/textures_v4/mli_fold_roughness.png",
    "aurora_panels_color": "assets/textures_v4/aurora_panels_color.png",
    "aurora_panels_finish": "assets/textures_v4/aurora_panels_finish.png",
    "aurora_panels_normal": "assets/textures_v4/aurora_panels_normal.png",
    "mars_painterly": "assets/textures_v4/mars_painterly_2k.jpg",
    "s02_cirrus_density": "assets/textures_v4/s02_cirrus_density.png",
    "s02_cloud_bank": "assets/textures_v4/s02_cloud_bank.vdb",
    "s02_cloud_scattered": "assets/textures_v4/s02_cloud_scattered.vdb",
    "s02_tugela_relief": "assets/textures_v4/s02_tugela_relief.png",
    "s02_draken_relief": "assets/textures_v4/s02_draken_relief.png",
    "s02_rock_face_color": "assets/textures_v4/s02_rock_face_color.jpg",
    "s02_rock_face_relief": "assets/textures_v4/s02_rock_face_relief.jpg",
    "s02_rock_face_arm": "assets/textures_v4/s02_rock_face_arm.jpg",
    "s02_rocky_terrain_color": "assets/textures_v4/s02_rocky_terrain_color.jpg",
    "s02_rocky_terrain_relief": "assets/textures_v4/s02_rocky_terrain_relief.jpg",
}

RENDER_PROFILES: dict[str, dict[str, object]] = {
    "asset_qa": {
        "width": 960,
        "height": 540,
        "samples": 24,
        "fps": 24,
        "frame_step": 1,
        "adaptive_threshold": 0.03,
    },
    "keyframe_qa": {
        "width": 960,
        "height": 540,
        "samples": 20,
        "fps": 24,
        "frame_step": 1,
        "adaptive_threshold": 0.03,
    },
    "previs_12fps": {
        "width": 1280,
        "height": 720,
        "samples": 16,
        "fps": 24,
        "frame_step": 2,
        "adaptive_threshold": 0.04,
    },
    "previs_24fps": {
        "width": 1280,
        "height": 720,
        "samples": 24,
        "fps": 24,
        "frame_step": 1,
        "adaptive_threshold": 0.025,
    },
    "master_1080p": {
        "width": 1920,
        "height": 1080,
        "samples": 48,
        "fps": 24,
        "frame_step": 1,
        "adaptive_threshold": 0.015,
    },
}


def resolve_tripo_dir(override: str | Path | None = None) -> Path:
    if override:
        return Path(override).resolve()
    v4_dir = Path(__file__).resolve().parent
    return (v4_dir.parent / "assets" / "tripo_blender").resolve()


def resolve_texture(key: str, previs_root: Path | None = None) -> Path | None:
    root = previs_root or Path(__file__).resolve().parent.parent
    rel = TEXTURE_ASSETS.get(key)
    if not rel:
        return None
    p = (root / rel).resolve()
    if p.exists():
        return p
    # Fallback to docs/opening-previs/tripo-refs/batch_d_env_textures/ in repo
    repo_root = root.parent.parent
    alt = repo_root / "docs/opening-previs/tripo-refs/batch_d_env_textures" / Path(rel).name
    if alt.exists():
        return alt.resolve()
    return None
