"""透視投影された三角形メッシュの、調査点ごとの最近交差(両面ヒット)。"""
import unittest

import numpy as np

NEAR = 1e-8                     # Z > NEAR のみ有効
EPS = np.finfo(np.float64).eps
TIE_RTOL = 1e-12                # 丸め誤差の範囲で同じとみなす深度の相対幅


def _image_boxes(v):
    """Z > NEAR の部分を正規化像座標 (X/Z, Y/Z) へ投影した外接箱。

    v は F×3×3 で、各面とも Z > NEAR の頂点を1つ以上持つこと。
    """
    z = v[..., 2]
    front = z > NEAR
    uv = v[..., :2] / np.where(front, z, 1.0)[..., None]
    lo = np.where(front[..., None], uv, np.inf).min(axis=1)
    hi = np.where(front[..., None], uv, -np.inf).max(axis=1)

    # 後方へまたがる面は、辺と Z = NEAR の交点も箱に含める
    mixed = np.flatnonzero(~front.all(axis=1))
    for a, b in ((0, 1), (1, 2), (2, 0)):
        f = mixed[front[mixed, a] != front[mixed, b]]
        p, q = v[f, a], v[f, b]
        t = (NEAR - p[:, 2]) / (q[:, 2] - p[:, 2])
        c = (p[:, :2] + t[:, None] * (q[:, :2] - p[:, :2])) / NEAR
        slack = 64 * EPS / NEAR * np.maximum(
            np.abs(p).max(axis=1), np.abs(q).max(axis=1))[:, None]
        lo[f] = np.minimum(lo[f], c - slack)
        hi[f] = np.maximum(hi[f], c + slack)

    pad = 1e-10 * (1.0 + np.maximum(np.abs(lo), np.abs(hi)))
    return lo - pad, hi + pad


def front_faces(xyz, triangles, xy, focal, principal):
    """(face_index[K], barycentric[K,3], depth[K]) を返す。

    重心座標は3次元の三角形平面上の値で、triangles の頂点順に対応する。
    ミスは -1, nan, inf。非有限の頂点を含む面、縮退面、視線を含む面は対象外。
    """
    xyz = np.asarray(xyz, dtype=np.float64).reshape(-1, 3)
    tri = np.asarray(triangles).reshape(-1, 3).astype(np.int64)
    xy = np.asarray(xy, dtype=np.float64).reshape(-1, 2)
    principal = np.asarray(principal, dtype=np.float64).reshape(2)
    focal = float(focal)
    if not (np.isfinite(focal) and focal > 0):
        raise ValueError("focal は正の有限値が必要です")
    if tri.size and (tri.min() < 0 or tri.max() >= len(xyz)):
        raise ValueError("triangles に範囲外の頂点番号があります")

    count = len(xy)
    face_index = np.full(count, -1, dtype=np.int64)
    barycentric = np.full((count, 3), np.nan)
    depth = np.full(count, np.inf)
    if count == 0 or len(tri) == 0:
        return face_index, barycentric, depth

    v = xyz[tri]
    ids = np.flatnonzero(np.isfinite(v).all(axis=(1, 2))
                         & (v[..., 2] > NEAR).any(axis=1))
    if len(ids) == 0:
        return face_index, barycentric, depth
    v = v[ids]                  # ids は昇順なので、先頭候補が最小面番号
    lo, hi = _image_boxes(v)
    x0, y0 = lo.T.copy()
    x1, y1 = hi.T.copy()

    rays = (xy - principal) / focal
    mags = (np.abs(xy) + np.abs(principal)) / focal   # 視線の丸め誤差の尺度
    j, k = [1, 2, 0], [2, 0, 1]

    for i in range(count):
        if not np.isfinite(rays[i]).all():
            continue
        dx, dy = rays[i]
        qx, qy = mags[i]
        px, py = 64 * EPS * mags[i]
        c = np.flatnonzero((x0 <= dx + px) & (x1 >= dx - px)
                           & (y0 <= dy + py) & (y1 >= dy - py))
        if len(c) == 0:
            continue

        # 視線がZ軸に重なるようせん断し、原点に対する辺関数を求める。
        # Zで割らないため、後方の頂点があっても成り立つ。
        X, Y, Z = v[c, :, 0], v[c, :, 1], v[c, :, 2]
        x, y = X - dx * Z, Y - dy * Z
        mx = np.abs(X) + qx * np.abs(Z)
        my = np.abs(Y) + qy * np.abs(Z)
        ax, ay = np.abs(x), np.abs(y)
        e = x[:, j] * y[:, k] - x[:, k] * y[:, j]
        err = 8 * EPS * (mx[:, j] * ay[:, k] + ax[:, j] * my[:, k]
                         + mx[:, k] * ay[:, j] + ax[:, k] * my[:, j])

        area = e.sum(axis=1)
        e = e * np.sign(area)[:, None]                # 表裏の向きをそろえる
        ok = ((np.abs(area) > err.sum(axis=1))
              & (e >= -err).all(axis=1))
        if not ok.any():
            continue
        c, e, Z = c[ok], np.maximum(e[ok], 0.0), Z[ok]
        b = e / e.sum(axis=1, keepdims=True)
        d = (b * Z).sum(axis=1)                       # 視線のZ成分は1

        d_valid = np.where(d > NEAR, d, np.inf)
        nearest = d_valid.min()
        if not np.isfinite(nearest):
            continue
        h = np.flatnonzero(d_valid <= nearest * (1 + TIE_RTOL))[0]
        face_index[i] = ids[c[h]]
        barycentric[i] = b[h]
        depth[i] = d[h]

    return face_index, barycentric, depth


