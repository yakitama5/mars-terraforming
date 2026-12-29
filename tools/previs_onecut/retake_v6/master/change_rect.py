import numpy as np

def change_rect(a, b, cut=16):
    """n:変更画素数, rect:半開[x0,y0,x1,y1]かNone, inside:rect内の変更画素数, peak:最大差"""
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.ndim != 3 or a.shape[2] != 3 or a.size == 0:
        raise ValueError("a, b は同寸で空でない H,W,3 配列が必要")
    if a.dtype != np.uint8 or b.dtype != np.uint8:
        raise ValueError("dtype は uint8 が必要")
    if (isinstance(cut, (bool, np.bool_)) or not isinstance(cut, (int, np.integer))
            or not 1 <= cut <= 255):
        raise ValueError("cut は 1..255 の整数が必要")
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    m = d >= cut
    n, peak = int(m.sum()), int(d.max())
    if n == 0:
        return {"n": 0, "rect": None, "inside": 0, "peak": peak}

    def span(h):  # 各端の棄却数*400 < n (0.25%未満) なので4辺合計でも1%未満
        lo = int(np.argmax(np.cumsum(h) * 400 >= n))
        hi = len(h) - int(np.argmax(np.cumsum(h[::-1]) * 400 >= n))
        return lo, hi
    x0, x1 = span(m.sum(axis=0, dtype=np.int64))
    y0, y1 = span(m.sum(axis=1, dtype=np.int64))
    return {"n": n, "rect": [x0, y0, x1, y1],
            "inside": int(m[y0:y1, x0:x1].sum()), "peak": peak}

if __name__ == "__main__":
    z = np.zeros((200, 300, 3), np.uint8)
    assert change_rect(z, z) == {"n": 0, "rect": None, "inside": 0, "peak": 0}
    c = z.copy(); c[0, 0, 0] = 16; c[-1, -1, 2] = 255; c[5, 5] = 15  # 隅と閾値境界
    assert change_rect(z, c) == {"n": 2, "rect": [0, 0, 300, 200], "inside": 2, "peak": 255}
    o = z.copy(); o[50:150, 80:180] = 40; o[0, 0] = o[-1, -1] = 200  # 外れ値は棄却
    want = {"n": 10002, "rect": [80, 50, 180, 150], "inside": 10000, "peak": 200}
    assert change_rect(z, o) == change_rect(o, z) == want
    e = z.copy(); e[50:69, 80:101] = 40; e[0, 0] = 40  # ちょうど0.25%は残す
    assert change_rect(z, e)["rect"] == [0, 0, 101, 69]
    for args in [(z[:0], z[:0]), (z, z[:-1]), (z, z, 0), (z, z, 256), (z, z, 1.5)]:
        try:
            change_rect(*args)
        except ValueError:
            continue
        raise AssertionError("ValueError が必要")
