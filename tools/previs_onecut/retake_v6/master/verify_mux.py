#!/usr/bin/env python3
"""使い方: python3 verify_mux.py 動画素材 AAC音声素材 合成後.mp4"""
import argparse, json, os, subprocess, sys
from fractions import Fraction
from itertools import zip_longest

LIMIT = 10  # ストリームごとに詳細表示する不一致パケット数の上限

def ffprobe(path, *opts):
    cmd = ["ffprobe", "-v", "error", *opts, "-of", "json", "-i", os.path.abspath(path)]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False)
    err = r.stderr.decode("utf-8", "replace").strip()
    if r.returncode or err:
        raise RuntimeError(f"ffprobe失敗 rc={r.returncode} {path}: {err}")
    return json.loads(r.stdout)

def load(path, spec):
    d = ffprobe(path, "-select_streams", spec, "-show_streams", "-show_packets",
                "-show_data_hash", "sha256")
    if len(d.get("streams", [])) != 1 or not d.get("packets"):
        raise RuntimeError(f"{path}: {spec} のストリームまたはパケットがありません")
    tb = Fraction(d["streams"][0]["time_base"])
    sec = lambda p, k: Fraction(int(p[k])) * tb if k in p else None
    return [{"hash": p.get("data_hash"), "pts": sec(p, "pts"), "dts": sec(p, "dts"),
             "duration": sec(p, "duration")} for p in d["packets"]]

def compare(src, out):
    total, details, offsets = 0, [], set()
    for i, (a, b) in enumerate(zip_longest(src, out)):
        if a is None or b is None:
            diff = {"missing_in": "source" if a is None else "output"}
        else:
            diff = {}
            for k in ("hash", "pts", "dts", "duration"):
                if a[k] is None or a[k] != b[k]:  # 値の欠落も検証不能として不一致扱い
                    diff[k] = {"source": a[k], "output": b[k]}
                    if k != "hash" and None not in (a[k], b[k]):
                        diff[k]["output_minus_source"] = b[k] - a[k]
            if None not in (a["pts"], b["pts"]):
                offsets.add(b["pts"] - a["pts"])
        if diff:
            total += 1
            if len(details) < LIMIT or i == max(len(src), len(out)) - 1:  # 末端は必ず表示
                details.append({"packet": i, **diff})
    x, y = src[-1]["duration"], out[-1]["duration"]
    return {"source_packets": len(src), "output_packets": len(out), "mismatched_packets": total,
            "first_pts": {"source": src[0]["pts"], "output": out[0]["pts"]},
            "negative_pts_packets": {n: sum(p["pts"] is not None and p["pts"] < 0 for p in s)
                                     for n, s in (("source", src), ("output", out))},
            "constant_pts_offset": next(iter(offsets)) if len(offsets) == 1 else None,
            "tail_duration_diff": None if None in (x, y) else y - x, "mismatches": details}

def check_streams(path):
    streams, errors, durations = ffprobe(path, "-show_streams").get("streams", []), [], {}
    types = [s.get("codec_type") for s in streams]
    if sorted(map(str, types)) != ["audio", "video"]:
        errors.append(f"streamがvideo,audioの2つちょうどではない: {types}")
    for s in streams:
        name = f"{s.get('index')}:{s.get('codec_type')}"
        if s.get("start_pts") != 0:
            errors.append(f"{name} start_time={s.get('start_time')} start_pts={s.get('start_pts')}")
        ts = s.get("duration_ts")
        durations[name] = None if ts is None else int(ts) * Fraction(s["time_base"])
    if None in durations.values() or len(set(durations.values())) != 1:
        errors.append("duration_tsの実時間が不一致または欠落")
    return {"types": types, "duration_seconds": durations, "errors": errors}

def main():
    ap = argparse.ArgumentParser(description="合成後mp4のパケット無改変検証")
    for name in ("video", "audio", "output"):
        ap.add_argument(name)
    a = ap.parse_args()
    try:
        res = {"streams": check_streams(a.output),
               "video": compare(load(a.video, "v:0"), load(a.output, "v:0")),
               "audio": compare(load(a.audio, "a:0"), load(a.output, "a:0"))}
    except (RuntimeError, OSError, ValueError, KeyError, ZeroDivisionError) as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 2
    ok = not (res["streams"]["errors"] or res["video"]["mismatched_packets"]
              or res["audio"]["mismatched_packets"])
    print(json.dumps({"ok": ok, **res}, ensure_ascii=False, indent=2, default=str),
          file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
