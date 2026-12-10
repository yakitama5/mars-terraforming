#!/usr/bin/env python3
"""Scene 4 still-QA boards and seam metrics (PIL + numpy only, no Blender, no scipy).

Input : a render directory written by s04_stills_qa.py (kf_14..kf_18, cu1..cu6, ex1..ex4, f001, f016, f331, f332, f344, f351, f358
        PNGs + qa_manifest.json + qa_metrics.json) and the repository's storyboard / Scene 3 last frame.
Output: the published still set and the four review boards in --out-dir:
          compare_s04_workshop_to_pad.jpg   3200x772  storyboard v4 (top) vs render (bottom), Frame 14..18
          board_closeups.jpg                1280x1080 CU1..CU6, 2 x 3 panels of 640x360
          board_transition.jpg              1920x720  f=331 332 344 351 358 404 (3 x 2 panels), SSIM label on f=332
          board_extras.jpg                  1280x720  EX1..EX4 (2 x 2 panels of 640x360)
          compare_s03_end_vs_s04_start.jpg  1920x360  Scene 3 last frame | Scene 4 f=001 | 5x difference
          board_props.jpg                   1920x720  qa_v40_3 desk props: pr_back, pr_front, pr_top (QA cameras) over kf_14, kf_15, kf_16   (only when pr_* exist)
          board_arms.jpg                    1280x720  qa_v40_3 arm layout: overhead ov14 / ov16 above kf_14 / kf_16, with the spread metrics   (only when ov14 / ov16 exist)
          board_before_after.jpg            1920x1440 storyboard | previous set (--before-dir) | this set for F14 / F15 / F16 / F17   (only with --before-dir)
          s03_to_s04_seam_metrics.json, f331_to_f332_seam_metrics.json, qa_manifest.json (copy, with the published file names)

Seam metric method (identical to the one that produced the recorded 0.958505 of qa_v40_1, reproduced to 6 digits on the old frames):
  Rec.709 luma (0.2126 R + 0.7152 G + 0.0722 B) of the sRGB-ENCODED 0..1 values, both frames at 1280x720 (the 1080p Scene 3 last frame is
  resized with PIL LANCZOS), SSIM = uniform 11x11 window, symmetric border handling (scipy.ndimage.uniform_filter default), population
  covariance, C1 = 0.01^2, C2 = 0.03^2, mean over the whole region; PSNR / MAE on the same luma; delta_luma_pct = (mean_b - mean_a) / mean_a.

    python3 tools/previs_onecut/v4/s04_stills_boards.py --render-dir <run dir> --out-dir docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_3
        --before-dir docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_2
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[3]
QA_ROOT = REPO_ROOT / "docs/opening-previs/v4-qa"
STORYBOARD_DIR = REPO_ROOT / "docs/opening-previs/storyboard-v4/part2_frames"
S03_LAST = QA_ROOT / "s03_hunt_moon_sea/scene3_last.png"

TILE = (640, 360)
NAVY = (19, 24, 33)
GOLD = (214, 178, 96)
CHIP = (10, 12, 18)

STORYBOARD_FRAMES = [
    ("kf_14", "frame_14_window_pullback_workshop.png", "Frame 14  Window pullback"),
    ("kf_15", "frame_15_engineer_drafting_blueprint.png", "Frame 15  Drafting the blueprint"),
    ("kf_16", "frame_16_camera_rising_over_desk.png", "Frame 16  Camera rising over the desk"),
    ("kf_17", "frame_17_white_blueprint_overhead.png", "Frame 17  White blueprint overhead"),
    ("kf_18", "frame_18_saturn_v_on_pad.png", "Frame 18  Saturn V on the pad"),
]

# published file names: <key>_f<frame>_<slug>.png (kf keep the qa_v40_1 style)
SLUGS = {
    "kf_14": "s04_workshop_to_pad", "kf_15": "s04_workshop_to_pad", "kf_16": "s04_workshop_to_pad", "kf_17": "s04_workshop_to_pad", "kf_18": "s04_workshop_to_pad",
    "cu1": "f14_profile_hairline_sideburn_gaze", "cu2": "f15_brow_eyes_hairline_sideburn", "cu3": "f15_pencil_grip_desk_contact",
    "cu4": "f16_hands_ruler_blueprint_ink", "cu5": "f15_eye_iris_skin_hairline_88mm", "cu6": "f18_coast_dunes_vab_ocean_crop",
    "ex1": "f14_camera_retreat_after_f16", "ex2": "f14_camera_prearrival", "ex3": "blink_in_progress", "ex4": "gaze_shift_f14_to_f15",
}
CLOSEUP_LABELS = {
    "cu1": "CU1: F14 Profile, Hairline / Sideburn, Gaze & Chin Fist",
    "cu2": "CU2: F15 Brow, Eyes, Hairline & Sideburn",
    "cu3": "CU3: F15 Tripod Pencil Grip & Desk Contact",
    "cu4": "CU4: F16 Hands, Ruler & Blueprint Ink",
    "cu5": "CU5: F15 Eye Iris, Skin & Hairline 88mm",
    "cu6": "CU6: F18 Coastal Dunes, 4K VAB & Ocean Crop",
}
TRANSITION = [("f331", "f=331 (3D Blueprint)"), ("f332", "f=332 (Swap SSIM={ssim})"), ("f344", "f=344 (Fibrous Paper Melt)"),
              ("f351", "f=351 (Ink-to-3D Rocket Morph)"), ("f358", "f=358 (Final Rocket Ink Fade)"), ("kf_18", "f=404 (Frame 18 Sunrise Hero)")]
CU6_CROP_1080P = (0, 360, 1280, 1080)   # lower-left 2/3 of the 1080p F18 hero frame: VAB, ocean, dunes, tower foot


# ---------------------------------------------------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------------------------------------------------

def load_rgb01(path: Path, size: tuple[int, int] | None = None) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    if size is not None and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im).astype(np.float64) / 255.0


def luma709(a: np.ndarray) -> np.ndarray:
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


def _uniform_filter(a: np.ndarray, win: int) -> np.ndarray:
    """Separable box mean, same size, symmetric (edge-repeating) border like scipy.ndimage.uniform_filter(mode='reflect')."""
    lo, hi = win // 2, win - 1 - win // 2

    def one_axis(x: np.ndarray, axis: int) -> np.ndarray:
        pad = [(0, 0), (0, 0)]
        pad[axis] = (lo, hi)
        xp = np.pad(x, pad, mode="symmetric")
        c = np.cumsum(xp, axis=axis, dtype=np.float64)
        zero = np.zeros_like(np.take(c, [0], axis=axis))
        c = np.concatenate([zero, c], axis=axis)
        n = x.shape[axis]
        return (np.take(c, range(win, win + n), axis=axis) - np.take(c, range(0, n), axis=axis)) / win

    return one_axis(one_axis(a, 0), 1)


def ssim_luma(a: np.ndarray, b: np.ndarray, win: int = 11) -> float:
    ux, uy = _uniform_filter(a, win), _uniform_filter(b, win)
    vx = _uniform_filter(a * a, win) - ux * ux
    vy = _uniform_filter(b * b, win) - uy * uy
    vxy = _uniform_filter(a * b, win) - ux * uy
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    s = ((2 * ux * uy + c1) * (2 * vxy + c2)) / ((ux * ux + uy * uy + c1) * (vx + vy + c2))
    return float(s.mean())


def luma_metrics(la: np.ndarray, lb: np.ndarray) -> dict[str, float]:
    mse = float(np.mean((la - lb) ** 2))
    ma, mb = float(la.mean()), float(lb.mean())
    return {
        "luma_ssim": round(ssim_luma(la, lb), 6),
        "psnr_db": round(float(10.0 * np.log10(1.0 / max(mse, 1e-12))), 2),
        "mae": round(float(np.mean(np.abs(la - lb))), 5),
        "mean_luma_a": round(ma, 4),
        "mean_luma_b": round(mb, 4),
        "delta_luma_pct": round((mb - ma) / max(ma, 1e-9) * 100.0, 2),
    }


def region_metrics(la: np.ndarray, lb: np.ndarray) -> dict[str, dict[str, float]]:
    h, w = la.shape
    boxes = {
        "full_frame": (0, h, 0, w),
        "upper_sky_moon_y0_50pct": (0, h // 2, 0, w),
        "lower_ocean_y50_100pct": (h // 2, h, 0, w),
        "moon_box_x40_60_y15_45pct": (int(0.15 * h), int(0.45 * h), int(0.40 * w), int(0.60 * w)),
    }
    return {name: luma_metrics(la[y0:y1, x0:x1], lb[y0:y1, x0:x1]) for name, (y0, y1, x0, x1) in boxes.items()}


# ---------------------------------------------------------------------------------------------------------------------
# drawing helpers
# ---------------------------------------------------------------------------------------------------------------------

def _font(size: int) -> ImageFont.ImageFont:
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/HelveticaNeue.ttc", "/Library/Fonts/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def tile(img: Image.Image, size: tuple[int, int] = TILE) -> Image.Image:
    return img.convert("RGB").resize(size, Image.LANCZOS)


def chip(canvas: Image.Image, xy: tuple[int, int], text: str, size: int = 13) -> None:
    """Dark label chip with light text (same look as the previous boards)."""
    d = ImageDraw.Draw(canvas, "RGBA")
    f = _font(size)
    tw = d.textlength(text, font=f)
    d.rectangle((xy[0], xy[1], xy[0] + tw + 16, xy[1] + size + 10), fill=CHIP + (225,))
    d.text((xy[0] + 8, xy[1] + 4), text, font=f, fill=(236, 238, 242))


def save_jpg(img: Image.Image, path: Path) -> None:
    img.convert("RGB").save(path, quality=92, subsampling=0, optimize=True)


# ---------------------------------------------------------------------------------------------------------------------
# boards
# ---------------------------------------------------------------------------------------------------------------------

def board_compare(out: Path, renders: dict[str, Path], run_label: str) -> Path:
    w, h = TILE[0] * 5, 26 + 360 + 2 + 26 + 360
    canvas = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(canvas)
    f = _font(13)
    d.text((8, 6), "STORYBOARD v4 (reference: look, composition, pose)", font=f, fill=(206, 210, 220))
    d.text((8, 26 + 360 + 2 + 6), f"RENDER {run_label}  (Blender 4.5 Cycles, char_von_braun_v40)", font=f, fill=(206, 210, 220))
    for i, (key, sb_name, label) in enumerate(STORYBOARD_FRAMES):
        x = i * TILE[0]
        canvas.paste(tile(Image.open(STORYBOARD_DIR / sb_name)), (x, 26))
        canvas.paste(tile(Image.open(renders[key])), (x, 26 + 360 + 2 + 26))
        chip(canvas, (x + 6, 26 + 6), label, 12)
    d.rectangle((0, 26 + 360, w, 26 + 360 + 1), fill=GOLD)
    path = out / "compare_s04_workshop_to_pad.jpg"
    save_jpg(canvas, path)
    return path


def board_closeups(out: Path, renders: dict[str, Path]) -> Path:
    canvas = Image.new("RGB", (TILE[0] * 2, TILE[1] * 3), NAVY)
    for i, key in enumerate(("cu1", "cu2", "cu3", "cu4", "cu5", "cu6")):
        x, y = (i % 2) * TILE[0], (i // 2) * TILE[1]
        canvas.paste(tile(Image.open(renders[key])), (x, y))
        chip(canvas, (x, y), CLOSEUP_LABELS[key])
    path = out / "board_closeups.jpg"
    save_jpg(canvas, path)
    return path


def board_transition(out: Path, renders: dict[str, Path], ssim_331_332: float) -> Path:
    canvas = Image.new("RGB", (TILE[0] * 3, TILE[1] * 2), NAVY)
    for i, (key, label) in enumerate(TRANSITION):
        x, y = (i % 3) * TILE[0], (i // 3) * TILE[1]
        canvas.paste(tile(Image.open(renders[key])), (x, y))
        chip(canvas, (x + 6, y + 6), label.format(ssim=f"{ssim_331_332:.4f}"))
    path = out / "board_transition.jpg"
    save_jpg(canvas, path)
    return path


def board_extras(out: Path, renders: dict[str, Path], manifest: dict[str, dict]) -> Path:
    canvas = Image.new("RGB", (TILE[0] * 2, TILE[1] * 2), NAVY)
    titles = {"ex1": "EX1: F14 camera, retreat after f=16", "ex2": "EX2: F14 camera, just before arrival",
              "ex3": "EX3: blink in progress", "ex4": "EX4: gaze shift F14 -> F15"}
    for i, key in enumerate(("ex1", "ex2", "ex3", "ex4")):
        x, y = (i % 2) * TILE[0], (i // 2) * TILE[1]
        canvas.paste(tile(Image.open(renders[key])), (x, y))
        fr = manifest.get(key, {}).get("frame")
        chip(canvas, (x, y), f"{titles[key]} (f={fr}, t={(fr - 1) / 24.0:.2f}s)" if fr else titles[key])
    path = out / "board_extras.jpg"
    save_jpg(canvas, path)
    return path


def board_blink_strip(out: Path, render_dir: Path, metrics: dict) -> Path | None:
    frames = list(range(111, 121))
    paths = [render_dir / f"bk{f}.png" for f in frames]
    if not all(p.exists() for p in paths):
        return None
    fa = metrics.get("face_animation", {})
    pulse, starts = fa.get("blink_pulse_lid", []), fa.get("blink_start_frames", [])

    def lid_at(f: int) -> float:
        for s0 in starts:
            if 0 <= f - s0 < len(pulse):
                return float(pulse[f - s0])
        return 0.0

    tw, th = 384, 216
    canvas = Image.new("RGB", (tw * 5, th * 2), NAVY)
    for i, (f, pth) in enumerate(zip(frames, paths)):
        x, y = (i % 5) * tw, (i // 5) * th
        canvas.paste(Image.open(pth).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
        chip(canvas, (x + 4, y + 4), f"f={f}  lid={lid_at(f):.2f}", 12)
    path = out / "board_blink_strip.jpg"
    save_jpg(canvas, path)
    return path


def board_props(out: Path, render_dir: Path, renders: dict[str, Path]) -> Path | None:
    """qa_v40_3 desk props: the three QA cameras (far band, front-left, straight above) over the delivered F14 / F15 / F16."""
    top = [("pr_back", "PR_BACK: far band from the front-left (f=92)"), ("pr_front", "PR_FRONT: front-left corner (f=256)"), ("pr_top", "PR_TOP: from straight above (f=92)")]
    bottom = [("kf_14", "F14 (f=92)"), ("kf_15", "F15 (f=172)"), ("kf_16", "F16 (f=256)")]
    if not all((render_dir / f"{k}.png").exists() for k, _ in top):
        return None
    canvas = Image.new("RGB", (TILE[0] * 3, TILE[1] * 2), NAVY)
    for i, (key, label) in enumerate(top):
        canvas.paste(tile(Image.open(render_dir / f"{key}.png")), (i * TILE[0], 0))
        chip(canvas, (i * TILE[0] + 6, 6), label)
    for i, (key, label) in enumerate(bottom):
        canvas.paste(tile(Image.open(renders[key])), (i * TILE[0], TILE[1]))
        chip(canvas, (i * TILE[0] + 6, TILE[1] + 6), label)
    path = out / "board_props.jpg"
    save_jpg(canvas, path)
    return path


def board_arms(out: Path, render_dir: Path, renders: dict[str, Path], metrics: dict) -> Path | None:
    """qa_v40_3 arm layout: overhead cameras above the delivered F14 / F16, labelled with the elbow / wrist spread over the shoulder width."""
    if not all((render_dir / f"{k}.png").exists() for k in ("ov14", "ov16")):
        return None
    pose = metrics.get("pose", {})

    def label(f: str) -> str:
        sp = pose.get(f, {}).get("spread_over_shoulder", {})
        bend = pose.get(f, {}).get("wrist_bend_deg", {})
        return f"elbow {sp.get('elbow_lateral', '?')}x / wrist {sp.get('wrist_lateral', '?')}x shoulder, bend L {bend.get('L', '?')} / R {bend.get('R', '?')} deg"

    canvas = Image.new("RGB", (TILE[0] * 2, TILE[1] * 2), NAVY)
    for i, (key, ov, f, title) in enumerate((("kf_14", "ov14", "92", "F14"), ("kf_16", "ov16", "256", "F16"))):
        canvas.paste(tile(Image.open(render_dir / f"{ov}.png")), (i * TILE[0], 0))
        chip(canvas, (i * TILE[0] + 6, 6), f"{title} from above (f={f})")
        canvas.paste(tile(Image.open(renders[key])), (i * TILE[0], TILE[1]))
        chip(canvas, (i * TILE[0] + 6, TILE[1] + 6), f"{title}: {label(f)}", 12)
    path = out / "board_arms.jpg"
    save_jpg(canvas, path)
    return path


def board_before_after(out: Path, before_dir: Path, renders: dict[str, Path]) -> Path | None:
    """storyboard | previous published set | this set, for the four frames the qa_v40_3 changes touch (arms F14 / F16, paper F15 / F16 / F17, props)."""
    rows = [("kf_14", "frame_14_window_pullback_workshop.png", "F14"), ("kf_15", "frame_15_engineer_drafting_blueprint.png", "F15"),
            ("kf_16", "frame_16_camera_rising_over_desk.png", "F16"), ("kf_17", "frame_17_white_blueprint_overhead.png", "F17")]
    canvas = Image.new("RGB", (TILE[0] * 3, TILE[1] * len(rows)), NAVY)
    for r, (key, sb_name, title) in enumerate(rows):
        before = before_dir / f"{key}_{SLUGS[key]}.png"
        if not before.exists():
            return None
        for c, (src, label) in enumerate(((STORYBOARD_DIR / sb_name, f"{title}  storyboard v4"), (before, f"{title}  before ({before_dir.name})"), (renders[key], f"{title}  after"))):
            canvas.paste(tile(Image.open(src)), (c * TILE[0], r * TILE[1]))
            chip(canvas, (c * TILE[0] + 6, r * TILE[1] + 6), label)
    path = out / "board_before_after.jpg"
    save_jpg(canvas, path)
    return path


def seam_s03_s04(out: Path, s04_f001: Path) -> dict:
    size = (1280, 720)
    a = load_rgb01(S03_LAST, size)     # Scene 3 last frame (1080p) -> 1280x720, LANCZOS (same as the recorded qa_v40_1 value)
    b = load_rgb01(s04_f001, size)
    la, lb = luma709(a), luma709(b)
    metrics = {"resolution": "1280x720", **region_metrics(la, lb)}
    diff = np.clip(np.abs(a - b) * 5.0, 0.0, 1.0)
    canvas = Image.new("RGB", (TILE[0] * 3, TILE[1]), NAVY)
    for i, arr in enumerate((a, b, diff)):
        canvas.paste(tile(Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8))), (i * TILE[0], 0))
    full = metrics["full_frame"]
    chip(canvas, (0, 0), "Scene 3 End (f=336)")
    chip(canvas, (TILE[0], 0), "Scene 4 Start (f=001)")
    chip(canvas, (TILE[0] * 2, 0), f"5x Diff (SSIM={full['luma_ssim']:.4f} dL={full['delta_luma_pct']:+.2f}%)")
    save_jpg(canvas, out / "compare_s03_end_vs_s04_start.jpg")
    (out / "s03_to_s04_seam_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def seam_f331_f332(out: Path, f331: Path, f332: Path) -> dict:
    a, b = load_rgb01(f331), load_rgb01(f332)
    la, lb = luma709(a), luma709(b)
    ink = lambda arr: np.sort(luma709(arr).ravel())[: max(1, arr.shape[0] * arr.shape[1] // 100)]  # noqa: E731

    def ink_rgb(arr: np.ndarray) -> list[float]:
        lum = luma709(arr)
        mask = lum <= np.quantile(lum, 0.01)
        return [round(float(arr[..., c][mask].mean()), 4) for c in range(3)]

    metrics = {
        "resolution": f"{a.shape[1]}x{a.shape[0]}",
        "method": "luma SSIM uniform 11x11 (symmetric border, population covariance) on Rec.709 luma of sRGB-encoded values, full frame",
        "f331_vs_f332": luma_metrics(la, lb),
        "f331_mean_rgb": [round(float(a[..., c].mean()), 4) for c in range(3)],
        "f332_mean_rgb": [round(float(b[..., c].mean()), 4) for c in range(3)],
        "f331_ink1pct_rgb": ink_rgb(a),
        "f332_ink1pct_rgb": ink_rgb(b),
    }
    del ink
    (out / "f331_to_f332_seam_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


# ---------------------------------------------------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------------------------------------------------

def publish(render_dir: Path, out: Path, manifest_list: list[dict]) -> tuple[dict[str, Path], dict[str, dict]]:
    """Copy the 15 stills under their published names (cu6 is cropped from the 1080p render). Returns key -> source path for the boards."""
    manifest = {m["name"]: m for m in manifest_list}
    renders: dict[str, Path] = {}
    published: list[dict] = []
    for key in ("kf_14", "kf_15", "kf_16", "kf_17", "kf_18", "cu1", "cu2", "cu3", "cu4", "cu5", "cu6", "ex1", "ex2", "ex3", "ex4"):
        src = render_dir / f"{key}.png"
        if not src.exists():
            raise SystemExit(f"missing render {src}")
        rec = manifest.get(key, {})
        frame = int(rec.get("frame", 0))
        name = f"{key}_{SLUGS[key]}.png" if key.startswith("kf_") else f"{key}_f{frame:03d}_{SLUGS[key]}.png"
        dst = out / name
        if key == "cu6":
            im = Image.open(src).convert("RGB")
            if im.size == (1920, 1080):
                im = im.crop(CU6_CROP_1080P)
            elif im.size[0] > 1280:
                s = im.size[0] / 1920.0
                im = im.crop(tuple(int(c * s) for c in CU6_CROP_1080P))
            im = im.resize((1280, 720), Image.LANCZOS) if im.size != (1280, 720) else im
            im.save(dst)
            renders[key] = dst
        else:
            shutil.copyfile(src, dst)
            renders[key] = dst
        published.append({**rec, "file": name})
    for key in ("f001", "f016", "f331", "f332", "f344", "f351", "f358"):
        src = render_dir / f"{key}.png"
        if src.exists():
            renders[key] = src
    (out / "qa_manifest.json").write_text(json.dumps(published, indent=2, ensure_ascii=False), encoding="utf-8")
    return renders, manifest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--render-dir", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--label", default="qa_v40_3")
    ap.add_argument("--before-dir", type=Path, default=None, help="previous published set (e.g. qa_v40_2): adds board_before_after.jpg")
    ap.add_argument("--selftest", action="store_true", help="reproduce the recorded qa_v40_1 S03->S04 seam metrics from the old frames and exit")
    args = ap.parse_args()
    if args.selftest:
        old = QA_ROOT / "s04_workshop_to_pad/s04_f001.png"
        m = seam_s03_s04(Path("/tmp"), old)
        print(json.dumps(m["full_frame"]))
        return 0
    out: Path = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    manifest_list = json.loads((args.render_dir / "qa_manifest.json").read_text(encoding="utf-8"))
    renders, manifest = publish(args.render_dir, out, manifest_list)
    s331 = seam_f331_f332(out, renders["f331"], renders["f332"]) if "f331" in renders and "f332" in renders else None
    ssim_val = s331["f331_vs_f332"]["luma_ssim"] if s331 else float("nan")
    paths = [board_compare(out, renders, args.label), board_closeups(out, renders), board_extras(out, renders, manifest)]
    qa_metrics_path = args.render_dir / "qa_metrics.json"
    qa_metrics = json.loads(qa_metrics_path.read_text(encoding="utf-8")) if qa_metrics_path.exists() else {}
    strip = board_blink_strip(out, args.render_dir, qa_metrics)
    if strip is not None:
        paths.append(strip)
    if qa_metrics:
        shutil.copyfile(qa_metrics_path, out / "qa_metrics.json")
    extras = [board_props(out, args.render_dir, renders), board_arms(out, args.render_dir, renders, qa_metrics)]
    if args.before_dir is not None:
        extras.append(board_before_after(out, args.before_dir, renders))
    for extra in extras:
        if extra is not None:
            paths.append(extra)
    if all(k in renders for k in ("f331", "f332", "f344", "f351", "f358")):
        paths.append(board_transition(out, renders, ssim_val))
    if "f001" in renders:
        seam = seam_s03_s04(out, renders["f001"])
        print("[SEAM S03->S04 f=001]", json.dumps(seam["full_frame"]))
    if s331:
        print("[SEAM f331->f332]", json.dumps(s331["f331_vs_f332"]))
    for p in paths:
        print("[BOARD]", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
