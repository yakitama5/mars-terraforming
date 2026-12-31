"""G3490〜3612の蒸気を元の物理時刻で再計算。G3582〜3589は蒸気だけで上映原画になる。"""
import argparse
import hashlib
from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile

import cv2 as cv
import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/"retake_v9"), str(BASE/"retake_v8/pad")]
import clock9 as show
import steam
from depth26 import hardware, solids
sys.path.insert(0, str(BASE/"retake_v7/finish"))
import response
from kit import require

BANK = steam.ROOT/"Break06"


def launch_models(assets):
    """遮蔽計算で参照する8点はギャラリーの複製と同じ FBX。台帳の原本を一度だけ使う。"""
    folder = assets/"tripo_v2/apollo/launch_v2"
    digests = {}
    for index in range(2, 10):
        candidates = list(folder.glob(f"p1_{index:02}_*.fbx"))
        require(len(candidates) == 1, f"発射台のモデル {index}")
        model, = candidates
        require(model.resolve() == model and model.is_file(), model)
        digest = show.sha(model)
        for copy in (assets/"v2_gallery_models").glob(f"p1_{index:02}_*.fbx"):
            require(copy.name == model.name and show.sha(copy) == digest, f"旧ギャラリーと異なる {model}")
        digests[model.name] = digest
    return folder, digests


@contextmanager
def source_data(dest):
    # 原本の外でC++をビルドし、同じ実行機でもビルド後の古い関数を使わない。
    folder, models = launch_models(BASE/"assets")
    previous = steam.ROOT, solids.OUT, hardware.gallery
    caches = (steam.engine, solids._native, solids._meshes)
    with tempfile.TemporaryDirectory(prefix="volume", dir=dest) as tmp:
        for cached in caches:
            cached.cache_clear()
        steam.ROOT = solids.OUT = Path(tmp)
        hardware.gallery = lambda old, i, size: previous[2](folder, i, size)
        try:
            yield models
        finally:
            steam.ROOT, solids.OUT, hardware.gallery = previous
            for cached in caches:
                cached.cache_clear()


def grade(image, clock):
    # 元の3〜25画素に相当する帯域だけを同じ画角で補正する。主像は撮影寸法を保つ。
    h, w = image.shape[:2]
    surround = response.surround

    def contrast(field):
        if w == 1280:
            return surround(field)
        small = cv.resize(field, (1280, 720), interpolation=cv.INTER_AREA)
        return cv.resize(surround(small), (w, h), interpolation=cv.INTER_CUBIC)

    response.surround = contrast
    try:
        return response.transform(image, clock)
    finally:
        response.surround = surround


def run(dest, picks, width, jobs, ground=None, lunar=None, plates_only=False):
    require(__debug__ and width >= 1280 and width % 32 == 0 and jobs >= 1, "画寸・並列数")
    def background(g):
        return lunar if g >= 3590 and lunar is not None else ground

    if plates_only:
        require(all(3582 <= g <= 3589 or background(g) is not None for g in picks),
                "原画のみを残す場合は発射台・月面の背景が必要")
    dest = dest.absolute()
    require(dest.resolve() == dest and not dest.exists(), "新しい出力先を使う")
    dest.mkdir(parents=True)
    (dest/"plates").mkdir()
    info = show.load(steam.OUT/"prints/RunE/order.json")
    recipe = steam.recipe()
    details = []
    with source_data(dest) as models:
        for g in picks:
            prior = show.prior(g)
            require(prior is not None and steam.FIRST <= prior < steam.CLEAR, g)
            src = BANK/f"{prior:04}.npy"
            mark = show.load(src.with_suffix(".json"))
            digest = show.sha(src)
            require(mark["recipe"] == recipe and mark["sha256"] == digest == info[prior-1]["capture"]["steam"],
                    f"採用時の原板 G{g}")
            layer, row = steam.trace(prior, width, jobs)
            require(row["p"] == mark["p"] and row["subframes"] == 3, g)
            filename = dest/f"{g}.npy"
            if plates_only:
                pixels_hash = hashlib.sha256(np.ascontiguousarray(layer).data).hexdigest()
                row.update(layer_pixels=pixels_hash, shape=list(layer.shape), dtype=str(layer.dtype))
            else:
                np.save(filename, layer, allow_pickle=False)
            pure = steam.COVER <= prior <= steam.INSIDE
            row.update(current=g, sample=show.sample(g), pts=(g-1)*512, sha256=None if plates_only else show.sha(filename),
                       original=digest, pure=pure, exposure="蒸気のみ")
            if pure or background(g) is not None:
                if pure:
                    require(row["minimum"] > .998, f"蒸気の下の透け G{g}")
                    base, curve = None, 2279
                else:
                    path = background(g)/f"{g}.png"
                    base = cv.imread(str(path), cv.IMREAD_UNCHANGED)
                    require(base is not None and base.shape == (width*9//16, width, 3) and
                            base.dtype == np.uint8, path)
                    curve = min(2273, steam.HEAD[4]+row["p"]-99) if prior < steam.COVER else prior+steam.show.SHIFT
                    row.update(base=show.sha(path), exposure="蒸気と現像済み背景の合成")
                screen = grade(steam.composite(base, layer, prior), curve)
                result = dest/f"plates/{g}.png"
                require(cv.imwrite(str(result), screen, [cv.IMWRITE_PNG_COMPRESSION, 2]), result)
                row["image"] = show.sha(result)
                if width == 1280 or pure:
                    before = cv.imread(str(show.BASE/f"{prior:04}.png"))
                    now = cv.resize(screen, (1280, 720), interpolation=cv.INTER_AREA)
                    err = cv.absdiff(now, before)
                    row.update(mean_difference=float(err.mean()), max_difference=int(err.max()))
            details.append(row)
            print(g, row["p"], "蒸気のみ" if pure else "重ね", row.get("mean_difference", "-"), flush=True)
    show.save(dest/"report.json", dict(fps=30, width=width, recipe=recipe, models=models, frames=details))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("frames", help="現行G。例 3582..3589")
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--ground", type=Path, help="蒸気を重ねる発射台と月面の現像済み背景")
    p.add_argument("--lunar", type=Path, help="G3590〜3612の背景。--groundと別の場所にある場合")
    p.add_argument("--plates-only", action="store_true", help="蒸気を原画へ重ね、浮動小数の一時層は書かない")
    args = p.parse_args()
    run(args.output, show.frames(args.frames, 3490, 3612), args.width, args.jobs, args.ground, args.lunar, args.plates_only)
