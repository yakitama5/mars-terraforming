# -*- coding: utf-8 -*-
"""シャッター内を動く小さな光点を、遮蔽付きで線形RGB画像へ加算する。

paths の列 (N,10) float64:
    x0, y0, x1, y1, z0, z1, R, G, B, sigma
    座標は画素中心基準(整数値 = 画素中心)、z は正の視線奥行き、RGB は露光全体の総光量。

source_visibility=True では、各光跡の発光点で遮蔽を判定した後に点像を展開する。
"""
import math
import time

import numpy as np

STEP_PX = 0.48             # 露光積分の最大間隔(px)
TRUNC = 3.0                # カーネル半径 = ceil(TRUNC * sigma)
DEPTH_EPS = 1e-6           # 同一奥行きを可視とするための相対許容値
CHUNK_CONTRIB = 4_000_000  # 一度に展開する寄与数の目安(メモリ抑制)


def _clip_axis(p0, d, lo, hi, ta, tb):
    """Liang-Barsky 法の1軸分。線分が [lo,hi] に入る t の範囲へ絞る。"""
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        a = (lo - p0) / d
        b = (hi - p0) / d
    near, far = np.minimum(a, b), np.maximum(a, b)
    # この軸方向に動かない点は、範囲内なら制限なし、範囲外なら空集合
    still = d == 0
    inside = (p0 >= lo) & (p0 <= hi)
    near = np.where(still, np.where(inside, -np.inf, np.inf), near)
    far = np.where(still, np.where(inside, np.inf, -np.inf), far)
    return np.maximum(ta, near), np.minimum(tb, far)


