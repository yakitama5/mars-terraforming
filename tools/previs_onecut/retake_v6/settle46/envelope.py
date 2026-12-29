import numpy as np


def _positive_scalar(value, name):
    """正の有限な実数スカラーを検証し、floatで返す。"""
    if isinstance(value, (bool, np.bool_)) or not isinstance(
        value, (int, float, np.integer, np.floating)
    ):
        raise TypeError(f"{name} は実数スカラーで指定してください")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} がfloat64の範囲を超えています") from exc
    if not np.isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} は正の有限値で指定してください")
    return result


def cone_cap(z, home, step, slope):
    """homeを種とする円錐群の下包絡をfloat64画像で返す。

    out[j, i] = min_{(y, x) in home}
                z[y, x] + slope * step * hypot(y - j, x - i)

    z     : 2次元の実数高低画像 (m)。全画素が有限であること
    home  : zと同形状のboolマスク。Trueが1点以上必要
    step  : 格子間隔 (m)、正の有限値
    slope : 傾斜上限 (高さ/水平距離)、正の有限値

    種の画素も、他の種の円錐のほうが低ければその値まで下がる。
    計算量は O(種数 * 画素数)、追加メモリは画像の数倍程度。
    """
    # マスク付き配列はasarrayでマスクが失われるため、明示的に拒否する
    if isinstance(z, np.ma.MaskedArray) or isinstance(home, np.ma.MaskedArray):
        raise TypeError("マスク付き配列には対応していません")

    z_in = np.asarray(z)
    mask = np.asarray(home)

    # 型の検証(整数・符号なし整数・浮動小数のみ。bool・複素数・objectは不可)
    if z_in.dtype.kind not in "iuf":
        raise TypeError("z は実数の数値配列で指定してください")
    if mask.dtype != np.bool_:
        raise TypeError("home はbool配列で指定してください")

    # 形状の検証
    if z_in.ndim != 2:
        raise ValueError("z は2次元配列で指定してください")
    if z_in.size == 0:
        raise ValueError("z が空です")
    if mask.shape != z_in.shape:
        raise ValueError("home は z と同じ形状にしてください")

    # 値の検証(float64への変換後に確認する)
    with np.errstate(over="ignore"):
        height = z_in.astype(np.float64)
    if not np.all(np.isfinite(height)):
        raise ValueError("z に非有限値、またはfloat64の範囲外の値があります")
    if not mask.any():
        raise ValueError("home にはTrueが1点以上必要です")

    step = _positive_scalar(step, "step")
    slope = _positive_scalar(slope, "slope")
    rise = slope * step  # 1画素あたりの上昇量
    if not np.isfinite(rise) or rise <= 0.0:
        raise ValueError("slope * step がfloat64で表現できません")

    rows, cols = height.shape

    # 相対位置 (-(rows-1)..rows-1, -(cols-1)..cols-1) の円錐を一度だけ作る。
    # 各種の円錐はこの表の切り出し(ビュー)なので、hypotの再計算は不要。
    dy = np.arange(-(rows - 1), rows, dtype=np.float64)[:, None]
    dx = np.arange(-(cols - 1), cols, dtype=np.float64)[None, :]

    out = np.full((rows, cols), np.inf, dtype=np.float64)
    work = np.empty_like(out)

    with np.errstate(over="ignore"):
        cone = rise * np.hypot(dy, dx)

        # 種を1点ずつ処理し、全点x全点の配列は作らない
        for y, x in np.argwhere(mask):
            # 表の中心 (rows-1, cols-1) が画素 (y, x) に重なる窓
            window = cone[
                rows - 1 - y : 2 * rows - 1 - y,
                cols - 1 - x : 2 * cols - 1 - x,
            ]
            np.add(window, height[y, x], out=work)
            np.minimum(out, work, out=out)

    if not np.all(np.isfinite(out)):
        raise OverflowError("計算結果がfloat64の範囲を超えました")
    return out


