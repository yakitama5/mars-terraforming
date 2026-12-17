# /// script
# dependencies = ["av>=14", "numpy", "pillow"]
# ///
"""uv run s05_step_b_qa.py <動画.mp4> --scene4 <採用終端.png> [--master]。同階層の motion/ を使用。"""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw

from s05_step_a import plan

SHOTS = list(plan())
REFERENCE = Path(__file__).resolve().parents[3]/"docs/opening-previs/v4-qa/s05_step_a/r100"
# 試写は24fps原画の奇数コマを12fps、マスターは全コマを24fpsで検査する。
WIDTH, HEIGHT, STEP, FPS = 1280, 720, 2, 12


def use_master():
    global WIDTH, HEIGHT, STEP, FPS
    WIDTH, HEIGHT, STEP, FPS = 1920, 1080, 1, 24


def index_of(frame):
    return (frame+STEP-1)//STEP


def frame_of(index):
    return STEP*index-(STEP-1)


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def trace(values):
    a = np.asarray(values)
    return dict(first=float(a[0]), last=float(a[-1]), min=float(a.min()), max=float(a.max()),
                min_step=float(np.diff(a).min()), max_step=float(np.diff(a).max()))


def inspect_motion(folder):
    result = {}
    for shot in SHOTS:
        cut = shot["cut"]
        doc = json.loads((folder/f"cut{cut:02d}.json").read_text())
        frames = doc["frames"]
        expected = list(range(shot["first"], shot["last"]+1, STEP))
        check([f["frame"] for f in frames] == expected, f"Cut {cut}: 原画番号")
        check([f["index"] for f in frames] == [index_of(f) for f in expected], f"Cut {cut}: 試写番号")
        data = dict(dry_run=doc["dry_run"], projections={})
        result[shot["name"]] = data
        for key in frames[0]["marks"]:
            xy = np.array([f["marks"][key]["px"] for f in frames])
            check(all(f["marks"][key]["depth"] > 0 for f in frames), key)
            check(np.all((xy >= 0) & (xy < [WIDTH, HEIGHT])), f"{key} が画面外")
            data["projections"][key] = dict(x=trace(xy[:, 0]), y=trace(xy[:, 1]))
        if cut == 3:
            relative = [f["marks"]["nose"]["world"][2]-f["marks"]["tower_top"]["world"][2] for f in frames]
            data["nose_above_tower_m"] = trace(relative)
            check(np.all(np.diff(relative) > 0), "離床が逆転")
        if cut in (4, 5):
            scale = np.array([f["plate_uv"]["scale"] for f in frames])
            offset = np.array([f["plate_uv"]["offset"] for f in frames])
            check(np.all((offset >= 0) & (scale > 0) & (offset+scale <= 1)), "背景範囲外")
            # 背景画像の中心が画面上を通る位置。実際の発射場とは区別。
            center = (.5-offset)/scale
            data["plate_center_px"] = dict(x=trace(center[:,0]*WIDTH), y=trace((1-center[:,1])*HEIGHT))
            data["plate_scale"] = trace(scale[:,0])
        if cut == 6:
            for space in ["px", "world"]:
                gaps = [np.linalg.norm(np.subtract(f["marks"]["spent_rim"][space],
                                                   f["marks"]["upper_bells"][space])) for f in frames]
                data["gap_"+space] = trace(gaps)
                check(np.all(np.diff(gaps) > 0), f"段間距離が逆転 {space}")
    return result


def cell(board, row, col, image, label):
    x, y = col*384, row*240
    board.paste(image.resize((384,216), Image.Resampling.LANCZOS), (x,y))
    ImageDraw.Draw(board).text((x+6,y+219), label, fill="white", font_size=15)


def difference(a, b):
    return round(float(np.abs(a.astype(np.int16)-b).mean()), 4)


