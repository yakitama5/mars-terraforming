import numpy as np

# 2次元三角形群どうしの最短距離 (Python3 + NumPy のみ)
#
# 方針
#   1. 各三角形の頂点0を代表点とし、代表点間の最近距離を最初の上限にする。
#   2. AABB間距離(真の距離の下限)が上限未満の組だけを厳密判定する。
#   3. 厳密判定は「頂点含有 -> 0」「辺交差 -> 0」「それ以外は頂点と辺の最短距離」。
#
# 補足
#   - 三角形は内部を含む閉集合として扱い、接触も距離0とする。頂点の回り順は不問。
#   - 点や線分に縮退した三角形は、辺交差と頂点-辺距離の分岐で処理される。
#   - 向き判定で丸め誤差と区別できない値は「線上」とみなす。そのため、
#     丸め誤差程度しか離れていない組は0になることがある。
#   - 最短の組が複数ある場合、どの組の添字を返すかは規定しない。
#   - このコードは未実行。末尾のテストで動作を確認すること。

_NEXT = [1, 2, 0]      # 辺 k は 頂点k -> 頂点_NEXT[k]
_ORIENT_EPS = 4e-16    # 向き判定の相対誤差係数 (理論上の約3.33e-16より少し大きめ)
_CHUNK = 4096          # 厳密判定を一度に行う組数


