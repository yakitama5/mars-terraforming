import cv2
import numpy as np
from numbers import Integral, Real

def dark_patch(a, b, c, threshold=5., width=10, height=4):
    for im in (a, b, c):
        if not isinstance(im, np.ndarray) or im.dtype != np.uint8 or im.ndim != 2 or im.size == 0:
            raise ValueError("画像は空でない2次元uint8配列が必要")
    if not a.shape == b.shape == c.shape:
        raise ValueError("画像の形状が不一致")
    if isinstance(threshold, (bool, np.bool_)) or not isinstance(threshold, Real) or not 0 <= threshold < float("inf"):
        raise ValueError("thresholdは0以上の有限実数が必要")
    for v, limit in ((width, a.shape[1]), (height, a.shape[0])):
        if isinstance(v, bool) or not isinstance(v, Integral) or not 1 <= v <= limit:
            raise ValueError("矩形サイズが不正")
    w, h = int(width), int(height)
    d = np.minimum(a, c).astype(np.float64) - b  # 符号を保持(整数値なのでfloat64で正確)
    s = cv2.integral(d, sdepth=cv2.CV_64F)
    sums = s[h:, w:] - s[:-h, w:] - s[h:, :-w] + s[:-h, :-w]
    y, x = map(int, np.unravel_index(np.argmax(sums), sums.shape))  # 同値は上、次に左を優先
    score = float(sums[y, x]) / (w * h)
    if score < threshold:
        return None
    positive = float(np.mean(d[y:y + h, x:x + w] > 0))
    return {"rect": [x, y, x + w, y + h], "score": score, "positive": positive}

if __name__ == "__main__":
    g = np.full((20, 30), 100, np.uint8)
    b = g.copy(); b[16:20, 20:30] = 50  # 右下端の孤立斑
    assert dark_patch(g, b, g) == {"rect": [20, 16, 30, 20], "score": 50., "positive": 1.}
    assert dark_patch(g, b, g, threshold=50) and dark_patch(g, b, g, threshold=50.1) is None
    assert dark_patch(g, g + 10, g + 20) is None and dark_patch(g + 20, g + 10, g) is None  # 単調変化
    b = g.copy(); b[3:7, 2:12] = b[3:7, 16:26] = b[12:16, 0:10] = 60  # 同値
    assert dark_patch(g, b, g)["rect"] == [2, 3, 12, 7]
    f = g[:4, :10]; b = f.copy(); b[:2] = 60; b[2:] = 110  # 矩形=画像全体、負の差も平均に含む
    assert dark_patch(f, b, f) == {"rect": [0, 0, 10, 4], "score": 15., "positive": .5}
    e = np.empty((0, 5), np.uint8)
    bad = [((e, e, e), {}), ((g, g[:-1], g), {}), ((g, g.astype(float), g), {}), ((g, None, g), {}),
           ((g, g, g), {"width": 31}), ((g, g, g), {"height": 0}), ((g, g, g), {"width": 2.5})]
    bad += [((g, g, g), {"threshold": t}) for t in (float("nan"), float("inf"), -1, "5", None, True)]
    for args, kw in bad:
        try: dark_patch(*args, **kw)
        except ValueError: continue
        raise AssertionError((args, kw))
