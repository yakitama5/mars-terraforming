"""2コマ・3コマ周期フリッカの検出 (Python 3 / numpy のみ)

テスト実行: python3 flicker.py
カメラや画面内容の影響があるため、検出された周期と位置は画像と照合する。
"""
import json
import math
import tracemalloc
import unittest

import numpy as np

_N = 12                 # 窓の長さ(周期2と周期3の公倍数)
_TILE_PIXELS = 1 << 17  # 1タイルの最大画素数(一時メモリは約160B/画素、20MiB台の想定)
_BINS_PER_LEVEL = 64    # 振幅ヒストグラムの分解能(1/64レベル)
_BINS = 256 * _BINS_PER_LEVEL


def _build_kernel():
    """12フレームに左から掛ける 12x12 行列を作る。

    行0    : 周期2 cos の回帰係数
    行1-2  : 周期3 cos, sin の回帰係数
    行3    : 周期2だけが説明する成分の正規直交基底
    行4-5  : 周期3だけが説明する成分の正規直交基底
    行6-11 : 全モデルの残差空間の正規直交基底
    """
    t = np.arange(_N, dtype=np.float64)
    u = (t - t.mean()) / t.max()
    poly = np.stack([np.ones(_N), u, u * u], axis=1)
    c2 = np.cos(np.pi * t)[:, None]
    w = 2.0 * np.pi * t / 3.0
    c3 = np.stack([np.cos(w), np.sin(w)], axis=1)
    x = np.hstack([poly, c2, c3])

    def unique_basis(target, others):
        # 他の説明変数で表せる分を除き、target固有の空間を直交化する
        q, _ = np.linalg.qr(others)
        return np.linalg.qr(target - q @ (q.T @ target))[0]

    coef = np.linalg.pinv(x)[3:6]
    u2 = unique_basis(c2, np.hstack([poly, c3]))
    u3 = unique_basis(c3, np.hstack([poly, c2]))
    q_full, _ = np.linalg.qr(x, mode="complete")
    return np.vstack([coef, u2.T, u3.T, q_full[:, 6:].T]).astype(np.float32)


_KERNEL = _build_kernel()


def _p95(hist, n):
    """ヒストグラムから95%点を求める(ビン中央値、量子化誤差は約1/128レベル)。"""
    if n == 0:
        return 0.0
    k = int(np.searchsorted(np.cumsum(hist), math.ceil(0.95 * n)))
    return (k + 0.5) / _BINS_PER_LEVEL