def inspect_video(path, scene4, out):
    cuts = [index_of(s["first"]) for s in SHOTS]
    total = index_of(SHOTS[-1]["last"])
    compare = Image.new("RGB", (384*4,240*6))
    boundaries = Image.new("RGB", (384*2,240*6))
    previous = np.asarray(Image.open(scene4).convert("RGB").resize((WIDTH,HEIGHT), Image.Resampling.LANCZOS))
    seen, rows = set(), []
    with av.open(str(path)) as video:
        stream = video.streams.video[0]
        codec = stream.codec_context
        color = dict(matrix=codec.colorspace, transfer=codec.color_trc,
                     primaries=codec.color_primaries, range=codec.color_range)
        check(color == dict(matrix=1, transfer=13, primaries=1, range=1), f"色指定 {color}")
        check(codec.pix_fmt == "yuv420p", codec.pix_fmt)
        check(stream.average_rate == FPS and stream.duration*stream.time_base == Fraction(35,2), "尺またはfps")
        for index, frame in enumerate(video.decode(stream), 1):
            check((frame.width, frame.height) == (WIDTH, HEIGHT), "解像度")
            check(frame.pts*frame.time_base == Fraction(index-1, FPS), f"PTS {index}")
            rgb = frame.to_ndarray(format="rgb24")
            digest = hashlib.sha256(rgb).hexdigest()
            seen.add(digest)
            cut = sum(index >= start for start in cuts)
            shot = SHOTS[cut-1]
            row = dict(index=index, frame=frame_of(index), pts=str(frame.pts*frame.time_base),
                       cut=cut, boundary=index in cuts, mad=difference(rgb,previous),
                       mean_rgb=rgb.mean(axis=(0,1)).round(3).tolist(), sha256=digest)
            rows.append(row)
            if index in cuts:
                preceding = "Scene 4 / f432" if index == 1 else f"Cut {cut-1} / #{index-1}"
                cell(boundaries, cut-1, 0, Image.fromarray(previous), preceding)
                cell(boundaries, cut-1, 1, Image.fromarray(rgb), f"Cut {cut} / #{index}  MAD {row['mad']}")
                ref = REFERENCE/f"cut{cut:02d}_f{shot['frame']:03d}.png"
                cell(compare, cut-1, 0, Image.open(ref), f"Cut {cut} / Step A f{shot['frame']}")
            selected = [cuts[cut-1], index_of(shot["frame"]), index_of(shot["last"]-(STEP-1))]
            if index in selected:
                col = selected.index(index)+1
                cell(compare, cut-1, col, Image.fromarray(rgb), f"Step B #{index} / f{frame_of(index)}")
                Image.fromarray(rgb).save(out/f"cut{cut:02d}_f{frame_of(index):03d}.png")
            previous = rgb
    check(len(rows) == total, f"{len(rows)} コマ")
    compare.save(out/"compare.png")
    boundaries.save(out/"boundaries.png")
    (out/"frames.json").write_text(json.dumps(rows, indent=2))
    return dict(frames=len(rows), unique=len(seen), fps=FPS, duration=17.5, color=color,
                boundaries={r["index"]: r["mad"] for r in rows if r["boundary"]},
                within_cut_mad={s["name"]: trace([r["mad"] for r in rows if r["cut"]==s["cut"]
                                                  and not r["boundary"]]) for s in SHOTS})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("movie", type=Path)
    parser.add_argument("--scene4", type=Path, required=True)
    parser.add_argument("--master", action="store_true", help="1080p・24fps 全コマのマスターを検査")
    args = parser.parse_args()
    if args.master:
        use_master()
    out = args.movie.parent/"qa"
    out.mkdir(parents=True, exist_ok=True)
    motion = inspect_motion(args.movie.parent/"motion")
    check(not any(c["dry_run"] for c in motion.values()), "描画時の記録が必要です")
    video = inspect_video(args.movie, args.scene4, out)
    report = dict(video=video, motion=motion, mp4_sha256=hashlib.sha256(args.movie.read_bytes()).hexdigest())
    (out/"report.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(json.dumps(video, indent=2))
    check(video["unique"] == video["frames"], "重複コマあり")


if __name__ == "__main__":
    main()
