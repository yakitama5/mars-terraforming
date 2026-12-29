import json
import unittest
import numpy as np

W709 = np.array([0.2126, 0.7152, 0.0722])


def spot(rgb, xy, inner=4., outer=7.):
    """局所背景(環状域の75百分位)との差から光量和・重心を測る。座標は左上原点、画素中心i+0.5。"""
    rgb = np.asarray(rgb)
    if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.size == 0:
        raise ValueError("rgb must be non-empty uint8 HxWx3")
    try:
        p = np.asarray(xy, dtype=float)
        inner, outer = float(inner), float(outer)
    except (TypeError, ValueError) as e:
        raise ValueError("xy/radius must be numeric") from e
    if p.shape != (2,) or not np.isfinite([*p, inner, outer]).all():
        raise ValueError("xy must be 2 finite values, radii finite")
    if not 0 < inner < outer:
        raise ValueError("need 0 < inner < outer")
    h, w = rgb.shape[:2]
    x, y = p
    if x - outer < 0 or y - outer < 0 or x + outer > w or y + outer > h:
        raise ValueError("outer circle exceeds image")

    yy, xx = np.indices((h, w)) + 0.5
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    core = d2 <= inner ** 2
    ring = ~core & (d2 <= outer ** 2)
    if not core.any() or not ring.any():
        raise ValueError("empty pixel set")

    bg = np.percentile(rgb[ring], 75, axis=0)
    px = rgb[core].astype(float)
    dy = np.maximum(px - bg, 0) @ W709
    flux = float(dy.sum())
    center = None
    if flux > 0:
        center = [float(xx[core] @ dy / flux), float(yy[core] @ dy / flux)]
    return {"flux": flux, "peak": float((px @ W709).max()),
            "xy": center, "bg": bg.tolist()}


class SpotTest(unittest.TestCase):
    def setUp(self):
        self.im = np.full((21, 21, 3), 10, np.uint8)

    def test_flat(self):
        r = json.loads(json.dumps(spot(self.im, (10.5, 10.5))))
        self.assertEqual(r["flux"], 0)
        self.assertIsNone(r["xy"])
        self.assertAlmostEqual(r["peak"], 10)
        self.assertEqual(r["bg"], [10, 10, 10])

    def test_single_point(self):
        self.im[10, 12] = 110
        r = spot(self.im, (11.5, 10.5))
        self.assertAlmostEqual(r["flux"], 100)
        self.assertAlmostEqual(r["peak"], 110)
        np.testing.assert_allclose(r["xy"], [12.5, 10.5])

    def test_symmetric_pair(self):
        self.im[10, [8, 12]] = 110
        r = spot(self.im, (10.5, 10.5))
        self.assertAlmostEqual(r["flux"], 200)
        np.testing.assert_allclose(r["xy"], [10.5, 10.5])

    def test_outlier_and_invalid(self):
        self.im[10, 16] = 255  # 環状域の外れ値は背景に影響しない
        r = spot(self.im, (10.5, 10.5))
        self.assertEqual((r["flux"], r["bg"]), (0, [10, 10, 10]))
        c = (10.5, 10.5)
        for args in [(self.im, (np.nan, 10)), (self.im, (10, 10, 10)),
                     (self.im, (3, 10)), (self.im, c, 7, 4),
                     (self.im, c, 4, np.inf), (self.im, (10, 10), .1, 5),
                     (self.im.astype(float), c), (self.im[..., 0], c)]:
            with self.subTest(args=args[1:]), self.assertRaises(ValueError):
                spot(*args)


if __name__ == "__main__":
    unittest.main()
