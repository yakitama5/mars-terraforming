"""現行Gから撮り直す露光と必要な前後の層をまとめて表示する。起動や上書きはしない。"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import shlex
import sys

import cues
import voyage
from kit import require

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
import clock9 as clk


skies = voyage.skies


def entry(g):
    prior = clk.prior(g)
    sub = [f"{layer} {cues.select(g, layer)[1]}" for layer in cues.additional(g)]
    sky = skies(g)
    if prior is None:
        script = "voyage"
        if 2000 <= g <= 2010:
            sub.append(f"objective {g}")
        elif 2011 <= g <= 2026:
            sub.append("glass 2010")
    elif 3582 <= g <= 3589:
        script = "mist"
    else:
        script = "capture"
        if 3490 <= g <= 3612:
            sub.append(f"steam {prior}")
        if g >= 1181 and g <= 1212:
            sub.append("ClearMoon 124")
        if cues.leaf_start(g) < g:
            sub.append(f"露光合わせ 731..{g-1}")
        if cues.bed_required(g):
            sub.append(f"Bed01 {prior}")
    return dict(reshoot=f"current/{script}.py", additional=" + ".join(sub),
                sky_v8=" + ".join(map(str, sky)), moon_source="ClearMoon 124" if sky else "")


def plan(name, picks, width, samples):
    require(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,59}", name), "英字で始まる新規名")
    require(width >= 1280 and width % 32 == 0 and samples > 0, "幅は1280以上32単位、標本数は正")
    require(picks and len(set(picks)) == len(picks), "重複のない上映Gを指定")
    main, sky, insert, steam, bed = set(), set(), [], [], []
    grass = sorted(g for g in picks if 361 <= g <= 1212)
    terrain = [g for g in grass if 578 <= g <= 1187]
    other = defaultdict(list)
    for g in sorted(picks):
        mode = entry(g)["reshoot"]
        if mode == "current/capture.py":
            main.update(range(cues.leaf_start(g), g+1))
        elif mode == "current/voyage.py":
            insert.append(g)
        if 3490 <= g <= 3612:
            steam.append(g)
        if cues.bed_required(g):
            bed.append(g)
            other["Bed01"].append(g)
        sky.update(skies(g))
    # 月面の原版と異なる時刻。海の原板は旧Gで受け渡す。
    for g in sorted(main):
        for layer in cues.additional(g):
            other[layer].append(g)
    if sky or any(g >= 1181 for g in grass):
        other["ClearMoon"] = [1208]
    if sky:
        main.update(clk.from_v8(g) for g in sky if g >= 1262)
    schedule = []
    commands = ("bash", "retake_v6/py.sh")
    shared = ["--width", str(width), "--samples", str(samples)]

    def add(label, n, *args):
        schedule.append(dict(task=label, count=n, command=shlex.join(args)))

    for layer, numbers in [("", sorted(main)), *sorted(other.items())]:
        if numbers:
            add(layer or "主露光", len(numbers), "python3", "-B", "current/capture.py",
                name+"_"+(layer or "Main"), "--spec", voyage.spec(numbers),
                *shared, "--resume", *(["--layer", layer] if layer else []))
    root = "assets/current/"+name
    lunar = root+f"_ClearMoon/G1208/G1208_{width}_{samples}"
    if terrain:
        add("山と草原の深度・槍の露光", len(terrain), *commands, "current/terrain.py",
            root+"_Terrain", voyage.spec(terrain), "--width", str(width))
    if grass:
        maps = ["--terrain", root+"_Terrain"] if terrain else []
        moon = ["--moon", lunar] if max(grass) >= 1181 else []
        add("草原と月の出の現像", len(grass), *commands, "current/fieldprint.py", root+"_Field",
            voyage.spec(grass), "--width", str(width), "--take", name, *maps, *moon)
    if sky:
        add("空と海の現像（旧G）", len(sky), *commands, "current/skies.py", root+"_Sky",
            voyage.spec(sorted(sky)), "--width", str(width), "--moon",
            lunar, "--shore", root+"_Main")
    if insert:
        background = ["--background", root+"_Sky"] if any(skies(g) for g in insert) else []
        add("航海の撮影と現像", len(insert), *commands, "current/voyage.py", name+"_Ship",
            voyage.spec(insert), *shared, "--resume", *background)
    for section, label, module, batch in [
            ("宇宙・月面", "Space", "spaceprint", sorted(g for g in main if g <= 360 or g >= 3590)),
            ("書斎", "Room", "roomprint", sorted(g for g in main if 2705 <= g <= 3253)),
            ("発射場", "Pad", "padprint", sorted(g for g in main if 3254 <= g <= 3581))]:
        if batch:
            add(section+"の現像", len(batch), *commands, f"current/{module}.py", root+"_"+label,
                voyage.spec(batch), "--width", str(width), "--take", name)
    if steam:
        add("蒸気を重ねる", len(steam), *commands, "current/mist.py", root+"_Steam",
            voyage.spec(steam), "--width", str(width), "--plates-only",
            "--ground", root+"_Pad/plates", "--lunar", root+"_Space/plates")
    output = root+"_order.json"
    add("上映順の照合",len(picks),"python3","-B","current/conform.py",name,voyage.spec(sorted(picks)),
        "--width",str(width),"--out",output)
    if width == 1280 or len(picks) == clk.N:
        add("再編集と音の統合",clk.N,"python3","-B","current/edit.py","--index",output,"--into",root+"_Show")
    return dict(name=name, width=width, height=width*9//16, fps=30, samples=samples,
                selection=voyage.spec(sorted(picks)), count=len(picks), main=len(main),
                extra=sum(map(len, other.values())), sky_v8=voyage.spec(sorted(sky)),
                bed=voyage.spec(bed), steam=voyage.spec(steam), voyage=len(insert), jobs=schedule)


def describe(report):
    print(f"上映 {report['count']:,} コマ、{report['width']}×{report['height']}、30 fps")
    for row in report["jobs"]:
        print(f"\n# {row['task']}　{row['count']:,}枚")
        print(row["command"])
    if report["bed"]:
        print(f"\n草と接地影を別撮りする範囲　G{report['bed']}。露光時に深度も取る。")
    if report["steam"]:
        print("蒸気との重なりでは Space・Pad の原画を背景として使い、Steam の原画を上映する。")
    print("この表では実行しない。部分的に画寸を上げたテストは上映順の照合まで。通し検品は書き出し後に行う。")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name")
    p.add_argument("spec", help="対象の現行上映G。例 1278..1280,1830,2130 または all")
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--json", type=Path, help="新しいファイルに出力する")
    args = p.parse_args()
    report = plan(args.name, clk.frames(args.spec, 1, clk.N), args.width, args.samples)
    if args.json:
        with args.json.open("x", encoding="utf8") as out:
            json.dump(report, out, ensure_ascii=False, indent=2)
            out.write("\n")
    describe(report)
