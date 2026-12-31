"""発射の生原板から手前の蒸気を除いた画を現像する。時計は現行G。"""
import argparse
from contextlib import contextmanager
from pathlib import Path
import sys

import cv2 as cv

from received import BASE, clk, expose, require, save
from mist import grade, source_data, steam
sys.path.insert(0, str(BASE/"retake_v8/finish"))
import pad
import expose as flight
import spray
from waterline49 import waterfront
cv.setNumThreads(1)


@contextmanager
def plant(folder, width):
    """別展開先の一時領域で放射輸送と遮蔽をビルド。実画角と深度を保つ。"""
    original, depth, blur = flight.volume.RESULT, pad.depth, pad.blur
    water = waterfront.OUT
    with source_data(folder) as models:
        k = width/1280
        flight.volume.engine.cache_clear()
        waterfront.native.cache_clear()
        waterfront.OUT = flight.volume.RESULT = steam.ROOT
        # track の錯乱円と境界条件は基準画素単位。実画素に適用するぼかしの半径だけを拡大。
        pad.depth = lambda row, w, h, equipment: depth(row, width, width*9//16, equipment)
        pad.blur = lambda a, s: blur(a, s*k)
        try:
            with spray.optics(steam.ROOT, width):
                yield models
        finally:
            flight.volume.engine.cache_clear()
            waterfront.native.cache_clear()
            waterfront.OUT = water
            flight.volume.RESULT, pad.depth, pad.blur = original, depth, blur


def plume(plate, frame, row, jobs):
    """V7のサブフレーム露光。体積、散乱、火の粉を出力画素に対して計算し直す。"""
    a = frame-flight.show.DELAY
    h, w = plate.shape[:2]
    if a <= flight.shutter.clock.IGNITION:
        return plate, 0
    (rays, cam, z), travel, count = flight.shutter.shoot(row, w, h, a, steam.hardware(), threads=jobs)
    rays = flight.mantle.combine(plate, rays, row["sim"][0])
    rays[:, :, 6] *= 1.-flight.ascent.smooth(frame, 281., 304.)
    image, stats = spray.expose(plate, rays, z, cam, a, travel=travel)
    if frame >= flight.show.SMOKE[0]:
        require(stats["embers"]["count"] == 0 and stats["peak_jet"] == 0., "手前の蒸気との二重散乱")
    return image, count


def develop(g, name, width, sources, jobs):
    require(3254 <= g <= 3581, g)
    before = clk.prior(g)
    raw, row, entry = expose(g, name, width, sources)
    if g <= 3302:
        q = pad.clk.approach(entry["F"])
        require(q == row["cut8"]["projected"] and round(q) == row["frame"], g)
        image = flight.stock.finish(raw, 5, round(q))
    else:
        p = pad.clk.physical(before)
        q = p-flight.show.OFFSET
        data = row["screening"]
        require((data["frame"], data["simulation"], row["frame"]) == (q, p, p) and
                data["projected"] == flight.show.camera(q-flight.show.DELAY), g)
        image = flight.stock.finish(raw, 5, p)
        w = flight.ascent.smooth(q, 96., 113.)
        if w < 1.:
            alt, old, _ = expose(g, name, width, sources, "masterV6_01")
            require(old["frame"] == q, g)
            image = flight.composite(flight.stock.finish(alt, 5, q), image, w)
        image, steps = plume(image, q, row, jobs)
        sources["subframes"] = steps
    picture, info = pad.track(image, row, q)
    sources["focus_m"] = info["focus_m"]
    return picture if g >= 3490 else grade(picture, min(2273, pad.HEAD[4]+q))


def run(dest, picks, name, width, jobs):
    require(__debug__ and width >= 1280 and not width%32 and jobs > 0, "画寸と並列数")
    require(name or width == 1280, "別の画寸では再撮影したテイクが必要")
    dest = dest.absolute()
    require(dest.resolve() == dest and not dest.exists(), "別の出力先を指定")
    (dest/"plates").mkdir(parents=True)
    rows = []
    with plant(dest, width) as models:
        for g in picks:
            sources = {}
            image = develop(g, name, width, sources, jobs)
            row = save(dest, g, image, sources, g < 3490)
            row["before_steam"] = g >= 3490
            rows.append(row)
    clk.save(dest/"report.json", dict(fps=30, source=clk.sha(__file__), models=models, frames=rows))
    if name is None:
        require(all(r.get("different", 0) == 0 for r in rows), "採用原画との差を確認")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("frames", help="現行G3254〜3581。G3490以降は現像後に mist.py へ渡す")
    p.add_argument("--take", help="call_sheet で指定した共通の名前。無指定は現像の再現照合")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--jobs", type=int, default=3)
    args = p.parse_args()
    run(args.output, clk.frames(args.frames, 3254, 3581), args.take, args.width, args.jobs)
