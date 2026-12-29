"""小タイルの照り(広い反射)と点状反射を見分けるための数値プロファイル"""
import numpy as np

SHAPE = (9, 15)


def profile(tile):
    a = np.asarray(tile)
    # 整数・浮動小数のみ許可（複素数・真偽値・文字列などは拒否）
    if a.dtype.kind not in "iuf":
        raise ValueError("実数の数値配列が必要です")
    if a.shape != SHAPE:
        raise ValueError(f"形状は{SHAPE}が必要です: {a.shape}")
    a = a.astype(np.float64)
    if not np.isfinite(a).all():
        raise ValueError("非有限値が含まれています")
    if a.min() < 0 or a.max() > 255:
        raise ValueError("値は0〜255の範囲が必要です")

    cols = a.mean(axis=0)                       # 列ごとの平均(15個)
    bands = cols.reshape(5, 3).mean(axis=1)     # 横3画素ごとの5帯
    crest = max(0.0, float(bands[1:4].max() - max(bands[0], bands[4])))
    x = np.arange(SHAPE[1]) - (SHAPE[1] - 1) / 2  # 中心化した横座標
    slope = (x @ cols) / (x @ x)                # 最小二乗の傾き
    resid = cols - (cols.mean() + slope * x)    # 直線からの残差
    return {
        "bands": [float(v) for v in bands],
        "span": float(bands.max() - bands.min()),
        "crest": crest,
        "tilt": float(bands[4] - bands[0]),     # 右 - 左
        "rough": float(np.sqrt(np.mean(resid ** 2))),
        "tail": float(np.percentile(a, 99) - np.median(a)),
    }


if __name__ == "__main__":
    # 一定: 全指標が0
    p = profile(np.full(SHAPE, 100))
    assert np.allclose(p["bands"], 100)
    assert np.allclose([p[k] for k in ("span", "crest", "tilt", "rough", "tail")], 0)
    # 単調: 傾きのみで山なし
    ramp = np.tile(np.arange(15) * 10.0, (9, 1))
    p = profile(ramp)
    assert np.allclose(p["bands"], [10, 40, 70, 100, 130])
    assert np.allclose([p["span"], p["tilt"], p["tail"]], [120, 120, 70])
    assert np.allclose([p["crest"], p["rough"]], 0)
    # 反転: 帯の順序と傾きの符号が逆になる
    q = profile(ramp[:, ::-1])
    assert np.allclose(q["bands"], p["bands"][::-1]) and np.isclose(q["tilt"], -120)
    # 中央の白斑(3x3): 山と裾が立つ
    spot = np.full(SHAPE, 100, dtype=np.uint8)
    spot[3:6, 6:9] = 255
    p = profile(spot)
    assert np.allclose([p["crest"], p["tail"], p["tilt"]], [155 / 3, 155, 0])
    assert p["rough"] > 1
    # 不正入力: すべてValueError
    base = np.full(SHAPE, 100.0)
    bads = [np.zeros((15, 9)), base + 0j, base + 200, base - 101]
    for v in (np.nan, np.inf):
        b = base.copy()
        b[0, 0] = v
        bads.append(b)
    for b in bads:
        try:
            profile(b)
        except ValueError:
            continue
        raise AssertionError("不正入力が受理されました")
    print("自己試験 OK")
