import math

RAMP = 0.33    # 第1補間の終了時刻[s]
LOW = 0.07     # 第1補間の到達加速度(gravity比)
LIMIT = 40.0   # 計算上限時刻[s]


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (6.0 * x - 15.0) + 10.0)


def hermite(x, s, y0, d0, y1, d1):
    """幅sの区間の3次Hermite補間 (0<=x<=1, dは時間微分)"""
    return ((1 + 2 * x) * (1 - x) ** 2 * y0 + x * (1 - x) ** 2 * s * d0
            + x * x * (3 - 2 * x) * y1 + x * x * (x - 1) * s * d1)


def reach(force, mass0, burn, gravity, target, *, stop=None, dt=1 / 2000):
    values = [force, mass0, burn, gravity, target, dt]
    if not all(map(math.isfinite, values)):
        raise ValueError("入力は有限値にしてください")
    if min(force, mass0, gravity) <= 0 or burn < 0 or not 0 < dt <= 0.01:
        raise ValueError("force, mass0, gravity>0, burn>=0, 0<dt<=0.01 が必要です")
    if mass0 - burn * LIMIT <= 0:
        raise ValueError("40秒間、質量が正である必要があります")
    if force / mass0 <= 1.08 * gravity or target <= 1.0:
        raise ValueError("force/mass0>1.08*gravity, target>1 が必要です")
    if stop is not None and not 0.05 <= stop <= 0.30:
        raise ValueError("stopは0.05~0.30mにしてください")

    low = LOW * gravity

    def free(t):
        return force / (mass0 - burn * t) - gravity

    def accel(t, T):
        if t >= T:
            return free(t)
        if t < RAMP:
            return low * smooth(t / RAMP)
        return low + (free(t) - low) * smooth((t - RAMP) / (T - RAMP))

    def march(t0, t1, h, v, T):
        """RK4で積分し、各刻みの(始点, 終点)を返す。区間端は刻みに一致"""
        n = max(1, math.ceil((t1 - t0) / dt))
        s = (t1 - t0) / n
        for i in range(n):
            ta, tb = t0 + i * s, t0 + (i + 1) * s
            am = accel(ta + s / 2, T)
            k1h, k1v = v, accel(ta, T)
            k2h, k2v = v + s / 2 * k1v, am
            k3h, k3v = v + s / 2 * k2v, am
            k4h, k4v = v + s * k3v, accel(tb, T)
            hb = h + s / 6 * (k1h + 2 * k2h + 2 * k3h + k4h)
            vb = v + s / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
            yield (ta, h, v), (tb, hb, vb)
            h, v = hb, vb

    def finish(t0, t1, h, v, T):
        for _, (_, h, v) in march(t0, t1, h, v, T):
            pass
        return h, v

    T = height = speed = peak = 0.0
    if stop is not None:
        h1, v1 = finish(0.0, RAMP, 0.0, 0.0, 2.0)  # この区間はTに依存しない
        lo, hi = RAMP, 2.0
        if not h1 < stop < finish(RAMP, hi, h1, v1, hi)[0]:
            raise ValueError("T<2秒の解がありません")
        for _ in range(50):
            mid = (lo + hi) / 2
            if finish(RAMP, mid, h1, v1, mid)[0] < stop:
                lo = mid
            else:
                hi = mid
        T = (lo + hi) / 2
        height, speed = finish(RAMP, T, h1, v1, T)
        # 余剰下向き力 = 質量 * (自由時の加速度 - 実際の加速度)
        for t0, t1 in ((0.0, RAMP), (RAMP, T)):
            n = max(1, math.ceil((t1 - t0) / dt))
            for i in range(n + 1):
                t = t0 + (t1 - t0) * i / n
                peak = max(peak, (mass0 - burn * t) * (free(t) - accel(t, T)))

    for (ta, ha, va), (tb, hb, vb) in march(T, LIMIT, height, speed, T):
        if hb >= target:
            s, lo, hi = tb - ta, 0.0, 1.0
            for _ in range(60):
                x = (lo + hi) / 2
                if hermite(x, s, ha, va, hb, vb) < target:
                    lo = x
                else:
                    hi = x
            x = (lo + hi) / 2
            return {"release_time": T, "release_height": height,
                    "reach_time": ta + x * s,
                    "speed": hermite(x, s, va, accel(ta, T), vb, accel(tb, T)),
                    "peak_load": peak}
    raise ValueError("40秒以内にtargetへ到達しません")


if __name__ == "__main__":
    # 試験1: stopなし・静質量 -> 等加速度運動の解析解
    F, M, G, H = 15000.0, 1000.0, 9.80665, 50.0
    a = F / M - G
    r = reach(F, M, 0.0, G, H)
    assert math.isclose(r["reach_time"], math.sqrt(2 * H / a), rel_tol=1e-9)
    assert math.isclose(r["speed"], math.sqrt(2 * a * H), rel_tol=1e-9)
    assert r["peak_load"] == 0.0
    print("解析解照合 OK", r)

    # 試験2: stopあり・質量減少 -> 刻み半分と照合
    p = reach(F, M, 5.0, G, H, stop=0.15)
    q = reach(F, M, 5.0, G, H, stop=0.15, dt=1 / 4000)
    for key in p:
        assert math.isclose(p[key], q[key], rel_tol=1e-6), (key, p[key], q[key])
    assert math.isclose(p["release_height"], 0.15, abs_tol=1e-9)
    print("刻み半分照合 OK", p)
