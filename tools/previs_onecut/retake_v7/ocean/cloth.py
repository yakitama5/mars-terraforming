"""Cloth02 の前景と現像を確認済みの海面差分を参照する。"""
import cv2
import numpy as np
from .glints import ROOT, number

MAPS = ROOT/'silver03'


def apply(bgr, s, f):
    g = number(s, f)
    if g is None:
        return bgr
    if bgr.shape!=(720,1280,3) or bgr.dtype!=np.uint8:
        raise ValueError('現像後の720p BGR原画が必要です。')
    source = MAPS/f'{g:04}.png'
    delta = cv2.imread(str(source),cv2.IMREAD_COLOR)
    if delta is None or delta.shape!=bgr.shape:
        raise FileNotFoundError(f'Cloth02 の反射差分が読めません。{source}')
    return cv2.addWeighted(bgr,1.,delta,1.,-128.)
