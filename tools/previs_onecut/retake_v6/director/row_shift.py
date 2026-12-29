import operator
import numpy as np


def row_shift(ref, frame, box, radius):
    """背景の上下移動量を (dy, peak, uniqueness) で返す。下向きが正、単位px。

    box の上下 radius 行を探索の余白とし、box の外は参照しない。
    入力不正は ValueError、模様なし・不定・ピークが探索端なら None。
    """
    ref = np.asarray(ref, dtype=np.float64)
    frame = np.asarray(frame, dtype=np.float64)
    if ref.ndim != 2 or ref.shape != frame.shape:
        raise ValueError("ref と frame は同形の2次元配列にしてください")
    if not (np.isfinite(ref).all() and np.isfinite(frame).all()):
        raise ValueError("NaN または無限大が含まれています")
    x, y, w, h = (operator.index(v) for v in box)
    r = operator.index(radius)
    if x < 0 or y < 0 or w < 1 or h < 1 or x + w > ref.shape[1] or y + h > ref.shape[0]:
        raise ValueError("box が画像の範囲外です")
    if r < 1 or h - 2 * r < 8:
        raise ValueError("radius >= 1 かつ h >= 2*radius + 8 が必要です")

    p = ref[y:y + h, x:x + w].mean(axis=1)[r:h - r]
    q = frame[y:y + h, x:x + w].mean(axis=1)
    n = p.size

    # 行 0 は基準、行 1 以降はずれ -r..+r に対応する frame 側の区間
    seg = np.stack([p] + [q[k:k + n] for k in range(2 * r + 1)])
    flat = np.ptp(seg, axis=1) <= 1e-9 * np.abs(seg).max(axis=1)
    if flat[0] or flat[1:].all():
        return None
    seg -= seg.mean(axis=1, keepdims=True)
    norm = np.linalg.norm(seg, axis=1)
    norm[flat] = 1.0
    seg /= norm[:, None]
    score = np.clip(seg[1:] @ seg[0], -1.0, 1.0)
    score[flat[1:]] = -np.inf  # 平坦な区間は相関が定義できない

    k = int(np.argmax(score))
    peak = float(score[k])
    if peak <= 0 or k == 0 or k == 2 * r:
        return None
    a, b, c = score[k - 1:k + 2]
    if not np.isfinite([a, c]).all():
        return None
    curve = a - 2 * b + c
    if curve >= -1e-12:
        return None

    far = np.abs(np.arange(score.size) - k) > 2
    others = score[far & np.isfinite(score)]
    uniqueness = float(peak - others.max()) if others.size else 0.0
    if others.size and uniqueness < 1e-9:
        return None  # 周期模様などで同点の候補があり、決められない
    return float(k - r + 0.5 * (a - c) / curve), peak, uniqueness


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    rows, cols = np.arange(160.0), np.arange(80.0)
    box, radius = (10, 15, 60, 120), 10

    def scene(shift, periods=(37, 23, 15.3, 11), noise=0.3):
        t = rows - shift
        line = sum(10 * np.sin(2 * np.pi * t / v + v) for v in periods)
        img = 100 + line[:, None] + 0.2 * cols
        return img + rng.normal(0, noise, img.shape)

    ref = scene(0)
    for s in (0.0, 0.3, -0.7, 3.4, -5.25):
        for gain, offset in ((1, 0), (0.6, 25), (1.4, -10)):
            dy, peak, uniq = row_shift(ref, gain * scene(s) + offset, box, radius)
            assert abs(dy - s) < 0.05, (s, dy)
            assert peak > 0.95 and uniq > 0.1, (s, peak, uniq)

    # 遠方の候補がない場合は uniqueness = 0
    assert row_shift(ref, scene(0.3), box, 2)[2] == 0.0

    # 定数、探索端のピーク、同点の周期模様は None
    const = np.full_like(ref, 0.1)
    stripe = scene(0, periods=(8,), noise=0)
    assert row_shift(const, ref, box, radius) is None
    assert row_shift(ref, const, box, radius) is None
    assert row_shift(ref, scene(10), box, radius) is None
    assert row_shift(stripe, stripe, box, radius) is None

    # 不正入力は ValueError
    bad = ref.copy()
    bad[0, 0] = np.nan
    for args in (
        (bad, ref, box, radius), (ref, bad, box, radius),
        (ref, ref[:-1], box, radius), (ref[0], ref[0], box, radius),
        (ref, ref, (-1, 15, 60, 120), radius), (ref, ref, (30, 15, 60, 120), radius),
        (ref, ref, (10, 50, 60, 120), radius), (ref, ref, (10, 15, 0, 120), radius),
        (ref, ref, box, 0), (ref, ref, box, 60),
    ):
        try:
            row_shift(*args)
        except ValueError:
            continue
        raise AssertionError("不正入力が通りました")
    print("自己試験: すべて合格")
