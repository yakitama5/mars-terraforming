"""実露光の散水を台座からカメラ軸へ投影する。"""
import ctypes as ct
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import subprocess

import numpy as np

from .geometry import meshes, ROOT

OUT = ROOT.parent/'assets/v6_retake_assets/waterline49'


@lru_cache(None)
def native():
    OUT.mkdir(parents=True, exist_ok=True)
    src = Path(__file__).with_name('water.cpp')
    key = hashlib.sha256(src.read_bytes()+(ROOT/'ignition26/raster.cpp').read_bytes()).hexdigest()[:16]
    target = OUT/f'water-{key}.dylib'
    if not target.exists():
        from threading import get_ident
        tmp = target.with_suffix(f'.{os.getpid()}.{get_ident()}.tmp')
        subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib',str(src),'-o',str(tmp)], check=True)
        tmp.replace(target)
    func = ct.CDLL(str(target)).paint
    ptr = np.ctypeslib.ndpointer
    floats = ptr(np.float32, flags='C_CONTIGUOUS')
    func.argtypes = [floats, ct.c_int, ct.c_int, floats, ct.c_int,
                     ptr(np.int32, flags='C_CONTIGUOUS'), floats, ct.c_int,
                     ptr(np.float64, shape=(18,), flags='C_CONTIGUOUS'), ct.c_double]
    func.restype = None
    return func


def batches(row):
    for p, v, ids, alpha in meshes(row):
        if len(ids) == 0:
            continue
        start = p.astype('f')
        points = np.column_stack((start, (p+v/30.).astype('f')-start))
        ids = np.ascontiguousarray(ids, dtype='i')
        assert 0 <= ids.min() and ids.max() < len(points) and ids.shape[1] == 3
        if np.isscalar(alpha):
            # 閉じた水束と八面体は表裏2回通るので一面分に換算する。
            alpha = np.full(len(ids), 1.-np.sqrt(1.-alpha), dtype='f')
        yield points, len(points), ids, np.ascontiguousarray(alpha, dtype='f'), len(ids)


def projection(row, w, h):
    cam = row['camera']
    view = np.linalg.inv(cam['camera_world'])[:3]
    view[1:] *= -1
    proj = np.asarray(cam['projection'])
    base = view @ row['vfx']['placement_check']['origin']
    return np.r_[base.ravel(), proj[0,0]*w/2, proj[1,1]*h/2,
                 (1-proj[0,2])*w/2, (1+proj[1,2])*h/2, cam['clip_m']]


def layers(row, w, h, offset=None, sample=None):
    """原点は左上。露光平均の実効被覆率と水面の最前 Z[m]。水のない画素は 0, +inf。
    sample は時刻差からカメラを更新した row を返す関数。省略時は中心カメラ。
    露光を分割する呼び手は offset に中心からの時間差（コマ数）を渡す。
    """
    depth = np.full((h,w), np.inf, 'f')
    mask = np.zeros((h,w), 'f')
    data = list(batches(row))
    if not data:
        return mask, depth
    paint = native()
    cam = row['camera']
    camera = projection(row,w,h)
    film = np.empty((h,w,2), 'f')
    front = np.zeros_like(mask)
    # 時間と画素内の標本位置を分散。旋回中は呼び手が視点も動かす。
    count = 7 if offset is None else 1
    for i in range(count):
        phase = (i+.5)/count-.5
        t = cam['shutter_frames']*phase if offset is None else offset
        uv = camera.copy() if sample is None else projection(sample(t),w,h)
        if offset is None:
            uv[14:16] -= ((3*i+2)%7+.5)/7, ((2*i+4)%7+.5)/7
        else:
            uv[14:16] -= .5
        film[:,:,0] = np.inf
        film[:,:,1] = 0.
        for batch in data:
            paint(film,w,h,*batch,uv,t)
        np.minimum(depth, film[:,:,0], out=depth)
        mask += film[:,:,1]
        front += (film[:,:,0] < uv[11])*film[:,:,1]
    # 原点を通るスクリーン平行面の前後を分け、一番手前の層だけを返す。
    np.copyto(mask, front, where=front>0)
    mask /= count
    depth[mask == 0] = np.inf
    return mask, depth
