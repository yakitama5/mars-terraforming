"""前後のコマは似るのに中央だけ局所的に輝度・色が跳ぶ箇所を探す検査モジュール。"""
import cv2
import numpy as np

T_SIG = 6.0       # 有意とみなす Lab 色差
T_EDGE = 45.0     # これを超える局所変動幅は急なエッジとして除外
MIN_REGION = 12   # これ未満の連結領域は雑音として捨てる
KERNEL = np.ones((5, 5), np.uint8)


def _check(frames):
    """型・形状・寸法を検査し、不正なら例外を送出する。"""
    for f in frames:
        if not isinstance(f, np.ndarray) or f.dtype != np.uint8:
            raise TypeError("入力は uint8 の numpy 配列に限ります")
        if f.ndim != 3 or f.shape[2] != 3 or min(f.shape[:2]) < 32:
            raise ValueError("入力は H×W×3 (各辺32画素以上) に限ります")
        if f.shape != frames[0].shape:
            raise ValueError("3枚のサイズが一致していません")


def _small_gray(f):
    """追跡を軽くするため半分の大きさの濃淡画像にする。"""
    h, w = f.shape[:2]
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    return cv2.resize(g, (w // 2, h // 2), interpolation=cv2.INTER_AREA)


def _outside(mid, ref):
    """近傍の最小〜最大の範囲からはみ出た符号付き差と、範囲の幅を返す。"""
    lo, hi = cv2.erode(ref, KERNEL), cv2.dilate(ref, KERNEL)
    return mid - np.clip(mid, lo, hi), (hi - lo).max(axis=2)


def _compare(mid, other, gray_mid, gray_other):
    """中央から other へ追跡し、残差・枠内マスク・変動幅を返す。"""
    h, w = mid.shape[:2]
    flow = cv2.calcOpticalFlowFarneback(
        gray_mid, gray_other, None, 0.5, 3, 15, 2, 5, 1.1, 0)
    sh, sw = gray_mid.shape
    flow = cv2.resize(flow, (w, h), interpolation=cv2.INTER_LINEAR)
    # 元の寸法に換算し、跳びの場所で暴れた動きは幅の1/8で頭打ちにする
    flow = np.clip(flow * np.float32([w / sw, h / sh]), -w / 8, w / 8)
    mx = (flow[..., 0] + np.arange(w)[None, :]).astype(np.float32)
    my = (flow[..., 1] + np.arange(h)[:, None]).astype(np.float32)
    inside = (mx >= -0.5) & (mx <= w - 0.5) & (my >= -0.5) & (my <= h - 0.5)
    warped = cv2.remap(other, mx, my, cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)
    # 画面全体に共通する明るさ・色の差は中央値で取り除く
    shift = np.median((mid - warped)[::4, ::4].reshape(-1, 3), axis=0)
    shift = shift.astype(np.float32)
    moved, width = _outside(mid, warped + shift)
    still, _ = _outside(mid, other + shift)
    # 追跡と静止のうち、よく合う方を採用する
    return np.where(np.abs(still) < np.abs(moved), still, moved), inside, width


def flash(a, b, c):
    """a, b, c は連続する3コマ。b だけに現れる局所的な跳びを辞書で返す。"""
    _check((a, b, c))
    h, w = b.shape[:2]
    la, lb, lc = (cv2.cvtColor(f.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
                  for f in (a, b, c))
    ga, gb, gc = (_small_gray(f) for f in (a, b, c))
    da, ina, wa = _compare(lb, la, gb, ga)
    dc, inc, wc = _compare(lb, lc, gb, gc)
    na, nc = np.linalg.norm(da, axis=2), np.linalg.norm(dc, axis=2)
    # 片側だけ合う画素は隠れ・出現とみなす
    hidden = (np.minimum(na, nc) < 4) & (np.maximum(na, nc) > 12)
    ok = ina & inc & ~hidden & (np.maximum(wa, wc) < T_EDGE)
    # 前後の両方に対し同じ向きにずれた分だけを残す(単調変化は消える)
    jump = np.where(da * dc > 0,
                    np.sign(da) * np.minimum(np.abs(da), np.abs(dc)), 0)
    jump = cv2.blur((jump * ok[..., None]).astype(np.float32), (5, 5))
    mag = np.linalg.norm(jump, axis=2)
    sig = ((mag > T_SIG) & ok).astype(np.uint8)
    n, labels, stats, centers = cv2.connectedComponentsWithStats(sig)
    size = stats[:, cv2.CC_STAT_AREA]
    keep = size >= MIN_REGION
    keep[0] = False  # 0番は背景
    out = {"score": 0.0, "xy": [(w - 1) / 2, (h - 1) / 2],
           "area": int(size[keep].sum()), "valid": float(ok.mean())}
    if keep.any():
        # 色差の総和が最大の領域を最悪とし、小領域の点数は割り引く
        total = np.bincount(labels.ravel(), mag.ravel(), n) * keep
        k = int(total.argmax())
        out["score"] = float(total[k] / size[k] * min(1.0, size[k] / 64))
        out["xy"] = [float(v) for v in centers[k]]
    return out


def selftest():
    """合成画像による自己検査。"""
    def texture(seed):
        z = np.random.default_rng(seed).normal(size=(300, 500, 3))
        z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 6)
        return np.clip(z / z.std() * 20 + 120, 60, 190).astype(np.uint8)
    big, other = texture(1), texture(2)
    base = big[20:260, 20:446].copy()
    box = (slice(100, 140), slice(180, 220))  # 中心は約 (199.5, 119.5)
    white, color = base.copy(), cv2.cvtColor(
        base.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    white[box] = 255
    color[box + (1,)] += 45  # 明度 L を保ち色だけ変える
    color = np.clip(cv2.cvtColor(color, cv2.COLOR_Lab2BGR) * 255, 0, 255)
    hits = [flash(base, m, base) for m in (white, color.round().astype(np.uint8))]
    for r in hits:
        assert r["score"] > 15 and 800 < r["area"] < 3000, r
        assert abs(r["xy"][0] - 199.5) < 6 and abs(r["xy"][1] - 119.5) < 6, r
        assert [type(r[k]) for k in ("score", "xy", "area", "valid")] == [
            float, list, int, float]
    same = flash(base, base, base)
    assert same["score"] == 0 and same["area"] == 0 and same["valid"] > 0.9, same
    assert same["xy"] == [212.5, 119.5], same
    for r in (flash(base, base + 10, base + 20), flash(base, base + 10, base)):
        assert r["area"] == 0, r  # 一定の明るさの変化
    pan = [big[20 + 2 * i:260 + 2 * i, 20 + 3 * i:446 + 3 * i] for i in range(3)]
    disc = [base.copy() for _ in range(3)]  # 枠内に留まって動く模様
    for i, f in enumerate(disc):
        f[80:160, 150 + 3 * i:250 + 3 * i] = other[80:160, 150:250]
    for r in (flash(*pan), flash(*disc)):
        assert r["score"] < 0.2 * hits[0]["score"] and r["valid"] > 0.6, r
    for bad in (None, base[..., 0], base[:-1], base.astype(np.float32), base[:0]):
        try:
            flash(base, bad, base)
        except (TypeError, ValueError):
            continue
        assert False, "不正入力が拒否されませんでした"


if __name__ == "__main__":
    selftest()