if __name__ == "__main__":

    def brute_force(z, home, step, slope):
        """定義式どおりの四重ループによる対照実装(小画像専用)。"""
        rows, cols = z.shape
        out = np.empty((rows, cols), dtype=np.float64)
        for j in range(rows):
            for i in range(cols):
                best = np.inf
                for y in range(rows):
                    for x in range(cols):
                        if home[y, x]:
                            value = float(z[y, x]) + slope * step * float(
                                np.hypot(y - j, x - i)
                            )
                            best = min(best, value)
                out[j, i] = best
        return out

    def close(actual, expected):
        np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)

    def check(z, home, step, slope):
        """総当たりとの一致、出力の形と型、入力の非破壊を確認する。"""
        z_before, home_before = z.copy(), home.copy()
        actual = cone_cap(z, home, step, slope)
        if actual.dtype != np.float64 or actual.shape != z.shape:
            raise AssertionError("出力の型または形状が不正です")
        close(actual, brute_force(z, home, step, slope))
        np.testing.assert_array_equal(z, z_before)
        np.testing.assert_array_equal(home, home_before)
        return actual

    def expect_error(error, *args):
        """指定した例外が発生することを確認する。"""
        try:
            cone_cap(*args)
        except error:
            return
        raise AssertionError(f"{error.__name__} が発生しませんでした")

    rng = np.random.default_rng(20240601)

    # 1x1画像
    close(check(np.array([[-2.5]]), np.array([[True]]), 0.5, 1.0), [[-2.5]])

    # 非正方・単一の種: 3-4-5の直角三角形で厳密距離を確認
    z = np.full((4, 6), 99.0)
    home = np.zeros(z.shape, dtype=bool)
    z[0, 0] = 10.0
    home[0, 0] = True
    result = check(z, home, 2.0, 0.5)
    close(result[3, 4], 15.0)

    # 1行・1列の画像
    for shape in ((1, 7), (7, 1)):
        home = np.zeros(shape, dtype=bool)
        home.flat[[1, 5]] = True
        check(rng.normal(size=shape), home, 0.7, 0.4)

    # 同一高さの種: 全点が種なら一定値のまま
    z = np.full((5, 4), 3.0)
    close(check(z, np.ones(z.shape, dtype=bool), 1.0, 0.3), z)
    home = np.zeros(z.shape, dtype=bool)
    home[0, 0] = home[4, 3] = True
    check(z, home, 1.0, 0.3)

    # 種の画素が他の種から制限される場合
    result = check(
        np.array([[0.0, 50.0, 100.0]]), np.array([[True, False, True]]), 1.0, 2.0
    )
    close(result, [[0.0, 2.0, 4.0]])

    # 傾斜面: 上限より緩ければ不変、急なら上限の傾きに制限される
    step = 0.5
    distance = np.broadcast_to(np.arange(7) * step, (4, 7))
    home = np.ones(distance.shape, dtype=bool)
    close(check(0.4 * distance, home, step, 1.0), 0.4 * distance)
    close(check(3.0 * distance, home, step, 1.0), distance)

    # 整数型の高さ
    check(rng.integers(-20, 20, size=(4, 5)), rng.random((4, 5)) < 0.5, 1, 2)

    # 乱数による総当たり比較
    for _ in range(40):
        shape = tuple(int(n) for n in rng.integers(1, 8, size=2))
        z = rng.normal(0.0, 10.0, size=shape)
        home = rng.random(shape) < 0.3
        home.flat[rng.integers(home.size)] = True  # 種を最低1点確保
        check(z, home, float(rng.uniform(0.1, 3.0)), float(rng.uniform(0.1, 3.0)))

    # 想定規模 (150x150、種80点): 抽出した画素を定義式と比較
    z = rng.normal(100.0, 20.0, size=(150, 150))
    home = np.zeros(z.shape, dtype=bool)
    home.flat[rng.choice(home.size, 80, replace=False)] = True
    result = cone_cap(z, home, 2.0, 0.6)
    sy, sx = np.nonzero(home)
    for j, i in rng.integers(0, 150, size=(200, 2)):
        close(result[j, i], np.min(z[sy, sx] + 0.6 * 2.0 * np.hypot(sy - j, sx - i)))

    # 異常入力: 配列
    z = np.zeros((2, 3))
    home = np.ones((2, 3), dtype=bool)
    expect_error(ValueError, np.zeros(3), np.ones(3, dtype=bool), 1.0, 1.0)
    expect_error(ValueError, np.zeros((0, 3)), np.ones((0, 3), dtype=bool), 1.0, 1.0)
    expect_error(ValueError, z, home.T, 1.0, 1.0)
    expect_error(ValueError, z, np.zeros_like(home), 1.0, 1.0)
    expect_error(TypeError, z, home.astype(int), 1.0, 1.0)
    expect_error(TypeError, z.astype(complex), home, 1.0, 1.0)
    expect_error(TypeError, z.astype(object), home, 1.0, 1.0)
    expect_error(TypeError, z.astype(bool), home, 1.0, 1.0)
    expect_error(TypeError, np.ma.masked_array(z), home, 1.0, 1.0)
    for bad in (np.nan, np.inf, -np.inf):
        broken = z.copy()
        broken[1, 2] = bad
        expect_error(ValueError, broken, home, 1.0, 1.0)

    # 異常入力: スカラー
    for bad in (0.0, -1.0, np.nan, np.inf, 10**400):
        expect_error(ValueError, z, home, bad, 1.0)
        expect_error(ValueError, z, home, 1.0, bad)
    for bad in (True, "1", None, 1j, np.array([1.0])):
        expect_error(TypeError, z, home, bad, 1.0)
        expect_error(TypeError, z, home, 1.0, bad)

    # 積のオーバーフロー・アンダーフロー、結果のオーバーフロー
    expect_error(ValueError, z, home, 1e200, 1e200)
    expect_error(ValueError, z, home, 1e-200, 1e-200)
    expect_error(
        OverflowError, np.zeros((1, 3)), np.array([[True, False, False]]), 1e308, 1.0
    )

    print("全テスト成功")
