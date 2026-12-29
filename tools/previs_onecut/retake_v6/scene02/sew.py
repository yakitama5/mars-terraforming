import numpy as np

TOL = 1e-7  # 同一座標とみなす丸め単位


def closed_delta(points, edges, strength, offset, steps=5):
    """同一座標の頂点群を1点とみなして均一ラプラシアン移動し、移動量を返す。

    points  : (N,3) float32  頂点座標(変更しない)
    edges   : (M,2) 整数      無向辺(重複・逆向き・自己辺があってもよい)
    strength: (N,)  非負      1ステップあたりの移動係数(群内平均を使用)
    offset  : (N,3)           平滑化後に1回だけ加える仕上げ移動(群内平均を使用)
    戻り値  : (N,3) float32   移動量。同じ群の頂点は完全に同一の値になる

    注意: 丸めによる判定なので、差が1e-7未満でも丸め境界をまたぐ2点は別の群になる。
    """
    points = np.asarray(points)
    edges = np.asarray(edges).reshape(-1, 2)
    strength = np.asarray(strength, dtype=np.float64)
    offset = np.asarray(offset, dtype=np.float64)
    n = len(points)

    if points.shape != (n, 3) or strength.shape != (n,) or offset.shape != (n, 3):
        raise ValueError("points, strength, offset の形状が不正です")
    if not (np.isfinite(points).all() and np.isfinite(strength).all()
            and np.isfinite(offset).all()):
        raise ValueError("NaN または inf が含まれています")
    if (strength < 0).any():
        raise ValueError("strength は非負である必要があります")
    if edges.size and (edges.min() < 0 or edges.max() >= n):
        raise ValueError("edges に範囲外の頂点番号があります")

    out = np.zeros((n, 3), dtype=np.float32)
    active = (strength > 0) | (offset != 0).any(axis=1)
    if not active.any():
        return out

    # --- 1. 対象頂点と同一座標の頂点を全て拾う(群の一部だけが対象でも分裂しない) ---
    # 全点の厳密な unique は重いため、ハッシュで候補を絞る。
    # ハッシュ衝突は余分な候補が増えるだけで、取りこぼしは起きない。
    key = np.rint(points.astype(np.float64) / TOL).astype(np.int64)
    k = key.astype(np.uint64)
    h = (k[:, 0] * np.uint64(0x9E3779B97F4A7C15)
         + k[:, 1] * np.uint64(0xC2B2AE3D27D4EB4F)
         + k[:, 2] * np.uint64(0x165667B19E3779F9))
    targets = np.unique(h[active])
    loc = np.searchsorted(targets, h)
    loc[loc == len(targets)] = 0
    hit = targets[loc] == h

    # --- 2. 候補に接する辺と、その端点(固定された近傍)だけを残す ---
    e = edges[hit[edges[:, 0]] | hit[edges[:, 1]]]
    need = hit.copy()
    need[e.ravel()] = True
    sub = np.flatnonzero(need)

    # --- 3. 残した頂点だけを、丸めた座標で厳密に群へまとめる ---
    uniq, inv = np.unique(key[sub], axis=0, return_inverse=True)
    inv = inv.reshape(-1)  # numpy のバージョンによる形状差を吸収
    g = len(uniq)
    local = np.full(n, -1, dtype=np.int64)
    local[sub] = inv

    # 係数と offset の群内平均(値が0のメンバーも分母に含める)
    count = np.bincount(inv, minlength=g)
    s = np.bincount(inv, weights=strength[sub], minlength=g) / count
    off = np.stack([np.bincount(inv, weights=offset[sub, a], minlength=g)
                    for a in range(3)], axis=1) / count[:, None]

    # --- 4. 群どうしの有向隣接を作り、自己辺と重複を除く ---
    ge = local[e]
    src = np.concatenate([ge[:, 0], ge[:, 1]])
    dst = np.concatenate([ge[:, 1], ge[:, 0]])
    keep = (src != dst) & (s[src] > 0)  # 平滑化で動く群の分だけあればよい
    code = np.unique(src[keep] * g + dst[keep])
    src, dst = code // g, code % g

    # --- 5. 均一ラプラシアン移動(全群を同時更新) ---
    base = uniq * TOL  # 群の代表座標
    x = base.copy()
    degree = np.bincount(src, minlength=g)
    move = np.flatnonzero(degree > 0)  # 隣接のない群は平滑化では動かない
    if len(move):
        w = s[move, None]
        d = degree[move, None]
        for _ in range(steps):
            total = np.stack([np.bincount(src, weights=x[dst, a], minlength=g)
                              for a in range(3)], axis=1)
            x[move] += w * (total[move] / d - x[move])

    # --- 6. 群の移動量を float32 に確定してから全メンバーへ配る ---
    delta = (x - base + off).astype(np.float32)
    out[sub] = delta[inv]
    return out


