"""現行の上映時計で、効果音・管制・つなぎを録音と合成元に結び付ける。"""
from pathlib import Path
import sys
import re

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
import clock9 as clk


def current(info=None):
    """画と同じ編集表で指定した音声原版のみを開く。"""
    if info is None:
        info = clk.load(clk.ASSETS/"current/edit.json")
    clk.check(re.fullmatch(r"[A-Za-z0-9_-]+",info["foley"]), "音声原版の名前")
    folder = clk.OUT/info["foley"]
    master = folder/"master.wav"
    clk.check(master.resolve() == master and clk.sha(master) == info["pcm"], "現行の編集表と音声が一致しません")
    return folder


def ranges(start, count, splice):
    """元の音源区間を、挿入の前後とクロスフェード内へそれぞれ写す。末尾は含まない。"""
    cut, shift = splice["start"], splice["length"]
    end = start+count
    clk.check(0 <= start < end <= clk.V8_N*clk.SPF, (start, end))
    # 挿入冒頭には旧編集点の後、挿入末尾には旧編集点の前の音を少し重ねる。
    for lo, hi, offset, part in (
        (0, cut, 0, "前半"),
        (cut, cut+splice["in_frames"]*clk.SPF, 0, "挿入冒頭の重ね"),
        (cut-splice["out_frames"]*clk.SPF, cut, shift, "挿入末尾の重ね"),
        (cut, clk.V8_N*clk.SPF, shift, "後半"),
    ):
        a, b = max(lo, start), min(hi, end)
        if a < b:
            yield a+offset, b+offset, part


def locate(mix, verify=False):
    """設定上の区間。ゲイン、無音、残響などを含む実波形の聞こえ始めとは異なる。"""
    cues = clk.load(mix/"cues.json")
    radio = clk.load(clk.SFX/"radio.json")
    cache = clk.SFX/"sfx_cache"
    table = clk.load(cache/"sfx_manifest.json")
    splice = cues["splice"]
    clk.check((splice["start"], splice["length"]) == (clk.CUT*clk.SPF, clk.EXTRA*clk.SPF), "音の挿入位置")
    clk.check(len(cues["prior"]) == 199 and len(cues["insert"]) == 29 and len(radio["events"]) == 6,
              "効果音と管制の件数")
    path = lambda p: p.relative_to(BASE).as_posix()
    if verify:
        clk.check(clk.sha(mix/"master.wav") == cues["pcm"], "音声原版")
        clk.check(clk.sha(clk.SFX/"charon.wav") == radio["take"]["sha256"], "管制の収録")
        clk.check(clk.sha(clk.SFX/"filtered.wav") == radio["processed"], "管制の加工")
    files = {}
    for key, data in table.items():
        wav = cache/(data["cache_key"]+".wav")
        clk.check(wav.parent == cache and wav.is_file() and wav.resolve() == wav, key)
        if verify:
            clk.check(clk.sha(wav) == data["sha256"], key)
        files[key] = path(wav)

    def recording(key):
        return [files[key], *[files[p] for p in table[key].get("source_cues", [])]]

    rows = []
    def add(source, label, a, b, part, command, index, files, gain=None):
        clk.check(0 <= a < b <= clk.SPF*clk.N, label)
        rows.append(dict(id=source, label=label, first=a//clk.SPF+1, last=(b-1)//clk.SPF+1,
                         start=a, stop=b, part=part, code=command, entry=index, files=files, gain_db=gain))

    for n, item in enumerate(cues["prior"]):
        key = item["cue_id"]
        clk.check(item["frame"] == clk.from_v8(item["old_G"]) and
                  item["sample"] == clk.sample(item["frame"]), item["label"])
        length = round(clk.RATE*item["duration_sec"])
        for a, b, part in ranges(clk.sample(item["old_G"]), length, splice):
            add(key, item["label"], a, b, part, "retake_v8/sound/remix.py",
                f"{path(mix)}/cues.json → prior[{n}]", recording(key), item["volume_db"])
    for n, item in enumerate(cues["insert"]):
        key, a = item["source"], item["start"]
        clk.check(a == clk.sample(item["G"]), item["label"])
        generated = key in ("wood", "cord", "stand")
        add(key, item["label"], a, a+clk.SPF*item["frames"],
            "挿入・摩擦音の計算" if generated else "挿入", "retake_v9/foley.py",
            f"{path(mix)}/cues.json → insert[{n}]", [] if generated else recording(key), item["db"])
    for n, event in enumerate(radio["events"]):
        a, b = event["start_sample"], event["end_sample"]
        shift = splice["length"]
        clk.check(a <= event["accent"] < b and clk.CUT < event["G"], event["word"])
        add("radio", event["word"], a+shift, b+shift, "管制", "retake_v8/sound/remix.py",
            f"{path(clk.SFX)}/radio.json → events[{n}]",
            [path(clk.SFX/name) for name in ("charon.wav", "filtered.wav", "dispatch.wav")], event["gain_db"])
        rows[-1].update(accent=event["accent"]+shift, mark=clk.from_v8(event["G"]))
    return sorted(rows, key=lambda r: (r["start"], r["stop"], r["label"]))


def active(events, g):
    return [row for row in events if row["first"] <= g <= row["last"]]
