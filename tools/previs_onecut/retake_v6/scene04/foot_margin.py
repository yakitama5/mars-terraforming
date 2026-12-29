import numpy as np


def _hull(p):
    """XY点群の凸包を反時計回りで返す(共線点は除去)。"""
    # 方向別の極値点が作る多角形の、確実な内部点をnumpyで除去
    if len(p) > 64:
        ang = 2 * np.pi * np.arange(32) / 32
        idx = np.array([np.argmax(p[:, 0] * c + p[:, 1] * s)
                        for c, s in zip(np.cos(ang), np.sin(ang))])
        q = p[idx]
        tol = 1e-12 * float(np.ptp(p, axis=0).max()) ** 2
        inside, used = np.ones(len(p), bool), 0
        for a, b in zip(q, np.roll(q, -1, axis=0)):
            e = b - a
            if e.any():
                used += 1
                inside &= e[0] * (p[:, 1] - a[1]) - e[1] * (p[:, 0] - a[0]) > tol
        if used >= 3:
            inside[idx] = False
            p = p[~inside]
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    p = p[np.r_[True, np.any(p[1:] != p[:-1], axis=1)]]
    if len(p) < 3:
        return p

    def chain(seq):
        h = []
        for x, y in seq:
            while len(h) > 1:
                (ax, ay), (bx, by) = h[-2], h[-1]
                if (bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0:
                    break
                h.pop()
            h.append((x, y))
        return h[:-1]
    s = p.tolist()
    return np.array(chain(s) + chain(s[::-1]), dtype=np.float64)


def foot_margin(points, tri, center, eps):
    pts = np.asarray(points, np.float64).reshape(-1, 3)
    tri = np.asarray(tri, np.int64).reshape(-1, 3)
    c = np.asarray(center, np.float64).reshape(3)[:2]
    if not (np.isfinite(eps) and eps >= 0):
        raise ValueError("eps must be finite and >= 0")
    if len(tri) == 0:
        return -np.inf, np.empty((0, 2))
    used = np.zeros(len(pts), bool)
    used[tri] = True
    z = pts[:, 2]
    h = z[used].min() + eps
    low = z <= h
    mask = low[tri]
    t = tri[mask.any(axis=1) & ~mask.all(axis=1)]
    e = np.concatenate((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]))
    e = e[low[e[:, 0]] != low[e[:, 1]]]
    # 常に下から上へ補間し、共有辺の切断点を一致させる
    a = np.where(low[e[:, 0]], e[:, 0], e[:, 1])
    b = e.sum(axis=1) - a
    w = ((h - z[a]) / (z[b] - z[a]))[:, None]
    cut = pts[a, :2] + w * (pts[b, :2] - pts[a, :2])
    xy = np.concatenate((pts[used & low, :2], cut))
    org = 0.5 * (xy.min(axis=0) + xy.max(axis=0))  # 桁落ち対策
    size = float(np.ptp(xy, axis=0).max())
    tol = 1e-12 * size + 8 * np.finfo(np.float64).eps * float(np.abs(xy).max())
    q = _hull(xy - org)
    n = np.roll(q, -1, axis=0)
    area2 = float(np.sum(q[:, 0] * n[:, 1] - q[:, 1] * n[:, 0]))
    if len(q) < 3 or area2 <= tol * size:
        return -np.inf, q + org
    d, r = n - q, (c - org) - q
    dist = (d[:, 0] * r[:, 1] - d[:, 1] * r[:, 0]) / np.hypot(d[:, 0], d[:, 1])
    return float(dist.min()), q + org


if __name__ == "__main__":
    box = np.array([[i & 1, i >> 1 & 1, i >> 2] for i in range(8)], float)
    F = np.array([[0, 2, 3], [0, 3, 1], [4, 5, 7], [4, 7, 6], [0, 1, 5], [0, 5, 4],
                  [2, 6, 7], [2, 7, 3], [0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5]])
    m, poly = foot_margin(box, F, [.5, .5, .5], 0)  # 水平な箱
    x, y = poly.T
    assert np.isclose(m, .5) and len(poly) == 4
    assert np.isclose(x @ np.roll(y, -1) - y @ np.roll(x, -1), 2)  # 反時計回り
    assert np.isclose(foot_margin(box, F, [1.3, .5, .5], 0)[0], -.3)  # 外部
    s = box.copy()
    s[:4, 2] = .1 * s[:4, 0]  # 傾斜底面: eps=0.05 で x=0.5 に切断
    m, poly = foot_margin(s, F, [.25, .5, .5], .05)
    assert np.isclose(m, .25) and np.isclose(poly[:, 0].max(), .5)
    assert np.isclose(foot_margin(s, F, [.6, .5, .5], .05)[0], -.1)
    assert foot_margin(s, F, [.25, .5, .5], 0)[0] == -np.inf  # 線接触
    T = np.array([[0, 0, 0], [1, 0, 1], [0, 1, 1], [-1, -1, 1]], float)
    m, poly = foot_margin(T, [[0, 2, 1], [0, 3, 2], [0, 1, 3], [1, 2, 3]], [0, 0, .7], 0)
    assert m == -np.inf and len(poly) == 1  # 点接触
