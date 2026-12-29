import json
import operator
import unittest

import numpy as np


def alternating(values, start=0, size=9):
    """1コマおきの交互変動をスライド窓ごとに検出する純粋関数。

    values : 正の有限実数の1次元配列(values[0] が絶対コマ番号 start に対応)
    start  : 先頭の絶対コマ番号(整数)
    size   : 窓幅(5以上の奇数)

    回帰モデル(自然対数):
        log(v) = c0 + c1*t + c2*t^2 + amp*(-1)^n
        t は窓内で [-1, 1] に正規化した時刻、n は絶対コマ番号

    戻り値: 窓ごとの辞書のリスト(データが窓幅未満なら空リスト)
        center : 窓中央の絶対コマ番号(int)
        amp    : 交互成分。正なら偶数コマ、負なら奇数コマが高い(自然対数単位)
        dip    : 1 - exp(-2*|amp|)。高い側に対する低い側の低下率
        rms    : 回帰残差のRMS(自然対数単位)
        flip   : 隣り合う連続差の組のうち、符号が反転する割合(0~1)
    """
    try:
        start = operator.index(start)
        size = operator.index(size)
    except TypeError:
        raise ValueError("start と size は整数で指定してください") from None
    if size < 5 or size % 2 == 0:
        raise ValueError("size は5以上の奇数で指定してください")

    raw = np.asarray(values)
    if raw.ndim != 1:
        raise ValueError("values は1次元配列で指定してください")
    if raw.dtype.kind not in "iuf":
        raise ValueError("values は実数の配列で指定してください")
    x = raw.astype(np.float64)
    if not np.all(np.isfinite(x) & (x > 0)):
        raise ValueError("values はすべて正の有限値である必要があります")
    if x.size < size:
        return []

    windows = np.lib.stride_tricks.sliding_window_view(np.log(x), size)
    half = size // 2
    k = np.arange(size)
    t = (k - half) / half
    local_sign = 1.0 - 2.0 * (k % 2)  # 窓の先頭を + とする交互符号
    design = np.column_stack([np.ones(size), t, t**2, local_sign])

    # 設計行列は全窓で共通なので、擬似逆行列は1回だけ計算する
    coef = windows @ np.linalg.pinv(design).T
    residual = windows - coef @ design.T
    rms = np.sqrt(np.mean(residual**2, axis=1))

    signs = np.sign(np.diff(windows, axis=1))
    flip = np.mean(signs[:, 1:] * signs[:, :-1] < 0, axis=1)

    result = []
    for i in range(len(windows)):
        # 窓内の符号を絶対コマ番号の偶奇へ変換する
        parity = 1.0 if (start + i) % 2 == 0 else -1.0
        amp = float(coef[i, 3]) * parity
        result.append({
            "center": start + i + half,
            "amp": amp,
            "dip": float(-np.expm1(-2.0 * abs(amp))),
            "rms": float(rms[i]),
            "flip": float(flip[i]),
        })
    return result


class AlternatingTest(unittest.TestCase):
    def test_constant(self):
        out = alternating(np.full(20, 42.0))
        self.assertEqual([r["center"] for r in out], list(range(4, 16)))
        for r in out:
            self.assertAlmostEqual(r["amp"], 0.0, places=10)
            self.assertAlmostEqual(r["dip"], 0.0, places=10)
            self.assertAlmostEqual(r["rms"], 0.0, places=10)
            self.assertEqual(r["flip"], 0.0)

    def test_exponential_drift(self):
        for rate in (0.03, -0.03):
            for r in alternating(100.0 * np.exp(rate * np.arange(30))):
                self.assertAlmostEqual(r["amp"], 0.0, places=10)
                self.assertAlmostEqual(r["rms"], 0.0, places=10)
                self.assertEqual(r["flip"], 0.0)

    def test_parity_reversal(self):
        a, change, size = 0.2, 20, 9
        n = np.arange(40)
        sign = np.where(n % 2 == 0, 1.0, -1.0)
        sign[change:] *= -1
        for r in alternating(100.0 * np.exp(a * sign), size=size):
            first = r["center"] - size // 2
            last = r["center"] + size // 2
            if last < change:            # 逆転前だけの窓
                self.assertAlmostEqual(r["amp"], a, places=10)
                self.assertAlmostEqual(r["rms"], 0.0, places=10)
                self.assertEqual(r["flip"], 1.0)
            elif first >= change:        # 逆転後だけの窓
                self.assertAlmostEqual(r["amp"], -a, places=10)
                self.assertAlmostEqual(r["rms"], 0.0, places=10)
                self.assertEqual(r["flip"], 1.0)
            else:                        # 逆転をまたぐ窓
                self.assertLess(abs(r["amp"]), a)
                self.assertGreater(r["rms"], 0.01)
                self.assertLess(r["flip"], 1.0)

    def test_known_half_dip(self):
        n = np.arange(20)
        values = np.where(n % 2 == 0, 100.0, 50.0)
        for r in alternating(values):
            self.assertAlmostEqual(r["amp"], np.log(2) / 2, places=10)
            self.assertAlmostEqual(r["dip"], 0.5, places=10)
            self.assertAlmostEqual(r["rms"], 0.0, places=10)
            self.assertEqual(r["flip"], 1.0)

    def test_half_dip_with_drift(self):
        n = np.arange(20)
        values = np.where(n % 2 == 0, 100.0, 50.0) * np.exp(0.03 * n)
        for r in alternating(values):
            self.assertAlmostEqual(r["dip"], 0.5, places=10)
            self.assertAlmostEqual(r["rms"], 0.0, places=10)

    def test_odd_start(self):
        n = np.arange(7, 27)  # 先頭は奇数コマ7
        values = np.where(n % 2 == 0, 100.0, 50.0)
        odd = alternating(values, start=7)
        self.assertEqual(odd[0]["center"], 11)
        for r in odd:
            self.assertAlmostEqual(r["amp"], np.log(2) / 2, places=10)
        # 同じ値でも先頭を偶数コマとみなせば amp の符号だけが反転する
        for p, q in zip(odd, alternating(values, start=8)):
            self.assertAlmostEqual(p["amp"], -q["amp"], places=10)
            self.assertAlmostEqual(p["dip"], q["dip"], places=10)

    def test_invalid_values(self):
        for bad in (0.0, -1.0, np.nan, np.inf, -np.inf):
            values = np.ones(12)
            values[5] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                alternating(values)
        for bad in (np.ones((3, 9)), 1.0, ["1"] * 9, [True] * 9, [1j] * 9):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                alternating(bad)

    def test_invalid_parameters(self):
        for kwargs in ({"size": 3}, {"size": 8}, {"size": 9.0},
                       {"start": 0.5}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                alternating(np.ones(12), **kwargs)

    def test_short_input(self):
        self.assertEqual(alternating([]), [])
        self.assertEqual(alternating(np.ones(8)), [])

    def test_json_and_purity(self):
        values = np.linspace(1.0, 2.0, 12)
        before = values.copy()
        out = alternating(values, start=np.int64(3))
        self.assertEqual(json.loads(json.dumps(out, allow_nan=False)), out)
        self.assertEqual(set(out[0]), {"center", "amp", "dip", "rms", "flip"})
        self.assertIs(type(out[0]["center"]), int)
        np.testing.assert_array_equal(values, before)


if __name__ == "__main__":
    unittest.main()
