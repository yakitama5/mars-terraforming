import json
import numpy as np

LUMA_BGR = np.array([0.0722, 0.7152, 0.2126], np.float32)  # BT.709係数、BGR順


def _check(before, after, scale):
    if isinstance(scale, bool) or not isinstance(scale, (int, np.integer)) or scale < 1:
        raise ValueError("scale は1以上の整数")
    if len(before) != 7 or len(after) != 7:
        raise ValueError("before, after は各7コマ")
    shape = getattr(before[0], "shape", ())
    for f in [*before, *after]:
        if not isinstance(f, np.ndarray) or f.dtype != np.uint8:
            raise ValueError("各コマは uint8 の ndarray")
        if f.shape != shape or f.ndim != 3 or f.shape[2] != 3 or f.size == 0:
            raise ValueError("各コマは同サイズの (H, W, 3)")


def _absdiff(a, b):
    return np.abs(a.astype(np.int16) - b.astype(np.int16))


def _peak(img, scale):
    """ブロック平均の最大値と左上座標。右端・下端の端数ブロックは実画素数で割る。"""
    h, w = img.shape
    ys, xs = np.arange(0, h, scale), np.arange(0, w, scale)
    total = np.add.reduceat(img, ys, axis=0, dtype=np.float64)
    total = np.add.reduceat(total, xs, axis=1)
    mean = total / np.outer(np.diff(np.append(ys, h)), np.diff(np.append(xs, w)))
    r, c = np.unravel_index(np.argmax(mean), mean.shape)
    value = float(mean[r, c])
    found = value > 0  # 変化ゼロなら座標は None
    return {"value": value, "x": int(xs[c]) if found else None,
            "y": int(ys[r]) if found else None}


def _measure(frames, scale):
    luma = [f.astype(np.float32) @ LUMA_BGR for f in frames]
    temporal = []
    for i in range(6):
        d = _absdiff(frames[i], frames[i + 1])
        temporal.append({"from": i, "to": i + 1, "mean_abs": float(d.mean()),
                         "p99_abs": float(np.percentile(d, 99)),
                         "max_block_luma_abs": _peak(np.abs(luma[i + 1] - luma[i]), scale)})
    out = {"temporal": temporal}
    per = {"dark": [], "bright": []}
    for t in range(1, 6):  # 両隣のあるコマだけが対象
        p, c, n = luma[t - 1:t + 2]
        dark = np.maximum(np.minimum(p, n) - c, 0)    # 前後の暗い方よりさらに暗い量
        bright = np.maximum(c - np.maximum(p, n), 0)  # 前後の明るい方よりさらに明るい量
        per["dark"].append({"frame": t, **_peak(dark, scale)})
        per["bright"].append({"frame": t, **_peak(bright, scale)})
    for name, rows in per.items():
        best = dict(max(rows, key=lambda r: r["value"]))
        if best["value"] == 0:
            best["frame"] = None
        out[name] = {"max": best, "per_frame": rows}
    return out


def splice(before, after, *, scale=16):
    """編集前後の7コマを実測する。値は0-255尺度、コマ番号は0始まり、逸脱量は常に正。"""
    _check(before, after, scale)
    h, w = before[0].shape[:2]
    same = [float(_absdiff(a, b).mean()) for a, b in zip(before, after)]
    return {"height": int(h), "width": int(w), "scale": int(scale), "center_frame": 3,
            "before": _measure(before, scale), "after": _measure(after, scale),
            "same_frame_mean_abs": same}


def _self_test():
    def seq(levels, h=37, w=53):
        return [np.full((h, w, 3), v, np.uint8) for v in levels]

    base = seq([100] * 7)
    for name, other, level in (("dark", "bright", 60), ("bright", "dark", 250)):
        cut = seq([100] * 7)
        cut[3][32:, 48:] = level  # 右下の5x5端数ブロックだけ、1コマだけ変化
        r = splice(base, cut)
        m, size = r["after"][name]["max"], abs(level - 100)
        assert (m["frame"], m["x"], m["y"]) == (3, 48, 32)
        assert abs(m["value"] - size) < 1e-3
        assert r["after"][other]["max"]["value"] == 0
        assert r["before"][name]["max"] == {"frame": None, "value": 0.0, "x": None, "y": None}
        expected = size * 25 / (37 * 53)
        assert abs(r["same_frame_mean_abs"][3] - expected) < 1e-9
        assert abs(r["after"]["temporal"][2]["mean_abs"] - expected) < 1e-9
        assert json.loads(json.dumps(r, allow_nan=False)) == r
    # 単調変化と段差は逸脱ゼロ、時間差分には現れる
    for levels in (range(10, 80, 10), range(80, 10, -10), [50] * 3 + [200] * 4):
        r = splice(base, seq(levels))["after"]
        assert r["dark"]["max"]["value"] == r["bright"]["max"]["value"] == 0
        assert max(t["p99_abs"] for t in r["temporal"]) >= 10
    # 0/255の極端値、scale未満の画像、BGR順
    r = splice(seq([0] * 7, 5, 3), seq([0, 0, 0, 255, 0, 0, 0], 5, 3))
    assert abs(r["after"]["bright"]["max"]["value"] - 255) < 1e-3
    assert r["after"]["temporal"][2]["p99_abs"] == r["same_frame_mean_abs"][3] == 255
    blue = seq([0] * 7)
    blue[3][..., 0] = 100
    assert abs(splice(base, blue)["after"]["bright"]["max"]["value"] - 7.22) < 1e-3


if __name__ == "__main__":
    _self_test()
    print("self-test OK")
