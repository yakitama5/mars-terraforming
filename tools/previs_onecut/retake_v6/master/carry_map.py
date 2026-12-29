import cv2
import numpy as np

def carry_map(back, offset, forward):
    """新A→前A→前B→新B の変位を合成し、(変位float32(H,W,2), 有効マスクbool(H,W)) を返す。"""
    flows = (back, offset, forward)
    for f in flows:
        if not isinstance(f, np.ndarray) or f.ndim != 3 or f.shape[2] != 2 or f.size == 0:
            raise ValueError("各引数は空でない (H,W,2) 配列が必要")
        if f.shape != back.shape or f.dtype != np.float32 or not np.isfinite(f).all():
            raise ValueError("各引数は同形の有限 float32 が必要")
    h, w = back.shape[:2]
    grid = np.stack(np.meshgrid(np.arange(w), np.arange(h)), -1).astype(np.float64)
    limit = np.array([w - 1, h - 1], np.float64)
    total, mask = np.zeros_like(grid), np.ones((h, w), bool)
    for f in flows:
        # 端へのクリップは BORDER_REPLICATE と等価で、巨大座標の桁あふれも防ぐ
        q = np.clip(grid + total, 0, limit).astype(np.float32)
        total += cv2.remap(np.ascontiguousarray(f), q[..., 0], q[..., 1],
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        p = grid + total
        mask &= ((p >= 0) & (p <= limit)).all(-1)
    return total.astype(np.float32), mask

if __name__ == "__main__":
    ys, xs = np.mgrid[:8, :8].astype(np.float32)
    def flow(x, y):
        return np.stack([np.zeros_like(xs) + x, np.zeros_like(xs) + y], -1).astype(np.float32)
    # 定数並進
    d, m = carry_map(flow(1, 0), flow(0, 1), flow(1, 1))
    assert d.dtype == np.float32 and m.dtype == bool and np.allclose(d, [2, 2])
    assert np.array_equal(m, (xs <= 5) & (ys <= 5))
    # 変化する場での順序: (1,1)→(2,1)→(2,3)→(5,3)
    d, m = carry_map(flow(1, 0), flow(0, xs), flow(ys, 0))
    assert np.allclose(d[1, 1], [4, 2]) and m[1, 1]
    # 半画素: x=1.5 で x^2 の双線形値は (1+4)/2=2.5
    d, m = carry_map(flow(0.5, 0), flow(0, xs ** 2), flow(0, 0))
    assert np.allclose(d[0, 1], [0.5, 2.5]) and m[0, 1]
    # 画面外: 途中で外へ出れば最終位置が画像内でも無効、値は端を複製
    d, m = carry_map(flow(-3, 0), flow(3 + xs, 0), flow(0, 0))
    assert np.allclose(d[0, 0], [0, 0]) and not m[:, :3].any()
    assert np.allclose(d[0, 4], [1, 0]) and m[0, 4]
    # 形状不正
    ok = flow(0, 0)
    for bad in (ok[:4], ok[..., 0], np.zeros((8, 8, 3), np.float32)):
        for args in ((bad, ok, ok), (ok, bad, ok), (ok, ok, bad)):
            try: carry_map(*args)
            except ValueError: continue
            raise AssertionError("不正な形状が受理された")
