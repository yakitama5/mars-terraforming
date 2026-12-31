"""各章の撮り直しを上映順へ戻す。原画を複製せず、edit.py 用の相対パスと照合値を記録する。"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

import edit
import progress
from kit import require

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"retake_v9"))
import clock9 as clk


def place(g):
    before = clk.prior(g)
    if before is None:
        return "Ship", g
    if before <= 360 or before >= 2293:
        return "Space", g
    if before <= 1212:
        return "Field", g
    if before <= 1384:
        return "Sky", before
    if before <= 1933:
        return "Room", g
    if before <= 2169:
        return "Pad", g
    return "Steam", g


def locations(name):
    require(re.fullmatch("[a-zA-Z][a-zA-Z0-9_]{0,59}",name),name)
    return {group: clk.OUT/(name+"_ShipPrint") if group == "Ship" else clk.ASSETS/f"current/{name}_{group}"
            for group in ("Space", "Field", "Sky", "Ship", "Room", "Pad", "Steam")}


def edition(name, paths, frames):
    """撮影開始時の編集表を採用。再開前に別版の編集表を置いた場合は改めて撮影する。"""
    expected = progress.edition()
    process = clk.ASSETS/f"current/{name}_Process/capture-plan.json"
    if process.exists():
        require(process.resolve() == process and clk.load(process).get("edition") == expected, process)
    for group in {place(g)[0] for g in frames}:
        if group == "Ship":
            mark = clk.OUT/f"{name}_Ship/report.json"
            key = clk.load(mark).get("edition")
        else:
            mark = paths[group]/"finished.json"
            key = clk.load(mark)["recipe"].get("edition") if mark.is_file() else None
        require(key == expected and mark.resolve() == mark,
                f"撮影時の編集表が異なるか照合票がありません。reshoot.py --run から確認 {mark}")
    return expected


def inventory(folder, group):
    require(folder.resolve() == folder and folder.is_dir(),folder)
    if group == "Ship":
        books = sorted(p for p in folder.iterdir() if re.fullmatch(r"[0-9]+_[0-9]+\.json",p.name))
    else:
        books = [folder/("sky.json" if group == "Sky" else "report.json")]
    found = {}
    for path in books:
        require(not path.is_symlink(),path)
        report = clk.load(path)
        if group != "Ship":
            require(report["fps"] == 30,path)
        else:
            require(report["count"] == len(report["frames"]),path)
        for row in report["frames"]:
            g = row["current" if group == "Steam" else "G"]
            # 発射場と月面の別露光には、まだ蒸気を重ねていない背景も含む。
            if group in ("Space","Pad") and row.get("before_steam"):
                require(place(g)[0] == "Steam" and not 3582 <= g <= 3589, g)
                continue
            require(g not in found and place(g)[0] == group,(group,g))
            if group == "Ship":
                require((row["cut"],row["F"]) == clk.cut_frame(g),g)
            elif group == "Sky":
                require(row["before"] == clk.prior(g),g)
            else:
                require((row["sample"],row["pts"]) == (clk.sample(g),(g-1)*512),g)
            if group == "Steam":
                require(row["G"] == clk.prior(g) and row["pure"] == (3582 <= g <= 3589),g)
                found[g] = row["image"]
            else:
                found[g] = row["sha256"]
    return found


def arrange(sources, frames, width):
    require(width >= 1280 and width%32 == 0 and frames and len(set(frames)) == len(frames), "上映Gと画寸")
    table, digests = {}, set()
    groups = defaultdict(list)
    for g in frames:
        groups[place(g)[0]].append(g)
    for group, picks in groups.items():
        path = sources[group]
        records = inventory(path,group)
        for g in picks:
            number = place(g)[1]
            file = (path if group == "Sky" else path/"plates")/f"{number:04}.png"
            require(g in records and file.resolve() == file and file.is_file(),file)
            require(edit.dimensions(file) == (width,width*9//16),file)
            digest = clk.sha(file)
            require(digest == records[g] and digest not in digests,f"G{g} の重複または不一致")
            digests.add(digest)
            table[g] = dict(G=g, source=file.relative_to(clk.ASSETS).as_posix(), sha256=digest,
                            pts=(g-1)*512, sample=clk.sample(g), time=clk.timecode(g))
        print(group, len(picks), flush=True)
    return dict(fps=30, width=width, height=width*9//16, frames=[table[g] for g in sorted(frames)])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name")
    p.add_argument("frames",help="撮り直した現行上映G、全編は all")
    p.add_argument("--width",type=int, required=True)
    p.add_argument("--out",type=Path,required=True,help="新規の上映表")
    args = p.parse_args()
    targets = locations(args.name)
    picks = clk.frames(args.frames,1,clk.N)
    identity = edition(args.name, targets, picks)
    result = arrange(targets,picks,args.width)
    require(progress.edition() == identity, "上映表の作成中に編集表が変わりました")
    result["edition"] = identity
    with args.out.open("x",encoding="utf8") as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2)
        stream.write("\n")
    print("登録",len(result["frames"]),"コマ",args.out)