def flicker(sequence, roi=None, *, min_amplitude=1.5, min_share=0.76):
    """画素ごとの2コマ・3コマ周期の点滅を検出する。入力は変更しない。

    sequence      : uint8 / float32 の ndarray (T,H,W)、T>=13、値域 0..255
    roi           : 有効画素を示す bool の ndarray (H,W)。None なら全画素
    min_amplitude : 振幅の下限(レベル)。周期2では山谷差の半分、
                    周期3では正弦波の振幅
    min_share     : 寄与率の下限 (0,1)

    寄与率 = D / (D + RSS)
      D   : その周期を加えることで減る残差エネルギー
      RSS : 二次傾向と両周期をすべて除いた後の残差エネルギー
    もう一方の周期を分母から外すので、二周期が同時にあっても両方検出できる。
    動きなどモデル外の変化は RSS を増やし、寄与率を下げる。
    ただし、細かい縞の移動で画素値が実際に2・3コマ周期になる場合は検出される。

    戻り値は json.dumps 可能な dict。各周期の worst は画素数が最大の窓で、
    同数なら振幅95%点が大きい窓。検出がなければ None。
    centroid は画像全体座標の [y, x]、end は窓の最終フレーム(その番号を含む)。
    """
    # ---- 入力検査 ----
    if not isinstance(sequence, np.ndarray):
        raise TypeError("sequence は numpy.ndarray にしてください")
    if sequence.dtype != np.uint8 and sequence.dtype != np.float32:
        raise TypeError("sequence の dtype は uint8 か float32 にしてください")
    if sequence.ndim != 3:
        raise ValueError("sequence の形は (T,H,W) にしてください")
    frames, height, width = sequence.shape
    if frames < 13 or height < 1 or width < 1:
        raise ValueError("T>=13、H>=1、W>=1 が必要です")
    if roi is not None:
        if not isinstance(roi, np.ndarray) or roi.dtype != np.bool_:
            raise TypeError("roi は bool の numpy.ndarray にしてください")
        if roi.shape != (height, width):
            raise ValueError("roi の形は (H,W) にしてください")
    min_amplitude = float(min_amplitude)
    min_share = float(min_share)
    if not (math.isfinite(min_amplitude) and min_amplitude > 0):
        raise ValueError("min_amplitude は正の有限値にしてください")
    if not 0.0 < min_share < 1.0:
        raise ValueError("min_share は 0 より大きく 1 より小さくしてください")

    valid = height * width if roi is None else int(np.count_nonzero(roi))
    if valid == 0:
        raise ValueError("roi に有効画素がありません")

    # ---- タイル分割 ----
    tile_w = min(width, _TILE_PIXELS)
    tile_h = max(1, _TILE_PIXELS // tile_w)
    is_float = sequence.dtype == np.float32
    amp_limit = min_amplitude - 1e-3  # float32 の丸めで境界値を落とさないため
    windows = {2: [], 3: []}

    for start in range(frames - _N + 1):
        # 集計値だけを保持し、画面全体の中間配列は作らない
        hist = {p: np.zeros(_BINS, dtype=np.int64) for p in (2, 3)}
        count = {2: 0, 3: 0}
        sum_y = {2: 0, 3: 0}
        sum_x = {2: 0, 3: 0}

        for y0 in range(0, height, tile_h):
            y1 = min(height, y0 + tile_h)
            for x0 in range(0, width, tile_w):
                x1 = min(width, x0 + tile_w)
                mask = None
                if roi is not None:
                    mask = roi[y0:y1, x0:x1].reshape(-1)
                    if not mask.any():
                        continue

                block = np.array(
                    sequence[start:start + _N, y0:y1, x0:x1],
                    dtype=np.float32, order="C",
                ).reshape(_N, -1)
                if mask is not None:
                    block[:, ~mask] = 0.0  # 無効画素の NaN なども無害化する

                if is_float:
                    # 2窓目以降は、新しく入ったフレームだけ検査すればよい
                    fresh = block if start == 0 else block[-1:]
                    if not (fresh.min() >= 0.0 and fresh.max() <= 255.0):
                        raise ValueError("有効画素に 0..255 外か非有限の値があります")

                block -= block.mean(axis=0)  # 桁落ちを抑える
                r = _KERNEL @ block
                del block

                rss = np.einsum("ij,ij->j", r[6:], r[6:])
                for period in (2, 3):
                    if period == 2:
                        amp = np.abs(r[0])
                        gain = r[3] * r[3]
                    else:
                        amp = np.hypot(r[1], r[2])
                        gain = r[4] * r[4] + r[5] * r[5]

                    # gain/(gain+rss) >= min_share をゼロ除算なしで判定する
                    hit = gain >= min_share * (gain + rss)
                    hit &= amp >= amp_limit
                    if mask is not None:
                        hit &= mask
                    n = int(np.count_nonzero(hit))
                    if n == 0:
                        continue

                    count[period] += n
                    bins = (amp[hit] * _BINS_PER_LEVEL).astype(np.intp)
                    np.minimum(bins, _BINS - 1, out=bins)
                    hist[period] += np.bincount(bins, minlength=_BINS)

                    # 行・列ごとの個数から重心用の座標和を求める
                    hit2d = hit.reshape(y1 - y0, x1 - x0)
                    rows = np.count_nonzero(hit2d, axis=1)
                    cols = np.count_nonzero(hit2d, axis=0)
                    sum_y[period] += int(rows @ np.arange(y0, y1))
                    sum_x[period] += int(cols @ np.arange(x0, x1))

        for period in (2, 3):
            n = count[period]
            windows[period].append({
                "start": start,
                "end": start + _N - 1,
                "pixels": n,
                "ratio": n / valid,
                "amplitude_p95": _p95(hist[period], n),
                "centroid": [sum_y[period] / n, sum_x[period] / n] if n else None,
            })

    # ---- 最悪の窓を選ぶ ----
    result = {
        "shape": [int(frames), int(height), int(width)],
        "window": _N,
        "valid_pixels": valid,
        "min_amplitude": min_amplitude,
        "min_share": min_share,
    }
    for period in (2, 3):
        worst = max(windows[period],
                    key=lambda m: (m["pixels"], m["amplitude_p95"]))
        detected = worst["pixels"] > 0
        result[f"period{period}"] = {
            "detected": detected,
            "worst": dict(worst) if detected else None,
            "windows": windows[period],
        }
    return result


# ---------------------------------------------------------------- テスト
def _expand(signal, h=16, w=20):
    """時間信号を全画素共通の float32 連番にする。"""
    s = np.asarray(signal, dtype=np.float32)[:, None, None]
    return np.repeat(np.repeat(s, h, axis=1), w, axis=2)


class FlickerTest(unittest.TestCase):
    def assert_clean(self, result):
        for key in ("period2", "period3"):
            self.assertFalse(result[key]["detected"])
            self.assertIsNone(result[key]["worst"])
            self.assertTrue(all(m["pixels"] == 0 for m in result[key]["windows"]))
        json.dumps(result, allow_nan=False)

    def test_単色(self):
        for value in (0, 128, 255):
            self.assert_clean(flicker(np.full((13, 9, 11), value, np.uint8)))

    def test_多項式変化(self):
        t = np.arange(20)
        seq = _expand(50 + 3 * t + 0.4 * t ** 2)
        self.assert_clean(flicker(seq))
        self.assert_clean(flicker(np.rint(seq).astype(np.uint8)))

    def test_全体の動き(self):
        t = np.arange(20)[:, None, None]
        x = np.arange(96)[None, None, :]
        wave = 128 + 60 * np.sin(2 * np.pi * (x - t) / 48)
        edge = np.where(x < 30 + t, 200, 40)
        for moving in (wave, edge):
            seq = np.repeat(moving, 8, axis=1).astype(np.float32)
            self.assert_clean(flicker(seq))

    def test_一部の矩形で反転する硬い縞(self):
        # 矩形はタイル境界をまたぐ。縞の空間平均は時間変化しない
        seq = np.full((13, 400, 400), 100, np.uint8)
        stripe = np.where((np.arange(50, 150) // 2) % 2 == 0, 20, -20)
        for t in range(13):
            seq[t, 300:360, 50:150] = 100 + stripe * (1 if t % 2 == 0 else -1)
        before = seq.copy()
        result = flicker(seq)
        worst = result["period2"]["worst"]
        self.assertEqual(worst["pixels"], 6000)
        self.assertAlmostEqual(worst["ratio"], 6000 / 160000)
        self.assertAlmostEqual(worst["amplitude_p95"], 20, delta=0.02)
        self.assertAlmostEqual(worst["centroid"][0], 329.5)
        self.assertAlmostEqual(worst["centroid"][1], 99.5)
        self.assertFalse(result["period3"]["detected"])
        np.testing.assert_array_equal(seq, before)  # 入力は不変

    def test_二周期同時(self):
        t = np.arange(18)
        result = flicker(_expand(
            100 + t + 8 * np.cos(np.pi * t) + 6 * np.sin(2 * np.pi * t / 3)))
        for key, amp in (("period2", 8), ("period3", 6)):
            self.assertEqual(result[key]["worst"]["ratio"], 1.0)
            self.assertAlmostEqual(
                result[key]["worst"]["amplitude_p95"], amp, delta=0.02)
        json.dumps(result, allow_nan=False)

    def test_3周期(self):
        # 3コマに1回だけ30レベル明るい信号の正弦波振幅は 30*2/3=20
        t = np.arange(15)
        result = flicker(_expand(np.where(t % 3 == 0, 130, 100)))
        self.assertFalse(result["period2"]["detected"])
        self.assertEqual(result["period3"]["worst"]["ratio"], 1.0)
        self.assertAlmostEqual(
            result["period3"]["worst"]["amplitude_p95"], 20, delta=0.02)

    def test_小振幅と引数(self):
        t = np.arange(14)
        seq = _expand(100 + np.cos(np.pi * t))
        self.assert_clean(flicker(seq))
        self.assertTrue(flicker(seq, min_amplitude=0.5)["period2"]["detected"])

    def test_最悪の窓(self):
        t = np.arange(20)
        result = flicker(_expand(100 + np.where(t >= 8, 10 * np.cos(np.pi * t), 0)))
        self.assertEqual(len(result["period2"]["windows"]), 9)
        self.assertEqual(result["period2"]["worst"]["start"], 8)
        self.assertEqual(result["period2"]["worst"]["end"], 19)

    def test_roi(self):
        t = np.arange(13)
        seq = _expand(100 + 10 * np.cos(np.pi * t))
        roi = np.zeros((16, 20), dtype=bool)
        roi[4:8, 5:15] = True
        seq[:, ~roi] = np.nan  # ROI外の異常値は無視される
        result = flicker(seq, roi)
        self.assertEqual(result["valid_pixels"], 40)
        self.assertEqual(result["period2"]["worst"]["pixels"], 40)
        self.assertEqual(result["period2"]["worst"]["ratio"], 1.0)

    def test_一時メモリ(self):
        seq = np.full((13, 1080, 1920), 100, np.uint8)
        seq[::2] = 120
        tracemalloc.start()
        try:
            flicker(seq)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 80 * 1024 * 1024)

    def test_不正形(self):
        ok = np.zeros((13, 4, 5), np.uint8)
        for bad in (np.zeros((12, 4, 5), np.uint8),
                    np.zeros((13, 4), np.uint8),
                    np.zeros((13, 0, 5), np.uint8)):
            with self.assertRaises(ValueError):
                flicker(bad)
        for bad in (ok.tolist(), ok.astype(np.float64), ok.astype(np.int16)):
            with self.assertRaises(TypeError):
                flicker(bad)
        for value in (np.nan, np.inf, -1.0, 256.0):
            seq = ok.astype(np.float32)
            seq[12, 1, 1] = value  # 最終フレームだけの異常も検査する
            with self.assertRaises(ValueError):
                flicker(seq)
        with self.assertRaises(ValueError):
            flicker(ok, np.ones((5, 4), dtype=bool))
        with self.assertRaises(ValueError):
            flicker(ok, np.zeros((4, 5), dtype=bool))
        with self.assertRaises(TypeError):
            flicker(ok, np.ones((4, 5), np.uint8))
        for kwargs in ({"min_amplitude": 0}, {"min_amplitude": np.nan},
                       {"min_share": 0}, {"min_share": 1}):
            with self.assertRaises(ValueError):
                flicker(ok, **kwargs)


if __name__ == "__main__":
    unittest.main()
