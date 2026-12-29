import json
import numpy as np

def extension(t, shoulder, elbow, wrist):
    """肘の内角[deg]、最大角速度[deg/s]、最大折り返し量[deg]、腕長の範囲を返す。"""
    try:
        t, s, e, w = (np.asarray(x, dtype=float) for x in (t, shoulder, elbow, wrist))
    except (TypeError, ValueError) as ex:
        raise ValueError("数値配列に変換できません") from ex
    n = t.size
    if t.ndim != 1 or n < 3 or any(p.shape != (n, 3) for p in (s, e, w)):
        raise ValueError("tは[N]、各関節は[N,3]、N>=3が必要です")
    if not all(np.isfinite(x).all() for x in (t, s, e, w)) or not (np.diff(t) > 0).all():
        raise ValueError("非有限値があるか、時刻が単調増加ではありません")
    u, v = s - e, w - e
    lu, lv = np.linalg.norm(u, axis=1), np.linalg.norm(v, axis=1)
    eps = 1e-12 * max(np.abs(p).max() for p in (s, e, w))
    if not (np.isfinite([lu, lv]).all() and min(lu.min(), lv.min()) > eps):
        raise ValueError("上腕または前腕の長さがゼロか、計算範囲外です")
    u, v = u / lu[:, None], v / lv[:, None]
    ang = np.degrees(np.arctan2(np.linalg.norm(np.cross(u, v), axis=1), (u * v).sum(axis=1)))
    speed = np.abs(np.diff(ang)) / np.diff(t)
    m = int(speed.argmax())
    right = [n - 1] * n                    # right[j]: j以降で角度が最大の添字
    for j in range(n - 2, -1, -1):
        right[j] = j if ang[j] > ang[right[j + 1]] else right[j + 1]
    left, best, witness = 0, 1e-9, []      # 1e-9度以下は丸め誤差とみなす
    for j in range(1, n - 1):
        k = right[j + 1]
        d = min(ang[left], ang[k]) - ang[j]
        if d > best:
            best, witness = float(d), [float(t[q]) for q in (left, j, k)]
        if ang[j] > ang[left]:
            left = j
    return {"angles_deg": ang.tolist(),
            "max_speed": {"deg_per_s": float(speed[m]), "interval_s": [float(t[m]), float(t[m + 1])]},
            "refold": {"deg": best if witness else 0.0, "times_s": witness},
            "upper_arm": {"min": float(lu.min()), "max": float(lu.max())},
            "forearm": {"min": float(lv.min()), "max": float(lv.max())}}

if __name__ == "__main__":
    def run(t, deg, fore=0.25):
        a, e = np.radians(deg), np.tile([1.0, 2.0, 3.0], (len(deg), 1))
        d = np.stack([np.sin(a) * 0.6, np.cos(a), np.sin(a) * 0.8], axis=1)
        return extension(t, e + [0, 0.3, 0], e, e + fore * d)
    T = [0, 0.1, 0.3, 0.4, 0.6]
    r = run(T, [90, 150, 60, 140, 100])
    assert np.allclose(r["angles_deg"], [90, 150, 60, 140, 100])
    assert np.isclose(r["refold"]["deg"], 80) and r["refold"]["times_s"] == [0.1, 0.3, 0.4]
    assert np.isclose(r["max_speed"]["deg_per_s"], 800) and r["max_speed"]["interval_s"] == [0.3, 0.4]
    assert np.allclose([*r["upper_arm"].values(), *r["forearm"].values()], [0.3, 0.3, 0.25, 0.25])
    for deg in ([60, 90, 120, 150, 180], [180, 150, 120, 90, 60], [60, 100, 150, 110, 70]):
        assert run(T, deg)["refold"] == {"deg": 0.0, "times_s": []}
    for bad in (lambda: run(T, [90] * 5, fore=0.0), lambda: run([0, 1, 1, 2, 3], [90] * 5)):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("ValueErrorが発生しませんでした")
    print(json.dumps(r, ensure_ascii=False, indent=2))
