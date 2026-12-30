"""定型送話の音声配置と効果音ダッキング(48 kHz 専用、時刻は0始まりの絶対標本)。"""
import numpy as np

FRAME = 1600  # 30 fps, 48 kHz
WORDS = ("five", "four", "three", "two", "one", "ignition")
CUTS = ((0.0, .633), (1.305, 1.878), (2.619, 3.183),
        (4.081, 4.536), (5.339, 5.835), (6.451, 7.0))
ACCENTS = (6720, 6720, 7680, 4320, 5280, 5760)
TARGET_DB = (-20.2, -20.0, -19.7, -19.3, -18.8, -18.55)
PRE, POST = 5952, 7296  # 124 ms, 152 ms


def _db(x):
    return float(20 * np.log10(max(float(x), 1e-12)))


def _rms(x):
    return np.sqrt(np.mean(np.square(x, dtype=np.float64)))


def _ramp(n):
    """0から1未満へ向かう sin² 曲線。"""
    return np.sin(np.linspace(0, np.pi / 2, n, endpoint=False)) ** 2


def _fade(x):
    """両端だけを処理(先頭2 ms sin²、末尾20 ms cos²)。"""
    y = np.array(x, dtype=np.float64)
    y[:96] *= _ramp(96)
    y[-960:] *= _ramp(960)[::-1]
    return y


def _band_noise(n, seed, rate):
    """決定的な 490〜2780 Hz の帯域雑音。"""
    spec = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    freq = np.fft.rfftfreq(n, 1 / rate)
    spec[(freq < 490) | (freq > 2780)] = 0
    return np.fft.irfft(spec, n)


def _burst(n, seed, rate, decay):
    """接点音・スケルチ用。ピークは -24 dBFS。"""
    y = _band_noise(n, seed, rate) * np.exp(-np.linspace(0, decay, n))
    edge = min(96, n // 4)
    y[:edge] *= _ramp(edge)
    y[-edge:] *= _ramp(edge)[::-1]
    return y * (10 ** (-24 / 20) / np.max(np.abs(y)))


def arrange(filtered, calls, *, rate=48000):
    source = np.asarray(filtered, dtype=np.float32)
    if rate != 48000:
        raise ValueError("rate must be 48000")
    if source.ndim != 1 or len(source) < 7 * rate or not np.isfinite(source).all():
        raise ValueError("filtered must be finite mono audio of at least 7 seconds")
    calls = [int(c) for c in calls]
    if len(calls) != 6 or any(b - a != 30 for a, b in zip(calls, calls[1:])):
        raise ValueError("calls must be six frame numbers spaced by 30")

    events, clips = [], []
    for i, (frame, (a, b)) in enumerate(zip(calls, CUTS)):
        clip = _fade(source[round(a * rate):round(b * rate)])
        level, peak = _db(_rms(clip)), _db(np.max(np.abs(clip)))
        if peak <= -120:
            raise ValueError(f"silent source segment: {WORDS[i]}")
        # ピークが -1 dBFS を超える場合のみ、目標RMSより下げる
        gain = min(TARGET_DB[i] - level, -1.0 - peak)
        clip *= 10 ** (gain / 20)
        head = (frame - 1) * FRAME
        start = head - ACCENTS[i] if i == 5 else head
        clips.append(clip)
        events.append({
            "word": WORDS[i], "G": frame,
            "start_sample": start, "end_sample": start + len(clip),
            "accent": start + ACCENTS[i], "gain_db": gain,
            "peak_db": _db(np.max(np.abs(clip))), "rms_db": _db(_rms(clip)),
        })

    gate_start = events[0]["start_sample"] - PRE
    if gate_start < 0:
        raise ValueError("first call leaves no room for the 124 ms pre-roll")
    size = events[-1]["end_sample"] + POST - gate_start
    voice = np.zeros(size, dtype=np.float64)
    for event, clip in zip(events, clips):
        offset = event["start_sample"] - gate_start
        voice[offset:offset + len(clip)] = clip

    carrier = _band_noise(size, 7306, rate)
    carrier = _fade(carrier * (10 ** (-45 / 20) / _rms(carrier)))
    effects = np.zeros(size, dtype=np.float64)
    last_end = size - POST
    # (位置, 長さ, seed, 減衰): 押下接点、開スケルチ、閉スケルチ、解放接点
    for pos, n, seed, decay in (
            (0, 288, 11, 5), (384, 1920, 12, 3),
            (last_end + 1440, 4800, 13, 1.5), (size - 384, 384, 14, 5)):
        effects[pos:pos + n] += _burst(n, seed, rate, decay)
        # スケルチ区間では搬送雑音を退避し、雑音の二重化を避ける
        duck_shape = np.ones(n)
        edge = min(96, n // 4)
        duck_shape[:edge] = _ramp(edge)
        duck_shape[-edge:] = _ramp(edge)[::-1]
        carrier[pos:pos + n] *= 1 - duck_shape

    return {
        "gate_start": int(gate_start),
        "voice": voice.astype(np.float32),
        "dispatch": (voice + carrier + effects).astype(np.float32),
        "events": events,
    }


def duck(bed, events, rate=48000):
    out = np.array(bed, dtype=np.float32, copy=True)
    if out.ndim != 2 or out.shape[1] != 2:
        raise ValueError("bed must have shape (n, 2)")
    five = events[0]["start_sample"]
    one = events[4]["start_sample"]
    ignition = events[5]["accent"]
    at = np.arange(len(out), dtype=np.float64)
    gain_db = np.zeros(len(out))
    # (開始, 終了, 変化量dB)
    for begin, end, delta in (
            (five - .22 * rate, five, -2.8),
            (one - .12 * rate, one + .08 * rate, -2.0),
            (ignition - .16 * rate, ignition, -1.0),
            (ignition + .28 * rate, ignition + .79 * rate, 5.8)):
        u = np.clip((at - begin) / (end - begin), 0, 1)
        gain_db += delta * np.sin(u * np.pi / 2) ** 2
    out *= (10 ** (gain_db / 20)).astype(np.float32)[:, None]
    return out
