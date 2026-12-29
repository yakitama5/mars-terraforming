"""Claude Code (Opus 5.6) に独立の平面問題として依頼した、支点固定の接触角の検算。"""
import numpy as np

def rotate_until_contact(V, pivot, axis, desired, tol=1e-8):
    """V:(N,M,3), pivot/axis:(N,3), desired:(N,) -> 頂点(N,M,3), 角度(N,)
    頂点数が異なる小片は、既存頂点の複製でMを揃える。"""
    V, p, u = (np.asarray(x, dtype=np.float64) for x in (V, pivot, axis))
    d = np.clip(np.asarray(desired, dtype=np.float64), -0.4, 0.4)
    if np.any(V[..., 2] < 0):
        raise ValueError("初期頂点は z>=0 が必要")
    if np.any(np.abs(u[:, 2]) > 1e-12) or not np.allclose(
            np.linalg.norm(u, axis=1), 1, rtol=0, atol=1e-12):
        raise ValueError("axis は水平な単位ベクトルが必要")

    r = V - p[:, None]
    uxr = np.cross(u[:, None], r)
    s = np.where(d < 0, -1.0, 1.0)

    # t=|theta| での高さ: h(t) = pz + a*cos(t) + b*sin(t) = pz + R*cos(t-phi)
    a, b = r[..., 2], s[:, None] * uxr[..., 2]
    R, phi = np.hypot(a, b), np.arctan2(b, a)

    # 許容値の半分で止め、残りを丸め誤差の余裕にする
    q = -0.5 * tol - p[:, None, 2]
    hit = R > np.abs(q)               # 偽なら下限を横切らない
    c = np.divide(q, R, out=np.zeros_like(R), where=hit)
    t = np.mod(phi + np.arccos(np.clip(c, -1, 1)), 2 * np.pi)
    first = np.where(hit, t, np.inf).min(axis=1)  # 最初の下向き交差
    theta = s * np.minimum(np.abs(d), first)

    # Rodrigues回転(伸縮なし)
    C = np.cos(theta)[:, None, None]
    S = np.sin(theta)[:, None, None]
    k = u[:, None]
    dot = np.sum(k * r, axis=-1, keepdims=True)
    return p[:, None] + r * C + uxr * S + k * dot * (1 - C), theta