class FrontFacesTest(unittest.TestCase):
    F = 500.0
    C = np.array([320.0, 240.0])

    def run_faces(self, xyz, tri, xy):
        return front_faces(np.asarray(xyz, float), np.asarray(tri),
                           np.asarray(xy, float), self.F, self.C)

    def project(self, p):
        return self.C + self.F * p[:2] / p[2]

    def assert_miss(self, result):
        f, b, d = result
        self.assertTrue((f == -1).all())
        self.assertTrue(np.isnan(b).all())
        self.assertTrue(np.isposinf(d).all())

    def test_both_sides_and_perspective(self):
        v = np.array([[-1.0, -1, 2], [2, -1, 5], [0, 3, 9]])
        w = np.array([0.2, 0.3, 0.5])
        p = w @ v
        for order in ([0, 1, 2], [0, 2, 1]):
            f, b, d = self.run_faces(v, [order], [self.project(p)])
            self.assertEqual(f[0], 0)
            np.testing.assert_allclose(b[0], w[order], atol=1e-12)
            np.testing.assert_allclose(d[0], p[2], rtol=1e-12)

    def test_overlap_and_tie(self):
        base = np.array([[-1.0, -1, 1], [1, -1, 1], [0, 1, 1]])
        v = np.vstack([base * 4, base * 2])
        f, _, d = self.run_faces(
            v, [[0, 1, 2], [3, 4, 5], [5, 4, 3]], [self.C])
        self.assertEqual(f[0], 1)
        self.assertAlmostEqual(d[0], 2.0)

    def test_behind_and_straddling(self):
        v = np.array([[-2.0, -1, 4], [2, -1, 4], [0, 3, -2]])
        w = np.array([0.4, 0.4, 0.2])
        p = w @ v
        f, b, d = self.run_faces(v, [[0, 1, 2]], [self.project(p)])
        self.assertEqual(f[0], 0)
        np.testing.assert_allclose(b[0], w, atol=1e-12)
        self.assertAlmostEqual(d[0], p[2])

        # 平面との交点が後方にしかない視線
        rear = np.array([0.1, 0.1, 0.8]) @ v
        self.assertLess(rear[2], 0)
        self.assert_miss(self.run_faces(v, [[0, 1, 2]], [self.project(rear)]))

        # 面全体が後方、または全頂点がゼロ
        behind = [[-1, -1, -2], [1, -1, -2], [0, 1, -2]]
        self.assert_miss(self.run_faces(behind, [[0, 1, 2]], [self.C]))
        self.assert_miss(
            self.run_faces(np.zeros((3, 3)), [[0, 1, 2]], [self.C]))

    def test_boundary(self):
        v = [[-1, -1, 2], [1, -1, 2], [1, 1, 2], [-1, 1, 2]]
        # 順に: 共有辺、共有頂点、右辺、左辺、右辺のすぐ外
        xy = [[320, 240], [570, 490], [570, 240], [70, 240], [570.01, 240]]
        f, b, d = self.run_faces(v, [[0, 1, 2], [0, 2, 3]], xy)
        np.testing.assert_array_equal(f, [0, 0, 0, 1, -1])
        np.testing.assert_allclose(b[0], [0.5, 0, 0.5], atol=1e-12)
        np.testing.assert_allclose(b[1], [0, 0, 1], atol=1e-12)
        np.testing.assert_allclose(d[:4], 2.0)

    def test_empty(self):
        no_v, no_t = np.empty((0, 3)), np.empty((0, 3), dtype=int)
        self.assert_miss(self.run_faces(no_v, no_t, [self.C, self.C]))
        v = [[-1, -1, 2], [1, -1, 2], [0, 1, 2]]
        f, b, d = self.run_faces(v, [[0, 1, 2]], np.empty((0, 2)))
        self.assertEqual((f.shape, b.shape, d.shape), ((0,), (0, 3), (0,)))


if __name__ == "__main__":
    unittest.main()
