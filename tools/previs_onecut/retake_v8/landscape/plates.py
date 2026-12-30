"""原画とカメラの時計。Gは上映順、sourceは旧撮影の演技時刻。"""
import ctypes
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
V4, V6, V7, V8 = (BASE / f'assets/v{i}_retake_assets' for i in (4, 6, 7, 8))
OUT = V8 / 'landscape'
ORIG = V7 / 'prints/RunA'
W, H = 1280, 720
YY, XX = (s.astype('f') + .5 for s in np.ogrid[:H, :W])
cv.setNumThreads(1)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.writing')
    tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + '\n')
    tmp.replace(path)


def write(path, img):
    assert img.shape == (H, W, 3) and img.dtype == np.uint8
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.writing.png')
    if not cv.imwrite(str(tmp), img, [cv.IMWRITE_PNG_COMPRESSION, 2]):
        raise OSError(path)
    tmp.replace(path)


@lru_cache(maxsize=1)
def order():
    return read(ORIG / 'order.json')


def original(g):
    src = ORIG / f'plates/{g:04}.png'
    item = order()[g-1]
    assert g == item['G'] and item['source'] == sha(src)
    return cv.imread(str(src)), item['source']


def record(g):
    if g <= 577:
        root, n = V4 / 'scene02/final02', g - 360
    elif g <= 730:
        root, n = V7 / 'basin/Terrace04', g - 360
    elif g <= 916:
        root, n = V7 / 'basin/Tension02', g - 360
    elif g <= 1081:
        root, n = V6 / 'scene02/sward37D', g - 360
    elif g <= 1084:
        root, n = V4 / 'scene02/final02', g - 328
    elif g <= 1384:
        root, n = V4 / 'scene03/final01', g - 1084
    elif g <= 1400:
        root, n = V4 / 'scene04/final01', g - 1384
    elif g <= 1428:
        root, n = V6 / 'scene04/still86B', g - 1384
    else:
        root, n = V7 / 'workshop/Cloth02', g - 1384
    return root / f'frames/{n:04}.json'


@lru_cache(maxsize=32)
def camera(g):
    meta = read(record(g))['camera']
    assert meta['shift'] == [0., 0.] and meta['shutter_frames'] == .5
    world = np.array(meta['camera_world'])
    focal = W * meta['lens_mm'] / meta['sensor_mm']
    assert abs(focal - meta['projection'][0][0]*W/2) < .001
    return world[:3, 3], world[:3, :3], focal


def rays(eye, rot, focal, width):
    f = focal * width / W
    basis = rot @ np.array([[(.5-width*.5)/f, 1./f, 0.],
                            [(width*9/32-.5)/f, 0., -1./f], [-1., 0., 0.]])
    return np.r_[eye, basis.T.ravel()].astype('f')


def library(source, *deps):
    code = next(p for p in (HERE / source, BASE / source) if p.is_file())
    key = hashlib.sha256()
    for p in (code, *deps):
        key.update(p.read_bytes())
    home = OUT / 'cpu'
    home.mkdir(parents=True, exist_ok=True)
    path = home / f'{code.stem}_{key.hexdigest()[:20]}.dylib'
    if not path.is_file():
        tmp = path.with_suffix(f'.{os.getpid()}.writing')
        subprocess.run(['clang++', '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                        '-shared', '-fPIC', str(code), '-o', str(tmp)], check=True)
        tmp.replace(path)
    return path


def function(path, name, *args):
    fn = getattr(ctypes.CDLL(str(path)), name)
    fn.restype = None
    fn.argtypes = args
    return fn


def ease(a, b, x):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


def blur(x, sx, sy=None):
    return cv.GaussianBlur(x, (0, 0), sx, sigmaY=sx if sy is None else sy)


def expose(src, delta):
    """肩と爪先で全色を同じ率に戻し、元からある飽和は増やさない。"""
    assert np.isfinite(delta).all()
    base = src.astype('f')
    margin = np.where(delta < 0., base-1., 254.-base)
    ratio = np.where(np.abs(delta) > .49, np.maximum(0., margin) /
                     np.maximum(.1, np.abs(delta)), 1.)
    value = base + delta * np.minimum(np.min(ratio, axis=2), 1.)[..., None]
    return np.rint(value).astype('uint8')
