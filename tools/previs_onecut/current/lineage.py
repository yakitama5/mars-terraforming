"""上映Gを原画、撮影票、合成前の入力と編集元の時計へ戻す。"""
import argparse
import csv
import json
from pathlib import Path
import sys

from capture import SCENES
import reels
import call_sheet
from kit import checked_path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
import clock9 as clk

ASSETS = BASE/"assets"
V8 = clk.OLD
V7 = ASSETS/"v7_retake_assets"
V6 = ASSETS/"v6_retake_assets"
V5 = ASSETS/"v5_retake_assets"
SETTINGS = ASSETS/"current/edit.json"
CUTS = ("canvas", "ship", "altitude", "desk", "desk", "tube", "summit", "summit")
POST = ("finish/space", "landscape/develop", "landscape/coast", "workshop/develop8",
        "finish/pad", "finish/space", "finish/space")


def ordered(file, n):
    records = clk.load(file)
    clk.check(len(records) == n and all(r["G"] == g for g, r in enumerate(records, 1)),
              f"上映順の不足 {file}")
    return records


def signed(rel, digest, audit):
    path = checked_path(BASE.parents[1], "tools/previs_onecut/"+rel)
    clk.check(path.is_file() and (not audit or clk.sha(path) == digest), f"撮影入力 {rel}")
    return rel


def base_clocks():
    source = ordered(V8/"prints/RunE/order.json", 3184)
    previous = ordered(V7/"prints/RunA/order.json", 3200)
    intermediate = ordered(V6/"C/01/show/order.json", 3456)
    raw = ordered(V6/"C/01/order.json", 3600)
    early = ordered(V5/"C/01/order.json", 3116)
    change = {r["G"]: r for r in clk.load(V7/"splices/Cut02/prints.json")}
    departments = {r["G"]: r for name in ("landscape", "workshop")
                   for r in clk.load(V8/name/"order.json")}
    for r in intermediate:
        clk.check(raw[r["original_G"]-1]["source"] == r["original"], f'現像前 {r["G"]}')
    for r in previous:
        base = (change[r["G"]]["sha256"] if "/splices/" in r["origin"]
                else intermediate[r["v6"]-1]["source"])
        clk.check(base == r["origin_sha"], f'撮影の前段 {r["G"]}')
    for r in source:
        g = r["G"]
        if r["peer"] is not None:
            clk.check(previous[r["peer"]-1]["source"] == r["from_sha"], f"比較対象 G{g}")
        if r["capture"]["take"] in ("landscape", "workshop"):
            clk.check(departments[g]["source"] == r["capture"]["sha"] and
                      departments[g]["from_sha"] == previous[g-1]["source"], f"合成元 G{g}")
    return source, previous, intermediate, raw, early, departments, change


def parent(g, clocks, audit, production_only=False):
    """旧上映時計・比較する振付・撮影の物理時刻を区別。以前の入力は比較対象を含む。"""
    source, previous, intermediate, raw, early, departments, change = clocks
    item = source[g-1]
    cap = item["capture"]
    scene = item["scene"]
    orig = previous[item["v7"]-1]
    current = intermediate[orig["v6"]-1]
    initial = raw[current["original_G"]-1]
    legacy = initial["input"]
    inherit = {}
    if legacy.startswith("assets/v5_retake_assets/C/01/plates/"):
        x = int(Path(legacy).stem)
        e = early[x-1]
        clk.check(e["source"] == initial["input_hash"], f"原撮の引継ぎ G{g}")
        inherit = dict(v5=x, reference4=e["old_G"], prior_path=e["input"])
    take = cap["take"]
    if take == "workshop":
        take += "/" + departments[g]["take"]
    post = "finish/pad" if "steam" in cap else POST[scene-1]
    pre = change[orig["G"]]["take"] if "/splices/" in orig["origin"] else ""
    layers = []
    if cap.get("input"):
        layers.append(signed(cap["input"], cap["sha"], audit))
    if "steam" in cap:
        layers.append(signed(f"assets/v8_retake_assets/steam/Break06/{g:04}.npy", cap["steam"], audit))
    clk.check(layers, g)
    offline = []
    main = reels.primary(g, item, take, orig, audit, offline if production_only else None)
    if offline:
        main["offline_linear"] = " + ".join(path for path, _ in offline)
        main["offline_sha256"] = " + ".join(key for _, key in offline)
    blend = "" if take == "Break06" else "assets/"+SCENES[scene-1]
    return dict(scene=scene, source_F=item["F"], take=take, **main,
                set=blend, recipe="retake_v8/"+post+".py",
                inputs=" + ".join(layers), v8=g, comparison=item["peer"], lookup7=item["v7"],
                take7=orig["take"], splice=pre, v6=orig["v6"], take6=current["origin"],
                uncut=current["original_G"], earlier=legacy, **inherit)


