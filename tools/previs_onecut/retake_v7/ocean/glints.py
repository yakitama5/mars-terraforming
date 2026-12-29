"""現像済み原画用。生成済みの水面差分だけを読む。"""
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2] / 'assets' / 'v7_retake_assets' / 'ocean'
MAPS = ROOT / 'silver01'


def number(s, f):
    if s == 3 and 194 <= f <= 300:
        return 1084 + f
    if s == 4 and 1 <= f <= 244:
        return 1384 + f
    return None


def apply(bgr, s, f):
    """V6 C/01/show または書斎 V7 plates の uint8 BGR に一度だけ適用する。"""
    g = number(s, f)
    if g is None:
        return bgr
    if bgr.shape != (720, 1280, 3) or bgr.dtype != np.uint8:
        raise ValueError('現像済み 720p BGR が必要です')
    path = MAPS / f'{g:04}.png'
    delta = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if delta is None or delta.shape != bgr.shape:
        raise FileNotFoundError(f'{path} が読めません。ocean/bake.py を実行してください。')
    return cv2.addWeighted(bgr, 1., delta, 1., -128.)
