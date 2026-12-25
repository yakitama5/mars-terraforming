"""Scene 6 Step B 試写の機械検品。python -m tools.previs_onecut.v4.s06_step_b_qa --run b01

MP4 を全コマ復号し、形式・コマの固有性・描画原画との一致・隣接差・主点の位置を
集計する。qa/ に report.json、全コマ一覧、承認静止画との比較、SPS 停止の連番を出力。
"""

import argparse
import hashlib
import json
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R04 = Path(__file__).resolve().parents[3] / "docs/opening-previs/v4-qa/s06_step_a/r04"


def decode(path):
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        ctx = stream.codec_context
        info = {
            "codec": ctx.name,
            "width": ctx.width,
            "height": ctx.height,
            "pix_fmt": ctx.pix_fmt,
            "rate": str(stream.average_rate),
            "color_primaries": ctx.color_primaries,
            "color_trc": ctx.color_trc,
            "colorspace": ctx.colorspace,
            "color_range": ctx.color_range,
        }
        frames, pts = [], []
        for frame in container.decode(stream):
            pts.append(float(frame.pts * stream.time_base))
            frames.append(frame.to_ndarray(format="rgb24"))
    return info, frames, pts


def label(image, text):
    draw = ImageDraw.Draw(image)
    draw.text((8, 4), text, "#ffda99", ImageFont.load_default(size=18))
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="b01")
    parser.add_argument("--against", help="承認済み試写の run。同じ原画番号のコマを縮小して照合する")
    args = parser.parse_args()
    out = Path(".previs_colab_dist/s06_step_b") / args.run / "out"
    qa = out / "qa"
    qa.mkdir(exist_ok=True)
    mp4 = out / f"scene6_step_b_{args.run}.mp4"
    info, frames, pts = decode(mp4)
    motion = json.loads((out / "motion.json").read_text())
    numbers = [m["frame"] for m in motion]
    assert len(frames) == len(motion), (len(frames), len(motion))

    hashes = [hashlib.sha256(f.tobytes()).hexdigest() for f in frames]
    steps = np.diff(pts)
    adjacent = [float(np.abs(a.astype(int) - b).mean()) for a, b in zip(frames, frames[1:])]
    source = []
    for n, f in zip(numbers, frames):
        png = np.asarray(Image.open(out / "frames" / f"f{n:04d}.png").convert("RGB"), dtype=int)
        source.append(float(np.abs(png - f).mean()))
    inside = all(
        0 <= m["ship"][0] and m["ship"][2] <= 1 and 0 <= m["ship"][1] and m["ship"][3] <= 1
        for m in motion
    )
    moon_hidden = [m["frame"] for m in motion if m["moon_limb"][0] > 1 or m["moon_limb"][1] < 0]
    report = {
        "file": str(mp4),
        "sha256": hashlib.sha256(mp4.read_bytes()).hexdigest(),
        "bytes": mp4.stat().st_size,
        **info,
        "frames": len(frames),
        "unique_frames": len(set(hashes)),
        "duration": pts[-1] + float(steps.mean()),
        "pts_step": [float(steps.min()), float(steps.max())],
        "source_vs_decoded_mean_abs": [min(source), max(source)],
        "adjacent_mean_abs": {"max": max(adjacent), "at": numbers[int(np.argmax(adjacent)) + 1]},
        "ship_bbox_inside": inside,
        "moon_limb_outside_until": max(moon_hidden) if moon_hidden else None,
        "ship_vs_stars_min": min(m["ship_vs_stars"] for m in motion),
        "stars_in_frame": [min(m["stars"] for m in motion), max(m["stars"] for m in motion)],
        "throttle_zero_from": min(m["frame"] for m in motion if m["throttle"] == 0),
    }
    if args.against:
        # 承認済み試写と同じ原画番号のコマを、試写の解像度に縮小して照合する。
        ref_info, ref_frames, _ = decode(
            Path(".previs_colab_dist/s06_step_b") / args.against / "out" / f"scene6_step_b_{args.against}.mp4"
        )
        ref_motion = json.loads(
            (Path(".previs_colab_dist/s06_step_b") / args.against / "out" / "motion.json").read_text()
        )
        mine = {n: f for n, f in zip(numbers, frames)}
        size = (ref_info["width"], ref_info["height"])
        diffs = []
        for m, ref in zip(ref_motion, ref_frames):
            small = np.asarray(Image.fromarray(mine[m["frame"]]).resize(size, Image.Resampling.LANCZOS), dtype=int)
            diffs.append(float(np.abs(small - ref).mean()))
        report["against"] = {"run": args.against, "pairs": len(diffs), "mean": float(np.mean(diffs)), "max": max(diffs)}
    (qa / "report.json").write_text(json.dumps(report, indent=1))
    (qa / "frames.json").write_text(json.dumps(
        [{"frame": n, "sha256": h, "adjacent": a} for n, h, a in zip(numbers, hashes, [0.0] + adjacent)],
        indent=1,
    ))

    # 全コマ一覧（12列）。
    cols, tw, th = 12, 240, 135
    rows = -(-len(frames) // cols)
    sheet = Image.new("RGB", (cols * tw, rows * th))
    for i, (n, f) in enumerate(zip(numbers, frames)):
        sheet.paste(label(Image.fromarray(f).resize((tw, th)), f"f{n:03d}"), ((i % cols) * tw, (i // cols) * th))
    sheet.save(qa / "sheet.png")

    # 承認静止画との比較。F23 の到達点と最終コマ。
    pick = {n: f for n, f in zip(numbers, frames)}
    w, h = frames[0].shape[1], frames[0].shape[0]
    board = Image.new("RGB", (2 * w, 2 * h))
    for row, (n, ref) in enumerate(((max(k for k in pick if k <= 72), "f23"), (numbers[-1], "f24"))):
        board.paste(label(Image.fromarray(pick[n]), f"{args.run} f{n:03d}"), (0, row * h))
        still = Image.open(R04 / f"{ref}.png").convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        board.paste(label(still, f"Step A r04 {ref.upper()}"), (w, row * h))
    board.save(qa / "compare.png")

    # SPS 停止の前後（f073〜f111）を原寸の左半分で並べる。
    strip = [n for n in numbers if 73 <= n <= 111]
    crop = (0, h // 6, w // 2, h // 6 + h // 2)
    cut = Image.new("RGB", (5 * (w // 2), -(-len(strip) // 5) * (h // 2)))
    for i, n in enumerate(strip):
        cut.paste(label(Image.fromarray(pick[n]).crop(crop), f"f{n:03d}"), ((i % 5) * (w // 2), (i // 5) * (h // 2)))
    cut.save(qa / "cutoff.png")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
