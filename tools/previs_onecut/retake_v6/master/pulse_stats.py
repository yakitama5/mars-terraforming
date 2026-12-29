import json
import numpy as np


def pulse_stats(t, y, flat_tol=5.0, top=5):
    """中央値 y[i] が閉区間 [min(y[i-1],y[i+1]), max(同)] からはみ出した距離を系列別に集計。

    t: 1ずつ増える整数 (N,)、y: 有限の実数 (N,K)。違反(欠番・非有限など)は ValueError。
    分位は逸脱0の時刻も含む全 N-2 時刻が母集団(線形補間)。
    top は逸脱の降順、同値なら時刻順。逸脱0も含み得る(sign=0)。
    flat_max は |前-後| <= flat_tol の時刻だけの最大逸脱。該当なしは None。
    """
    t, y = np.asarray(t), np.asarray(y)
    if t.ndim != 1 or y.ndim != 2 or len(t) != len(y):
        raise ValueError("t は (N,)、y は (N,K) が必要")
    if len(t) < 3 or y.shape[1] < 1:
        raise ValueError("N>=3, K>=1 が必要")
    if t.dtype.kind not in "iu":
        raise ValueError("t は整数が必要")
    if y.dtype.kind not in "iuf":
        raise ValueError("y は実数が必要")
    t = t.astype(np.int64)
    y = y.astype(np.float64)  # uint8 などの減算の桁あふれを防ぐ
    if np.any(np.diff(t) != 1):
        raise ValueError("t に欠番・重複・逆順がある")
    if not np.isfinite(y).all():
        raise ValueError("y に非有限値がある")

    prev, cur, nxt = y[:-2], y[1:-1], y[2:]
    over = np.maximum(cur - np.maximum(prev, nxt), 0.0)
    under = np.maximum(np.minimum(prev, nxt) - cur, 0.0)
    dev = over + under  # 同時に正になることはない
    sign = (over > 0).astype(int) - (under > 0).astype(int)
    flat = np.abs(prev - nxt) <= flat_tol

    result = []
    for k in range(y.shape[1]):
        d, f = dev[:, k], flat[:, k]
        p50, p95, p99 = np.percentile(d, [50, 95, 99])
        order = np.argsort(-d, kind="stable")[:top]
        result.append({
            "series": k,
            "n": int(d.size),
            "n_nonzero": int(np.count_nonzero(d)),
            "p50": float(p50),
            "p95": float(p95),
            "p99": float(p99),
            "max": float(d.max()),
            "top": [{
                "t": int(t[i + 1]),
                "prev": float(prev[i, k]),
                "cur": float(cur[i, k]),
                "next": float(nxt[i, k]),
                "dev": float(d[i]),
                "sign": int(sign[i, k]),
            } for i in order],
            "flat_n": int(f.sum()),
            "flat_max": float(d[f].max()) if f.any() else None,
        })
    return result


def _self_test():
    def rejects(t, y):
        try:
            pulse_stats(t, y)
        except ValueError:
            return True
        return False

    t = np.arange(100, 109)
    zero = np.zeros(9)
    ramp = np.arange(9) * 10.0
    pos = np.full(9, 50.0)
    pos[4] = 90.0
    neg = np.full(9, 50.0)
    neg[4] = 20.0
    r = pulse_stats(t, np.stack([zero, ramp, -ramp, pos, neg], axis=1))
    json.dumps(r, allow_nan=False)

    assert all(s["n"] == 7 and len(s["top"]) == 5 for s in r)
    assert all(s["max"] == 0 and s["n_nonzero"] == 0 for s in r[:3])
    assert r[0]["flat_max"] == 0 and r[0]["flat_n"] == 7
    assert r[1]["flat_max"] is None and r[1]["flat_n"] == 0
    for s, cur, dev, sg in ((r[3], 90, 40, 1), (r[4], 20, 30, -1)):
        assert s["top"][0] == {"t": 104, "prev": 50, "cur": cur,
                               "next": 50, "dev": dev, "sign": sg}
        assert s["max"] == s["flat_max"] == dev
        assert s["n_nonzero"] == 1 and s["p50"] == 0

    assert rejects([0, 1, 3], np.zeros((3, 1)))  # 欠番
    for bad in (np.nan, np.inf, -np.inf):        # 非有限
        assert rejects([0, 1, 2], [[0.0], [bad], [0.0]])


if __name__ == "__main__":
    _self_test()
    print("ok")
