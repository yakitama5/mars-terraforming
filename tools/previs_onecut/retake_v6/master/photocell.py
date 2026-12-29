"""画素積分: g[m,n] = ∫ N(x; j[n], sigma^2) dx, x = i[m]-0.5 .. i[m]+0.5(正規化なし)
対称性で |i-j| の片側に折り返し、中央付近は erf、尾は erfc の差で桁落ちを防ぐ。
倍精度の下限(sigma比で約38σ)より遠い値は 0 になる。実行するとテストが走る。"""
import math
import unittest

import numpy as np

_erf = np.vectorize(math.erf, otypes=[float])
_erfc = np.vectorize(math.erfc, otypes=[float])


def _coords(a, name):
    try:
        a = np.asarray(a, dtype=float)
    except (TypeError, ValueError) as e:
        raise ValueError(f"{name} は実数の1次元配列が必要") from e
    if a.ndim != 1 or a.size == 0 or not np.isfinite(a).all():
        raise ValueError(f"{name} は空でない有限値の1次元配列が必要")
    return a


def aperture(i, j, sigma):
    """形状 (len(i), len(j)) の画素積分行列を返す。"""
    i, j = _coords(i, "i"), _coords(j, "j")
    try:
        s = float(sigma)
    except (TypeError, ValueError, OverflowError) as e:
        raise ValueError("sigma は正の有限スカラーが必要") from e
    if not math.isfinite(s) or s <= 0:
        raise ValueError("sigma は正の有限スカラーが必要")

    with np.errstate(over="ignore"):
        d = np.abs(i[:, None] - j[None, :])
        lo = (d - 0.5) / s / math.sqrt(2)
        hi = (d + 0.5) / s / math.sqrt(2)

    g = np.empty_like(d)
    c = lo < 0.5  # 中央付近
    t = ~c        # 尾
    if c.any():
        g[c] = 0.5 * (_erf(hi[c]) - _erf(lo[c]))
    if t.any():
        g[t] = 0.5 * (_erfc(lo[t]) - _erfc(hi[t]))
    return g


class TestAperture(unittest.TestCase):
    def test_symmetry(self):
        g = aperture(np.arange(9) + 0.5, [4.5], 1.3)
        self.assertEqual(g.shape, (9, 1))
        np.testing.assert_array_equal(g, g[::-1])

    def test_center(self):
        g = aperture([4.5], [4.5], 0.8)[0, 0]
        self.assertAlmostEqual(g, math.erf(0.5 / (0.8 * math.sqrt(2))), places=15)

    def test_sum(self):
        g = aperture(np.arange(60) + 0.5, [30.0, 28.3], 1.7)
        np.testing.assert_allclose(g.sum(axis=0), 1.0, rtol=0, atol=1e-13)

    def test_not_normalized(self):
        # 点が左端にあると、画像内に入るのは半分だけ
        g = aperture(np.arange(40) + 0.5, [0.0], 1.5)
        self.assertAlmostEqual(g.sum(), 0.5, places=13)

    def test_far_tail_matches_simpson(self):
        g = aperture([-10.5, 10.5], [0.0], 1.0)[:, 0]
        x = np.linspace(10.0, 11.0, 2001)
        w = np.ones(x.size)
        w[1:-1:2], w[2:-1:2] = 4, 2
        pdf = np.exp(-x * x / 2) / math.sqrt(2 * math.pi)
        ref = (w * pdf).sum() * (x[1] - x[0]) / 3
        np.testing.assert_allclose(g, ref, rtol=1e-9)
        self.assertEqual(g[0], g[1])

    def test_very_far_stays_positive(self):
        g = aperture([-30.0, 30.0], [0.0], 1.0)
        self.assertTrue(((g > 0) & (g < 1e-150)).all())

    def test_invalid(self):
        ok = [0.5]
        bad = [
            ([], ok, 1), (ok, [], 1),
            ([[0.5]], ok, 1), (ok, 0.5, 1),
            ([np.inf], ok, 1), (ok, [np.nan], 1),
            (ok, ok, 0), (ok, ok, -1),
            (ok, ok, np.inf), (ok, ok, np.nan), (ok, ok, None),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                aperture(*args)


if __name__ == "__main__":
    unittest.main()
