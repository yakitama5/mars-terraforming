"""Cradle01の前景マットと現像に合わせた海面差分専用の読み込み口。"""
import cv2
import numpy as np

from .glints import ROOT, number

MAPS = ROOT / 'silver02'


def apply(bgr, s, f):
    """現像後の720p原画に、同時刻の反射差分を一度だけ加える。"""
    g = number(s, f)
    if g is None:
        return bgr
    if bgr.shape != (720, 1280, 3) or bgr.dtype != np.uint8:
        raise ValueError('現像済み 720p BGR が必要です')
    path = MAPS / f'{g:04}.png'
    delta = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if delta is None or delta.shape != bgr.shape:
        raise FileNotFoundError(f'Cradle01 用の反射差分を読めません。{path}')
    return cv2.addWeighted(bgr, 1., delta, 1., -128.)
