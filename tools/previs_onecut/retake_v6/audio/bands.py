import numpy as np

FLOOR_DB = -180.0
BANDS = (("20-100", 20, 100), ("100-500", 100, 500), ("500-2500", 500, 2500),
         ("2500-10000", 2500, 10000), ("10000-nyquist", 10000, np.inf), ("full", 0, np.inf))


def band_audit(x, rate=48000, window=.125):
    """窓ごとの帯域別RMS絶対値(dBFS)。帯域は下端を含み上端を含まない。逆相でも相殺しない。"""
    x, step = np.asarray(x, dtype=np.float64), rate * window
    if x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
        raise ValueError("x は有限値の (時間, 2) 配列であること")
    if not (np.isfinite(step) and step >= 4):
        raise ValueError("窓長は4サンプル以上であること")
    rows = []
    for k in range(int(np.ceil(len(x) / step))):
        # 境界を毎回丸めるので、非整数窓長でも誤差が累積しない
        a, b = round(k * step), min(round((k + 1) * step), len(x))
        n = b - a
        if n < 4:
            continue
        w = np.hanning(n + 1)[:-1]  # 周期Hann
        p = np.abs(np.fft.rfft(x[a:b] * w[:, None], axis=0)) ** 2 / (n * np.sum(w ** 2))
        p[1:(n + 1) // 2] *= 2  # 片側化: DCとナイキストは倍にしない
        p, f = p.mean(axis=1), np.fft.rfftfreq(n, 1 / rate)  # chのパワー平均
        row = {"start_s": float(a / rate), "end_s": float(b / rate), "samples": int(n)}
        for name, lo, hi in BANDS:
            power = p[(f >= lo) & (f < hi)].sum()
            row[name] = float(max(FLOOR_DB, 10 * np.log10(max(power, 1e-30))))
        rows.append(row)
    return rows


if __name__ == "__main__":
    def tone(n, rate):
        s = .5 * np.sin(2 * np.pi * 64 * np.arange(n) / rate)
        return np.column_stack((s, -s))

    names = [b[0] for b in BANDS]
    silent = band_audit(np.zeros((48000, 2)))
    assert len(silent) == 8 and all(r[k] == FLOOR_DB for r in silent for k in names)
    assert all(type(v) in (int, float) for r in silent for v in r.values())
    for r in band_audit(tone(48000, 48000)):  # 左右逆相
        assert abs(r["full"] + 9.03) <= .01 and abs(r["20-100"] + 9.03) <= .01
    odd = band_audit(tone(45100, 44100), rate=44100)  # 窓長5512.5、端数1000
    assert len(odd) == 9 and sum(r["samples"] for r in odd) == 45100
    assert all(abs(r["full"] + 9.03) <= .01 for r in odd[:-1])
    assert len(band_audit(tone(44103, 44100), rate=44100)) == 8  # 端数3は破棄
    n = 96000
    fade = band_audit(tone(n, 48000) * (1 - np.arange(n) / n)[:, None])
    c = 1 - (np.arange(16) + .5) / 16  # 窓中央の振幅。0.02001はHann^2重みの分散
    want = 10 * np.log10(.125 * (c ** 2 + .02001 / 16 ** 2))
    assert np.allclose([r["full"] for r in fade], want, rtol=0, atol=.02)
    print("OK")
