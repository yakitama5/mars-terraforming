"""Claude Code Opus 5.6 に分担した描画装置の照合。"""
import math
import re

MARKERS = ("Path tracing on:", "Denoising on:")
MARKER_RE = re.compile(r"Path tracing on:|Denoising on:|\bType: (?:OpenImageDenoise|OptiX)\b")
SHOT_RE = re.compile(r"SHOT (?:frames )?(-?[0-9]+) ([0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)")


def collect(lines, expected, gpu):
    if not isinstance(gpu, str) or not gpu.strip():
        raise ValueError("GPU名が空")
    expected = list(expected)
    if any(type(f) is not int for f in expected) or len(set(expected)) != len(expected):
        raise ValueError("予定フレームが不正または重複")
    # "M3" が "M3 Max" に一致しないよう、名前と (Metal) の間は括弧書きだけ許す
    device = re.compile(r"[\w .-]*(?<!\w)" + re.escape(gpu.strip())
                        + r"(?!\w)(?:\s*\([^()]*\))*?\s*\(Metal\)(?!\s*[,+&/])")
    result, proof = [], {}
    for number, line in enumerate(lines, 1):
        if not isinstance(line, str):
            raise ValueError(f"{number}行目: 文字列ではない")
        if re.match(r"SHOT\b", line):
            shot = SHOT_RE.fullmatch(line.rstrip())
            if not shot:
                raise ValueError(f"{number}行目: 終端の形式が不正")
            frame, seconds = int(shot[1]), float(shot[2])
            if not math.isfinite(seconds) or seconds <= 0:
                raise ValueError(f"{number}行目: 秒数が不正")
            if len(result) >= len(expected) or frame != expected[len(result)]:
                raise ValueError(f"{number}行目: 予定外のフレーム {frame}")
            if len(proof) != 3:
                raise ValueError(f"{number}行目: フレーム {frame} の証拠不足")
            result.append({"frame": frame, "seconds": seconds,
                           "lines": [proof[0], proof[1], proof[2], number]})
            proof = {}
            continue
        hits = list(MARKER_RE.finditer(line))
        if not hits:
            continue
        if len(hits) > 1:
            raise ValueError(f"{number}行目: 1行に複数の証拠が混在")
        text = hits[0][0]
        if text in MARKERS:
            if not device.match(line, hits[0].end()):
                raise ValueError(f"{number}行目: 別デバイス")
            kind = MARKERS.index(text)
        elif text.endswith("OptiX"):
            raise ValueError(f"{number}行目: 別のデノイズ方式")
        else:
            kind = 2
        proof.setdefault(kind, number)  # 重複時は最初の行番号を残す
    if proof:
        raise ValueError("末尾に未確定の証拠")
    if len(result) != len(expected):
        raise ValueError("枚数が予定と不一致")
    return result


def self_test():
    gpu = "Apple M3"
    p = "x | Path tracing on: Apple M3 (GPU - 10 cores) (Metal)\n"
    d = "x | Denoising on: Apple M3 (Metal)"
    t = "  Type: OpenImageDenoise"
    a, b = "SHOT 1 4.5\n", "SHOT frames 2 0.25"
    good = collect(iter([p, "noise", d, p, t, a, t, d, p, b]), [1, 2], gpu)
    want = [{"frame": 1, "seconds": 4.5, "lines": [1, 3, 5, 6]},
            {"frame": 2, "seconds": 0.25, "lines": [9, 8, 7, 10]}]
    if good != want:
        raise AssertionError(good)
    bad = [([p, d, a], [1]), ([p, t, a], [1]), ([d, t, a], [1]),
           ([p, d, t, a, b], [1, 2]), ([p, d, t, a, p], [1]),
           ([p, d, t, a], [1, 2]), ([p, d, t, b], [1]), ([p, d, t, a], []),
           ([p, d, t, a] * 2, [1, 1]), ([p, d, t, a] * 2, [1, 2]),
           ([p + d, t, a], [1]), ([p, d, t, "Type: OptiX", a], [1]),
           ([p, d.replace("M3", "M3 Max"), t, a], [1]),
           ([p.replace("(Metal)", "(CPU)"), d, t, a], [1]),
           ([p, d, "Path tracing on: CPU (CPU)", t, a], [1])]
    bad += [([p, d, t, "SHOT 1 " + s], [1]) for s in ("0", "-1", "nan", "inf", "1e999", "")]
    for lines, expected in bad:
        try:
            collect(iter(lines), expected, gpu)
        except ValueError:
            continue
        raise AssertionError((lines, expected))


if __name__ == "__main__":
    self_test()
