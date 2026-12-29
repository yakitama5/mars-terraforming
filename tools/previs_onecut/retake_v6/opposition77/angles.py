"""Claude Code Opus 5.6。親指の関節を時系列に追う。"""
import numpy as np


def angular_trace(q, fps):
    """wxyz四元数列 (n,4) の世界座標系での角速度・角加速度の最大値を計測する。"""
    try:
        if np.iscomplexobj(q) or np.iscomplexobj(fps) or np.ndim(fps) != 0:
            raise ValueError("q は実数配列、fps は実数スカラーが必要です")
        q = np.asarray(q, dtype=np.float64)
        fps = float(fps)
    except (TypeError, OverflowError) as e:
        raise ValueError("q と fps は数値が必要です") from e

    if q.ndim != 2 or q.shape[1] != 4 or q.shape[0] < 4:
        raise ValueError("q の shape は (n, 4)、n >= 4 が必要です")
    if not np.isfinite(q).all():
        raise ValueError("q に非有限値が含まれています")
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("fps は正の有限値が必要です")

    # 最大成分で割ってから正規化し、極端な値での桁あふれを防ぐ
    peak = np.abs(q).max(axis=1, keepdims=True)
    if (peak == 0).any():
        raise ValueError("四元数のノルムは 1e-9 より大きい必要があります")
    q = q / peak
    norm = np.linalg.norm(q, axis=1, keepdims=True)
    if (peak <= 1e-9 / norm).any():
        raise ValueError("四元数のノルムは 1e-9 より大きい必要があります")
    q = q / norm

    # 左掛けの差分: q[i+1] = d * q[i]  →  d = q[i+1] * conj(q[i])
    aw, av = q[:-1, :1], q[:-1, 1:]
    bw, bv = q[1:, :1], q[1:, 1:]
    w = aw * bw + np.sum(av * bv, axis=1, keepdims=True)
    v = aw * bv - bw * av + np.cross(av, bv)

    # q と -q は同じ回転なので、w >= 0 に揃えて最短弧にする
    sign = np.where(w < 0, -1.0, 1.0)
    w, v = w * sign, v * sign

    # 回転ベクトル (deg)。微小角では angle / s → 2
    s = np.linalg.norm(v, axis=1, keepdims=True)
    angle = 2.0 * np.arctan2(s, w)
    scale = np.divide(angle, s, out=np.full_like(s, 2.0), where=s > 0)
    rotvec = np.degrees(v * scale)

    # 区間 i はフレーム i→i+1、加速度 j の中央はフレーム j+1
    step = np.linalg.norm(rotvec, axis=1)
    speed = step * fps
    accel = np.linalg.norm(np.diff(rotvec, axis=0), axis=1) * fps * fps
    i = int(np.argmax(speed))
    j = int(np.argmax(accel))

    return {
        "speed": float(speed[i]),
        "speed_end": i + 1,
        "accel": float(accel[j]),
        "accel_center": j + 1,
        "arc": float(step.sum()),
    }
