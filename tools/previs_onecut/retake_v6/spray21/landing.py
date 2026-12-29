import unittest
from unittest import mock

import numpy as np

_MAX_ITER = 50
_STEP_RTOL = 1e-12
_RESIDUAL_TOL = 1e-8
_SERIES_LIMIT = 0.5

# phi2(x) = sum_n (-x)^n / (n+2)! の係数 (x <= 0.5 で倍精度に十分)
_PHI2_COEF = [1.0 / 2.0]
for _n in range(1, 14):
    _PHI2_COEF.append(-_PHI2_COEF[-1] / (_n + 2))
_PHI2_COEF = tuple(_PHI2_COEF)


def _state(t, z, vz, k, g):
    """時刻 t の高さと鉛直速度を、桁落ちしない形で返す。

    x = k*t, phi1 = (1-exp(-x))/x, phi2 = (1-phi1)/x として
        z(t) = z + vz*t*phi1 - g*t^2*phi2
        v(t) = vz*exp(-x) - g*t*phi1
    k で割らないため k = 0 も同じ式で扱える。
    """
    x = k * t
    small = x < _SERIES_LIMIT

    # 小さい x: 級数
    xs = np.minimum(x, _SERIES_LIMIT)
    phi2_s = np.full_like(xs, _PHI2_COEF[-1])
    for c in _PHI2_COEF[-2::-1]:
        phi2_s *= xs
        phi2_s += c
    phi1_s = 1.0 - xs * phi2_s

    # 大きい x: 直接計算 (小さい x の位置はダミー値 1 で除算を保護)
    xl = np.where(small, 1.0, x)
    phi1_l = -np.expm1(-xl) / xl
    phi2_l = (1.0 - phi1_l) / xl

    phi1 = np.where(small, phi1_s, phi1_l)
    phi2 = np.where(small, phi2_s, phi2_l)

    height = z + t * (vz * phi1 - g * t * phi2)
    velocity = vz * np.exp(-x) - g * t * phi1
    return height, velocity


def landing(z, vz, drag, gravity=9.81):
    """床 z=0 へ落下する時刻と、衝突直前の鉛直速度 (上向き正) を返す。

    引数は実数または配列で、互いに broadcast される。
    戻り値は broadcast 後の形状を持つ 2 つの ndarray (全てスカラーなら 0 次元)。
    z=0 かつ vz>0 では 2 回目の根、z=0 かつ vz<=0 では時刻 0 と速度 vz を返す。

    ValueError:   入力が不正
    RuntimeError: 反復が収束しない、または残差が 1e-8 を超える
    """
    z, vz, k, g = np.broadcast_arrays(
        *(np.asarray(a, dtype=float) for a in (z, vz, drag, gravity))
    )
    for name, a in (("z", z), ("vz", vz), ("drag", k), ("gravity", g)):
        if not np.all(np.isfinite(a)):
            raise ValueError(f"{name} は有限の実数でなければなりません")
    if np.any(z < 0):
        raise ValueError("z は 0 以上でなければなりません")
    if np.any(k < 0):
        raise ValueError("drag は 0 以上でなければなりません")
    if np.any(g <= 0):
        raise ValueError("gravity は正でなければなりません")

    t_out = np.zeros(z.shape)
    v_out = np.array(vz)

    active = (z > 0) | (vz > 0)
    if not np.any(active):
        return t_out, v_out
    z, vz, k, g = z[active], vz[active], k[active], g[active]

    with np.errstate(all="ignore"):
        # 初期値は抵抗なしの落下時刻 (vz<=0 では桁落ちしない有理化形)。
        # この時刻は常に頂点より後なので v<0。
        # z(t) が凹 (g+k*vz>=0) なら 1 歩目以降は根の右側から単調に収束し、
        # 凸 (g+k*vz<0) なら初期値が根の左側にあり、左から単調に収束する。
        root = np.hypot(vz, np.sqrt(2.0 * g * z))
        up = vz > 0
        t = np.where(
            up,
            (vz + root) / g,
            2.0 * z / np.where(up, 1.0, root - vz),
        )

        converged = False
        for _ in range(_MAX_ITER):
            h, v = _state(t, z, vz, k, g)
            step = h / v
            t = t - step
            # NaN は比較が False になるので収束扱いにならない
            if np.all(np.abs(step) <= _STEP_RTOL * np.abs(t)):
                converged = True
                break
        if not converged:
            raise RuntimeError("Newton 反復が収束しませんでした")

        h, v = _state(t, z, vz, k, g)

    if not np.all(np.abs(h) <= _RESIDUAL_TOL):
        raise RuntimeError("着地高さの残差が 1e-8 を超えました")
    if not np.all((t > 0) & (v < 0)):
        raise RuntimeError("落下側の根が得られませんでした")

    t_out[active] = t
    v_out[active] = v
    return t_out, v_out


