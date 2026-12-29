import numpy as np


def detect_rebounds(levels, tolerance=4.0):
    """各窓(列)の明るさ時系列から、谷→その後の山の最大上昇を検出する。

    levels: [フレーム, 窓] の2次元配列(0..255、無効値は np.nan)。入力は変更しない。
    start/end は元配列の0始まり行index。全欠損の列は結果に含めない。
    谷が同値で続く場合は山に最も近い行、山が同値の場合は最初の行を返す。
    最大上昇が同じ区間が複数ある場合は先の区間を採用する。
    """
    arr = np.asarray(levels, dtype=np.float64)
    if arr.ndim != 2:
        raise ValueError("levels は [フレーム, 窓] の2次元配列が必要です")

    results = []
    for col in range(arr.shape[1]):
        series = arr[:, col]
        valid = np.flatnonzero(~np.isnan(series))
        if valid.size == 0:
            continue

        best_rise = 0.0
        best_start = best_end = int(valid[0])

        # 欠損をまたがないよう、連続する有効区間ごとに処理する
        runs = np.split(valid, np.flatnonzero(np.diff(valid) > 1) + 1)
        for run in runs:
            padded = np.pad(series[run], 1, mode="edge")
            smooth = np.median(
                np.stack([padded[:-2], padded[1:-1], padded[2:]]), axis=0
            )

            # 各時点における、それまでの最小値からの上昇量
            rises = smooth - np.minimum.accumulate(smooth)
            peak = int(np.argmax(rises))
            rise = float(rises[peak])

            if rise > best_rise:
                before = smooth[: peak + 1]
                trough = int(np.flatnonzero(before == before.min())[-1])
                best_rise = rise
                best_start = int(run[trough])
                best_end = int(run[peak])

        results.append({
            "column": col,
            "rise": best_rise,
            "start": best_start,
            "end": best_end,
            "flag": bool(best_rise > tolerance),
        })
    return results


if __name__ == "__main__":
    n = np.nan
    data = np.array([
        [100, 90, 80, 70, 60, 50, 40, 30],    # 0: 単調低下
        [100, 80, 60, 60, 75, 75, 50, 40],    # 1: 15の戻り
        [100, 90, 80, 120, 70, 60, 50, 40],   # 2: 1フレームの突発値は中央値で除去
        [n, n, n, n, n, n, n, n],             # 3: 全欠損は除外
        [n, 40, 30, n, 90, 80, 70, 60],       # 4: 欠損をまたぐ上昇は無視
        [n, 50, 40, n, 20, 20, 30, 30],       # 5: 後半区間に10の戻り
        [50, 40, 40, 44, 44, 30, 20, 10],     # 6: 許容値ちょうどは判定外
    ], dtype=np.float64).T
    original = data.copy()

    expected = [
        {"column": 0, "rise": 0.0, "start": 0, "end": 0, "flag": False},
        {"column": 1, "rise": 15.0, "start": 3, "end": 4, "flag": True},
        {"column": 2, "rise": 0.0, "start": 0, "end": 0, "flag": False},
        {"column": 4, "rise": 0.0, "start": 1, "end": 1, "flag": False},
        {"column": 5, "rise": 10.0, "start": 5, "end": 6, "flag": True},
        {"column": 6, "rise": 4.0, "start": 2, "end": 3, "flag": False},
    ]
    assert detect_rebounds(data) == expected
    assert detect_rebounds(data, tolerance=3.9)[-1]["flag"] is True
    assert detect_rebounds(np.empty((0, 3))) == []
    np.testing.assert_array_equal(data, original)  # 入力が不変であること
    print("OK")
