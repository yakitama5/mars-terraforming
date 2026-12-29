"""Claude Code Opus 5.6。発光する気体の暗点と、光跡の縦線。"""
import cv2
import numpy as np


def spot_contrast(gray, mask):
    """暗点(pit)と明るい縦筋(line)の強さを、マスク内かつ外枠2pxを除く画素で集計する。"""
    if not isinstance(gray, np.ndarray) or gray.dtype != np.uint8 or gray.ndim != 2:
        raise ValueError("gray は2次元の uint8 ndarray である必要があります")
    if not isinstance(mask, np.ndarray) or mask.dtype != np.bool_:
        raise ValueError("mask は bool の ndarray である必要があります")
    if mask.shape != gray.shape:
        raise ValueError("gray と mask の shape が一致しません")
    if gray.shape[0] < 5 or gray.shape[1] < 5:
        raise ValueError("画像は縦横とも5px以上必要です")

    # 外枠2pxを除いた有効画素（np.nonzero は行優先順）
    ys, xs = np.nonzero(mask[2:-2, 2:-2])
    if ys.size == 0:
        raise ValueError("縁から2px以上離れた True が mask にありません")
    ys = ys + 2
    xs = xs + 2

    src = np.ascontiguousarray(gray)
    g = src.astype(np.int16)  # uint8 差の溢れを防ぐ

    # 暗点: 5x5中央値 - 中心
    pit = np.maximum(cv2.medianBlur(src, 5).astype(np.int16) - g, 0)

    # 縦筋: 左右との差の小さい方を求め、上下1行を含む3行の最小値をとる
    side = np.zeros_like(g)
    side[:, 1:-1] = g[:, 1:-1] - np.maximum(g[:, :-2], g[:, 2:])
    line = np.zeros_like(g)
    line[1:-1] = np.minimum(np.minimum(side[:-2], side[1:-1]), side[2:])
    line = np.maximum(line, 0)

    def summarize(strength):
        values = strength[ys, xs]
        i = int(np.argmax(values))  # 同値なら行優先で最初の画素
        maximum = int(values[i])
        return {
            "maximum": maximum,
            "xy": [int(xs[i]), int(ys[i])] if maximum > 0 else None,
            "p995": float(np.percentile(values, 99.5)),
            "count": int(np.count_nonzero(values >= 24)),
        }

    return {"pit": summarize(pit), "line": summarize(line)}
