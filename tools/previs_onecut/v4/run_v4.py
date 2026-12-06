#!/usr/bin/env python3
"""Headless Blender 4.5 LTS entrypoint for Dear Mars Opening Movie v4.

Modes:
  --mode asset_qa   : Render 4-panel verification of all 4 zero-credit touch-ups (~20s on T4)
  --mode keyframes  : Render all 32 storyboard v4 keyframes + 3 part contact sheets (~90s on T4)
  --mode render     : Render full motion frames for selected scenes & stitch final MP4

Example (on Google Colab Tesla T4):
  /opt/blender-4.5/blender --background --factory-startup --python-exit-code 1 \
      --python tools/previs_onecut/v4/run_v4.py -- \
      --mode keyframes --profile keyframe_qa \
      --tripo-dir /content/tripo_blender --output-dir /content/out_v4
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
PREVIS_ROOT = V4_DIR.parent
REPO_ROOT = PREVIS_ROOT.parent.parent
for p in (str(PREVIS_ROOT), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from v4.blender_common import (  # noqa: E402
    add_light,
    aim_camera,
    apply_mammoth_eyes,
    apply_mirror_gold_visor,
    attach_glb_action,
    build_clean_prehistoric_spear,
    build_earth_planet,
    build_starfield_world,
    create_camera,
    load_tripo_asset,
    pose_tripo_biped,
    reset_scene,
    transfer_mars_astronaut_rig,
)
from v4.spec import FPS, KEYFRAMES_32, SCENE_BY_ID, SCENES, resolve_tripo_dir  # noqa: E402


SCENE_MODULES: dict[str, str] = {
    "s01_space_aurora_mars": "v4.scenes.s01_space_aurora_mars",
    "s02_mars_sun_savanna": "v4.scenes.s02_mars_sun_savanna",
    "s03_hunt_moon_sea": "v4.scenes.s03_hunt_moon_sea",
    "s04_workshop_to_pad": "v4.scenes.s04_workshop_to_pad",
    "s05_launch_multicut": "v4.scenes.s05_launch_multicut",
    "s06_csm_to_moon": "v4.scenes.s06_csm_to_moon",
    "s07_lunar_landing_visor": "v4.scenes.s07_lunar_landing_visor",
    "s08_aurora_mars_finale": "v4.scenes.s08_aurora_mars_finale",
}


def _make_grid(image_paths: list[tuple[str, Path]], out_path: Path, cols: int, thumb_w: int = 640, thumb_h: int = 360) -> None:
    """Assemble labeled contact sheet via Pillow (fallback ffmpeg tile)."""
    try:
        from PIL import Image, ImageDraw  # type: ignore[import-not-found]

        rows = math.ceil(len(image_paths) / cols)
        canvas = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (14, 17, 23))
        draw = ImageDraw.Draw(canvas)
        for idx, (label, path) in enumerate(image_paths):
            if not path.exists():
                continue
            im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            r, c = divmod(idx, cols)
            x, y = c * thumb_w, r * thumb_h
            canvas.paste(im, (x, y))
            draw.rectangle([x + 6, y + 6, x + min(thumb_w - 6, 14 + len(label) * 8), y + 28], fill=(10, 12, 18))
            draw.text((x + 12, y + 11), label, fill=(240, 232, 195))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path, quality=92)
        print(f"[GRID] Saved {out_path} ({cols}x{rows})")
    except Exception as exc:
        print(f"[WARN] Pillow grid failed ({exc}); skipping {out_path}")


def run_asset_qa(out_dir: Path, profile: str, tripo_dir: Path) -> None:
    """Verify all 4 zero-credit Blender touch-ups visually on Colab T4."""
    import bpy  # type: ignore[import-not-found]

    qa_dir = out_dir / "asset_qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    panels: list[tuple[str, Path]] = []

    # Panel 1: Mammoth Eyes + Gallop Pose
    scene = reset_scene(profile)
    build_starfield_world(scene, sky_blend=1.0, sky_horizon_color=(0.82, 0.72, 0.56), sky_zenith_color=(0.24, 0.44, 0.76), previs_root=PREVIS_ROOT)
    m = load_tripo_asset("mammoth", target_height=3.6, tripo_dir=tripo_dir)
    apply_mammoth_eyes(m)
    if m["armature"]:
        attach_glb_action(m["armature"], "anim_mammoth_run", cyclic=True, strip_location=True, tripo_dir=tripo_dir)
    add_light("Key", "SUN", (10, -10, 12), energy=5.0, color=(1.0, 0.92, 0.78), target=(0, 0, 2))
    add_light("Fill", "AREA", (-5, -5, 4), energy=120.0, color=(0.7, 0.85, 1.0), target=(1, 0, 2.5), size=4.0)
    cam = create_camera("Cam_QA1", lens=55.0)
    aim_camera(cam, (3.2, -2.1, 2.65), (0.85, 0.0, 2.35), lens=55.0)
    scene.frame_set(4)
    p1 = qa_dir / "01_mammoth_eyes.png"
    scene.render.filepath = str(p1)
    bpy.ops.render.render(write_still=True)
    panels.append(("1. Mammoth Eyes + Gallop", p1))

    # Panel 2: Mirror Gold Visor reflecting bright Earth (astronaut rotated -90 deg to face camera -Y!)
    scene = reset_scene(profile)
    build_starfield_world(scene, milky_way_strength=0.2, sky_blend=0.0, previs_root=PREVIS_ROOT)
    af = load_tripo_asset("astro_female", target_height=1.74, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(af)
    af["root"].rotation_euler = (0.0, 0.0, math.radians(-90.0))
    build_earth_planet("QA_EarthReflect", location=(0.25, -2.4, 1.75), radius=0.85, previs_root=PREVIS_ROOT)
    add_light("Key", "SUN", (6, -5, 5), energy=6.5, color=(1.0, 0.96, 0.90), target=(0, 0, 1.5))
    cam = create_camera("Cam_QA2", lens=65.0)
    aim_camera(cam, (0.24, -0.78, 1.55), (0.0, 0.0, 1.53), lens=65.0)
    p2 = qa_dir / "02_mirror_gold_visor.png"
    scene.render.filepath = str(p2)
    bpy.ops.render.render(write_still=True)
    panels.append(("2. Mirror Gold Visor + Earth", p2))

    # Panel 3: Clean Single-Shaft Prehistoric Spear (tip at +X!)
    scene = reset_scene(profile)
    build_starfield_world(scene, sky_blend=1.0, sky_horizon_color=(0.35, 0.38, 0.42), sky_zenith_color=(0.15, 0.18, 0.22), previs_root=PREVIS_ROOT)
    build_clean_prehistoric_spear(length=2.15, tripo_dir=tripo_dir)
    add_light("Key", "SUN", (5, -5, 6), energy=5.0, target=(0, 0, 0))
    cam = create_camera("Cam_QA3", lens=45.0)
    aim_camera(cam, (0.55, -1.65, 0.35), (0.45, 0.0, 0.0), lens=45.0)
    p3 = qa_dir / "03_clean_spear.png"
    scene.render.filepath = str(p3)
    bpy.ops.render.render(write_still=True)
    panels.append(("3. Clean Single-Shaft Spear", p3))

    # Panel 4: Mars Future Astronaut with Transferred 78-Bone Rig (Seated Pose facing -Y!)
    scene = reset_scene(profile)
    build_starfield_world(scene, milky_way_strength=0.15, sky_blend=0.0, previs_root=PREVIS_ROOT)
    donor = load_tripo_asset("astro_male", target_height=1.82, tripo_dir=tripo_dir)
    mars_a = load_tripo_asset("astro_mars", target_height=1.82, tripo_dir=tripo_dir)
    transfer_mars_astronaut_rig(mars_a, donor)
    apply_mirror_gold_visor(mars_a)
    for o in donor["objects"]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(donor["root"], do_unlink=True)
    mars_a["root"].rotation_euler = (0.0, 0.0, math.radians(-90.0))
    pose_tripo_biped(mars_a["armature"], {
        "L_Thigh": (0.0, -82.0, 0.0), "R_Thigh": (0.0, -82.0, 0.0),
        "L_Calf": (0.0, 82.0, 0.0), "R_Calf": (0.0, 82.0, 0.0),
        "L_Upperarm": (-52.0, 0.0, -38.0), "R_Upperarm": (52.0, 0.0, 38.0),
        "L_Forearm": (0.0, -45.0, -18.0), "R_Forearm": (0.0, -45.0, 18.0),
        "Head": (0.0, 8.0, -10.0),
    })
    add_light("Cyan", "POINT", (1.2, -1.6, 1.6), energy=110.0, color=(0.25, 0.85, 1.0))
    add_light("Amber", "POINT", (-1.2, -1.4, 1.3), energy=90.0, color=(1.0, 0.65, 0.22))
    cam = create_camera("Cam_QA4", lens=40.0)
    aim_camera(cam, (1.1, -2.1, 1.25), (0.0, 0.0, 1.05), lens=40.0)
    p4 = qa_dir / "04_mars_suit_78bone_rig.png"
    scene.render.filepath = str(p4)
    bpy.ops.render.render(write_still=True)
    panels.append(("4. Mars Suit (78-Bone Transfer)", p4))

    _make_grid(panels, out_dir / "v4_asset_qa_4panel.jpg", cols=2, thumb_w=640, thumb_h=360)


def run_keyframes(out_dir: Path, profile: str, tripo_dir: Path, scene_filter: set[str] | None = None) -> None:
    """Render all 32 Storyboard v4 exact keyframes and assemble comparison boards."""
    import bpy  # type: ignore[import-not-found]

    kf_dir = out_dir / "keyframes_32"
    kf_dir.mkdir(parents=True, exist_ok=True)

    rendered_all: list[tuple[str, Path]] = []
    by_part: dict[int, list[tuple[str, Path]]] = {1: [], 2: [], 3: []}
    timings: list[dict[str, Any]] = []

    for sc_spec in SCENES:
        if scene_filter and sc_spec.scene_id not in scene_filter:
            continue
        kfs = [k for k in KEYFRAMES_32 if k.scene_id == sc_spec.scene_id]
        if not kfs:
            continue

        t0 = time.time()
        print(f"\n=== [KEYFRAMES] Building {sc_spec.scene_id} ({len(kfs)} keyframes) ===")
        scene = reset_scene(profile)
        mod = importlib.import_module(SCENE_MODULES[sc_spec.scene_id])
        mod.build_scene(scene, tripo_dir=tripo_dir, previs_root=PREVIS_ROOT)
        build_s = time.time() - t0
        print(f"[BUILD] {sc_spec.scene_id} ready in {build_s:.1f}s")

        for kf in kfs:
            f_idx = max(1, min(sc_spec.num_frames, int(round(1 + kf.local_t * (sc_spec.num_frames - 1)))))
            scene.frame_set(f_idx)
            out_png = kf_dir / f"kf_{kf.frame_num:02d}_{sc_spec.scene_id}.png"
            t_r = time.time()
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)
            dt = time.time() - t_r
            print(f"  [KF {kf.frame_num:02d}/32] {kf.label:24s} (f={f_idx:3d}/{sc_spec.num_frames}) -> {dt:.2f}s")
            rendered_all.append((kf.label, out_png))
            by_part[kf.part].append((kf.label, out_png))
            timings.append({"frame_num": kf.frame_num, "scene_id": sc_spec.scene_id, "label": kf.label, "render_s": round(dt, 2)})

    if by_part[1]:
        _make_grid(by_part[1], out_dir / "v4_part1_10frames.jpg", cols=5, thumb_w=512, thumb_h=288)
    if by_part[2]:
        _make_grid(by_part[2], out_dir / "v4_part2_11frames.jpg", cols=4, thumb_w=512, thumb_h=288)
    if by_part[3]:
        _make_grid(by_part[3], out_dir / "v4_part3_11frames.jpg", cols=4, thumb_w=512, thumb_h=288)
    if rendered_all:
        _make_grid(rendered_all, out_dir / "v4_all32_keyframes.jpg", cols=4, thumb_w=480, thumb_h=270)

    (out_dir / "keyframes_report.json").write_text(json.dumps(timings, indent=2), encoding="utf-8")


def run_full_render(out_dir: Path, profile: str, tripo_dir: Path, scene_filter: set[str] | None = None) -> None:
    """Render full motion sequences per scene and stitch into a unified MP4."""
    import bpy  # type: ignore[import-not-found]

    frames_root = out_dir / f"frames_{profile}"
    frames_root.mkdir(parents=True, exist_ok=True)
    clips: list[Path] = []

    for sc_spec in SCENES:
        if scene_filter and sc_spec.scene_id not in scene_filter:
            continue
        sc_dir = frames_root / sc_spec.scene_id
        sc_dir.mkdir(parents=True, exist_ok=True)
        clip_mp4 = out_dir / f"{sc_spec.scene_id}_{profile}.mp4"

        print(f"\n=== [RENDER] {sc_spec.scene_id} ({sc_spec.num_frames} frames @ {profile}) ===")
        scene = reset_scene(profile)
        mod = importlib.import_module(SCENE_MODULES[sc_spec.scene_id])
        mod.build_scene(scene, tripo_dir=tripo_dir, previs_root=PREVIS_ROOT)

        step = scene.frame_step
        t0 = time.time()
        rendered_count = 0
        for f in range(1, sc_spec.num_frames + 1, step):
            out_png = sc_dir / f"frame_{f:04d}.png"
            if out_png.exists() and out_png.stat().st_size > 2048:
                continue
            scene.frame_set(f)
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)
            rendered_count += 1
        print(f"[DONE] {sc_spec.scene_id}: rendered {rendered_count} frames in {time.time() - t0:.1f}s")

        # Encode scene clip via ffmpeg (if step==2, encode at 12fps and output 24fps smooth)
        eff_fps = max(1, FPS // step)
        cmd = [
            "ffmpeg", "-y", "-framerate", str(eff_fps),
            "-pattern_type", "glob", "-i", str(sc_dir / "frame_*.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-r", str(FPS),
            str(clip_mp4),
        ]
        subprocess.run(cmd, check=True)
        clips.append(clip_mp4)

    if len(clips) > 1:
        concat_txt = out_dir / f"concat_{profile}.txt"
        concat_txt.write_text("".join(f"file '{c.resolve()}'\n" for c in clips), encoding="utf-8")
        master_mp4 = out_dir / f"dear_mars_op_v4_{profile}.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-movflags", "+faststart",
             str(master_mp4)],
            check=True,
        )
        print(f"\n[MASTER MP4] {master_mp4}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    p = argparse.ArgumentParser(description="Dear Mars Opening Movie v4 Blender 4.5 LTS Runner")
    p.add_argument("--mode", choices=["asset_qa", "keyframes", "render", "dry_run"], default="keyframes")
    p.add_argument("--profile", default="keyframe_qa")
    p.add_argument("--tripo-dir", default=None)
    p.add_argument("--output-dir", default="/content/out_v4")
    p.add_argument("--scenes", default="all", help="Comma-separated scene IDs (e.g. s01_space_aurora_mars,s02_mars_sun_savanna) or 'all'")
    return p.parse_args(argv)


def main() -> None:
    args = parse_args(sys.argv[1:])
    tripo_dir = resolve_tripo_dir(args.tripo_dir)
    out_dir = Path(args.output_dir).resolve()
    if args.mode == "dry_run":
        print(f"[DRY-RUN] Scenes: {len(SCENES)}, Keyframes: {len(KEYFRAMES_32)}, Tripo dir: {tripo_dir}")
        missing = [k for k, v in SCENE_MODULES.items() if k not in SCENE_BY_ID]
        assert not missing, f"Scene mismatch: {missing}"
        print("[DRY-RUN] OK")
        return

    out_dir.mkdir(parents=True, exist_ok=True)

    scene_filter = None
    if args.scenes and args.scenes.lower() != "all":
        scene_filter = {s.strip() for s in args.scenes.split(",") if s.strip()}
        unknown = scene_filter - set(SCENE_BY_ID.keys())
        if unknown:
            raise ValueError(f"Unknown scene IDs: {sorted(unknown)}")

    if args.mode == "asset_qa":
        run_asset_qa(out_dir, args.profile, tripo_dir)
    elif args.mode == "keyframes":
        run_keyframes(out_dir, args.profile, tripo_dir, scene_filter)
    elif args.mode == "render":
        run_full_render(out_dir, args.profile, tripo_dir, scene_filter)


if __name__ == "__main__":
    main()
