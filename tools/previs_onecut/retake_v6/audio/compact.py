"""小型再生系の低域減衰を近似する独自モデル。実機の測定値や再現ではない。"""
import numpy as np

FS = 48_000
NFFT = 65_536


def _design(cutoff):
    """双一次変換(プリワープ済み)による2次Butterworth HPFの利得と極。"""
    k = np.tan(np.pi * cutoff / FS)
    g = 1.0 / (1.0 + np.sqrt(2.0) * k + k * k)
    return g, g * complex(1.0 - k * k, np.sqrt(2.0) * k)


def compact_playback(x, cutoff=115.0):
    """float32 (N,2) -> float32 (N,)。初期状態ゼロ、因果的、2次HPFを2回。"""
    if not isinstance(x, np.ndarray) or x.dtype != np.float32:
        raise TypeError("x は numpy float32 配列であること")
    if x.ndim != 2 or x.shape[1] != 2:
        raise ValueError("x の shape は (N, 2) であること")
    if not FS <= len(x) <= 150 * FS:
        raise ValueError("長さは 1〜150 秒であること")
    if not 80.0 <= cutoff <= 250.0:
        raise ValueError("cutoff は 80〜250 Hz であること")
    g, p = _design(cutoff)
    size = int(np.ceil(40.0 / -np.log(abs(p))))  # 包絡が e^-40 になるまで
    q = (p ** np.arange(1, size + 1)).imag / p.imag  # 全極部の応答(閉形式)
    h = g * np.diff(np.concatenate(([0.0, 0.0], q)), n=2)
    spec = np.fft.rfft(h, NFFT) ** 2  # 2回通し、応答長は 2*size-1
    step = NFFT - 2 * size + 2  # 線形畳み込みとなり回り込まないブロック長
    n = len(x)
    y = np.zeros(n + NFFT)
    for s in range(0, n, step):  # ブロック単位の overlap-add
        mono = x[s:s + step].astype(np.float64).mean(axis=1)
        if not np.isfinite(mono).all():
            raise ValueError("x に NaN または無限大が含まれる")
        y[s:s + NFFT] += np.fft.irfft(np.fft.rfft(mono, NFFT) * spec, NFFT)
    return y[:n].astype(np.float32)


def _self_test(fc=115.0):
    n = 2 * FS
    g, p = _design(fc)

    def check(name, got, want, tol=1e-6):
        err = float(np.max(np.abs(np.asarray(got) - want)))
        assert err <= tol, f"{name}: 誤差 {err:.3g} > {tol:.3g}"
        print(f"OK {name}: 最大誤差 {err:.3g}")

    y = compact_playback(np.full((n, 2), 0.5, np.float32), fc)
    check("一定 先頭標本", y[0], 0.5 * g * g)
    check("一定 0.5秒以降", y[FS // 2:], 0.0)
    check("無音", compact_playback(np.zeros((n, 2), np.float32), fc), 0.0, 0.0)

    t = np.arange(n) / FS
    a = (0.5 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    check("逆相", compact_playback(np.stack((a, -a), axis=1), fc), 0.0, 0.0)

    for f in (40.0, 115.0, 1000.0):
        tone = (0.5 * np.sin(2 * np.pi * f * t)).astype(np.float32)
        y = compact_playback(np.stack((tone, tone), axis=1), fc)
        ref = np.exp(-2j * np.pi * f * t[FS:])  # 定常となる後半1秒で複素利得を測る
        gain = 4j * np.mean(y[FS:] * ref)
        z = np.exp(-2j * np.pi * f / FS)
        want = (g * (1 - z) ** 2 / ((1 - p * z) * (1 - np.conj(p) * z))) ** 2
        check(f"{f:g}Hz 振幅位相 ({20 * np.log10(abs(gain)):.3f} dB)", gain, want)
        if f == fc:
            check("遮断周波数の振幅 1/2", abs(gain), 0.5)

    x = np.zeros((n, 2), np.float32)
    x[-1] = 1.0
    y = compact_playback(x, fc)
    check("最後の1標本 以前への漏れ", y[:-1], 0.0, 1e-12)
    check("最後の1標本 応答", y[-1], g * g)


if __name__ == "__main__":
    _self_test()
