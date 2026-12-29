"""Claude Code Opus 5.6 に分担した、往復光学流での動き補償差分。"""
import json
import math

import cv2
import numpy as np

Y_BGR = np.array([0.114, 0.587, 0.299], np.float32)


def _check(a, b):
    for im in (a, b):
        if not isinstance(im, np.ndarray) or im.dtype != np.uint8:
            raise TypeError("入力は uint8 の ndarray が必要です")
        if im.ndim != 3 or im.shape[2] != 3 or im.size == 0:
            raise ValueError("入力は空でない HxWx3 の BGR 画像が必要です")
    if a.shape != b.shape:
        raise ValueError(f"寸法が一致しません: {a.shape} != {b.shape}")


def _flow(p, q):
    return cv2.calcOpticalFlowFarneback(
        p, q, None, 0.5, 4, 21, 5, 7, 1.5, cv2.OPTFLOW_FARNEBACK_GAUSSIAN)


def _blur(x):
    return cv2.GaussianBlur(x, (5, 5), 0.9, borderType=cv2.BORDER_REFLECT_101)


def residual(a, b):
    """a 基準で b を動き補償し、残差・可視マスク・要約を返す。"""
    _check(a, b)
    h, w = a.shape[:2]
    ga, gb = (cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) for im in (a, b))
    fwd, bwd = _flow(ga, gb), _flow(gb, ga)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mx, my = xx + fwd[..., 0], yy + fwd[..., 1]

    # 境界外と、往復して元の位置に戻らない画素を除外
    back = cv2.remap(bwd, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    err2 = ((fwd + back) ** 2).sum(axis=2)
    mag2 = (fwd ** 2).sum(axis=2) + (back ** 2).sum(axis=2)
    eps = 0.05
    inside = (mx >= -eps) & (mx <= w - 1 + eps) & (my >= -eps) & (my <= h - 1 + eps)
    visible = inside & np.isfinite(err2) & (err2 <= 0.01 * mag2 + 0.5)
    if not visible.any():
        raise ValueError("有効画素がありません")

    warped = cv2.remap(b.astype(np.float32), mx, my, cv2.INTER_CUBIC,
                       borderMode=cv2.BORDER_REPLICATE)
    diff = np.clip(warped, 0, 255) - a.astype(np.float32)

    # マスク正規化ぼかし: 不可視画素の値を混入させない
    diff[~visible] = 0
    weight = np.maximum(_blur(visible.astype(np.float32)), 1e-6)
    diff = _blur(diff) / weight[..., None]
    diff[~visible] = 0

    signed = (diff @ Y_BGR).astype(np.float32)
    color = np.sqrt((diff ** 2).mean(axis=2)).astype(np.float32)
    s, c = signed[visible].astype(np.float64), color[visible].astype(np.float64)
    p50, p90, p99 = np.percentile(np.abs(s), [50, 90, 99])
    k = max(1, math.ceil(c.size * 0.05))
    summary = {
        "visible_ratio": float(visible.mean()),
        "abs_p50": float(p50),
        "abs_p90": float(p90),
        "abs_p99": float(p99),
        "signed_median": float(np.median(s)),
        "color_top5_mean": float(np.partition(c, c.size - k)[-k:].mean()),
    }
    if not all(math.isfinite(v) for v in summary.values()):
        raise ValueError("要約に非有限値が含まれます")
    return {"signed": signed, "color": color, "visible": visible, "summary": summary}


def _self_test():
    h, w = 160, 200
    noise = np.random.default_rng(7).normal(size=(h, w + 16, 3)).astype(np.float32)
    tex = cv2.GaussianBlur(noise, (0, 0), 2.0)
    big = (60 + 130 * (tex - tex.min()) / (tex.max() - tex.min())).astype(np.uint8)
    a = big[:, 8:8 + w].copy()
    recolored = (a.astype(np.int16) + np.array([40, 0, -15])).astype(np.uint8)
    cases = {"同一": a.copy(), "3px平行移動": big[:, 5:5 + w].copy(),
             "照度+20": a + np.uint8(20), "同明度別色": recolored}
    res = {}
    for name, b in cases.items():
        r = res[name] = residual(a, b)
        print(name, json.dumps(r["summary"], allow_nan=False))
        assert r["signed"].shape == r["color"].shape == r["visible"].shape == (h, w)
        assert r["signed"].dtype == r["color"].dtype == np.float32
        assert r["visible"].dtype == np.bool_
        assert not r["signed"][~r["visible"]].any() and not r["color"][~r["visible"]].any()
        assert r["summary"]["visible_ratio"] > 0.85
    same, move, light, hue = (r["summary"] for r in res.values())
    assert same["abs_p99"] < 0.5 and same["color_top5_mean"] < 0.5
    assert move["abs_p90"] < 3 and abs(move["signed_median"]) < 1
    assert res["3px平行移動"]["visible"][:, -1].mean() < 0.2
    assert abs(light["signed_median"] - 20) < 1 and abs(light["abs_p50"] - 20) < 1
    r = res["同明度別色"]
    assert abs(hue["signed_median"]) < 1 and hue["abs_p90"] < 3
    assert abs(float(np.median(r["color"][r["visible"]])) - 24.7) < 2
    print("OK")


if __name__ == "__main__":
    _self_test()
