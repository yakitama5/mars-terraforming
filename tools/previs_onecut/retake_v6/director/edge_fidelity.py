import json
import numpy as np


def _gradient(img):
    """正規化[1,2,1]平滑(valid)後の中心差分。出力は元画像の [2:-2, 2:-2] に対応。"""
    a = img.astype(np.float64)
    a = (a[:-2] + 2.0 * a[1:-1] + a[2:]) / 4.0
    a = (a[:, :-2] + 2.0 * a[:, 1:-1] + a[:, 2:]) / 4.0
    dx = (a[1:-1, 2:] - a[1:-1, :-2]) / 2.0
    dy = (a[2:, 1:-1] - a[:-2, 1:-1]) / 2.0
    return np.stack((dx, dy))


def edge_fidelity(x, y):
    """x: 符号化前, y: 復号後。xの勾配が3階調/px以上の点で細部の残り具合を測る。"""
    for a in (x, y):
        if not isinstance(a, np.ndarray) or a.dtype != np.uint8 or a.ndim != 2:
            raise ValueError("x, y は np.uint8 の2次元配列が必要です")
    if x.shape != y.shape or min(x.shape) < 7:
        raise ValueError("x, y は同じshapeで各辺7以上が必要です")

    mae = float(np.mean(np.abs(x.astype(np.float64) - y.astype(np.float64))))
    gx, gy = _gradient(x), _gradient(y)
    mask = np.sum(gx * gx, axis=0) >= 9.0  # ノルム3以上を二乗で比較
    n = int(np.count_nonzero(mask))
    if n == 0:
        return {"n": 0, "gain": None, "cosine": None, "residual": None, "mae": mae}

    u, v = gx[:, mask].ravel(), gy[:, mask].ravel()
    uu, vv, uv = (float(np.sum(p * q)) for p, q in ((u, u), (v, v), (u, v)))
    gain = uv / uu
    cosine = 0.0 if vv == 0.0 else uv / float(np.sqrt(uu) * np.sqrt(vv))
    r = v - gain * u
    return {
        "n": n,
        "gain": gain,
        "cosine": max(-1.0, min(1.0, cosine)),
        "residual": float(np.sqrt(np.sum(r * r) / uu)),
        "mae": mae,
    }


if __name__ == "__main__":
    def check(x, y, gain, cosine, residual):
        d = edge_fidelity(x, y)
        json.dumps(d, allow_nan=False)
        assert d["n"] > 0
        assert np.allclose([d["gain"], d["cosine"], d["residual"]],
                           [gain, cosine, residual], rtol=0, atol=1e-12), d
        return d

    x = (2 * np.random.default_rng(0).integers(0, 128, (24, 31))).astype(np.uint8)
    flat = np.full_like(x, 100)
    assert edge_fidelity(flat, flat) == {
        "n": 0, "gain": None, "cosine": None, "residual": None, "mae": 0.0}
    check(x, flat, 0, 0, 0)                         # 復号後が定数
    assert check(x, x, 1, 1, 0)["mae"] == 0.0       # 同一
    half = check(x, x // 2, 0.5, 1, 0)              # 倍率
    assert np.isclose(half["mae"], x.mean() / 2)
    check(x, 255 - x, -1, -1, 0)                    # 反転
    for slope, n in ((3, 15), (2, 0)):              # しきい値の境界
        ramp = np.tile(np.arange(9, dtype=np.uint8) * slope, (7, 1))
        assert edge_fidelity(ramp, ramp)["n"] == n

    bad = [(x, x[:-1]), (x[:6], x[:6]), (x.astype(float), x),
           (x[None], x[None]), (x.tolist(), x)]
    for a, b in bad:
        try:
            edge_fidelity(a, b)
        except ValueError:
            continue
        raise AssertionError("ValueErrorが発生しませんでした")
    print("OK")
