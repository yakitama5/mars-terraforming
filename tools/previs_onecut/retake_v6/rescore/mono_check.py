import math

import numpy as np


def mono_band(x, fs=48000, lo=20, hi=110):
    """帯域 lo<=f<hi の (モノラル化パワー比[dB], 左右の正規化相関係数) を返す。

    dBの基準は左右の帯域パワーの平均。正確な逆相は -inf。
    無音・片側0・標本不足・不正引数は ValueError。
    """
    for name, v in (("fs", fs), ("lo", lo), ("hi", hi)):
        if isinstance(v, (bool, np.bool_)) or not isinstance(
            v, (int, float, np.integer, np.floating)
        ):
            raise ValueError(f"{name} は実数で指定してください")
    try:
        fs, lo, hi = float(fs), float(lo), float(hi)
    except OverflowError:
        raise ValueError("fs, lo, hi が大きすぎます") from None
    if not all(map(math.isfinite, (fs, lo, hi))):
        raise ValueError("fs, lo, hi は有限値で指定してください")
    if not (fs > 0 and 0 <= lo < hi <= fs / 2):
        raise ValueError("fs > 0 かつ 0 <= lo < hi <= fs/2 が必要です")

    if not isinstance(x, np.ndarray) or x.ndim != 2 or x.shape[1] != 2:
        raise ValueError("x は形状 (N, 2) の配列が必要です")
    if not np.issubdtype(x.dtype, np.floating):
        raise ValueError("x は float 配列が必要です")

    # Hann主ローブ(4ビン幅)が帯域に収まり、DCの主ローブが帯域外になる長さを要求
    n = x.shape[0]
    if n == 0 or 4 * fs / n > hi - lo or (lo > 0 and 2 * fs / n > lo):
        raise ValueError("標本数が不足しています")

    with np.errstate(all="ignore"):
        y = np.array(x, dtype=np.float64)
        if not np.isfinite(y).all():
            raise ValueError("x に非有限値が含まれています")

        peak = np.max(np.abs(y), axis=0)
        if np.any(peak == 0):
            raise ValueError("無音のチャンネルがあります")
        common = np.max(peak)
        gain = peak / common

        window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)
        freq = np.arange(n // 2 + 1) * fs / n
        band = (freq >= lo) & (freq < hi)
        if not band.any():
            raise ValueError("帯域内に周波数ビンがありません")

        # 片側スペクトルの重み(DCとナイキストは対になるビンがない)
        weight = np.full(freq.size, 2.0)
        weight[0] = 1.0
        if n % 2 == 0:
            weight[-1] = 1.0

        # チャンネル別に正規化し、オーバーフローと桁落ちを防ぐ
        spec = np.fft.rfft((y / peak) * window[:, None], axis=0)
        power = weight[:, None] * (spec.real**2 + spec.imag**2)
        total = power.sum(axis=0)
        p = power[band].sum(axis=0)
        floor = (16 * np.finfo(np.float64).eps) ** 2 * total
        if np.any(p <= floor):
            raise ValueError("帯域内が無音のチャンネルがあります")

        # 時間領域で加算し、正確な逆相を厳密に0にする
        scaled = y / common
        mid = 0.5 * scaled[:, 0] + 0.5 * scaled[:, 1]
        m = np.fft.rfft(mid * window)[band]
        w = weight[band]
        p_mid = float(np.sum(w * (m.real**2 + m.imag**2)))
        p_ref = float(0.5 * np.sum(gain**2 * p))

        s = spec[band]
        cross = float(
            np.sum(
                w * (s[:, 0].real * s[:, 1].real + s[:, 0].imag * s[:, 1].imag)
            )
        )
        corr = cross / math.sqrt(float(p[0])) / math.sqrt(float(p[1]))

    # 理論上の範囲(比<=0 dB、|相関|<=1)からの丸め誤差によるはみ出しを抑える
    loss = -math.inf if p_mid == 0 else min(0.0, 10 * math.log10(p_mid / p_ref))
    return float(loss), float(max(-1.0, min(1.0, corr)))


if __name__ == "__main__":
    import warnings

    def check(name, x, db, corr):
        got = mono_band(x)
        ok = (
            all(type(v) is float for v in got)
            and (got[0] == db or abs(got[0] - db) < 1e-9)
            and abs(got[1] - corr) < 1e-9
        )
        if not ok:
            raise SystemExit(f"失敗: {name}: {got}, 期待値 {(db, corr)}")

    def check_error(name, x):
        try:
            got = mono_band(x)
        except ValueError:
            return
        raise SystemExit(f"失敗: {name}: ValueErrorにならず {got}")

    with warnings.catch_warnings():
        warnings.simplefilter("error")

        t = np.arange(48000) / 48000
        s = np.sin(2 * np.pi * 50 * t)
        c = np.cos(2 * np.pi * 50 * t)
        z = np.zeros_like(s)

        check("正相", np.column_stack((s, s)), 0.0, 1.0)
        check("逆相", np.column_stack((s, -s)), -math.inf, -1.0)
        check("直交", np.column_stack((s, c)), 10 * math.log10(0.5), 0.0)
        check("片側ゲイン2倍", np.column_stack((s, 2 * s)),
              10 * math.log10(0.9), 1.0)

        check_error("無音", np.column_stack((z, z)))
        check_error("片側無音", np.column_stack((s, z)))
        bad = np.column_stack((s, s))
        bad[100, 0] = np.nan
        check_error("NaN", bad)
        check_error("短すぎる入力", np.column_stack((s, s))[:64])

    import sys
    if len(sys.argv) == 1:
        print("モノ化の自己試験8件が合格")
    else:
        import hashlib
        import json
        import subprocess
        from pathlib import Path

        path = Path(sys.argv[1])
        with path.open("rb") as h:
            source = hashlib.file_digest(h, "sha256").hexdigest()
        pcm = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
            "-c:a", "pcm_f32le", "-f", "f32le", "-"])
        signal = np.frombuffer(pcm, dtype="<f4").reshape((-1,2))
        if signal.shape != (3456 * 1600, 2):
            raise ValueError("上映時計の48kHzステレオに合いません")
        checks = []
        # 着地に揺れの頭を含める。時刻は全編の1始まりのG。
        for label, g, count in [
            *[(f"足音{i}", k+360-3, 12) for i,k in enumerate((397,437,470,498,522,541),1)],
            ("点火", 2008, 69), ("離床", 2134, 60), ("上昇", 2194, 298), ("煙幕", 2492, 45)
        ]:
            x = signal[(g - 1) * 1600:(g - 1 + count) * 1600]
            loss, r = mono_band(x)
            checks.append(dict(event=label, start=g, count=count, mono_db=loss, correlation=r))
        print(json.dumps(dict(source=source, pcm=hashlib.sha256(pcm).hexdigest(),
                              low=20, high=110, windows=checks),
                         allow_nan=False, ensure_ascii=False, indent=2))