def scatter(depth, paths, *, source_visibility=False):
    """depth(H,W) と paths(N,10) から、線形RGB画像 (H,W,3) float32 を返す。"""
    depth = np.asarray(depth, dtype=np.float32)
    paths = np.asarray(paths, dtype=np.float64)
    if depth.ndim != 2:
        raise ValueError("depth は (H,W) が必要です")
    if paths.ndim != 2 or paths.shape[1] != 10:
        raise ValueError("paths は (N,10) が必要です")

    H, W = depth.shape
    out = np.zeros((H, W, 3), dtype=np.float32)
    if len(paths) == 0 or H == 0 or W == 0:
        return out
    if not np.isfinite(paths).all():
        raise ValueError("paths に非有限値があります")
    if (paths[:, 4:6] <= 0).any() or (paths[:, 9] <= 0).any():
        raise ValueError("奥行きと sigma は正の値が必要です")
    if (paths[:, 6:9] < 0).any():
        raise ValueError("光量は0以上が必要です")

    # ---- 1. サンプル生成の前に、画面へ届かない区間をクリップ ----
    x0, y0, x1, y1 = paths[:, :4].T
    dx, dy = x1 - x0, y1 - y0
    rad = np.ceil(TRUNC * paths[:, 9]).astype(np.int64)

    # カーネルが画面に触れ得る範囲より 0.5px 広い矩形を使う
    ta, tb = np.zeros(len(paths)), np.ones(len(paths))
    ta, tb = _clip_axis(x0, dx, -rad - 1.0, W + rad, ta, tb)
    ta, tb = _clip_axis(y0, dy, -rad - 1.0, H + rad, ta, tb)
    alive = np.flatnonzero((ta <= tb) & (paths[:, 6:9] > 0).any(axis=1))
    if alive.size == 0:
        return out

    # 半径順に並べ、同じ大きさのカーネルをまとめて処理しやすくする
    alive = alive[np.argsort(rad[alive], kind="stable")]
    P, rad = paths[alive], rad[alive]
    dx, dy, ta, tb = dx[alive], dy[alive], ta[alive], tb[alive]

    # 分割数はクリップ前の全長で決める。これにより1サンプルの光量は
    # 常に「総光量 / n」となり、画面外の分が画面内へ移ることはない。
    n = np.maximum(1.0, np.ceil(np.hypot(dx, dy) / STEP_PX))
    first = np.clip(np.ceil(ta * n - 0.5), 0, n - 1)
    last = np.clip(np.floor(tb * n - 0.5), -1, n - 1)
    count = np.maximum(0, last - first + 1).astype(np.int64)

    # ---- 2. 深度に -inf の縁を付け、画面外を「必ず遮蔽」として扱う ----
    pad = 2 * int(rad.max())
    Hp, Wp = H + 2 * pad, W + 2 * pad
    dpad = np.full((Hp, Wp), -np.inf, dtype=np.float32)
    dpad[pad:pad + H, pad:pad + W] = depth
    dflat = dpad.ravel()
    acc = [None, None, None]

    # 寄与数を基準に軌跡を分割する。N=500 程度なら通常は1回で済む。
    cost = count * (2 * rad + 1) ** 2
    chunk_id = (np.cumsum(cost) - cost) // CHUNK_CONTRIB
    cuts = np.flatnonzero(np.diff(chunk_id)) + 1
    bounds = np.concatenate(([0], cuts, [len(P)]))

    for s, e in zip(bounds[:-1], bounds[1:]):
        # ---- 3. 露光区間の中点サンプルを生成 ----
        cnt = count[s:e]
        total = int(cnt.sum())
        if total == 0:
            continue
        pid = np.repeat(np.arange(s, e), cnt)
        local = np.arange(total) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        t = (first[pid] + local + 0.5) / n[pid]
        x = P[pid, 0] + t * dx[pid]
        y = P[pid, 1] + t * dy[pid]
        cx, cy = np.floor(x + 0.5), np.floor(y + 0.5)
        r = rad[pid]

        # カーネルが画面に全く触れないサンプルを除く
        keep = ((cx >= -r) & (cx <= W - 1 + r) &
                (cy >= -r) & (cy <= H - 1 + r))
        pid, t, x, y, cx, cy, r = (
            a[keep] for a in (pid, t, x, y, cx, cy, r))
        if pid.size == 0:
            continue

        # 奥行きの逆数を線形補間する
        inv_z = (1.0 - t) / P[pid, 4] + t / P[pid, 5]
        z = ((1.0 - DEPTH_EPS) / inv_z).astype(np.float32)
        fx, fy = x - cx, y - cy
        ix, iy = cx.astype(np.int64), cy.astype(np.int64)
        rgb = P[pid, 6:9] / n[pid, None]
        gauss = -0.5 / P[pid, 9] ** 2

        if source_visibility:
            # 発光点の被覆率を隣接4本の光線から求め、レンズで広がる前に減光する。
            # 奥行きそのものの補間は金属の縁に存在しない面を作る。
            # 画面外の光源から画面内に届く光には縁の深度を外挿する。
            px, py = np.clip(x,0,W-1), np.clip(y,0,H-1)
            left, top = np.floor(px).astype(int), np.floor(py).astype(int)
            sx, sy = px - left, py - top
            base = (top + pad) * Wp + left + pad
            visible = np.zeros_like(x)
            for off, frac in ((0, 1.-sy), (Wp, sy)):
                visible += frac * ((1.-sx)*(z <= dflat[base+off])
                                   + sx*(z <= dflat[base+off+1]))
            rgb *= visible[:, None]

        # ---- 4. 半径ごとにカーネルを展開 ----
        size = int(((2 * r + 1) ** 2).sum())
        all_idx = np.empty(size, dtype=np.intp)
        all_val = np.empty((3, size), dtype=np.float64)
        pos = 0
        for radius in np.unique(r):
            radius = int(radius)
            q = np.flatnonzero(r == radius)
            K = 2 * radius + 1
            shape = (len(q), K, K)
            end = pos + len(q) * K * K
            o = np.arange(-radius, radius + 1)

            # 切り捨て後の全カーネルで正規化する。
            # 画面端と遮蔽の判定より前なので、失われた光量は再配分されない。
            wx = np.exp((o - fx[q, None]) ** 2 * gauss[q, None])
            wy = np.exp((o - fy[q, None]) ** 2 * gauss[q, None])
            wx /= wx.sum(axis=1, keepdims=True)
            wy /= wy.sum(axis=1, keepdims=True)

            base = (iy[q] + pad) * Wp + ix[q] + pad
            offset = o[:, None] * Wp + o[None, :]
            idx = all_idx[pos:end].reshape(shape)
            np.add(base[:, None, None], offset, out=idx)

            # 遮蔽は画素ごとに判定する。+inf は背景、NaN は不可視となる。
            weight = wy[:, :, None] * wx[:, None, :]
            if not source_visibility:
                weight *= z[q, None, None] <= dflat[idx]
            for c in range(3):
                np.multiply(weight, rgb[q, c, None, None],
                            out=all_val[c, pos:end].reshape(shape))
            pos = end

        # ---- 5. 重複する画素も含めて加算 ----
        for c in range(3):
            b = np.bincount(all_idx, weights=all_val[c], minlength=Hp * Wp)
            if acc[c] is None:
                acc[c] = b
            else:
                acc[c] += b

    for c in range(3):
        if acc[c] is not None:
            out[:, :, c] = acc[c].reshape(Hp, Wp)[pad:pad + H, pad:pad + W]
    return out


