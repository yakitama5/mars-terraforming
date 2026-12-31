"""第3章の水平線を含む原画を、旧カメラと同じ時刻・画角で現像する。"""
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile

import cv2 as cv
import numpy as np

from clock9 import ASSETS, check, load, sha
from retake_v7.ocean import bake


@lru_cache(maxsize=1)
def sources():
    return load(ASSETS/"v5_retake_assets/C/01/order.json")


def negative(g, width, shore):
    """第3章では v5 の画は v4 生原板のまま。高解像度では撮り直した原板を読む。"""
    row = sources()[g-1]
    f = g-1084
    old = ASSETS/f"v4_retake_assets/scene03/final01/frames/{f:04}.png"
    check(row["G"] == g and row["frame"] == f and row["scene"] == 3
          and not row["shoot"] and row["emulsion"] == 0 and row["source"] == row["input_hash"]
          and row["input"] == str(old.relative_to(ASSETS.parent)), f"旧G{g} 生原板の由来")
    if shore is None:
        check(width == 1280 and sha(old) == row["source"], f"旧G{g} の再撮影原板を --shore に指定")
        image = old
    else:
        candidates = [path for stem in (shore, shore/f"G{g+1320:04}")
                      for path in stem.glob(f"G{g:04}_{width}_*/capture.json")]
        check(len(candidates) == 1, f"旧G{g} の実露光票が1枚必要 {candidates}")
        ticket = candidates[0]
        report = load(ticket)
        image = ticket.parent/report["png"]
        check(report["G_v8"] == g and report["G_v9"] == g+1320 and report["chapter"] == 3
              and report["F"] == f and report["stage"] == f+756 and report["fps"] == 30
              and report["png"] == f"final01/frames/{f:04}.png"
              and report.get("variant", "frames") == "frames" and report["exposure"]["width"] == width
              and sha(image) == report["sha256"] and report["original_png"] == row["source"],
              f"旧G{g} の生原板と上映時刻")
    bgr = cv.imread(str(image))
    check(bgr is not None and bgr.shape == (width*9//16, width, 3), image)
    return bgr, sha(image)


@lru_cache(maxsize=2)
def library(width):
    """C++ の列数とピクセル中心を同時に変更。旧撮影器と旧キャッシュは変更しない。"""
    check(1280 <= width <= 16384 and not width%32, width)
    text = (bake.HERE/"rays.cpp").read_text()
    for old, new, count in (("constexpr int W=1280;", f"constexpr int W={width};", 1),
                            ("639.5f", f"{width//2-.5}f", 2),
                            ("359.5f", f"{width*9//32-.5}f", 2)):
        check(text.count(old) == count, f"海面の投影式を確認 {old}")
        text = text.replace(old, new)
    with tempfile.TemporaryDirectory() as folder:
        exe = Path(folder)/"rays.dylib"
        subprocess.run(["clang++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-O3", "-fPIC",
                        "-shared", "-x", "c++", "-", "-o", str(exe)], input=text, text=True, check=True)
        # ロード後の関数ポインターは ctypes がライブラリの寿命まで保持する。
        old = bake.LIB
        try:
            bake.LIB = exe
            bake.tracer.cache_clear()
            return bake.tracer()
        finally:
            bake.tracer.cache_clear()
            bake.LIB = old


@contextmanager
def raster(width, sizes):
    k = width/1280
    blur = bake.blur
    fn = library(width)
    bake.view.cache_clear()
    try:
        with sizes(bake, W=width, H=width*9//16, tracer=lambda: fn,
                   blur=lambda a, x, y=None: blur(a, x*k, None if y is None else y*k)):
            yield
    finally:
        bake.view.cache_clear()


def reflection(g, original, sizes):
    """旧版同様、薄雲を足す前の海面から反射差分を決める。"""
    width = original.shape[1]
    with raster(width, sizes):
        info = bake.sample(g)
        delta = bake.develop(g, original, info)
        if width == 1280:
            # 旧差分は旧現像原画の色と波の局所コントラストに依存する。同じ画寸でも
            # 新撮影の水面に対する差分とは異なるので、基準の色で照合し直す。
            plate = cv.imread(str(bake.paths(g)[0]))
            ref = cv.imread(str(bake.ROOT/f"silver03/{g:04}.png"))
            check(plate is not None and plate.shape == original.shape and ref is not None,
                  f"旧G{g} 水面の原画と反射差分")
            control = delta if np.array_equal(plate,original) else bake.develop(g,plate,info)
            check(np.array_equal(ref,control), f"旧G{g} 水面の反射差分")
    return delta, info


def skim(g, mid, area, info, coast, sizes):
    """第2の現像には同じ3時刻で積分した波の幾何と反射を渡す。"""
    from types import SimpleNamespace
    width = mid.shape[1]
    # 水平線の縦距離だけを720p画素に直し、3D座標・距離・光量は保持する。
    shared = dict(info, horizon=info["horizon"]*(1280/width))

    def sample(at):
        check(at == g, (at, g))
        return shared

    with sizes(coast, V=coast.V*(1280/width), water=lambda: SimpleNamespace(sample=sample)):
        return coast.skim(g, mid, area)
