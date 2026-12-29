import cv2
import numpy as np


def hot_patch(bgr):
    """uint8 BGR画像1枚のハイライト潰れを診断し、Pythonスカラーの辞書を返す。

    誤検出と限界:
    - 白い紙・壁、白背景、文字、UIなど、正常な白も「白飛び」に数える。
    - 1chだけの飽和や、250未満に圧縮・減光された白飛びは検出できない。
    - 暖色は固定閾値なので、肌・木材・夕景も該当し、露出やWBにも左右される。
    - 画素値だけでは元の階調の有無は分からない。結果は目安であり断定ではない。
    """
    if not isinstance(bgr, np.ndarray):
        raise TypeError("bgr は numpy.ndarray が必要です")
    if bgr.dtype != np.uint8:
        raise TypeError("bgr の dtype は uint8 が必要です")
    if bgr.ndim != 3 or bgr.shape[2] != 3:
        raise ValueError("bgr の形は (H, W, 3) が必要です")
    if bgr.size == 0:
        raise ValueError("空の画像は扱えません")

    b, g, r = (bgr[:, :, i].astype(np.int16) for i in range(3))  # 減算の桁あふれ防止
    white = (b >= 250) & (g >= 250) & (r >= 250)
    warm = (r >= 200) & (r - g >= 9) & (g - b >= 6)
    total = white.size
    out = {"white": float(white.sum() / total), "warm": float(warm.sum() / total),
           "largest": 0.0, "core_px": 0, "rim": 0.0}

    if not out["white"]:
        return out
    mask = np.ascontiguousarray(white, dtype=np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n < 2:  # 背景ラベルのみ
        return out
    # 同面積なら最初のラベルを採用する。細い線でつながった別々の白も1領域になる。
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    region = (labels == k).astype(np.uint8)
    out["largest"] = float(stats[k, cv2.CC_STAT_AREA] / total)

    # 枠外を黒とするため1px余白を付ける。中心画素基準なので辺は 2d-1(偶数辺は1px過小)。
    # 領域内の小さな黒点(ノイズ等)でも core_px は大きく下がる。
    padded = cv2.copyMakeBorder(region, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    dist = cv2.distanceTransform(padded, cv2.DIST_C, 3)
    out["core_px"] = 2 * int(round(float(dist.max()))) - 1

    # 7x7膨張との差分が外側3px(L∞)。領域内の穴の縁や、近くの別の白領域も分母に含む。
    grown = cv2.dilate(region, np.ones((7, 7), np.uint8))
    ring = (grown > 0) & (region == 0)
    count = int(ring.sum())
    if count:
        out["rim"] = float((warm & ring).sum() / count)
    return out


if __name__ == "__main__":
    WARM = (180, 200, 220)  # B, G, R

    def check(img, *expected):
        res = hot_patch(img)
        assert list(res) == ["white", "warm", "largest", "core_px", "rim"]
        assert all(type(v) in (int, float) for v in res.values())
        assert np.allclose(list(res.values()), expected), (res, expected)

    def canvas(h, w, color=(0, 0, 0)):
        return np.full((h, w, 3), color, np.uint8)

    check(canvas(9, 9, (255, 255, 255)), 1, 0, 1, 9, 0)  # 全面白: 外周なし
    check(canvas(9, 9), 0, 0, 0, 0, 0)                   # 全面黒

    img = canvas(12, 12, WARM)                           # 端接触: 枠外は分母に入らない
    img[:4, :6] = 255
    check(img, 24 / 144, 120 / 144, 24 / 144, 3, 1)      # 偶数辺4は3になる

    img = canvas(20, 20)                                 # 複数領域: 斜め接触は同一領域
    img[2:5, 2:5] = img[5:8, 5:8] = 255
    img[14:18, 14:18] = 255
    check(img, 34 / 400, 0, 18 / 400, 3, 0)

    img = canvas(20, 20)                                 # 暖色の枠に囲まれた白
    img[4:15, 4:15] = WARM
    img[7:12, 7:12] = 255
    check(img, 25 / 400, 96 / 400, 25 / 400, 5, 1)

    img = canvas(15, 15)                                 # 幅1pxの白枠、内側だけ暖色
    img[3:12, 3:12] = 255
    img[4:11, 4:11] = WARM
    check(img, 32 / 225, 49 / 225, 32 / 225, 1, 48 / 192)

    for bad, err in [(None, TypeError), (np.zeros((4, 4, 3), np.float32), TypeError),
                     (np.zeros((4, 4), np.uint8), ValueError),
                     (np.zeros((4, 4, 4), np.uint8), ValueError),
                     (np.zeros((0, 4, 3), np.uint8), ValueError)]:
        try:
            hot_patch(bad)
        except err:
            continue
        raise AssertionError("異常入力が拒否されませんでした")
    print("自己テスト: すべて成功")
