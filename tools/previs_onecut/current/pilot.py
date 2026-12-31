"""航海の試し撮りを画寸の間で比較する。絵の拡大は行わず、縮小は測定用だけ。"""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
from clock9 import OUT, check, sha, save, load, cut_frame, sample
from codec import probe
from editor import encode

cv.setNumThreads(1)


def compare(a, b):
    old, new = [cv.imread(str(p)) for p in (a, b)]
    check(old is not None and new is not None and new.shape[1] >= old.shape[1], b)
    h, w = old.shape[:2]
    if old.shape != new.shape:
        new = cv.resize(new, (w, h), interpolation=cv.INTER_AREA)
    err = cv.absdiff(old, new)
    return dict(mean=float(err.mean()), max=int(err.max()), over1=int((err.max(axis=2)>1).sum()),
                over8=int((err.max(axis=2)>8).sum()), p999=float(np.percentile(err, 99.9)))


def grade(edition):
    values = {}
    for file in sorted(edition.glob("????_????.json")):
        report = load(file)
        for frame in report["frames"]:
            g = frame["G"]
            check(g not in values, f"重複 G{g}")
            values[g] = frame
    return values


def test(name, against, target, *, movie=False):
    take, final = OUT/name, OUT/(name+"Print")
    report = load(take/"report.json")
    width = report["width"]
    check(report["fps"] == 30 and not report["reference_sky"], "フレームレートと実寸の空")
    before, after = grade(OUT/against), grade(final)
    check(sorted(after) == report["frames"] and set(after) <= set(before), "同じ時刻を比較")
    check(sha(final/f"{min(after)}_{max(after)}.json") == report["grade"], "現像票")
    evidence, order = [], []
    target.mkdir(parents=True, exist_ok=False)
    for g in sorted(after):
        receipt = take/f"camera/{g}.json"
        check(sha(receipt) == report["camera"][str(g)], f"撮影票 G{g}")
        a, b = [folder/f"plates/{g}.png" for folder in (OUT/against, final)]
        check(sha(a) == before[g]["sha256"] and sha(b) == after[g]["sha256"], f"原画 G{g}")
        check(before[g]["camera"] == after[g]["camera"] == load(receipt)["camera"], f"視線・動作 G{g}")
        check(sha(take/f"raw/{g}.png") == after[g]["rgb"], f"原撮 G{g}")
        errors = compare(a, b)
        order.append(dict(G=g, sha256=after[g]["sha256"]))
        evidence.append(dict(G=g, cut=cut_frame(g)[0], sample=sample(g), camera=True, difference=errors))
        print(g, round(errors["mean"], 5), errors["max"], errors["over8"], flush=True)
    for key, digest in report["objective"].items():
        receipt = take/f"objective/camera/{key}.json"
        check(sha(receipt) == digest and sha(take/f"objective/raw/{key}.png") == load(receipt)["raw"],
              f"接眼内の月面 G{key}")
    result = dict(name=name, against=against, width=width, height=width*9//16, fps=30,
                  samples=report["samples"], camera_equal=True, frames=evidence,
                  original=sha(take/"report.json"), objective=len(report["objective"]))
    if movie:
        # 非連続の抜粋。動画形式と時間軸の検査だけに使用し、等速試写の対象に含めない。
        short = target/"format.mp4"
        encode(short, order, final/"plates", None, size=(width, width*9//16))
        stream, = probe(short, "-show_streams", "-count_frames")["streams"]
        check(stream["r_frame_rate"] == "30/1" and stream["time_base"] == "1/15360"
              and int(stream["nb_read_frames"]) == len(order), "再復号の時計")
        result["test_encode"] = {k: stream[k] for k in ("width", "height", "level", "nb_read_frames",
                                  "time_base", "duration_ts", "r_frame_rate", "pix_fmt")}
    save(target/"checked.json", result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", help="voyage.py で指定したテイク")
    p.add_argument("against", help="比較元の現像フォルダ名")
    p.add_argument("output", type=Path)
    p.add_argument("--movie", action="store_true", help="画寸・時計の符号化と再復号も試す")
    args = p.parse_args()
    check(all(n.isascii() and n.isidentifier() for n in (args.name, args.against)), "テイク名")
    test(args.name, args.against, args.output, movie=args.movie)


if __name__ == "__main__":
    main()
