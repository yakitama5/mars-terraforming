import cv2
import numpy as np


def _corr(d, lag, tol):
    """lag行ずらした2領域を1次元化し、相関係数を返す(一定ならNone)。"""
    x, y = d[:-lag].ravel(), d[lag:].ravel()
    x, y = x - x.mean(), y - y.mean()
    sx, sy = np.sqrt(np.mean(x * x)), np.sqrt(np.mean(y * y))
    if sx <= tol or sy <= tol:
        return None
    return float(np.clip(np.mean((x / sx) * (y / sy)), -1.0, 1.0))


def row_structure(patch, lag, sigma):
    """(行平均のみ除去, 横ガウス成分と行平均を除去) の相関係数を返す。"""
    p = np.asarray(patch)
    if p.ndim != 2 or p.size == 0:
        raise ValueError("patch は空でない2次元配列が必要です")
    if p.dtype.kind not in "iuf" or not np.isfinite(p).all():
        raise ValueError("patch は有限の実数配列が必要です")
    if isinstance(lag, (bool, np.bool_)) or not isinstance(lag, (int, np.integer)):
        raise TypeError("lag は整数が必要です")
    if not 1 <= lag < p.shape[0]:
        raise ValueError("lag は1以上、行数未満が必要です")
    if not np.isscalar(sigma) or not np.isreal(sigma) or not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("sigma は正の有限値が必要です")

    a = p.astype(np.float64)
    tol = 1e-12 * float(np.abs(a).max())  # 丸め誤差を構造と見なさないための閾値
    k = 2 * int(np.ceil(4 * sigma)) + 1
    # カーネル高さ1で横方向だけをぼかす
    low = cv2.GaussianBlur(a, (k, 1), sigmaX=float(sigma), borderType=cv2.BORDER_REFLECT_101)
    high = a - low
    return tuple(_corr(d - d.mean(axis=1, keepdims=True), lag, tol) for d in (a, high))


if __name__ == "__main__":
    row = np.random.default_rng(0).integers(0, 256, 64).astype(np.uint8)
    same = np.tile(row, (16, 1))
    alt = same.copy()
    alt[1::2] = 255 - alt[1::2]
    assert np.allclose(row_structure(same, 1, 3.0), (1.0, 1.0))   # 全行同じ
    assert np.allclose(row_structure(alt, 1, 3.0), (-1.0, -1.0))  # 交互反転、奇数lag
    assert np.allclose(row_structure(alt, 2, 3.0), (1.0, 1.0))    # 交互反転、偶数lag
    assert row_structure(np.full((16, 64), 128, np.uint8), 1, 3.0) == (None, None)
    print("自己検査: OK")