# ======================== テスト ========================

def _path(x0, y0, x1, y1, z0=5.0, z1=5.0, rgb=(1.0, 2.0, 3.0), sigma=0.9):
    return np.array([[x0, y0, x1, y1, z0, z1, *rgb, sigma]], dtype=np.float64)


def _background(H=48, W=64):
    return np.full((H, W), np.inf, dtype=np.float32)


def _reference(depth, paths):
    """高速化しない、定義どおりの参照実装。"""
    H, W = depth.shape
    out = np.zeros((H, W, 3), dtype=np.float64)
    for x0, y0, x1, y1, z0, z1, red, green, blue, sigma in paths:
        n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / STEP_PX))
        r = math.ceil(TRUNC * sigma)
        color = np.array([red, green, blue]) / n
        for i in range(n):
            t = (i + 0.5) / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = 1.0 / ((1 - t) / z0 + t / z1)
            cx, cy = math.floor(x + 0.5), math.floor(y + 0.5)
            xs, ys = np.arange(cx - r, cx + r + 1), np.arange(cy - r, cy + r + 1)
            wx = np.exp(-0.5 * ((xs - x) / sigma) ** 2)
            wy = np.exp(-0.5 * ((ys - y) / sigma) ** 2)
            wx, wy = wx / wx.sum(), wy / wy.sum()
            for yy, v in zip(ys, wy):
                for xx, u in zip(xs, wx):
                    if (0 <= xx < W and 0 <= yy < H and
                            z * (1 - DEPTH_EPS) <= depth[yy, xx]):
                        out[yy, xx] += color * u * v
    return out


def test_empty():
    img = scatter(_background(), np.empty((0, 10)))
    assert img.shape == (48, 64, 3) and img.dtype == np.float32
    assert not img.any()


def test_energy():
    # サブピクセル位置、sigma、軌跡長によらず総光量は一定
    for sigma in (0.46, 0.8, 1.18):
        for f in (0.0, 0.23, 0.5, 0.91):
            for length in (0.0, 5.0, 25.0):
                p = _path(20 + f, 20 + f, 20 + f + length, 24, sigma=sigma)
                total = scatter(_background(), p).sum(axis=(0, 1),
                                                      dtype=np.float64)
                np.testing.assert_allclose(total, [1, 2, 3], rtol=2e-6)


def test_position():
    # 重心が静止点の位置、または軌跡の中点に一致する
    yy, xx = np.mgrid[:48, :64]
    cases = (((20.3, 17.7, 20.3, 17.7), (20.3, 17.7)),
             ((12.2, 10.4, 40.6, 30.8), (26.4, 20.6)))
    for line, expected in cases:
        g = scatter(_background(), _path(*line))[:, :, 0].astype(np.float64)
        center = ((g * xx).sum() / g.sum(), (g * yy).sum() / g.sum())
        np.testing.assert_allclose(center, expected, atol=0.005)


def test_inverse_depth():
    # 1/z = 1 - 2t/3 なので、z <= 1.75 となるのは t <= 9/14
    depth = np.full((48, 64), 1.75, dtype=np.float32)
    img = scatter(depth, _path(8, 24, 56, 24, z0=1, z1=3))
    assert abs(float(img[:, :, 0].sum()) - 9 / 14) < 0.02


def test_occlusion():
    p = _path(10, 20, 40, 25)
    full = scatter(_background(), p)
    depth = _background()
    depth[:, :25] = 1.0
    img = scatter(depth, p)
    assert not img[:, :25].any()
    # 可視画素の値は遮蔽の有無で変わらない
    np.testing.assert_array_equal(img[:, 25:], full[:, 25:])
    assert 0 < img.sum() < full.sum()
    # 同じ奥行きは可視、手前の面があれば不可視
    np.testing.assert_array_equal(
        scatter(np.full((48, 64), 5.0, np.float32), p), full)
    assert not scatter(np.full((48, 64), 4.99, np.float32), p).any()


