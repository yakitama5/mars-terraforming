"""各タイルが両隣フレームから同方向に逸脱する割合を求める(標準ライブラリのみ)。"""
import math
from numbers import Real
from statistics import median


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, Real):
        raise ValueError(f"{name}: 実数ではありません")
    try:
        v = float(x)
    except OverflowError:
        raise ValueError(f"{name}: 範囲外です") from None
    if not math.isfinite(v):
        raise ValueError(f"{name}: 有限値ではありません")
    return v


def synchronous(rows, threshold=1.0):
    t = _num(threshold, "threshold")
    if t <= 0:
        raise ValueError("threshold: 正の値が必要です")
    try:
        data = [[_num(x, "rows") for x in row] for row in rows]
    except TypeError:
        raise ValueError("rows: 2次元リストが必要です") from None
    if len(data) < 3:
        raise ValueError("rows: 3行以上必要です")
    n = len(data[0])
    if n == 0 or any(len(row) != n for row in data):
        raise ValueError("rows: 空でない矩形が必要です")
    out = []
    for i in range(1, len(data) - 1):
        up, down = [], []
        for left, mid, right in zip(data[i - 1], data[i], data[i + 1]):
            a, b = mid - left, mid - right
            if min(a, b) >= t:
                up.append(min(a, b))
            elif max(a, b) <= -t:
                down.append(max(a, b))
        major = [] if len(up) == len(down) else max(up, down, key=len)
        out.append({"i": i, "up": len(up) / n, "down": len(down) / n,
                    "signed": float(median(major)) if major else 0.0})
    return out


if __name__ == "__main__":
    def r(i, up, down, signed):
        return {"i": i, "up": up, "down": down, "signed": signed}

    assert synchronous([[5, 5]] * 4) == [r(1, 0, 0, 0), r(2, 0, 0, 0)]
    assert synchronous([[0, 9], [3, 6], [6, 3]]) == [r(1, 0, 0, 0)]
    assert synchronous([[0, 0], [4, 6], [1, 0], [1, 0]]) == [r(1, 1, 0, 4.5), r(2, 0, 0, 0)]
    assert synchronous([[0], [8], [0], [8]]) == [r(1, 1, 0, 8), r(2, 0, 1, -8)]
    assert synchronous([[0, 0], [5, -7], [0, 0]]) == [r(1, .5, .5, 0)]
    assert synchronous([[0], [1], [0]])[0]["up"] == 1
    ok = [[0], [1], [0]]
    bad = [([], 1), (ok[:2], 1), ([[], [], []], 1), ([[0], [1, 2], [0]], 1),
           ([[0], [math.nan], [0]], 1), ([[0], [math.inf], [0]], 1), ([0, 1, 2], 1),
           ([["a"]] * 3, 1), (None, 1), (ok, 0), (ok, -1), (ok, math.nan)]
    for rows, th in bad:
        try:
            synchronous(rows, th)
        except ValueError:
            continue
        raise AssertionError(f"ValueErrorにならない: {rows!r}, {th!r}")
    print("OK")
