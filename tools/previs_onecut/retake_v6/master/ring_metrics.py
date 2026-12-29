import numpy as np


def ring_metrics(values, radii):
    """極座標の環状金具画像から、斑点と外縁の暗い尾の指標を返す。"""
    v, r = np.asarray(values), np.asarray(radii)
    for name, a in (("values", v), ("radii", r)):
        if a.dtype.kind not in "fiu":
            raise ValueError(f"{name} は実数の数値配列が必要です")
    v, r = v.astype(float), r.astype(float)
    if v.ndim != 2 or r.ndim != 1 or v.shape[0] != r.size:
        raise ValueError("values は(半径, 角度)の2次元、radii は行数と同じ長さが必要です")
    if r.size < 81 or v.shape[1] < 64:
        raise ValueError("半径は81行以上、角度は64列以上が必要です")
    if not (np.isfinite(v).all() and np.isfinite(r).all()):
        raise ValueError("非有限値が含まれています")
    if v.min() < 0 or v.max() > 255:
        raise ValueError("輝度は0〜255の範囲が必要です")
    grid = np.linspace(0.0, 1.6, r.size)
    if not np.allclose(r, grid, rtol=0, atol=1e-6):
        raise ValueError("radii は0.0〜1.6の等間隔昇順が必要です")

    def band(lo, hi):  # 端点を含む。浮動小数の丸めだけ許容
        return np.median(v[(grid >= lo - 1e-9) & (grid <= hi + 1e-9)], axis=0)

    n = v.shape[1]
    t = np.arange(n) * 2 * np.pi / n
    # 滑らかな照り(定数+1次+2次)を除いた残差
    face = band(0.84, 0.97)
    basis = np.column_stack(
        [np.ones(n), np.cos(t), np.sin(t), np.cos(2 * t), np.sin(2 * t)])
    residual = face - basis @ np.linalg.lstsq(basis, face, rcond=None)[0]
    p5, p95 = np.percentile(residual, [5, 95])

    # 正の値ほど、外縁が背景より暗い
    drop = band(1.36, 1.54) - band(1.03, 1.28)
    bright = np.flatnonzero(drop < 20)
    if bright.size == 0:
        run = n
    else:  # 尾でない角度どうしの間隔から、円周上の最長連続数を得る
        run = int(np.diff(np.append(bright, bright[0] + n)).max()) - 1
    return {
        "residual_rms": float(np.sqrt(np.mean(residual ** 2))),
        "residual_p95_p5": float(p95 - p5),
        "tail_width_deg": float(run * 360.0 / n),
        "tail_drop_p95": float(np.percentile(drop, 95)),
    }


def _self_test():
    r, n = np.linspace(0, 1.6, 161), 360
    t = np.arange(n) * 2 * np.pi / n
    rim = (r > 1.0) & (r < 1.3)
    flat = np.full((r.size, n), 120.0)

    m = ring_metrics(flat, r)  # 定数
    assert all(type(x) is float for x in m.values())
    assert np.allclose(list(m.values()), 0, atol=1e-9)
    m = ring_metrics(flat + 30 * np.cos(t) + 10 * np.sin(2 * t), r)  # 照り
    assert m["residual_rms"] < 1e-9 and m["tail_width_deg"] == 0
    m = ring_metrics(flat + 10 * np.cos(5 * t), r)  # 高調波は残る
    assert abs(m["residual_rms"] - 10 / np.sqrt(2)) < 1e-9
    assert abs(m["residual_p95_p5"] - 19.75) < 0.3

    wrap = flat.copy()  # 350〜359度と0〜19度の計30度
    wrap[np.ix_(rim, np.r_[350:360, 0:20])] -= 40
    m = ring_metrics(wrap, r)
    assert np.allclose([m["tail_width_deg"], m["tail_drop_p95"]], [30, 40])
    full = flat.copy()  # 全周、差はしきい値ちょうどの20
    full[rim] -= 20
    assert ring_metrics(full, r)["tail_width_deg"] == 360

    bad = [(np.where(flat > 0, x, 0), r) for x in (np.nan, np.inf, -1.0, 256.0)]
    bad += [(flat[0], r), (flat[:, :63], r), (flat[:-1], r), (flat, r[::-1]),
            (flat[:80], np.linspace(0, 1.6, 80)), (flat.astype(str), r)]
    for args in bad:
        try:
            ring_metrics(*args)
        except ValueError:
            continue
        raise AssertionError("不正値が受理されました")


if __name__ == "__main__":
    _self_test()
    print("ok")
