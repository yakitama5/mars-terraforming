"""台座座標で焼いた全粒子の露光マスク。整数コマを任意順で再生できる。"""
from functools import lru_cache
from pathlib import Path
import hashlib
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / 'assets/v6_retake_assets/scene05'
OUT = ROOT / 'spray21check'
FIRST, LAST = 88, 410


def signature(d):
    # 並び・弾道・伸長の変更時に旧版のマスクを流用しない。
    digest = hashlib.blake2b(digest_size=16)
    for key in ('p', 'v', 'r', 'ratio', 'age', 'port', 'hit'):
        digest.update(np.ascontiguousarray(d[key], dtype='<f4'))
    return digest.hexdigest()


@lru_cache(maxsize=1)
def table():
    with np.load(OUT / 'mask.npz') as data:
        return data['visible'], data['signatures']


def radii(f, d):
    """flow.drops(f) の辞書を渡す。範囲外は消灯。"""
    r = d['r']
    if not FIRST <= f <= LAST:
        return np.zeros_like(r)
    if int(f) != f:
        raise ValueError('露光マスクは整数コマ専用')
    visible, signatures = table()
    i = int(f) - FIRST
    if signatures[i] != signature(d):
        raise ValueError(f'F{f} の散水と接触表が不一致')
    return np.where(np.unpackbits(visible[i], count=len(r)), r, 0.)