class LandingTest(unittest.TestCase):
    G = 9.81

    def test_normal_random_10000(self):
        rng = np.random.default_rng(0)
        n = 10_000
        z = rng.uniform(0.0, 10.0, n)
        vz = rng.uniform(-49.9, 49.9, n)
        k = rng.uniform(0.1, 4.0, n)
        g = self.G
        t, v = landing(z, vz, k)
        # 問題文の式をそのまま使った残差
        h = z + (vz + g / k) * (1 - np.exp(-k * t)) / k - g * t / k
        self.assertLess(np.max(np.abs(h)), 1e-8)
        # 運動方程式を積分した独立な関係: v = vz - g*t + k*z
        np.testing.assert_allclose(v, vz - g * t + k * z, rtol=0, atol=1e-10)
        self.assertTrue(np.all(t > 0))
        self.assertTrue(np.all(v < 0))

    def test_zero_drag(self):
        z = np.array([10.0, 2.0, 5.0])
        vz = np.array([0.0, 30.0, -20.0])
        t, v = landing(z, vz, 0.0)
        s = np.sqrt(vz**2 + 2 * self.G * z)
        np.testing.assert_allclose(t, (vz + s) / self.G, rtol=1e-13)
        np.testing.assert_allclose(v, -s, rtol=1e-13)

    def test_small_drag(self):
        z, vz, g = 1.0, 20.0, self.G
        s = np.sqrt(vz**2 + 2 * g * z)
        t0 = (vz + s) / g
        for k in (1e-9, 1e-12, 1e-15):
            with self.subTest(k=k):
                # k の 1 次摂動解と比較
                dt = k * (vz * t0**2 / 2 - g * t0**3 / 6) / (-s)
                t, v = landing(z, vz, k)
                self.assertAlmostEqual(float(t), t0 + dt, delta=2e-14)
                self.assertAlmostEqual(
                    float(v), vz - g * (t0 + dt) + k * z, delta=2e-13
                )

    def test_series_switch_is_continuous(self):
        t = np.full(2, 1.0)
        k = np.array([np.nextafter(0.5, 0.0), 0.5])
        h, v = _state(t, 3.0, 7.0, k, self.G)
        self.assertAlmostEqual(h[0], h[1], delta=1e-13)
        self.assertAlmostEqual(v[0], v[1], delta=1e-13)

    def test_broadcast_and_scalar(self):
        z = np.array([[1.0], [5.0]])
        vz = np.array([-3.0, 0.0, 8.0])
        t, v = landing(z, vz, 0.7)
        self.assertEqual(t.shape, (2, 3))
        self.assertEqual(v.shape, (2, 3))
        for i in range(2):
            for j in range(3):
                ts, vs = landing(z[i, 0], vz[j], 0.7)
                self.assertEqual(ts.shape, ())
                self.assertEqual(vs.shape, ())
                self.assertAlmostEqual(float(ts), t[i, j], delta=1e-12)
                self.assertAlmostEqual(float(vs), v[i, j], delta=1e-11)

    def test_ground_start(self):
        vz = np.array([10.0, 0.0, -5.0, 1e-6])
        t, v = landing(0.0, vz, 0.0)
        np.testing.assert_allclose(
            t, [20.0 / self.G, 0.0, 0.0, 2e-6 / self.G], rtol=1e-13
        )
        np.testing.assert_allclose(v, [-10.0, 0.0, -5.0, -1e-6], rtol=1e-13)

        # 抵抗があれば滞空時間は短く、衝突速度は小さい
        td, vd = landing(0.0, 10.0, 1.0)
        self.assertTrue(0.0 < td < 20.0 / self.G)
        self.assertTrue(-10.0 < vd < 0.0)

    def test_faster_than_terminal_velocity(self):
        z, vz, k = 10.0, -49.0, 4.0
        t, v = landing(z, vz, k)
        self.assertTrue(vz < v < -self.G / k)
        self.assertAlmostEqual(float(v), vz - self.G * float(t) + k * z, delta=1e-11)

    def test_invalid_input(self):
        cases = [
            (-1.0, 0.0, 0.1, 9.81),
            (1.0, 0.0, -0.1, 9.81),
            (1.0, 0.0, 0.1, 0.0),
            (1.0, 0.0, 0.1, -9.81),
            (np.nan, 0.0, 0.1, 9.81),
            (1.0, np.inf, 0.1, 9.81),
            ([1.0, -1.0], 0.0, 0.1, 9.81),
            ([1.0, 2.0], [0.0, 1.0, 2.0], 0.1, 9.81),
        ]
        for args in cases:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    landing(*args)

    def test_non_convergence_raises(self):
        with mock.patch.dict(landing.__globals__, {"_MAX_ITER": 1}):
            with self.assertRaises(RuntimeError):
                landing(5.0, 20.0, 2.0)


if __name__ == "__main__":
    unittest.main()
