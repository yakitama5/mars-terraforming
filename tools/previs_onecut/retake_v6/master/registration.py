import cv2
import numpy as np


def _wmedian(v, w):
    o = np.argsort(v)
    c = np.cumsum(w[o])
    return float(v[o][np.searchsorted(c, c[-1] * 0.5)])


def _parabola(l, c, r):
    d = l - 2 * c + r
    return float(np.clip(0.5 * (l - r) / d, -0.5, 0.5)) if d < -1e-6 else 0.0


def _gradient(img):
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    return cv2.merge([cv2.Sobel(f, cv2.CV_32F, 1, 0, scale=1 / 8),
                      cv2.Sobel(f, cv2.CV_32F, 0, 1, scale=1 / 8)])


def measure_vertical(a, b, box, limit=18):
    """(dx, dy, score)を返す。scoreは0~1、測定不能なら(0, 0, 0)。"""
    if a.ndim != 2 or a.shape != b.shape or a.dtype != np.uint8 or b.dtype != np.uint8:
        raise ValueError("a, b must be uint8 single-channel images of the same size")
    limit = int(limit)
    if limit < 0:
        raise ValueError("limit must be >= 0")

    x, y, w, h = map(int, box)
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, a.shape[1]), min(y + h, a.shape[0])
    if x1 - x0 < 12 or y1 - y0 < 12:
        return 0.0, 0.0, 0.0

    # 補間用に探索範囲の外側を1px余分に計算
    mx, my = 3, limit + 1
    ga = _gradient(a)
    gb = cv2.copyMakeBorder(_gradient(b), my, my, mx, mx,
                            cv2.BORDER_CONSTANT, value=(0, 0))
    nx = int(np.clip((x1 - x0) // 24, 1, 8))
    ny = int(np.clip((y1 - y0) // 24, 1, 8))
    xs = np.linspace(x0, x1, nx + 1).astype(int)
    ys = np.linspace(y0, y1, ny + 1).astype(int)

    found = []
    for ya, yb in zip(ys[:-1], ys[1:]):
        for xa, xb in zip(xs[:-1], xs[1:]):
            t = ga[ya:yb, xa:xb]
            # 鉛直方向の手がかりがない区間を除外
            if np.sqrt(np.mean(t[..., 1] ** 2)) < 0.4:
                continue
            s = gb[ya:yb + 2 * my, xa:xb + 2 * mx]
            r = np.nan_to_num(cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED))
            iy, ix = np.unravel_index(np.argmax(r[1:-1, 1:-1]), r[1:-1, 1:-1].shape)
            iy, ix = iy + 1, ix + 1
            peak = float(r[iy, ix])
            # 低相関、または真のピークが探索範囲外
            if peak < 0.5 or max(r[iy - 1, ix], r[iy + 1, ix]) > peak:
                continue
            # 周期模様など、別の鉛直位置に同程度のピークがある区間を除外
            p = r.max(axis=1)
            other = ((p[1:-1] >= p[:-2]) & (p[1:-1] >= p[2:])
                     & (np.abs(np.arange(1, len(p) - 1) - iy) > 2))
            if other.any() and peak - p[1:-1][other].max() < 0.1:
                continue
            found.append((
                ix - mx + _parabola(r[iy, ix - 1], peak, r[iy, ix + 1]),
                iy - my + _parabola(r[iy - 1, ix], peak, r[iy + 1, ix]),
                min(peak, 1.0)))

    if not found:
        return 0.0, 0.0, 0.0
    dx, dy, wt = np.array(found, dtype=np.float64).T
    ok = np.abs(dy - _wmedian(dy, wt)) < 0.5
    # 相関の高さと、全区間に占める一致区間の割合を同時に反映
    score = float(wt[ok].sum() / (nx * ny))
    return _wmedian(dx[ok], wt[ok]), _wmedian(dy[ok], wt[ok]), score


def _test():
    rng = np.random.default_rng(0)
    H, W = 260, 320
    box = (70, 50, 160, 160)

    def texture(hh, ww):
        t = cv2.GaussianBlur(rng.normal(size=(hh, ww)), (0, 0), 1.2,
                             borderType=cv2.BORDER_REFLECT)
        return (t - t.mean()) / t.std() * 32 + 110

    def to_u8(img):
        return np.clip(np.rint(img + rng.normal(0, 1.5, img.shape)), 0, 255).astype(np.uint8)

    for true_dy in (0.35, 11.5):
        bg, obj = texture(H, W), texture(70, 50)
        # 位相シフトで正確な小数画素移動を生成
        phase = np.exp(-2j * np.pi * np.fft.fftfreq(H)[:, None] * true_dy)
        moved = np.fft.ifft2(np.fft.fft2(bg) * phase).real
        fa, fb = bg.copy(), moved.copy()
        fa[90:160, 110:160] = obj
        fb[83:153, 118:168] = obj  # 背景とは別の動き
        a, b = to_u8(fa), to_u8(fb * 1.15 + 8)  # 露出差

        dx, dy, score = measure_vertical(a, b, box)
        print(f"true={true_dy:5.2f}  dx={dx:+.3f}  dy={dy:+.3f}  score={score:.3f}")
        assert abs(dx) < 0.1 and abs(dy - true_dy) < 0.1 and score > 0.4

    flat = np.full((H, W), 100, np.uint8)
    assert measure_vertical(flat, flat, box)[2] == 0.0
    assert measure_vertical(to_u8(texture(H, W)), to_u8(texture(H, W)), box)[2] < 0.2
    print("OK")


if __name__ == "__main__":
    _test()
