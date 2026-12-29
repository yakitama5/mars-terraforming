"""AURORA を撮り直す両章の時刻。フォルダー名を撮影処理と検査で共有する。"""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
V6 = BASE / 'retake_v6'
REF = BASE / 'assets/v6_retake_assets'
STORE = BASE / 'assets/v7_retake_assets/hull'
SILVER = 'outbound'
EARLY = 'orbital'
LATE = 'aurora30D'
TAKES = {
    SILVER: (1, 61, 254, (61, 70, 79, 80, 90, 99, 106, 115, 140, 180, 217, 254)),
    EARLY: (7, 185, 270, (185, 201, 220, 227, 242, 253, 262, 270)),
    LATE: (7, 271, 559, (271, 279, 284, 296, 331, 371, 412, 468, 559)),
}
KEYS = (SILVER, EARLY, LATE)
FOLDS = {SILVER: (90, 99, 106, 115, 140), EARLY: (227, 253, 262, 270),
         LATE: (271, 279, 296, 331)}


def folder(take):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9]{1,35}', take) or take == 'Selected':
        raise ValueError(take)
    return STORE / take


def frames(key, spec):
    _, lo, hi, keys = TAKES[key]
    if spec == 'picks':
        return keys
    if spec == 'folds':
        return FOLDS[key]
    if spec == 'all':
        return tuple(range(lo, hi + 1))
    result = []
    for entry in spec.split(','):
        match = re.fullmatch(r'(\d+)(?:\.\.(\d+))?', entry)
        if match is None:
            raise ValueError(entry)
        first, last = match.groups()
        a, b = int(first), int(last or first)
        if not lo <= a <= b <= hi:
            raise ValueError((key, entry))
        result.extend(range(a, b + 1))
    if len(result) != len(set(result)):
        raise ValueError(spec)
    return tuple(result)


def reference(key, frame):
    if key == SILVER:
        if frame < 80:
            return BASE / 'assets/v4_retake_assets/scene01/final01'
        return REF / 'cladding32/cladding32F2'
    if key == EARLY:
        return REF / 'scene07/masterV6_01'
    if key == LATE:
        return REF / 'scene07/aurora30D2'
    raise ValueError(key)
