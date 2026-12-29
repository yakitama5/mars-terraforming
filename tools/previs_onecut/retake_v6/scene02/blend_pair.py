import numpy as np


def blend_pair(points, edges, a, b, influence, steps=36):
    """2骨の合計を保ち比率だけを平滑化する。返り値はfloat64の(新a, 新b)。"""
    wa, wb = np.array(a, np.float64), np.array(b, np.float64)
    inf = np.clip(np.asarray(influence, np.float64), 0.0, 1.0)
    e = np.asarray(edges, np.int64).reshape(-1, 2)
    if len(wa) == 0 or len(e) == 0 or steps <= 0:
        return wa, wb
    # 同位置の頂点を1e-7単位で溶接
    q = np.rint(np.asarray(points, np.float64) / 1e-7).astype(np.int64)
    order = np.lexsort(q.T)
    s = q[order]
    new = np.r_[True, np.any(s[1:] != s[:-1], axis=1)]
    group = np.empty(len(q), np.int64)
    group[order] = np.cumsum(new) - 1
    first = order[new]
    n = len(first)
    ginf = np.bincount(group, inf, n) / np.bincount(group, minlength=n)
    gsum = wa[first] + wb[first]
    active = gsum >= 0.05
    movable = active & (ginf > 0)
    # 可動点に接する有効な辺だけを残し、向きと重複を正規化
    e = group[e]
    e = e[(e[:, 0] != e[:, 1]) & active[e].all(axis=1) & movable[e].any(axis=1)]
    if len(e) == 0:
        return wa, wb
    key = np.unique(e.min(axis=1) * n + e.max(axis=1))
    ids, loc = np.unique(np.concatenate([key // n, key % n]), return_inverse=True)
    lo, hi = loc.reshape(2, -1)
    dst, src = np.concatenate([lo, hi]), np.concatenate([hi, lo])
    keep = movable[ids][dst]
    dst, src = dst[keep], src[keep]
    # 距離に依存しない均等重みの緩和。influenceは拡散速度として働く
    m = len(ids)
    deg = np.maximum(np.bincount(dst, minlength=m), 1)
    rate = np.where(movable[ids], 0.5 * ginf[ids], 0.0)
    r = wa[first[ids]] / gsum[ids]
    for _ in range(steps):
        r += rate * (np.bincount(dst, r[src], m) / deg - r)
    ratio = np.full(n, -1.0)
    ratio[ids[movable[ids]]] = np.clip(r[movable[ids]], 0.0, 1.0)
    # 固定点は入力値のまま、可動点だけを書き換える
    v = np.flatnonzero(ratio[group] >= 0)
    total = wa[v] + wb[v]
    wa[v] = total * ratio[group[v]]
    wb[v] = np.maximum(total - wa[v], 0.0)
    return wa, wb


if __name__ == "__main__":
    nx, ny, c = 41, 5, 20
    yy, xx = np.mgrid[:ny, :nx]
    x, y = np.r_[xx.ravel(), np.full(ny, c)], np.r_[yy.ravel(), np.arange(ny)]
    P = np.stack([x * 0.1, y * 0.1, x * 0], axis=1).astype(np.float32)
    gid = np.arange(nx * ny).reshape(ny, nx)
    dup = nx * ny + np.arange(ny)  # 中央列の複製で継ぎ目を作る
    left = gid[:, :-1].copy()
    left[:, c] = dup
    E = np.concatenate([
        np.stack([left.ravel(), gid[:, 1:].ravel()], axis=1),
        np.stack([gid[:-1].ravel(), gid[1:].ravel()], axis=1)])
    A, B = np.where(x <= c, 0.8, 0.0), np.where(x <= c, 0.0, 0.8)
    low = gid[2, c + 3]
    A[low], B[low] = 0.01, 0.02
    I = np.clip(1 - np.abs(x - c) / 12, 0, 1)
    I[dup] *= 0.5
    na, nb = blend_pair(P, E, A, B, I)
    assert np.allclose(na + nb, A + B, rtol=0, atol=1e-12)
    assert np.isfinite(na).all() and min(na.min(), nb.min()) >= 0
    fixed = (I == 0) | (A + B < 0.05)
    assert np.array_equal(na[fixed], A[fixed]) and np.array_equal(nb[fixed], B[fixed])
    assert np.array_equal(na[dup], na[gid[:, c]]) and np.array_equal(nb[dup], nb[gid[:, c]])
    ok = E[(E != low).all(axis=1)]
    jump = lambda w: np.abs(np.diff((w / (A + B))[ok], axis=1)).max()
    assert jump(A) > 0.99 and jump(na) < 0.3
    ra, rb = blend_pair(P, np.concatenate([E, E[::-1, ::-1], E[:9]]), A, B, I)
    assert np.array_equal(ra, na) and np.array_equal(rb, nb)
    print("OK")
