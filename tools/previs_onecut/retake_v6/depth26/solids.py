"""S5 台座・機体・支持機構のカメラ軸方向の深さ。CPUのみ。"""
import ctypes as ct
import hashlib
import itertools
import json
import os
from functools import lru_cache
from pathlib import Path
import subprocess
import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1] / 'assets'
OUT = ASSETS / 'v6_retake_assets/depth26'
SCENE = OUT.parent / 'scene05'
MASTER = SCENE / 'masterV6_01'
STEEL = SCENE / 'steel01'


@lru_cache(None)
def _native():
    src = HERE.parent / 'ignition26/raster.cpp'
    OUT.mkdir(parents=True, exist_ok=True)
    name = 'raster-' + hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    library = OUT / (name + '.dylib')
    if not library.exists():
        temp = OUT / (name + f'.{os.getpid()}.tmp')
        subprocess.run(['clang++', '-std=c++17', '-O3', '-dynamiclib',
                        str(src), '-o', str(temp)], check=True)
        temp.replace(library)
    fn = ct.CDLL(str(library)).raster
    ptr = np.ctypeslib.ndpointer
    fn.argtypes = [ptr(np.float32, 2, flags='C'), ct.c_int, ct.c_int,
                   ptr(np.float32, 3, flags='C'), ct.c_int,
                   ptr(np.float64, 2, (3, 4), 'C'), *([ct.c_double] * 5)]
    fn.restype = ct.c_int
    return fn


def _batch(meshes):
    # 部品の外接箱が視錐台の外なら、その部品の投影を省く。
    triangles = [np.ascontiguousarray(t, dtype='f') for t in meshes]
    corners = np.array(list(itertools.product([0, 1], repeat=3)))
    boxes = []
    for t in triangles:
        p = t.reshape(-1, 3)
        boxes.append(np.where(corners, p.max(0), p.min(0)))
    return triangles, np.asarray(boxes, dtype='d')


@lru_cache(None)
def _meshes():
    if __package__:
        from .hardware import complete
    else:
        from hardware import complete
    with np.load(MASTER / 'passage.npz') as p:
        pad = [p['steel'][p['plates']]]
        rocket = [p['fairing'][p['fins']]]
    with np.load(MASTER / 'release.npz') as data:
        jaws = dict(data)
    for i, meta in enumerate(json.loads((STEEL / 'geometry.json').read_text())):
        if i < 2:
            continue
        with np.load(STEEL / f'mesh{i}.npz') as mesh:
            t = mesh['tri']
        if meta['name'] == 'Heat shield':
            # 計測版の全遮熱板を使い、同じ面を重ねない。
            t = jaws['shield'][jaws['shield_faces']]
        (rocket if meta['group'] == 5 else pad).append(t)
    complete(ASSETS, pad, rocket)
    return _batch(pad), _batch(rocket), jaws


def _arms(data, row):
    # jaws.measure の支点座標。解放中は1/32コマ、範囲外は両端で静止。
    for i in range(4):
        key = f'jaw{i}_'
        a = np.interp(row['frame'], data['frames'], data[key+'rotation'])
        m = data[key+'bind']
        c, s = np.cos(a), np.sin(a)
        axes = m[:3, :3] @ [[c, -s, 0], [s, c, 0], [0, 0, 1]]
        for j, name in enumerate(data[key+'names']):
            p = data[key+str(j)]
            if j == 1:
                z = row['vfx'].get('passage', {}).get('piston_local_z', {}).get(
                    name, np.interp(row['frame'], data['frames'], data[key+'stroke']))
                p = p + data[key+'direction'] * z
            yield (p @ axes.T + m[:3, 3])[data[key+str(j)+'_faces']]


def depth(row, w=1280, h=720, additional=None):
    """画像左上原点。画素中心を通る光線の最前面の +Z [m]。空は +inf。"""
    if additional is not None:
        additional = np.ascontiguousarray(additional, dtype='f')
        if additional.ndim != 3 or additional.shape[1:] != (3, 3):
            raise ValueError('additional は (n,3,3) の台座座標三角形')
    cam = row['camera']
    projection = np.asarray(cam['projection'])
    fx, fy = projection[0, 0]*w/2, projection[1, 1]*h/2
    cx, cy = (1-projection[0, 2])*w/2, (1+projection[1, 2])*h/2
    near, far = cam['clip_m']
    view = np.linalg.inv(cam['camera_world'])[:3]
    view[1:] *= -1
    placement = row['vfx']['placement_check']
    base, vehicle = view @ placement['origin'], view @ placement['vehicle']
    pixels = np.full((h, w), np.inf, dtype='f')
    raster = _native()

    def draw(t, matrix):
        status = raster(pixels, w, h, t, len(t), matrix, fx, fy, cx, cy, near)
        if status:
            raise ValueError(f'raster error {status}')

    pad, rocket, jaws = _meshes()
    for (meshes, boxes), matrix in ((pad, base), (rocket, vehicle)):
        x, y, z = (boxes @ matrix[:, :3].T + matrix[:, 3]).T
        u, v = fx*x + cx*z, fy*y + cy*z
        visible = np.logical_and.reduce([(a >= 0).any(0)
                                        for a in (z-near, far-z, u, w*z-u, v, h*z-v)])
        for i in np.flatnonzero(visible):
            draw(meshes[i], matrix)
    draw(np.concatenate(list(_arms(jaws, row))).astype('f'), base)
    if additional is not None:
        draw(additional, base)
    pixels[pixels > far] = np.inf
    return pixels
