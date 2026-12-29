import numbers
import numpy as np


def screen_radiance(rays, through, gate=1.0):
    """手前の薄霧(線形透過率 through)越しに見た奥層の寄与を (H,W,8) float32 で返す。

    ch0..2 散乱放射輝度, ch3 透過率, ch4..5 屈折変位, ch6 光源強度, ch7 蒸気濃度
    """
    for name, a, ndim in (("rays", rays, 3), ("through", through, 2)):
        if not isinstance(a, np.ndarray):
            raise TypeError(f"{name} は numpy.ndarray が必要です")
        if a.dtype != np.float32:
            raise TypeError(f"{name} は float32 が必要です: {a.dtype}")
        if a.ndim != ndim:
            raise ValueError(f"{name} は {ndim} 次元が必要です: {a.shape}")
    if rays.shape[2] != 8 or rays.shape[:2] != through.shape:
        raise ValueError(f"形状が不整合です: {rays.shape}, {through.shape}")
    if isinstance(gate, (bool, np.bool_)) or not isinstance(gate, numbers.Real):
        raise TypeError("gate は実数スカラが必要です")
    if not 0 <= gate <= 1:  # NaN と無限大もここで弾く
        raise ValueError("gate は有限の 0..1 が必要です")
    if not (np.isfinite(rays).all() and np.isfinite(through).all()):
        raise ValueError("rays と through は有限値が必要です")
    for name, a in (("rays[..., 3]", rays[..., 3]), ("through", through)):
        if ((a < 0) | (a > 1)).any():
            raise ValueError(f"{name} は 0..1 が必要です")

    w = through.astype(np.float64) * float(gate)
    out = np.empty(rays.shape, dtype=np.float32)
    with np.errstate(under="ignore"):
        out[...] = rays * w[..., None]
        # 1-w*(1-t) と等価。微小な t の桁落ちを避ける形
        out[..., 3] = (1.0 - w) + w * rays[..., 3]
    out[w == 0] = (0, 0, 0, 1, 0, 0, 0, 0)  # -0.0 も残さない
    full = w == 1
    out[full] = rays[full]  # -0.0 を含めビット同一
    return out


def _test():
    from fractions import Fraction as F
    rng = np.random.default_rng(0)
    rays = rng.normal(0, 50, (6, 5, 8)).astype(np.float32)
    rays[..., 3] = rng.random((6, 5))
    rays[0, 0] = (-0.0, 1e38, -1e-42, 1e-30, -7, 0, 3, -2)
    rays[0, 1, 3] = -0.0
    th = rng.random((6, 5)).astype(np.float32)
    r0, t0 = rays.tobytes(), th.tobytes()

    # w=1 はビット同一、w=0 は ch3 のみ 1
    ones = np.ones_like(th)
    assert screen_radiance(rays, ones).tobytes() == r0
    empty = np.zeros_like(rays)
    empty[..., 3] = 1
    assert screen_radiance(rays, ones, 0).tobytes() == empty.tobytes()
    assert screen_radiance(rays, ones * 0).tobytes() == empty.tobytes()

    # 有理数による厳密値と 1 ULP 以内で一致
    out = screen_radiance(rays, th, 0.7)
    for (y, x, c), v in np.ndenumerate(out):
        w, s = F(float(th[y, x])) * F(0.7), F(float(rays[y, x, c]))
        exact = 1 - w * (1 - s) if c == 3 else w * s
        assert abs(F(float(v)) - exact) <= F(float(np.spacing(abs(v))))
    assert out.dtype == np.float32 and out.flags.c_contiguous
    assert not np.shares_memory(out, rays)

    # 非連続・逆順・Fortran 順・読み取り専用
    rv, tv = rays[::2, ::-1], th[::2, ::-1]
    assert np.array_equal(screen_radiance(rv, tv, 0.7), out[::2, ::-1])
    rf, tf = np.asfortranarray(rays), np.asfortranarray(th)
    rf.flags.writeable = tf.flags.writeable = False
    of = screen_radiance(rf, tf, 0.7)
    assert of.flags.c_contiguous and of.tobytes() == out.tobytes()
    assert rays.tobytes() == r0 and th.tobytes() == t0

    def bad(a, idx, v):
        b = a.copy()
        b[idx] = v
        return b

    cases = [(ValueError, (rays[..., :7], th)), (ValueError, (rays, th[:-1])),
             (ValueError, (rays[0], th)), (TypeError, (rays.tolist(), th)),
             (TypeError, (rays.astype(np.float64), th)),
             (TypeError, (rays, th.astype(np.float16)))]
    cases += [(ValueError, (rays, th, g)) for g in (-0.1, 1.1, np.nan, np.inf)]
    cases += [(TypeError, (rays, th, g)) for g in (True, "1", None, th, 1j)]
    for v in (np.nan, np.inf, -np.inf, -0.01, 1.01):
        cases += [(ValueError, (bad(rays, (1, 1, 3), v), th)),
                  (ValueError, (rays, bad(th, (1, 1), v)))]
    cases += [(ValueError, (bad(rays, (1, 1, 6), v), th)) for v in (np.nan, np.inf)]
    for exc, args in cases:
        try:
            screen_radiance(*args)
        except exc:
            continue
        raise AssertionError(f"{exc.__name__} が発生しません")


if __name__ == "__main__":
    _test()
    print("OK")
