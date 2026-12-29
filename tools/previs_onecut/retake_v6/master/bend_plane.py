import json
import numpy as np


def bend_plane(t, shoulder, elbow, wrist):
    """上腕軸まわりの肘屈曲面の回転(deg)。正方向は肩→肘軸の右ねじ。"""
    try:
        t, s, e, w = (np.asarray(x, dtype=float) for x in (t, shoulder, elbow, wrist))
    except (TypeError, ValueError) as err:
        raise ValueError("入力を数値配列に変換できません") from err
    if t.ndim != 1 or len(t) < 3 or any(x.shape != (len(t), 3) for x in (s, e, w)):
        raise ValueError("tは長さN>=3、各点はN×3が必要です")
    if not all(np.isfinite(x).all() for x in (t, s, e, w)):
        raise ValueError("NaNまたは無限大が含まれています")
    dt = np.diff(t)
    if np.any(dt <= 0):
        raise ValueError("tは狭義の昇順が必要です")

    upper, fore = e - s, w - e
    lu, lf = np.linalg.norm(upper, axis=1), np.linalg.norm(fore, axis=1)
    if min(lu.min(), lf.min()) <= 1e-9 * max(lu.max(), lf.max()):
        raise ValueError("腕の長さがゼロです")
    u, f = upper / lu[:, None], fore / lf[:, None]
    p = f - np.sum(f * u, axis=1, keepdims=True) * u
    lp = np.linalg.norm(p, axis=1, keepdims=True)  # = sin(肘の曲がり角)
    if np.any(lp < 1e-6):
        raise ValueError("腕が一直線で回転が未定義です")
    p /= lp

    a, b, p0, p1 = u[:-1], u[1:], p[:-1], p[1:]
    c = np.sum(a * b, axis=1, keepdims=True)
    if np.any(1 + c < 1e-9):
        raise ValueError("隣接する上腕が反平行で最小回転が未定義です")
    v = np.cross(a, b)
    # Rodrigues: q = c p + v×p + v(v・p)/(1+c)
    q = c * p0 + np.cross(v, p0) + v * np.sum(v * p0, axis=1, keepdims=True) / (1 + c)
    d = np.degrees(np.arctan2(np.sum(b * np.cross(q, p1), axis=1), np.sum(q * p1, axis=1)))
    cum = np.concatenate(([0.0], np.cumsum(d)))
    return {
        "cumulative_deg": cum.tolist(),
        "delta_deg": d.tolist(),
        "max_abs_velocity_deg_s": float(np.max(np.abs(d / dt))),
        "range_deg": float(np.ptp(cum)),
        "total_variation_deg": float(np.sum(np.abs(d))),
    }


if __name__ == "__main__":
    def make(swing, phi):
        """上腕を大円上でswing、軸回りにphi(各deg)動かした3点を作る。"""
        g, h = np.radians(swing), np.radians(phi)[:, None]
        z = np.zeros_like(g)
        u = np.stack([np.sin(g), z, np.cos(g)], axis=1)
        e1 = np.stack([np.cos(g), z, -np.sin(g)], axis=1)
        p = np.cos(h) * e1 + np.sin(h) * np.array([0.0, 1.0, 0.0])
        s = np.tile([0.1, 0.2, 1.4], (len(g), 1))
        e = s + 0.3 * u
        return s, e, e + 0.25 * (0.5 * u + np.sqrt(0.75) * p)

    def check(actual, expected):
        np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-6)

    t = np.linspace(0, 1, 101)
    zero = np.zeros_like(t)
    r = bend_plane(t, *make(zero, 480 * t))  # 一定回転、360度超
    check(r["cumulative_deg"], 480 * t)
    check(r["max_abs_velocity_deg_s"], 480)
    json.dumps(r)

    phi = 40 * np.sin(2 * np.pi * t)  # 往復
    r = bend_plane(t, *make(zero, phi))
    check(r["cumulative_deg"], phi)
    check([r["range_deg"], r["total_variation_deg"]], [80, 160])

    r = bend_plane(t, *make(120 * t, zero + 35))  # 上腕の向きのみ変化
    check(r["cumulative_deg"], 0)

    pts = make(120 * t, phi)  # 剛体変換に対する不変性
    R, _ = np.linalg.qr(np.random.default_rng(0).normal(size=(3, 3)))
    if np.linalg.det(R) < 0:
        R[:, 0] *= -1
    r0 = bend_plane(t, *pts)
    r1 = bend_plane(t, *(x @ R.T + [3.0, -2.0, 5.0] for x in pts))
    check(r0["cumulative_deg"], phi)
    for key in r0:
        check(r1[key], r0[key])

    s, e, w = pts
    t3 = np.arange(3.0)
    bad = [(t[::-1], s, e, w), (t, s, s, w), (t, s, e, 2 * e - s),
           (t3, *make(np.array([0.0, 180.0, 180.0]), np.zeros(3)))]
    for args in bad:  # 時刻逆順、腕長ゼロ、一直線、反平行
        try:
            bend_plane(*args)
        except ValueError:
            continue
        raise AssertionError("ValueErrorが発生しませんでした")
    print("OK")
