"""時刻系の異なる2本の映像を比較するための、コマ対応表の作成と自己検査。"""
import math


def _require_int(name, value, minimum):
    """bool を除く整数で、minimum 以上であることを確認する。"""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} は整数で指定してください: {value!r}")
    if value < minimum:
        raise ValueError(f"{name} は {minimum} 以上にしてください: {value!r}")


def frame_plan(begin, end, handles, total, offset, at_source):
    """[(章内コマ a, 通しコマ offset + a, 比較先コマ round(b)), ...] を返す。

    begin, end : 章内の開始・終了コマ(1始まり、両端含む)
    handles    : 前後に付けるコマ数(章の外に出る分は切り捨て)
    total      : 章内の全長
    offset     : 前章までの累積コマ数
    at_source  : 章内コマ a を比較先の時刻 b(コマ単位)に変換する関数
    """
    _require_int("begin", begin, 1)
    _require_int("end", end, 1)
    _require_int("handles", handles, 0)
    _require_int("total", total, 1)
    _require_int("offset", offset, 0)
    if not begin <= end <= total:
        raise ValueError(
            f"begin <= end <= total が必要です: {begin}, {end}, {total}"
        )
    if not callable(at_source):
        raise TypeError("at_source は呼び出し可能にしてください")

    first = max(1, begin - handles)
    last = min(total, end + handles)

    rows = []
    prev_time = None
    prev_frame = 0  # 丸め値は正なので、最初の比較は 1 以上の確認を兼ねる
    for a in range(first, last + 1):
        b = at_source(a)
        if isinstance(b, bool) or not isinstance(b, (int, float)):
            raise TypeError(f"at_source({a}) が数値ではありません: {b!r}")
        if isinstance(b, float) and not math.isfinite(b):
            raise ValueError(f"at_source({a}) が有限値ではありません: {b!r}")
        if prev_time is not None and b <= prev_time:
            raise ValueError(f"比較先の時刻が増加していません: a={a}, b={b!r}")
        frame = round(b)
        if frame <= prev_frame:
            raise ValueError(
                f"比較先コマが正でないか、重複・逆行しています: "
                f"a={a}, b={b!r}, 丸め値={frame}"
            )
        rows.append((a, offset + a, frame))
        prev_time, prev_frame = b, frame
    return rows


def _raises(expected, *args):
    """frame_plan(*args) が expected の例外を出せば True。"""
    try:
        frame_plan(*args)
    except expected:
        return True
    return False


def _self_test():
    same = float

    # 通常: 前後1コマ付き、offset を加算
    assert frame_plan(3, 4, 1, 10, 100, same) == [
        (2, 102, 2), (3, 103, 3), (4, 104, 4), (5, 105, 5)
    ]

    # 境界: 章頭、章末、両側でのクリップ
    assert [r[0] for r in frame_plan(1, 2, 3, 10, 0, same)] == [1, 2, 3, 4, 5]
    assert [r[0] for r in frame_plan(9, 10, 3, 10, 0, same)] == [6, 7, 8, 9, 10]
    assert [r[0] for r in frame_plan(2, 3, 99, 4, 0, same)] == [1, 2, 3, 4]

    # 短区間: 1コマの区間、1コマの章
    assert frame_plan(5, 5, 0, 10, 20, same) == [(5, 25, 5)]
    assert frame_plan(1, 1, 5, 1, 7, same) == [(1, 8, 1)]

    # 等速だがコマ数の異なる比較先(24fps -> 30fps、先頭コマを1に揃える)
    assert [r[2] for r in frame_plan(
        1, 4, 0, 4, 0, lambda a: 1 + (a - 1) * 30 / 24
    )] == [1, 2, 4, 5]

    # 非等速: 4コマ目から 2.2 倍速
    def ramp(a):
        return float(a) if a <= 3 else 3 + 2.2 * (a - 3)

    assert frame_plan(3, 5, 1, 6, 50, ramp) == [
        (2, 52, 2), (3, 53, 3), (4, 54, 5), (5, 55, 7), (6, 56, 10)
    ]

    # 整数引数への bool、float、文字列の混入
    good = [1, 2, 0, 5, 0]
    for i in range(len(good)):
        for bad in (True, 1.0, "1"):
            args = good.copy()
            args[i] = bad
            assert _raises(TypeError, *args, same)
    assert _raises(TypeError, 1, 2, 0, 5, 0, None)

    # 範囲外の引数
    assert _raises(ValueError, 0, 2, 0, 5, 0, same)
    assert _raises(ValueError, 3, 2, 0, 5, 0, same)
    assert _raises(ValueError, 1, 6, 0, 5, 0, same)
    assert _raises(ValueError, 1, 2, -1, 5, 0, same)
    assert _raises(ValueError, 1, 2, 0, 5, -1, same)

    # 比較先時刻の異常
    for bad in (math.nan, math.inf, -math.inf):
        assert _raises(ValueError, 1, 2, 0, 5, 0, lambda a, v=bad: v)
    assert _raises(TypeError, 1, 1, 0, 5, 0, lambda a: True)
    assert _raises(TypeError, 1, 1, 0, 5, 0, lambda a: None)
    assert _raises(ValueError, 1, 2, 0, 5, 0, lambda a: 100.0 - a)     # 逆行
    assert _raises(ValueError, 1, 2, 0, 5, 0, lambda a: 5.0)           # 停止
    assert _raises(ValueError, 1, 2, 0, 5, 0, lambda a: a - 1.0)       # 丸め値 0
    assert _raises(ValueError, 1, 2, 0, 5, 0, lambda a: 1 + a * 0.20)  # 重複


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assert が無効です。-O を付けずに実行してください")
    _self_test()
    print("自己検査: すべて成功")
