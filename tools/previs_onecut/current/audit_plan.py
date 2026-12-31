"""撮影せずに、上映全コマの単独発注と一括発注で必要な露光・工程が同じか確かめる。"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shlex

import adoption
import call_sheet
import capture
import conform
from kit import require
import voyage
import timeline

clk = call_sheet.clk
DEVELOP = dict(Space="spaceprint", Field="fieldprint", Sky="skies", Ship="voyage",
               Room="roomprint", Pad="padprint", Steam="mist")


def jobs(plan):
    """同じ露光が複数コマを作る場合がある。コマの単位で重複を除いて比較する。"""
    lookup = set()
    for task in plan["jobs"]:
        args = shlex.split(task["command"])
        unit = Path(args[2]).stem
        if unit in ("conform", "edit"):
            continue
        require(args[args.index("--width")+1] == str(plan["width"]), task)
        layer = args[args.index("--layer")+1] if "--layer" in args else ""
        spec = args[args.index("--spec")+1] if unit == "capture" else args[4]
        frames = clk.frames(spec, 1, clk.N)
        require(len(frames) == task["count"], task)
        lookup.update((unit, layer, g) for g in frames)
        if unit == "voyage":
            for cut, group in voyage.schedule(frames):
                lookup.update(("raw", str(cut), g) for g in group)
                if 2011 in group:
                    lookup.update(("objective", "", g) for g in range(2000,2011))
    return lookup


def audit(width, verify=False):
    count = Counter()
    individual = set()
    for g in range(1,clk.N+1):
        plan = call_sheet.plan("One", [g], width, 16)
        work = jobs(plan)
        group, n = conform.place(g)
        require((DEVELOP[group], "", n) in work, f"単独で合成できない G{g}")
        require(plan["jobs"][-1]["command"].split()[2] == (
            "current/edit.py" if width == 1280 else "current/conform.py"), f"部分編集 G{g}")
        # 編集索引で参照する補助原板と、1コマだけ撮る際に要求する全露光を突き合わせる。
        exposed = {(number, layer or "") for number, layer, _ in timeline.secondary(g)}
        if call_sheet.entry(g)["reshoot"] == "current/capture.py":
            exposed.add((g, ""))
        demanded = {(number, layer) for unit, layer, number in work if unit == "capture"}
        require(exposed == demanded, ("編集索引の追加露光", g, sorted(exposed ^ demanded)))
        individual.update(work)
        count[group] += 1
    full = call_sheet.plan("Whole", list(range(1,clk.N+1)), width, 16)
    whole = jobs(full)
    require(whole == individual, ("単独と全編の差分", sorted(whole ^ individual)[:8]))
    require(full["jobs"][-1]["command"].split()[2] == "current/edit.py", "全編の書き出し")
    digest = sha256()
    engines = Counter()
    for unit, layer, g in sorted(whole):
        if unit != "capture":
            continue
        chapter, frame, _ = capture.request(g,layer or None)
        driver = capture.driver(chapter,frame,layer or None)
        require((capture.BASE/driver).is_file(), driver)
        engines[driver] += 1
        if verify:
            source = adoption.reference(g,layer or None)
            digest.update(json.dumps([g, layer, source], sort_keys=True).encode()+b"\n")
    if verify:
        for name, files in sorted(voyage.sources(range(clk.CUT+1,clk.LAST+1), None).items()):
            digest.update(json.dumps([name, files], sort_keys=True).encode()+b"\n")
    return dict(width=width, height=width*9//16, fps=clk.FPS, per_frame=sum(count.values()), groups=count,
                operations=Counter(x[0] for x in whole), drivers=engines, same=True, rendered=False,
                checked_sources=digest.hexdigest() if verify else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--verify", action="store_true", help="採用した原撮、撮影票、航海の入力を照合")
    args = parser.parse_args()
    require(__debug__, "Pythonの最適化を解除")
    print(json.dumps(audit(args.width,args.verify), ensure_ascii=False, indent=2))
