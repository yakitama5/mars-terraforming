"""航海01〜08の一部または全部を再撮影。画角は16:9、時計は30fpsの上映G。"""
import argparse
from itertools import groupby
from pathlib import Path
import math
import re
import sys
import tempfile

import progress

from capture import locks
from sky_sources import AIR_FILES, needs_air

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
import clock9 as clk


def skies(g):
    """01・08で使う旧Gの隣接対。高解像度で細い透過部が現れる可能性も含める。"""
    if g <= 1320 and g > clk.CUT:
        at = g+22.*clk.smooth(11., 62., g-1231)
    elif 2352 <= g <= clk.LAST:
        delta = clk.LAST+1-g
        at = 1231.-delta if delta <= 12 else 1219.-6.*(1.-math.exp((12.-delta)/6.))
    elif 1213 <= g <= 1230 or 2551 <= g <= 2704:
        return [clk.prior(g)]
    else:
        return []
    return sorted({math.floor(at), math.ceil(at)})


def schedule(picks):
    # 接眼内の11枚は2011を含めた月面セットから自動撮影。
    # 2011以降の16枚には2010の光学ガラスの縁を使う。
    selected = set(picks)
    if any(2000 <= g <= 2010 for g in picks):
        selected.add(2011)
    if any(2011 <= g <= 2026 for g in picks):
        selected.add(2010)
    for cut, group in groupby(sorted(selected), key=lambda g: min(7, clk.cut_frame(g)[0])):
        yield cut, list(group)


def spec(rows):
    parts = []
    for _, run in groupby(enumerate(rows), key=lambda pair: pair[1]-pair[0]):
        times = [g for i, g in run]
        parts.append(str(times[0]) if len(times) == 1 else f"{times[0]}..{times[-1]}")
    return ",".join(parts)


def sources(picks, sky):
    """実際に組むセットの入力だけを照合。試作の紙や一時FBXの有無に左右されない。"""
    selected = {i for g in picks for i in skies(g)}
    base = sky or clk.BASE
    cuts = {cut for cut, group in schedule(picks)}
    names, models = set(), set()
    shore = set(selected)
    if 1 in cuts:
        # canvas.disk_at は一部だけの撮影でも前後1コマを含む全キーで帆を照らす。
        shore.update(range(clk.START[0]-1, clk.START[1]+1))
    if cuts & {1, 2}:
        names.update(("flax.png", "flax.json"))
    if 2 in cuts:
        models.add("voyage_carrack_hull_8k.fbx")
    if 4 in cuts:
        names.update(("sailing.png", "sailing.json"))
    if cuts & {5, 6}:
        names.update(("lunar_sketch.png", "lunar_sketch.json"))
        models.add("voyage_occhiale_sleeve_8k.fbx")
    if 7 in cuts:
        names.update(("moon.json", "lunar.png", "selenography.npy"))
    return dict(plates={name:clk.sha(clk.INPUT/name) for name in sorted(names)},
                air={name:clk.sha(clk.ASSETS/name) for name in AIR_FILES} if needs_air(picks) else {},
                models={name:clk.sha(clk.ASSETS/"tripo_blender"/name) for name in sorted(models)},
                sky={str(i):clk.sha(base/f"{i:04}.png") for i in sorted(selected)},
                shore={str(i):clk.sha(clk.OLD/f"landscape/shore/{i:04}.json") for i in sorted(shore)})


def exposed(take, group, args):
    """途中のコマだけを再撮影する場合も、既存の撮影票の内容を先に検査する。"""
    import spool
    evidence = {}
    for g in group:
        card = take/f"camera/{g}.json"
        if card.exists():
            evidence[str(g)] = spool.verify(take,g,args.width)
            stamp = clk.load(card)["stamp"]
            clk.check(stamp["version"] == args.software["version"] and stamp["samples"] == args.samples and not stamp["draft"] and not stamp["cpu"]
                      and "control" not in stamp, f"異なる条件 G{g}")
    return evidence


def expose_cut(args, take, cut, group):
    import spool
    receipt = take/f"cut{cut:02}.json"
    eye = list(range(2000,2011)) if 2011 in group else []
    cards = exposed(take,group,args)
    interior = exposed(take/"objective",eye,args)
    if receipt.exists():
        saved = clk.load(receipt)
        log = saved["run"]
        clk.check(re.fullmatch(f"cut{cut:02}_[0-9]+[.]log",log["file"])
                  and log["sha256"] == clk.sha(take/log["file"]),f"撮影ログ {cut}")
        clk.check(len(cards)==len(group) and len(interior)==len(eye) and
                  cards==saved["camera"] and interior==saved["objective"], f"撮影済み記録 {cut}")
        if args.blend:
            clk.check(saved["blend"]==clk.sha(take/f"cut{cut:02}.blend"),f"撮影セット {cut}")
        print(f"カット{cut:02} 完了分の一致を確認",flush=True)
        return saved
    # 中断した試行のログは残す。stage.capture は撮影票と原撮が一致するコマを省く。
    attempt = 1
    while (take/f"cut{cut:02}_{attempt}.log").exists():
        attempt += 1
    log = take/f"cut{cut:02}_{attempt}.log"
    options = ["--blend"] if args.blend else []
    spool.expose(take,cut,spec(group),args.samples,args.width,log,*options)
    cards = exposed(take,group,args)
    interior = exposed(take/"objective",eye,args)
    clk.check(len(cards)==len(group) and len(interior)==len(eye),f"撮影の不足 {cut}")
    result = dict(camera=cards, objective=interior,
                  run=dict(cut=cut,frames=spec(group),file=log.name,sha256=clk.sha(log)),
                  blend=clk.sha(take/f"cut{cut:02}.blend") if args.blend else None)
    clk.save(receipt,result)
    return result