def _orient(p, q, r):
    """有向直線 p->q に対する r の側を -1, 0, +1 で返す。"""
    left = (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1])
    right = (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    det = left - right
    err = _ORIENT_EPS * (np.abs(left) + np.abs(right))
    return np.where(np.abs(det) > err, np.sign(det), 0.0)


def _contains_vertex(tri, pts):
    """tri[K,3,2] が pts[K,3,2] のいずれかの頂点を含むか。Kは1でも可。"""
    s = _orient(tri[:, None, :, :], tri[:, None, _NEXT, :], pts[:, :, None, :])
    same_side = np.all(s >= 0, axis=2) | np.all(s <= 0, axis=2)

    # 細長い三角形の延長線上にある点を誤って内部としないよう、AABB内に限定する
    lo = tri.min(axis=1)[:, None, :]
    hi = tri.max(axis=1)[:, None, :]
    in_box = np.all((pts >= lo) & (pts <= hi), axis=2)

    # 縮退三角形には内部がないので除外する (辺側の判定で処理される)
    has_area = _orient(tri[:, 0], tri[:, 1], tri[:, 2]) != 0
    return has_area & np.any(same_side & in_box, axis=1)


def _edges_intersect(t, u):
    """t[1,3,2] と u[K,3,2] の辺が1組でも交差または接触するか。"""
    p1, p2 = t[:, :, None, :], t[:, _NEXT, None, :]
    q1, q2 = u[:, None, :, :], u[:, None, _NEXT, :]

    # 互いに相手の直線をまたぎ、かつ線分のAABBが重なれば交差。
    # 同一直線上の線分や、点に縮退した線分もこの条件で正しく扱える。
    cross_q = _orient(q1, q2, p1) * _orient(q1, q2, p2) <= 0
    cross_p = _orient(p1, p2, q1) * _orient(p1, p2, q2) <= 0
    lo = np.maximum(np.minimum(p1, p2), np.minimum(q1, q2))
    hi = np.minimum(np.maximum(p1, p2), np.maximum(q1, q2))
    overlap = np.all(lo <= hi, axis=-1)
    return np.any(cross_q & cross_p & overlap, axis=(1, 2))


def _vertex_edge_dist2(pts, tri):
    """pts の3頂点と tri の3辺の、最小二乗距離を組ごとに返す。"""
    p = pts[:, :, None, :]
    s = tri[:, None, :, :]
    d = tri[:, None, _NEXT, :] - s
    w = p - s
    dd = np.sum(d * d, axis=-1)
    # 長さ0の辺は t=0 となり、点と点の距離になる
    t = np.sum(w * d, axis=-1) / np.where(dd > 0, dd, 1.0)
    t = np.clip(t, 0.0, 1.0)
    diff = w - t[..., None] * d
    return np.min(np.sum(diff * diff, axis=-1), axis=(1, 2))


def _pair_dist2(t, u):
    """三角形 t[3,2] と三角形群 u[K,3,2] の二乗距離 [K] を返す。"""
    t = t[None]
    hit = _contains_vertex(t, u) | _contains_vertex(u, t) | _edges_intersect(t, u)
    # 交差も含有もなければ、最短距離は必ず一方の頂点と他方の辺の間で実現する
    d2 = np.minimum(_vertex_edge_dist2(t, u), _vertex_edge_dist2(u, t))
    return np.where(hit, 0.0, d2)


def distance_triangles(a, b):
    """三角形群 a[N,3,2], b[M,3,2] の (最小距離, a添字, b添字) を返す。"""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    for name, x in (("a", a), ("b", b)):
        if x.ndim != 3 or x.shape[1:] != (3, 2) or len(x) == 0:
            raise ValueError(f"{name} は空でない [N,3,2] 配列が必要です")
        if not np.all(np.isfinite(x)):
            raise ValueError(f"{name} に NaN または無限大が含まれています")

    # 代表頂点の最近距離を求める (N*M の行列は作らず、aの1行ずつ処理)
    n = len(a)
    rep2 = np.empty(n)
    rep_j = np.empty(n, dtype=np.int64)
    bx, by = b[:, 0, 0].copy(), b[:, 0, 1].copy()
    for i in range(n):
        dx = bx - a[i, 0, 0]
        dy = by - a[i, 0, 1]
        d2 = dx * dx + dy * dy
        j = int(np.argmin(d2))
        rep2[i], rep_j[i] = d2[j], j

    best_i = int(np.argmin(rep2))
    best_j = int(rep_j[best_i])
    best2 = float(rep2[best_i])
    if best2 == 0.0:
        return 0.0, best_i, best_j

    # AABB (bは連続メモリの列に分けておく)
    amin, amax = a.min(axis=1), a.max(axis=1)
    bmin, bmax = b.min(axis=1), b.max(axis=1)
    bx0, by0 = bmin[:, 0].copy(), bmin[:, 1].copy()
    bx1, by1 = bmax[:, 0].copy(), bmax[:, 1].copy()

    # 代表距離が近い a から調べ、上限を早く下げる
    for i in np.argsort(rep2):
        i = int(i)
        gx = np.maximum(np.maximum(bx0 - amax[i, 0], amin[i, 0] - bx1), 0.0)
        gy = np.maximum(np.maximum(by0 - amax[i, 1], amin[i, 1] - by1), 0.0)
        low2 = gx * gx + gy * gy

        cand = np.flatnonzero(low2 < best2)
        if len(cand) == 0:
            continue
        cand = cand[np.argsort(low2[cand])]

        for k in range(0, len(cand), _CHUNK):
            idx = cand[k:k + _CHUNK]
            # 下限の昇順なので、先頭が上限以上なら残りはすべて不要
            if low2[idx[0]] >= best2:
                break
            d2 = _pair_dist2(a[i], b[idx])
            m = int(np.argmin(d2))
            if d2[m] < best2:
                best2, best_i, best_j = float(d2[m]), i, int(idx[m])
                if best2 == 0.0:
                    return 0.0, best_i, best_j

    return float(np.sqrt(best2)), best_i, best_j


if __name__ == "__main__":
    def check(t, u, expected):
        # 引数の入れ替えと頂点の逆順でも同じ距離になることを確認
        t, u = np.array([t], dtype=float), np.array([u], dtype=float)
        for x, y in ((t, u), (u, t), (t[:, ::-1], u), (t, u[:, ::-1])):
            d, i, j = distance_triangles(x, y)
            assert np.isclose(d, expected, rtol=1e-12, atol=1e-12), (d, expected)
            assert (i, j) == (0, 0)

    tri = [[0, 0], [2, 0], [0, 2]]
    big = [[-10, -10], [10, -10], [0, 10]]

    # 分離: 頂点と頂点、頂点と辺
    check(tri, [[5, 0], [6, 0], [5, 1]], 3.0)
    check(tri, [[2, 2], [3, 2], [2, 3]], np.sqrt(2))
    # 完全な内包
    check(big, [[0, 0], [1, 0], [0, 1]], 0.0)
    # 互いの頂点を含まない辺交差
    check([[0, 0], [4, 0], [2, 3]], [[0, 2], [4, 2], [2, -1]], 0.0)
    # 頂点での接触、辺の一部共有
    check(tri, [[2, 0], [3, 0], [3, 1]], 0.0)
    check(tri, [[1, 0], [3, 0], [2, -1]], 0.0)
    # 点への縮退: 内部、辺上、外部、点どうし
    check(big, [[0, 0]] * 3, 0.0)
    check(tri, [[1, 1]] * 3, 0.0)
    check(tri, [[2, 2]] * 3, np.sqrt(2))
    check([[0, 0]] * 3, [[3, 4]] * 3, 5.0)
    # 線分への縮退: 貫通、内包、外部
    check(tri, [[-1, 0.5], [3, 0.5], [1, 0.5]], 0.0)
    check(big, [[-1, 0], [1, 0], [0, 0]], 0.0)
    check(tri, [[3, -1], [3, 1], [3, 0]], 1.0)
    # 線分どうし: 交差、同一直線上で分離、同一直線上で重なり
    check([[0, 0], [2, 2], [1, 1]], [[0, 2], [2, 0], [1, 1]], 0.0)
    check([[0, 0], [1, 1], [1, 1]], [[3, 3], [4, 4], [4, 4]], np.sqrt(8))
    check([[0, 0], [2, 2], [2, 2]], [[1, 1], [4, 4], [4, 4]], 0.0)

    # 乱数: AABB絞込みありの結果を、絞込みなしの全組計算と比較
    rng = np.random.default_rng(0)
    for trial in range(100):
        a = rng.uniform(0, 10, (15, 1, 2)) + rng.uniform(-0.3, 0.3, (15, 3, 2))
        b = rng.uniform(0, 10, (40, 1, 2)) + rng.uniform(-0.3, 0.3, (40, 3, 2))
        if trial % 2:
            b[:, :, 0] += 11.0            # 必ず分離する配置も試す
        a[0] = a[0, 0]                    # 点に縮退
        b[0, 2] = b[0, 1]                 # 線分に縮退
        full = np.array([_pair_dist2(t, b) for t in a])
        d, i, j = distance_triangles(a, b)
        assert np.isclose(d, np.sqrt(full.min()), rtol=1e-12, atol=1e-12)
        assert np.isclose(d, np.sqrt(full[i, j]), rtol=1e-12, atol=1e-12)

    print("すべてのテストに成功")
