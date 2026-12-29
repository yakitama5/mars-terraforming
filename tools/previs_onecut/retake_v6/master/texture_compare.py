import json

import cv2
import numpy as np


def analyze(a, b, crop=None):
    """同一構図のRGB uint8画像 a, b (H,W,3) を比較し、JSON互換dictを返す。

    crop: None で全画像、または (x, y, w, h)。比較領域は16x16以上。
    差の符号はすべて b - a。値は0〜255スケール、飽和率は0〜1。
    MAEと95/99%誤差はRGB全チャンネル、SSIM・ローパス・エッジ・細部は輝度で計算。
    """
    for name, img in (("a", a), ("b", b)):
        if not isinstance(img, np.ndarray) or img.dtype != np.uint8:
            raise TypeError(f"{name} は uint8 の numpy 配列が必要です")
        if img.ndim != 3 or img.shape[2] != 3:
            raise ValueError(f"{name} の形状は (H, W, 3) が必要です")
    if a.shape != b.shape:
        raise ValueError(f"形状が一致しません: {a.shape} != {b.shape}")

    height, width = a.shape[:2]
    x, y, w, h = (0, 0, width, height) if crop is None else (int(v) for v in crop)
    if x < 0 or y < 0 or x + w > width or y + h > height:
        raise ValueError("crop が画像範囲外です")
    if w < 16 or h < 16:
        raise ValueError("比較領域は16x16以上が必要です")

    # crop後に計算するため、領域外の画素は結果に影響しない
    fa = a[y:y + h, x:x + w].astype(np.float64)
    fb = b[y:y + h, x:x + w].astype(np.float64)

    # ガンマ符号化値のままのRec.709輝度(フルレンジ)
    weights = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
    ya = fa @ weights
    yb = fb @ weights

    def blur(img, sigma, ksize=(0, 0)):
        return cv2.GaussianBlur(img, ksize, sigmaX=sigma, sigmaY=sigma,
                                borderType=cv2.BORDER_REFLECT_101)

    def ssim_mean(p, q):
        c1, c2 = (0.01 * 255.0) ** 2, (0.03 * 255.0) ** 2

        def g(img):
            # 境界補完の影響がない、窓が完全に収まる領域だけを使う
            return blur(img, 1.5, (11, 11))[5:-5, 5:-5]

        mp, mq = g(p), g(q)
        vp = np.maximum(g(p * p) - mp * mp, 0.0)
        vq = np.maximum(g(q * q) - mq * mq, 0.0)
        cov = g(p * q) - mp * mq
        num = (2.0 * mp * mq + c1) * (2.0 * cov + c2)
        den = (mp * mp + mq * mq + c1) * (vp + vq + c2)
        return float(np.mean(num / den))

    def edge_mean(img):
        gx = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=3,
                       borderType=cv2.BORDER_REFLECT_101)
        gy = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=3,
                       borderType=cv2.BORDER_REFLECT_101)
        return float(np.mean(np.hypot(gx, gy)))

    def detail_std(img):
        return float(np.std(img - blur(img, 1.0)))

    def clip_rate(img, value):
        # 1チャンネルでも value に達した画素の割合
        return float(np.mean(np.any(img == value, axis=2)))

    err = np.abs(fb - fa)
    p95, p99 = np.percentile(err, [95, 99])

    return {
        "region": {"x": x, "y": y, "width": w, "height": h},
        "mae": float(np.mean(err)),
        "abs_error_p95": float(p95),
        "abs_error_p99": float(p99),
        "mean_luma_diff": float(np.mean(yb) - np.mean(ya)),
        "saturation_rate_diff": {
            "high_255": clip_rate(fb, 255.0) - clip_rate(fa, 255.0),
            "low_0": clip_rate(fb, 0.0) - clip_rate(fa, 0.0),
        },
        "ssim_mean": ssim_mean(ya, yb),
        "lowpass_sigma2_mae": float(np.mean(np.abs(blur(yb, 2.0) - blur(ya, 2.0)))),
        "sobel_edge_mean": {"a": edge_mean(ya), "b": edge_mean(yb)},
        "detail_std": {"a": detail_std(ya), "b": detail_std(yb)},
    }


def _self_test():
    def close(p, q, tol=1e-6):
        return abs(p - q) <= tol

    rng = np.random.default_rng(0)
    base = rng.integers(40, 200, size=(48, 64, 3), dtype=np.uint8)

    # 1. 完全一致
    r = analyze(base, base.copy())
    json.dumps(r, allow_nan=False)
    assert r["mae"] == r["abs_error_p95"] == r["abs_error_p99"] == 0.0
    assert r["mean_luma_diff"] == 0.0
    assert r["saturation_rate_diff"] == {"high_255": 0.0, "low_0": 0.0}
    assert close(r["ssim_mean"], 1.0)
    assert r["lowpass_sigma2_mae"] == 0.0
    assert r["sobel_edge_mean"]["a"] == r["sobel_edge_mean"]["b"]
    assert r["detail_std"]["a"] == r["detail_std"]["b"]

    # 2. 一定値の明度変化 (+10、クリップなし)
    r = analyze(base, base + np.uint8(10))
    for key in ("mae", "abs_error_p95", "abs_error_p99",
                "mean_luma_diff", "lowpass_sigma2_mae"):
        assert close(r[key], 10.0), key
    assert r["saturation_rate_diff"] == {"high_255": 0.0, "low_0": 0.0}
    assert r["ssim_mean"] < 1.0
    assert close(r["sobel_edge_mean"]["a"], r["sobel_edge_mean"]["b"])
    assert close(r["detail_std"]["a"], r["detail_std"]["b"])

    # 3. 1画素のみに白点を追加
    flat = np.full((32, 32, 3), 100, dtype=np.uint8)
    dot = flat.copy()
    dot[16, 16] = 255
    r = analyze(flat, dot)
    expected = 155.0 / (32 * 32)
    assert close(r["mae"], expected)
    assert r["abs_error_p95"] == r["abs_error_p99"] == 0.0
    assert close(r["mean_luma_diff"], expected)
    assert close(r["saturation_rate_diff"]["high_255"], 1.0 / (32 * 32))
    assert r["saturation_rate_diff"]["low_0"] == 0.0
    assert r["ssim_mean"] < 1.0
    assert close(r["lowpass_sigma2_mae"], expected)
    assert r["sobel_edge_mean"]["b"] > r["sobel_edge_mean"]["a"]
    assert r["detail_std"]["b"] > r["detail_std"]["a"]

    # 4. 白点を含まない最小サイズのcropでは差が出ない
    r = analyze(flat, dot, crop=(0, 0, 16, 16))
    assert r["mae"] == 0.0 and close(r["ssim_mean"], 1.0)


if __name__ == "__main__":
    _self_test()
    print("self-test OK")