def voyage(g, info, audit):
    cut, f = clk.cut_frame(g)
    plate = clk.OUT/info["exposure"]
    blends = clk.OUT/info["sets"]
    film = min(cut, 7)
    extra = ""
    if 2000 <= g <= 2010:
        extra = f"objective/raw/{g}.png"
    elif 2011 <= g <= 2026:
        extra = "raw/2010.png"
    for sub in [f"raw/{g}.png"] + ([extra] if extra else []):
        file = plate/sub
        card = clk.load(file.parent.parent/f"camera/{file.stem}.json")
        clk.check(card["G"] == int(file.stem) and file.is_file() and
                  (not audit or clk.sha(file) == card["raw"]), f"原撮 G{g} {sub}")
    primary = (plate/f"raw/{g}.png").relative_to(BASE).as_posix()
    second = (plate/extra).relative_to(BASE).as_posix() if extra else ""
    receipt = clk.load(plate/f"camera/{g}.json")
    stage = g-clk.START[film-1]+1
    clk.check(receipt["F"] == stage, f"撮影セット内の時刻 G{g}")
    return dict(scene=3, source_F=f, take=f"A{cut:02} {clk.TITLES[cut-1]}",
                take_F=stage, plate_F=g, stage=stage, start="retake_v9/shoot.py",
                set=(blends/f"cut{film:02}.blend").relative_to(BASE).as_posix(),
                raw=primary, raw_sha256=receipt["raw"], inputs=primary, layers=second, second=second,
                also="retake_v9/develop.py", recipe=f"retake_v9/{CUTS[cut-1]}.py")


def ledger(info, audit=False, only=None, production_only=False):
    for key in ("exposure", "sets", "edition"):
        clk.check(info[key].isascii() and info[key].isidentifier(), key)
    clocks = base_clocks()
    order = info["order"]
    clk.check(len(order) == clk.N, "現行上映順")
    for g, row in enumerate(order, 1):
        if only is not None and only != g:
            continue
        old = clk.prior(g)
        clk.check((row["G"], row["v8"], row["sample"], row["pts"]) ==
                  (g, old, clk.sample(g), (g-1)*512), f"上映時計 G{g}")
        if old is None:
            data = voyage(g, info, audit)
            clk.check((row["cut"], row["F"]) == clk.cut_frame(g), f"挿入 G{g}")
        else:
            data = parent(old, clocks, audit, production_only)
            clk.check(row["sha256"] == clocks[0][old-1]["source"], f"旧原画 G{g}")
        chapter = data["scene"]
        clk.check(chapter == sum(g >= i for i in clk.CHAPTERS), f"章 G{g}")
        img = clk.source(g, clk.OUT/info["edition"]/"plates").relative_to(BASE).as_posix()
        signed(img, row["sha256"], audit)
        clk.check(bool(data["set"]) == (data["take"] != "Break06"), f"撮影セット G{g}")
        for key in ("recipe", "start", "set"):
            if data[key]:
                reels.asset(data[key])
        yield dict(G=g, time=clk.timecode(g), chapter_F=g-clk.CHAPTERS[chapter-1]+1, **data, **call_sheet.entry(g),
                   pts=row["pts"], sample=row["sample"], image=img, sha256=row["sha256"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frame", type=int, help="現行の上映G、1始まり")
    p.add_argument("--tsv", type=Path, help="新しい一覧を書き出す")
    p.add_argument("--verify", action="store_true", help="撮影入力と採用原画のSHA-256も再計算する")
    p.add_argument("--production-only", action="store_true",
                   help="月面の旧線形出力がない場合は別記。編集・再撮影の入力はすべて照合")
    args = p.parse_args()
    rows = list(ledger(clk.load(SETTINGS), args.verify, args.frame, args.production_only))
    clk.check(rows, "上映番号の範囲")
    if args.frame is not None:
        print(json.dumps(rows[0], ensure_ascii=False, indent=2))
    if args.tsv:
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with args.tsv.open("x", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
            writer.writeheader()
            writer.writerows(rows)
    offline = {name for row in rows if row.get("offline_linear") for name in row["offline_linear"].split(" + ")}
    if offline:
        print(f"旧月面の線形出力 {len(offline)} 件は未展開・照合対象外。照合値は offline_sha256 に記録")
    print(f"{len(rows):,}コマ　{clk.FPS} fps、1コマ {clk.SPF} 標本")


if __name__ == "__main__":
    main()