def _naive(points, edges, strength, offset, steps):
    """検証用: 早期除外をしない素朴な実装。"""
    groups = {}
    gid = [groups.setdefault(tuple(q), len(groups))
           for q in np.rint(points.astype(np.float64) / TOL).astype(np.int64).tolist()]
    gid = np.array(gid)
    g = len(groups)
    base = np.array([points[gid == i].astype(np.float64).mean(axis=0) for i in range(g)])
    s = np.array([strength[gid == i].mean() for i in range(g)])
    off = np.array([offset[gid == i].mean(axis=0) for i in range(g)])
    nbr = [set() for _ in range(g)]
    for a, b in gid[edges]:
        if a != b:
            nbr[a].add(b)
            nbr[b].add(a)
    x = base.copy()
    for _ in range(steps):
        x = np.array([x[i] + s[i] * (x[list(nbr[i])].mean(axis=0) - x[i])
                      if nbr[i] else x[i] for i in range(g)])
    return (x - base + off)[gid], gid


def test_closed_delta():
    rng = np.random.default_rng(0)
    m = 12
    nb = m * m

    # 格子メッシュを作り、一部の頂点を複製してUVによる分裂を再現する
    yy, xx = np.mgrid[0:m, 0:m]
    grid = np.stack([xx.ravel() * 0.1, yy.ravel() * 0.1,
                     rng.normal(0, 0.03, nb)], axis=1).astype(np.float32)
    ids = np.concatenate([np.arange(nb), rng.choice(nb, 50, replace=False)])
    points = grid[ids]
    n = len(points)

    idx = np.arange(nb).reshape(m, m)
    be = np.concatenate([
        np.stack([idx[:, :-1].ravel(), idx[:, 1:].ravel()], axis=1),
        np.stack([idx[:-1].ravel(), idx[1:].ravel()], axis=1)])
    copy = np.arange(nb)
    copy[ids[nb:]] = np.arange(nb, n)  # 複製があれば複製側の番号
    edges = np.concatenate([
        be[::2],
        copy[be[1::2]],            # 複製側だけが持つ辺
        copy[be[::3]][:, ::-1],    # 逆向きの重複辺
        [[ids[nb], nb]]])          # 同じ群の中の辺

    # 頂点ごとに独立に対象を選ぶので、群の一部だけが対象の場合を含む
    strength = np.where(rng.random(n) < 0.2, rng.uniform(0, 0.6, n), 0)
    offset = np.where(rng.random((n, 1)) < 0.1, rng.normal(0, 0.01, (n, 3)), 0)
    v = nb                         # 複製側だけを対象にした群を必ず1つ作る
    strength[[ids[v], v]] = 0, 0.6
    offset[[ids[v], v]] = [[0, 0, 0], [0, 0, 0.02]]

    before = points.copy()
    got = closed_delta(points, edges, strength, offset)
    want, gid = _naive(points, edges, strength, offset, 5)

    assert got.shape == (n, 3) and got.dtype == np.float32
    assert np.array_equal(points, before)            # 入力を変更しない
    assert np.allclose(got, want, rtol=0, atol=1e-6)  # 素朴な実装と一致
    assert np.any(got[v] != 0)
    for i in range(gid.max() + 1):                   # 群内の移動量が完全一致
        assert (got[gid == i] == got[gid == i][0]).all()

    # 対象を含まない群は厳密に0
    act = (strength > 0) | (offset != 0).any(axis=1)
    assert (got[~np.isin(gid, gid[act])] == 0).all()

    # 対象なし、辺なしの場合
    zero = np.zeros((n, 3))
    assert not closed_delta(points, edges, np.zeros(n), zero).any()
    no_edges = np.empty((0, 2), dtype=np.int64)
    assert not closed_delta(points, no_edges, strength, zero).any()
    print("すべてのテストに合格")


if __name__ == "__main__":
    test_closed_delta()
