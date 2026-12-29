import cv2
import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
EPS, CAST_MAX, KNEE, LIMIT = 0.003, 0.075, 0.65, 0.95

def _check(img, name):
    if not isinstance(img, np.ndarray) or img.dtype != np.float32:
        raise ValueError(f"{name}: float32のndarrayが必要です")
    if img.ndim != 3 or img.shape[2] != 3 or img.size == 0:
        raise ValueError(f"{name}: 形状は空でない(H, W, 3)が必要です")
    if not np.isfinite(img).all() or img.min() < 0 or img.max() > 1:
        raise ValueError(f"{name}: 値は有限かつ0〜1が必要です")

def _blur(img, sigma):
    dims = img.shape[:2]
    sig = [min(sigma, 2.0 * n) for n in dims]  # 反射境界ではこれ以上はほぼ全体平均
    small = [max(1, round(n * 4 / s)) if s > 8 else n for n, s in zip(dims, sig)]
    sy, sx = (s * m / n for s, m, n in zip(sig, small, dims))
    out = np.ascontiguousarray(img)
    if tuple(small) != dims:
        out = cv2.resize(out, (small[1], small[0]), interpolation=cv2.INTER_AREA)
    out = cv2.GaussianBlur(out, (0, 0), sigmaX=sx, sigmaY=sy, borderType=cv2.BORDER_REFLECT)
    if tuple(small) != dims:
        out = cv2.resize(out, (dims[1], dims[0]), interpolation=cv2.INTER_LINEAR)
    return out

def _soft_limit(ev):
    a, span = np.abs(ev), LIMIT - KNEE
    return np.where(a <= KNEE, ev, np.sign(ev) * (KNEE + span * np.tanh((a - KNEE) / span)))

def gain_field(reference, current, sigma):
    """currentをreferenceに合わせるRGB別EV差(H, W, 3)。適用は current * 2**EV。"""
    _check(reference, "reference")
    _check(current, "current")
    if reference.shape != current.shape:
        raise ValueError("2枚の画像の形状が一致しません")
    if isinstance(sigma, (bool, np.bool_)) or not np.isscalar(sigma) or not np.isreal(sigma) \
            or not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("sigmaは有限の正数が必要です")
    ref, cur = _blur(reference, float(sigma)), _blur(current, float(sigma))
    # ぼかしは線形なので、ぼかしたRGBの輝度は輝度のぼかしと等しい
    ev_y = np.log2((ref @ LUMA + EPS) / (cur @ LUMA + EPS))[..., None]
    cast = np.clip(np.log2((ref + EPS) / (cur + EPS)) - ev_y, -CAST_MAX, CAST_MAX)
    cast[..., 1] = 0  # 緑は輝度EVのみに従う
    return _soft_limit(ev_y + cast).astype(np.float32)

if __name__ == "__main__":
    full = lambda *rgb: np.full((48, 64, 3), rgb, np.float32)
    noise = np.random.default_rng(0).random((48, 64, 3), dtype=np.float32)
    for s in (0.5, 3, 30, 1e6):  # 恒等
        g = gain_field(noise, noise, s)
        assert g.shape == noise.shape and g.dtype == np.float32 and np.allclose(g, 0, atol=1e-6)
    ev = np.log2(0.403 / 0.203)  # 2倍: 約0.99EVなのでtanh域に入る
    assert np.allclose(gain_field(full(.4), full(.2), 5), .65 + .3 * np.tanh((ev - .65) / .3), atol=1e-4)
    assert np.allclose(gain_field(full(.26), full(.2), 5), np.log2(.263 / .203), atol=1e-4)  # 不変域
    assert np.allclose(gain_field(full(0), full(0), 5), 0, atol=1e-6)  # ゼロ
    assert np.allclose(gain_field(full(1), full(0), 5), .95, atol=1e-5)  # 飽和
    assert np.allclose(gain_field(full(0), full(1), 5), -.95, atol=1e-5)
    gray = np.repeat(noise[..., :1], 3, axis=2)  # 無彩色: 3チャネルが一致
    assert np.ptp(gain_field(gray, full(.5), 12), axis=2).max() < 1e-4
    g = gain_field(full(.45, .3, .3), full(.3), 5)  # 色被りは±.075で頭打ち
    assert np.allclose(g[..., 0] - g[..., 1], .075, atol=1e-4)
    assert np.allclose(g[..., 2] - g[..., 1], -.075, atol=1e-4)
    ok = full(.5)
    bad = [(full(np.nan), ok, 5), (full(1.5), ok, 5), (ok, full(-.1), 5), (ok.astype(np.float64), ok, 5),
           (ok[..., 0], ok, 5), (ok[:9], ok, 5), (ok[:0], ok[:0], 5), (None, ok, 5),
           (ok, ok, 0), (ok, ok, -1), (ok, ok, np.inf), (ok, ok, np.nan), (ok, ok, True), (ok, ok, "5")]
    for args in bad:  # 不正値
        try:
            gain_field(*args)
        except (ValueError, TypeError):
            continue
        raise AssertionError("不正入力が受理されました")
    print("OK")
