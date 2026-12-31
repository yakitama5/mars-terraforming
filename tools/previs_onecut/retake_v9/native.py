"""AVPlayerの等速再生で実測したコマ時刻と同時に復号した音声量を確認。システム音量は不変。"""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from clock9 import FPS, HERE, check, sha, save


def run(binary, movie, first, count, sound):
    parent = movie.parent / "view" / movie.stem
    parent.mkdir(exist_ok=True, parents=True)
    digest = sha(movie)
    cmd = [binary, movie, str(first)]
    replay = json.loads(subprocess.check_output(cmd, timeout=35+count/FPS))
    info = dict(name=movie.name, sha256=digest, first=first, count=count, sound=sound,
                browser=f"AVFoundation / AVPlayer (macOS {platform.mac_ver()[0]})",
                observation="AVPlayerItemVideoOutput と音声処理タップ。消音。音声は機器のバッファを含む。",
                errors=replay["errors"], playback=replay)
    check(sha(movie) == digest, "再生中に変更された映像")
    save(parent / "observed.json", info)
    print(movie.name, {k: replay[k] for k in ("unique", "dropped", "duration", "elapsed",
          "wall", "startup", "rate", "samples", "sampleRate", "errors")}, flush=True)
    check(not replay["error"] and not replay["errors"] and replay["rate"] == 1, "プレーヤー")
    check(abs(replay["elapsed"]-count/FPS) < .5 and
          abs(replay["duration"]-count/FPS) < 1e-3 and
          abs(replay["end"]-count/FPS) < .002, "上映時間")
    check(replay["total"] == replay["unique"] == count and
          replay["dropped"] == 0 and not replay["holes"] and not replay["missing"],
          f"提示の欠け・重複 {replay['holes'][:8]}")
    for i, (g, seconds, pts, now) in enumerate(replay["marks"]):
        check(g == first+i and abs(pts*FPS-i) < .001 and abs(pts-now) < 1.01/FPS, f"表示時刻 {g}")
    if sound:
        check(replay["sampleRate"] > 0 and replay["audioBytes"] > 0 and
              replay["samples"]/replay["sampleRate"] >= count/FPS-.1, "音声の同時復号")
    else:
        check(not replay["audioBytes"], "無音試写の検査")
    save(parent / "player.json", info)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument("first", type=int)
    cli.add_argument("count", type=int)
    cli.add_argument("--silent", action="store_true")
    cli.add_argument("--binary", type=Path)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        binary = args.binary or Path(tmp) / "Observe"
        if not args.binary:
            subprocess.run(["swiftc", "-parse-as-library", HERE/"observe.swift", "-o", binary], check=True)
        run(binary.resolve(), args.file.resolve(), args.first, args.count, not args.silent)


if __name__ == "__main__":
    main()