def test_source_visibility():
    # 光線の半分だけが隙間を通ると、点像全体が半分の強さになる。
    depth = _background()
    depth[:, :25] = 1.
    for x, fraction in ((24., 0.), (24.5, .5), (24.75, .75), (25., 1.)):
        p = _path(x, 20., x, 20.)
        visible = scatter(depth, p, source_visibility=True)
        np.testing.assert_allclose(visible, fraction * scatter(_background(), p),
                                   atol=1.e-7)
    p = _path(-1., 10., 8., 9.)
    np.testing.assert_array_equal(scatter(_background(), p, source_visibility=True),
                                  scatter(_background(), p))


def test_screen_edge():
    # 広い画面で描いて切り抜いた結果と一致する
    p = _path(-8.3, 5.2, 12.4, -3.1, sigma=1.18)
    shifted = p.copy()
    shifted[:, :4] += 20
    small = scatter(_background(), p)
    large = scatter(_background(88, 104), shifted)
    np.testing.assert_allclose(small, large[20:68, 20:84], atol=1e-6)
    assert small[:, :, 0].sum() < 1


def test_far_clipping():
    assert not scatter(_background(), _path(1e6, 1e6, 1e6 + 50, 1e6)).any()
    # 長大な軌跡でも、画面を通過した長さに応じた光量だけが残る
    p = _path(-1e7, 20, 1e7, 20, rgb=(2e7, 0, 0))
    img = scatter(_background(), p)
    assert abs(float(img[:, :, 0].sum(dtype=np.float64)) - 64) < 0.5


def test_against_reference():
    rng = np.random.default_rng(7)
    depth = rng.uniform(1, 10, (40, 48)).astype(np.float32)
    depth[rng.random(depth.shape) < 0.4] = np.inf
    p = np.empty((40, 10))
    p[:, [0, 2]] = rng.uniform(-12, 60, (40, 2))
    p[:, [1, 3]] = rng.uniform(-12, 52, (40, 2))
    p[:, 4:6] = rng.uniform(1, 10, (40, 2))
    p[:, 6:9] = rng.uniform(0, 5, (40, 3))
    p[:, 9] = rng.uniform(0.46, 1.18, 40)
    depth_copy, path_copy = depth.copy(), p.copy()
    np.testing.assert_allclose(scatter(depth, p), _reference(depth, p),
                               rtol=2e-5, atol=1e-6)
    # 入力配列を書き換えない
    np.testing.assert_array_equal(depth, depth_copy)
    np.testing.assert_array_equal(p, path_copy)


def benchmark():
    """1280x720、N=500、長さ5〜50px の所要時間を表示する。"""
    rng = np.random.default_rng(1)
    N, H, W = 500, 720, 1280
    depth = np.full((H, W), np.inf, dtype=np.float32)
    depth[200:500, 400:800] = 5.0
    p = np.empty((N, 10))
    p[:, 0], p[:, 1] = rng.uniform(0, W, N), rng.uniform(0, H, N)
    angle, length = rng.uniform(0, 2 * np.pi, N), rng.uniform(5, 50, N)
    p[:, 2] = p[:, 0] + length * np.cos(angle)
    p[:, 3] = p[:, 1] + length * np.sin(angle)
    p[:, 4:6] = rng.uniform(1, 10, (N, 2))
    p[:, 6:9] = rng.uniform(0, 5, (N, 3))
    p[:, 9] = rng.uniform(0.46, 1.18, N)
    scatter(depth, p)  # ウォームアップ
    times = []
    for _ in range(15):
        start = time.perf_counter()
        scatter(depth, p)
        times.append((time.perf_counter() - start) * 1000)
    # 実行環境に左右されるため、合否判定はせず表示だけ行う
    print(f"中央値 {np.median(times):.1f} ms / 最小 {min(times):.1f} ms"
          "(目標 50 ms)")


if __name__ == "__main__":
    for test in (test_empty, test_energy, test_position, test_inverse_depth,
                 test_occlusion, test_source_visibility, test_screen_edge, test_far_clipping,
                 test_against_reference):
        test()
        print("OK", test.__name__)
    benchmark()
