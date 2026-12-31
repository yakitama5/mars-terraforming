"""採用SEと管制の収録から、30fps全編を別フォルダに再ミックスして照合する。"""
import argparse
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
from clock9 import ASSETS, OLD, SFX, RATE, SPF, N, check, sha, save, load
import foley
import sound_map


def build(dest, reference):
    check(__debug__ and dest.resolve() == dest.absolute() and not dest.exists(), "新規の出力先を指定")
    dest.mkdir(parents=True)
    sys.path[:0] = [str(BASE/"retake_v8/sound"), str(ASSETS/"current/support")]
    import remix
    # 原音、セリフ、信号処理を既存の収録から読む。照合に必要な158点に絞ったキャッシュ。
    remix.OUT = dest
    remix.CACHE = SFX/"sfx_cache"
    measurements = OLD/"steam/Break06/summary.json"
    remix.compose(measurements=measurements)
    sound = dest/"sound"
    bed = ("master.wav", "voice.wav", "background.wav", "dispatch.wav", "filtered.wav", "effects.wav")
    for name in bed:
        check(sha(sound/name) == sha(SFX/name), f"基準音の不一致 {name}")
    for name in ("cues.json", "radio.json", "sfx_cache/sfx_manifest.json"):
        check(load(sound/name) == load(SFX/name), name)
    # 合成したばかりのPCMで接続とレベルを再検査する。
    foley.CACHE = sound/"sfx_cache"
    previous = foley.v8
    foley.v8 = lambda: previous(sound/"master.wav")
    result = dest/"mix"
    mix = foley.Mix()
    mix.cue()
    mix.save(result)
    names = ("cues.json", "rights.json", "credits.txt", "insert.wav", "master.wav")
    hashes = {name: sha(result/name) for name in names}
    for name, value in hashes.items():
        check(value == sha(reference/name), f"通し音の不一致 {name}")
    report = dict(rate=RATE, samples=N*SPF, mix=hashes, bed={n:sha(sound/n) for n in bed},
                  positions=len(load(sound/"cues.json")["cues"]), extra=len(mix.log),
                  smoke=sha(measurements), takes=len(load(foley.CACHE/"sfx_manifest.json")))
    save(dest/"verified.json", report)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dest", type=Path)
    args = cli.parse_args()
    report = build(args.dest, sound_map.current())
    print(report["positions"], report["extra"], report["mix"]["master.wav"])


if __name__ == "__main__":
    main()
