import json
import math
from statistics import median


def decompose(rigid, free):
    """縦変位を全体並進(rigidの中央値)と残差に分解する。

    sign_fraction[t] は、時点tで残差が並進 mean_path[t] と同符号の点の比率。
    残差・並進のどちらかが0なら不一致と数える。
    """
    rigid = [[float(v) for v in row] for row in rigid]
    free = [[float(v) for v in row] for row in free]
    if len(rigid) < 2:
        raise ValueError("rigid には2点以上必要です")
    n = len(rigid[0])
    if n == 0:
        raise ValueError("サンプルが空です")
    if any(len(row) != n for row in rigid + free):
        raise ValueError("サンプル数が不一致です")
    if not all(math.isfinite(v) for row in rigid + free for v in row):
        raise ValueError("非有限値が含まれています")
    path = [median(col) for col in zip(*rigid)]

    def stats(rows):
        if not rows:
            return None
        res = [[v - m for v, m in zip(row, path)] for row in rows]
        flat = [r for row in res for r in row]
        return {
            "rms": math.sqrt(math.fsum(r * r for r in flat) / len(flat)),
            "max_abs": max(abs(r) for r in flat),
            "common_direction": [
                sum(v * m > 0 for v in col) / len(rows)
                for col, m in zip(zip(*rows), path)
            ],
            "sign_fraction": [
                sum((r > 0 and m > 0) or (r < 0 and m < 0) for r in col) / len(rows)
                for col, m in zip(zip(*res), path)
            ],
        }

    return {"mean_path": path, "rigid": stats(rigid), "free": stats(free)}


if __name__ == "__main__":
    out = decompose([[1, -2, 0], [3, -2, 0]], [[3, -5, 1]])
    assert out["rigid"]["common_direction"] == [1,1,0]
    assert out["mean_path"] == [2, -2, 0]
    assert math.isclose(out["rigid"]["rms"], math.sqrt(2 / 6))
    assert out["rigid"]["sign_fraction"] == [0.5, 0, 0]
    assert math.isclose(out["free"]["rms"], math.sqrt(11 / 3))
    assert out["free"]["max_abs"] == 3
    assert out["free"]["sign_fraction"] == [1, 1, 0]
    assert decompose([[1], [1]], [])["free"] is None
    json.dumps(out, allow_nan=False)
    nan = float("nan")
    for bad in (([[1]], []), ([[], []], []), ([[1], [1, 2]], []), ([[1], [1]], [[nan]])):
        try:
            decompose(*bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueErrorが発生しません: {bad}")
    print("OK")
