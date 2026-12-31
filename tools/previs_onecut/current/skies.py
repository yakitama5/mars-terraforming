"""満月を挟む旧Gの空と海を、同じ時刻・画角で実寸現像する。"""
import argparse
from contextlib import contextmanager, ExitStack
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

import cv2 as cv
import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE/"retake_v9"), str(BASE/"retake_v7/skies")]
from clock9 import ASSETS, BASE as REFERENCE, check, frames, load, save, sha
import nightfall
import loft
import anchor
import stock
from retake_v7.finish import response
from retake_v8.landscape import coast
import tidal

cv.setNumThreads(1)


@contextmanager
def sizes(module, **values):
    """この1本だけで旧撮影器を順番に使い、終了時・例外時ともに戻す。"""
    previous = {k: getattr(module, k) for k in values}
    try:
        vars(module).update(values)
        yield
    finally:
        vars(module).update(previous)


@contextmanager
def engines(folder, *plates):
    """雲や地表の計算を仮置き場でビルド。元の計測・撮影原本のフォルダを変更しない。"""
    import air
    with tempfile.TemporaryDirectory(prefix="optics_", dir=folder) as scratch, ExitStack() as stack:
        def redirect(module, name, attr):
            original = getattr(module, name)
            def call(*args, **kwargs):
                with sizes(module, **{attr:Path(scratch)}):
                    return original(*args, **kwargs)
            stack.enter_context(sizes(module, **{name:call}))
        for model in (loft,air):
            redirect(model, "engine", "ROOT")
        for library in dict.fromkeys((coast.p,*plates)):
            redirect(library, "library", "OUT")
        yield


