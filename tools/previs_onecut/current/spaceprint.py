"""第1、6、7章の乳剤、光学応答、火星大気。第6章の蒸気と重なる23枚は背景まで。"""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from optical import window

from received import BASE, clk, expose, require, save
import cues
from mist import grade

sys.path.insert(0, str(BASE/"retake_v8/finish"))
import space
from martian import globe
from timeline import film
cv.setNumThreads(1)


def negative(bgr, scene, f, take):
    if scene == 6:
        if take == "Regolith01":
            q = .167+.273*film.smooth(f,104,182)+.56*film.smooth(f,292,343)
        else:
            q = .245+.210*film.smooth(f,104,182)+.545*film.smooth(f,292,348)
        bgr = cv.addWeighted(bgr, 1.-q, film.develop(bgr, f), q, 0.)
    elif scene == 7:
        t = film.clock(scene, f)
        if film.opacity(t) > 0:
            bgr = film.develop(bgr, t)
    return space.stock.finish(bgr, scene, f)


def integrate(g, name, width, sources, current):
    """v7 optics/proof と同じ天球を保持し、積分窓と光学的なにじみだけを差し替える。"""
    path = clk.ASSETS/f"v7_retake_assets/hull/optics/Integral02/area/{g:04}.json"
    config = clk.load(path)
    require(config["G"] == g and config["factor"] == 16, path)
    left, bottom, dx, dy = window(config, width)
    height = width*9//16
    top = height-bottom-dy
    old, _, _ = expose(g, name, width, sources, "Hull01")
    before = negative(old, 1, g, "Hull01")
    v, u = np.ogrid[:height, :width]
    border = np.maximum(np.maximum(left-u, u+1-left-dx), np.maximum(top-v, v+1-top-dy))
    alpha = np.clip(1.-border/(8.*width/1280.), 0., 1.).astype("f")
    weight = (alpha**2*(3.-2.*alpha))[:, :, None]
    result = np.rint(before+(current.astype("f")-before)*weight).astype("u1")
    require(np.array_equal(result[alpha == 0], before[alpha == 0]), "積分外の星と火星")
    return result


def develop(g, name, width, sources):
    c, f, take = cues.select(g)
    require(c in (1, 6, 7), "第1、6、7章の原撮を指定")
    base, _, row = expose(g, name, width, sources)
    prior = row["G"]
    require(f == row["F"] and prior == space.HEAD[c-1]+f, g)
    current = negative(base, c, f, take)
    if take == "Integral02":
        current = integrate(g, name, width, sources, current)
    if 3590 <= g <= 3612:
        require("steam" in row["capture"], g)
        return current
    timing = prior + (space.SHIFT if c >= 6 else 0)
    result = grade(current, timing)
    q = row["capture"].get("take_fraction", 1.)
    if q < 1.:
        # Traverse01 と Shield01 の採用時は V7 側の重みが1。Landing01は比較用として残す。
        previous = {1:"Hull01", 6:"Traverse01", 7:"Shield01" if f <= 79 else "Hull01"}[c]
        require(abs(q-space.blend(c, f)) < 1.e-8, f"G{g} の重ね方")
        old, _, _ = expose(g, name, width, sources, previous)
        other = grade(negative(old, c, f, previous), timing)
        result = cv.addWeighted(other, 1.-q, result, q, 0.)
    return globe(result,c,f)[0]


def run(dest, picks, name, width):
    require(__debug__ and width >= 1280 and width%32 == 0, "画寸")
    require(name or width == 1280, "別の画寸では再撮影したテイクが必要")
    dest = dest.absolute()
    require(dest.resolve() == dest and not dest.exists(), "別の出力先を指定")
    (dest/"plates").mkdir(parents=True)
    rows = []
    for g in picks:
        notes = {}
        image = develop(g, name, width, notes)
        background = 3590 <= g <= 3612
        row = save(dest, g, image, notes, not background)
        row["before_steam"] = background
        rows.append(row)
    clk.save(dest/"report.json", dict(fps=30, source=clk.sha(__file__), frames=rows))
    if name is None:
        require(all(r.get("different", 0) == 0 for r in rows), "採用原画との差を確認")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("frames", help="現行G、1..360、3590..4504から選ぶ")
    p.add_argument("--take", help="call_sheet で指定した共通の名前。無指定は現像の再現照合")
    p.add_argument("--width", type=int, default=1280)
    args = p.parse_args()
    run(args.output, clk.frames(args.frames, 1, clk.N), args.take, args.width)