def verify_print(folder, take, picks):
    record = folder/f"{picks[0]}_{picks[-1]}.json"
    data = clk.load(record)
    clk.check(data["input"] == take.name and data["count"] == len(picks), record)
    for g, item in zip(picks, data["frames"], strict=True):
        clk.check(item["G"] == g and item["sha256"] == clk.sha(folder/f"plates/{g}.png")
                  and item["rgb"] == clk.sha(take/f"raw/{g}.png"), f"現像 G{g}")
    return clk.sha(record)


def session(args, take, final, picks, sky):
    import develop
    files = sources(picks,sky)
    args.software = progress.blender()
    settings = dict(width=args.width,samples=args.samples,blend=args.blend,frames=picks,
                    tools=progress.development(),edition=progress.edition(),
                    sources=files,reference_sky=args.reference_sky,code=progress.scripts(),software=args.software)
    with progress.session(take,settings,args.resume):
        recipe, cameras, objective = [], {}, {}
        for cut, group in schedule(picks):
            clk.check(progress.blender() == args.software, "撮影中のBlender更新")
            row = expose_cut(args,take,cut,group)
            recipe.append(row["run"])
            cameras.update(row["camera"])
            objective.update(row["objective"])
        report = take/"report.json"
        if final.exists():
            clk.check(report.is_file(),f"現像先が使用済み {final}")
            grade = verify_print(final,take,picks)
        else:
            work = Path(tempfile.mkdtemp(prefix="unfinished_"+take.name+"_",dir=clk.OUT))
            # 失敗途中の現像先を次の試行に混ぜない。原撮と現像票は別々に確定する。
            develop.run(take.name,work.name,picks,args.jobs,sky)
            grade = verify_print(work,take,picks)
        clk.check(settings["edition"] == progress.edition(), "航海の撮影中に編集表が変わりました")
        clk.check(files == sources(picks,sky) and settings["code"] == progress.scripts(),
                  "航海の撮影・現像中に原本または撮影コードが変更されました")
        info = dict(frames=picks,edition=settings["edition"],camera=cameras,objective=objective,runs=recipe,
                    width=args.width,samples=args.samples,fps=clk.FPS,grade=grade,
                    reference_sky=args.reference_sky)
        if report.exists():
            clk.check(clk.load(report)==info, "撮影記録との不整合")
        else:
            clk.save(report,info)
        if not final.exists():
            work.rename(final)
    print(f"{len(picks)}コマ、接眼内別撮り{len(objective)}コマ　{final/'plates'}")


def shoot(args):
    clk.check(__debug__ and re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]+", args.name), "半角英字で始まる新規名")
    clk.check(args.width >= 1280 and args.width%32 == 0 and args.samples > 0 and args.jobs > 0,
              "幅は1280以上32単位。標本数と並列数は正")
    take = clk.OUT/args.name
    final = clk.OUT/(args.name+"Print")
    for path in (take, final):
        clk.check(path.resolve() == path and (args.resume or not path.exists()), f"別の新規名を指定 {path}")
    clk.check(not final.exists() or (take/"report.json").is_file(), f"使用中の出力先 {final}")
    picks = sorted(clk.frames(args.spec, clk.CUT+1, clk.LAST))
    needs_sky = any(g <= 1320 or g >= 2352 for g in picks)
    sky = args.background.resolve(strict=True) if args.background else None
    clk.check(sky is None or (sky.is_dir() and sky != clk.BASE.resolve()), "新しい背景のパス")
    if args.reference_sky:
        clk.check(needs_sky and args.width > 1280, "試験用の背景指定は高解像度の01・08だけに使用")
        sky = clk.BASE
    clk.check(not needs_sky or args.width == 1280 or sky, "同じ幅の空を --background で指定")
    locks()
    session(args,take,final,picks,sky)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name")
    p.add_argument("spec", help="例 1741,2009..2012 または all")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--blend", action="store_true", help="各セットの最初のコマも保存")
    p.add_argument("--resume",action="store_true",help="同じ撮影条件・背景・原本で完了分を照合し再開")
    options = p.add_mutually_exclusive_group()
    options.add_argument("--background", type=Path, help="再撮影した同じ幅の旧GのRGB PNGフォルダ")
    options.add_argument("--reference-sky", action="store_true", help="試験専用。旧Gの空だけを720pで代用")
    shoot(p.parse_args())


if __name__ == "__main__":
    main()
