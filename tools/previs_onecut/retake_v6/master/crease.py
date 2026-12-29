import json
import numpy as np


def crease(a):
    """緑チャンネル(uint8, 720x1280)の斜め線に沿った折れ目を計測する。"""
    a = np.asarray(a)
    if a.shape != (720, 1280) or a.dtype != np.uint8:
        raise ValueError("a は uint8 の 720x1280 配列が必要です")

    rows = []
    for y in range(260, 381, 10):
        x = int(round(318 + 0.81 * (y - 310)))
        # 上下2pxを含む縦5画素平均。p[12] が中心 x に対応
        p = a[y - 2:y + 3, x - 12:x + 13].astype(np.float64).mean(axis=0)
        c = 12

        left, right = p[c - 4], p[c + 4]
        diff = right - left

        # 両外側(8〜12px)の1pxあたり勾配を平均し、8px幅の自然変化量を推定
        slope_l = (p[c - 8] - p[c - 12]) / 4.0
        slope_r = (p[c + 12] - p[c + 8]) / 4.0
        natural = 8.0 * (slope_l + slope_r) / 2.0

        # x-3..x+3 の隣接画素差の最大絶対値(勾配は差し引かない生の値)
        step = np.abs(np.diff(p[c - 3:c + 4])).max()

        rows.append({
            "y": y,
            "x": x,
            "left": float(left),
            "right": float(right),
            "diff": float(diff),
            "natural": float(natural),
            "crease": float(diff - natural),
            "local_step_abs": float(step),
        })

    return {
        "rows": rows,
        "mean_diff": float(np.mean([r["diff"] for r in rows])),
        "mean_abs_crease": float(np.mean([abs(r["crease"]) for r in rows])),
        "mean_abs_local_step": float(np.mean([r["local_step_abs"] for r in rows])),
    }


def _self_test():
    # 黒画像: すべて0
    r = crease(np.zeros((720, 1280), np.uint8))
    assert len(r["rows"]) == 13
    assert r["mean_diff"] == r["mean_abs_crease"] == r["mean_abs_local_step"] == 0
    json.dumps(r)

    # 横ランプ(計測域で1px毎に+1): 差は8、段差は1、折れ量は0
    ramp = np.clip(np.arange(1280) - 200, 0, 255).astype(np.uint8)
    r = crease(np.tile(ramp, (720, 1)))
    assert np.isclose(r["mean_diff"], 8)
    assert np.isclose(r["mean_abs_crease"], 0)
    assert np.isclose(r["mean_abs_local_step"], 1)
    json.dumps(r)


if __name__ == "__main__":
    _self_test()
    print("ok")
