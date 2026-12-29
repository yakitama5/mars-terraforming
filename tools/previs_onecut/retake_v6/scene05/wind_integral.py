"""Opus 5.6。点火時に立ち上がる横加速度の、個々の飛行区間での積分。"""
import numpy as np


def quintic(u):
    return u**3 * (10.0 - 15.0 * u + 6.0 * u**2)


def drift(emitted, now, start, duration):
    """放出時刻 emitted から now までの (変位 d, 速度 v) を解析的に返す。"""
    e = np.asarray(emitted, dtype=float)
    now, start, T = float(now), float(start), float(duration)
    if not T > 0.0:
        raise ValueError("duration must be positive")
    if np.any(e > now):
        raise ValueError("emitted must be <= now")
    end = start + T
    # 遷移区間 [lo, hi] と、終端後 (a=1) の飛行時間 p に分割
    lo = np.clip(e, start, end)
    hi = min(max(now, start), end)
    p = np.maximum(now - np.maximum(e, end), 0.0)
    u = np.clip((lo - start) / T, 0.0, 1.0)
    h = (hi - lo) / T
    # quintic(u+x) = sum c_k x^k(厳密)。原始関数同士の差を取らず h の多項式で積分
    w = 1.0 - u
    c = (quintic(u), 30.0 * (u * w)**2, 30.0 * u * w * (1.0 - 2.0 * u),
         10.0 - 60.0 * u * w, 30.0 * u - 15.0, 6.0)
    i0 = i1 = 0.0
    for k in range(5, -1, -1):  # Horner 法
        i0 = i0 * h + c[k] / (k + 1)
        i1 = i1 * h + c[k] / ((k + 1) * (k + 2))
    ramp_v = T * h * i0
    ramp_d = (T * h)**2 * i1
    d = ramp_d + max(now - hi, 0.0) * ramp_v + 0.5 * p**2
    return d, ramp_v + p


def _gauss(e, now, start, T):
    """境界で区間を分けた Gauss-Legendre 積分(検証用)。"""
    x, w = np.polynomial.legendre.leggauss(8)
    cuts = [e] + [t for t in (start, start + T) if e < t < now] + [now]
    d = v = 0.0
    for a, b in zip(cuts[:-1], cuts[1:]):
        back = (b - a) * (1.0 - x) / 2.0
        f = quintic(np.clip((b - back - start) / T, 0.0, 1.0)) * w * (b - a) / 2.0
        v += f.sum()
        d += (((now - b) + back) * f).sum()
    return d, v


def _self_test():
    rng = np.random.default_rng(0)
    start, T, eps = 2.0, 3.0, 1e-4
    for now in (1.0, 2.5, 4.0, 5.0, 9.0):  # 開始前・遷移中・終端・終端後
        e = np.r_[now, now - 1e-6, now - rng.uniform(0.01, 12.0, 40)]
        d, v = drift(e, now, start, T)
        ref = np.array([_gauss(t, now, start, T) for t in e]).T
        np.testing.assert_allclose((d, v), ref, rtol=1e-11, atol=1e-12)
        # 微分: dd/dnow = v, dv/dnow = a(now)
        e = e[2:]
        (dp, vp), (dm, vm) = (drift(e, now + s, start, T) for s in (eps, -eps))
        acc = quintic(np.clip((now - start) / T, 0.0, 1.0))
        np.testing.assert_allclose((dp - dm) / (2 * eps), v[2:], atol=1e-7)
        np.testing.assert_allclose((vp - vm) / (2 * eps), acc, atol=1e-7)
    # 遷移中の極短飛行(相対精度のみで判定)
    np.testing.assert_allclose(drift(3.5 - 1e-6, 3.5, start, T),
                               _gauss(3.5 - 1e-6, 3.5, start, T), rtol=1e-11)
    # 全体が開始前 / 終端後(大きな時刻での短い飛行)は厳密に一致
    d, v = drift(np.array([[-1e9, 0.0], [1.0, 1.5]]), 1.5, start, T)
    assert d.shape == v.shape == (2, 2) and not d.any() and not v.any()
    now, dt = 1e9, np.array([0.0, 2.0**-10, 0.5])
    d, v = drift(now - dt, now, start, T)
    assert np.array_equal(v, dt) and np.array_equal(d, dt**2 / 2)


if __name__ == "__main__":
    _self_test()
    print("ok")