def plate(width, original):
    k = width / 1280
    if original:
        report = load(original/"capture.json")
        image = original/report["png"]
        check(report["variant"] == "clear_moon" and report["F"] == 124
              and report["exposure"]["width"] == width and sha(image) == report["sha256"]
              and report["original_png"] == sha(anchor.STILL), "第3章の雲を外したF124")
    else:
        check(width == 1280, "同じ幅で再撮影した月面を --moon で指定")
        image = anchor.STILL
    tex = cv.imread(str(image))
    check(tex is not None and tex.shape == (width*9//16, width, 3), image)
    # 接線の外を隣の岩の色で延長し、雲の奥に黒い縁を入れない。
    cx, cy, r = np.array(anchor.source(3, 124)[4:]) * k
    v, u = np.ogrid[:len(tex), :width]
    valid = ((u.astype("f")+.5-cx)**2+(v.astype("f")+.5-cy)**2 < (r-1.6)**2).astype("f")
    color = anchor.LIGHT[tex] * valid[..., None]
    for sigma in (1.1, 2.1, 3.1):
        raw = anchor.blur(color, sigma)
        cover = anchor.blur(valid, sigma)
        take = (valid < .5) & (cover > .008)
        color[take] = raw[take] / cover[take, None]
        valid[take] = 1.
    return color, (cx, cy, r), sha(image)


def background(f, altitude, focal, width, height):
    # 天球上の座標と光度を旧撮影の星から取得。像のサイズに合わせて面積も補正する。
    rays, lum = anchor.stars()
    rot = anchor.camera(f)[0]
    scale = width/1280
    blur = anchor.blur
    with sizes(anchor, W=width, H=height, camera=lambda _: (rot, focal),
               stars=lambda: (rays, lum), blur=lambda a, s: blur(a, s*scale)*scale**2):
        return anchor.backdrop(f, altitude)


def sky(g, tex, sample, coast_base=None, *, blank_width=None):
    """天体の投影と5層の積分。撮影画角・時刻・雲の流速は moon24d のもの。"""
    f = g-1084
    if blank_width is None:
        h, w = tex.shape[:2]
    else:
        check(g == 1213 and coast_base is None, "月なしの上弦用の雲")
        h, w = blank_width*9//16, blank_width
    k = w/1280
    if w == 1280 and coast_base is not None:
        # 原寸再現時は、乳剤の丸めと初期の谷雲の投影も元の演算順を保つ。
        with sizes(anchor, disk=lambda: tex):
            return anchor.apply(coast_base, 3, f)
    rotation, focal, _, cx, cy, r, _ = anchor.camera(f)
    focal, cx, cy, r = (float(n)*k for n in (focal, cx, cy, r))
    scale = r/133.
    v, u = [a.astype("f")+.5 for a in np.ogrid[:h, :w]]
    x, y = (u-w/2)/focal, (h/2-v)/focal
    alt = (rotation[2, 1]*y-rotation[2, 2])/np.sqrt(1+x*x+y*y)
    # 水平線付近と窓へ移る直前はV4の生原板が透ける。空と同じ画素数で必ず供給する。
    weight = (1.-anchor.ease(260, 278, f))*anchor.smoothstep(
        .002, .024, alt+.085*(1.-anchor.ease(115, 160, f)))
    if f < 122:
        # 昇り始めだけ谷の撮影の縁を残す。幅は採用時のセンサー画素。
        margin = (r-np.hypot(u-cx, v-cy))/k
        weight *= anchor.ease(96,111,f)*(1.-anchor.smoothstep(-13.,8.,margin)*(1.-anchor.ease(106,122,f)))
    if coast_base is None:
        check(np.min(weight) == 1., f"旧G{g} は海の原板も必要")
    elif f >= 278:
        return coast_base
    back = background(f, alt+.084*(1.-anchor.ease(97, 184, f)), focal, w, h)
    dist = r-np.hypot(u-cx, v-cy)
    if blank_width is not None:
        alpha = np.zeros_like(dist)
        scene = back
    else:
        px, py, pr = map(float, sample)
        sigma = .45*math.sqrt(max(0., (pr/r)**2-1.))
        x = (u-cx)*pr/r+px-.5
        y = (v-cy)*pr/r+py-.5
        moon = cv.remap(anchor.blur(tex, sigma) if sigma > .17 else tex,
                        np.broadcast_to(x, (h,w)).astype("f"), np.broadcast_to(y, (h,w)).astype("f"),
                        cv.INTER_CUBIC)
        alpha = anchor.smoothstep(-1.2, 1.2, dist)
        moon *= (1.01-.12*np.exp(-np.square(dist/(4*scale))))[..., None]
        scene = back + (moon-back)*alpha[..., None]
    layers = anchor.trace(f, w//2, h//2)
    tau = np.zeros((h//2, w//2), "f")
    light = tau.copy()
    for layer, energy in zip(layers, (.22, .29, .167, .217, .263), strict=True):
        light += np.exp(-tau)*layer[:, :, 1]*energy
        tau += layer[:, :, 0]
    blur = anchor.blur
    coverage = blur(cv.resize(1.-np.exp(-tau), (w,h)), .93*scale)
    radiance = blur(cv.resize(light, (w,h)), 1.03*scale)
    glow = blur(alpha, 10*scale)*.012 + blur(alpha, 2.5*scale)*.009
    radiance += .36*(radiance-blur(radiance, 5.9*scale))
    scatter = np.maximum(0, radiance) + coverage*(.007+.072*blur(alpha, 20*scale)) + glow
    scene = scene*(1.-coverage*(.86+.03*alpha))[..., None]+scatter[..., None]*np.array([1.156, .836, .647], "f")
    phase = np.minimum(1., coverage*2.7)*np.exp(-np.square(dist/(13*scale)))
    scene += (blur(scene, 3.75*scale)-scene)*phase[..., None]*.81
    noise = np.random.default_rng(414).uniform(-.56, .56, size=(h,w)).astype("f")
    with sizes(anchor, dither=lambda: noise-blur(noise, 1.35)):
        if coast_base is not None:
            before = anchor.LIGHT[coast_base]
            scene = before + (scene-before)*weight[..., None]
        return anchor.encode(scene, weight)


def emulsion(g, negative):
    """生撮り→V6光学仕上げ→アンカー。その前段での低い雲も同じ倍率で積分する。"""
    h, w = negative.shape[:2]
    integrate = anchor.clouds.integrate

    def layers(scene, f, width, height, extra):
        check(scene == 3 and f == g-1084 and (width, height) == (640, 360), g)
        return integrate(scene, f, w//2, h//2, extra)

    with sizes(anchor.clouds, integrate=layers):
        return stock.finish(negative, 3, g-1084)


def develop(g, bgr, jobs, *, blank=False):
    h, w = bgr.shape[:2]
    k = w/1280
    v, u = [a.astype("f")+.5 for a in np.ogrid[:h, :w]]
    # 再投影の光軸は従来のセンサー上で解いたもの。画素数だけを変更。
    rot, focal, disk = loft.sky(g)
    origin, axis, sensor, recorded = coast.lens(g)
    check(np.allclose(rot, axis, atol=1e-6) and abs(focal-sensor) < 1e-6
          and np.allclose(disk, recorded, atol=.001), f"旧G{g} の空のカメラ")
    radius = [n*k for n in disk]
    cam = SimpleNamespace(sky=lambda _: (rot, focal*k, radius))
    dims = dict(W=w, H=h, U=u, V=v)
    dw, dh = w*3//4, h*3//4
    field = np.zeros((dh,dw,3), "f")
    with sizes(loft, DW=dw, DH=dh):
        rays = loft.lookup(g)[0]
        loft.engine()(dw, dh, rays, (g-1208.)/30., 0., jobs, field)
    check(np.isfinite(field).all(), f"薄雲の再計算 旧G{g}")
    options = {}
    if g >= 1278:
        waves, info = tidal.reflection(g, bgr, sizes)
        # 旧撮影器は銀の反射差分と雲が同時に掛からないことを検査する。
        def delta_map(path):
            check(path.name == f"{g:04}.png" and path.parent.name == "silver01", path)
            return waves
        options["tl"] = SimpleNamespace(get=delta_map)
    if blank:
        # 欠け際の前に来る巻雲は、月で遮らず空全体に積分する。
        mask_with_disk = nightfall.mask
        def cloud_mask(index):
            _, angle, elevation = mask_with_disk(index)
            return nightfall.ramp(.029, .091, elevation), angle, elevation
        options["mask"] = cloud_mask
    with sizes(nightfall, **dims, loft=cam, blur=lambda a, s: anchor.blur(a, s*k), **options):
        mid, _ = nightfall.develop(bgr, g, field.astype("f2").astype("f"))
    if g >= 1278:
        mid = cv.addWeighted(mid, 1., waves, 1., -128.)
    # 広い起伏に対する色補正の画角を保つ。
    surround = response.surround

    def contrast(y):
        if k == 1.:
            return surround(y)
        small = cv.resize(y, (1280,720), interpolation=cv.INTER_AREA)
        return cv.resize(surround(small), (w,h), interpolation=cv.INTER_CUBIC)

    with sizes(response, surround=contrast):
        mid = response.transform(mid, g)
    raw = coast.low_cloud(g, int(round(704*k/16))*16)
    blur = coast.blur
    with sizes(coast, **dims, lens=lambda _: (origin, axis, sensor*k, radius),
               blur=lambda a, x, y=None: blur(a, x*k, None if y is None else y*k)):
        mask = np.ones((h, w), "f")
        if blank:
            # 月面に重なる薄い雲だけを同じ太陽方位から撮る。ここには満月の増感を入れない。
            wet = cv.resize(raw, (w,h), interpolation=cv.INTER_CUBIC)
            fog, direct = cv.split(np.clip(wet,0.,1.))
            rim = direct-coast.blur(direct,4.6)
            air = 44.*fog + 111.*direct + 13.*rim
            delta = air[...,None]*np.array([1.25,1.,.72],'f') - mid*(.45*fog)[...,None]
            return coast.p.expose(mid,delta)
        delta, _ = coast.moon(g, mid, raw, mask)
        if g >= 1278:
            area, wave, _ = tidal.skim(g, mid, mask, info, coast, sizes)
            check(not np.any((np.max(np.abs(wave), axis=2) > .5) &
                             (np.max(np.abs(delta[area]), axis=2) > .5)), f"旧G{g} 空と海の境界")
            delta[area] += wave
    return coast.p.expose(mid, delta)


def bare_air(width, scratch, jobs=2):
    """満ちる前の上弦。旧G1213と同じ空を、満月・月面の輪郭補正だけを外して撮る。"""
    w = max(1280, width)
    with engines(scratch):
        bgr = sky(1213, None, None, blank_width=w)
        return develop(1213, bgr, jobs, blank=True)


def run(dest, picks, width, moon, jobs, shore=None):
    check(__debug__ and width >= 1280 and width % 32 == 0 and jobs > 0, "幅は1280以上32単位、並列数は正")
    tex, geometry, digest = plate(width, moon)
    dest.mkdir(parents=True, exist_ok=False)
    report = dict(width=width, height=width*9//16, fps=30, moon=digest, source=sha(__file__), tidal=sha(tidal.__file__), frames=[])
    with engines(dest):
        for g in picks:
            base, original = tidal.negative(g, width, shore) if g >= 1262 or (width == 1280 and shore is None) else (None, None)
            if base is not None:
                base = emulsion(g, base)
            image = develop(g, sky(g, tex, geometry, base), jobs)
            output = dest / f"{g:04}.png"
            check(cv.imwrite(str(output), image, [cv.IMWRITE_PNG_COMPRESSION, 2]), output)
            ref = cv.imread(str(REFERENCE/output.name))
            small = cv.resize(image, (1280,720), interpolation=cv.INTER_AREA)
            error = cv.absdiff(ref, small)
            row = dict(before=g, G=g+(1320 if g>1230 else 0), sha256=sha(output), coast=original,
                       mean=float(error.mean()), max=int(error.max()))
            # 実際に撮り直した空と海では新しいテイクの差を報告する。原板からの復元時だけ照合。
            if width == 1280 and not moon and not shore:
                check(row["mean"] < .001 and row["max"] <= 2, f"旧G{g} の現行原画との照合")
            report["frames"].append(row)
            print(g, round(row["mean"], 6), row["max"], flush=True)
    save(dest/"sky.json", report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, help="新規の出力先。画像名は旧Gで統一")
    p.add_argument("spec", help="旧Gで1213〜1384。航海01と08の背景、後続の海")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--moon", type=Path, help="同じ幅で撮影した雲なしの capture.json のあるフォルダ")
    p.add_argument("--shore", type=Path, help="旧G1262以降は同じ画寸で第3章を撮影した親フォルダ")
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    run(args.output, frames(args.spec, 1213, 1384), args.width, args.moon, args.jobs, args.shore)


if __name__ == "__main__":
    main()
