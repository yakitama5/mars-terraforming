import math


def _check(history):
    """入力を検証し、秒数をfloatにした複製を返す(元の入力は変更しない)。"""
    if not isinstance(history, list):
        raise ValueError("historyは辞書のリストが必要")
    takes = []
    for i, take in enumerate(history):
        if not isinstance(take, dict):
            raise ValueError(f"テイク{i}が辞書ではない")
        clean = {}
        for frame, sec in take.items():
            # boolはintの派生型なので明示的に拒否する
            if isinstance(frame, bool) or not isinstance(frame, int) or frame <= 0:
                raise ValueError(f"テイク{i}: 不正なフレーム番号 {frame!r}")
            if isinstance(sec, bool) or not isinstance(sec, (int, float)):
                raise ValueError(f"テイク{i} フレーム{frame}: 秒数が数値ではない")
            try:
                value = float(sec)
            except OverflowError:
                raise ValueError(f"テイク{i} フレーム{frame}: 秒数が過大") from None
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"テイク{i} フレーム{frame}: 不正な秒数 {value}")
            clean[int(frame)] = value
        takes.append(clean)
    return takes


def _median(values):
    s = sorted(values)
    lo, hi = s[(len(s) - 1) // 2], s[len(s) // 2]
    return lo + (hi - lo) / 2  # 和の桁あふれを避ける


def aggregate(history):
    """(最新の使用秒数, スパイク一覧)を返す。"""
    estimates, spikes, valid = {}, [], {}
    for i, take in enumerate(_check(history)):
        for frame, sec in sorted(take.items()):
            past = valid.setdefault(frame, [])
            if len(past) >= 2:
                med = _median(past[-5:])
                if sec > med * 1.9 and sec - med > 15:
                    # スパイクは有効値に加えず、中央値で代用する
                    spikes.append([i, frame, sec, med])
                    estimates[frame] = med
                    continue
            past.append(sec)
            estimates[frame] = sec
    return estimates, spikes


def selftest():
    run = lambda *secs: aggregate([{1: s} for s in secs])
    assert aggregate([]) == aggregate([{}, {}]) == ({}, [])
    assert run(90) == ({1: 90}, []) and run(10, 90) == ({1: 90}, [])  # 履歴不足
    assert run(10, 12, 90, 95) == ({1: 11}, [[2, 1, 90, 11], [3, 1, 95, 11]])
    assert run(10, 10, 90, 12) == ({1: 12}, [[2, 1, 90, 10]])  # 外れ値後の復帰
    assert run(10, 10, 25)[1] == [] and run(10, 10, 25.1)[1]  # 差15秒の境界
    assert run(100, 100, 190)[1] == [] and run(100, 100, 190.1)[1]  # 1.9倍の境界
    assert run(1, 1, 1, 15, 15, 15, 15, 31)[1] == [[7, 1, 31, 15]]  # 直近5個のみ
    src = [{1: 10, 2: 5}, {1: 10}, {1: 99, 3: 80}]
    assert aggregate(src) == ({1: 10, 2: 5, 3: 80}, [[2, 1, 99, 10]])
    assert src == [{1: 10, 2: 5}, {1: 10}, {1: 99, 3: 80}]  # 入力は不変
    for bad in (None, {}, [1], [{0: 1}], [{True: 1}], [{"1": 1}], [{1: True}], [{1: "2"}],
                [{1: 0}], [{1: -1}], [{1: math.nan}], [{1: math.inf}], [{1: 10**400}]):
        try:
            aggregate(bad)
        except ValueError:
            continue
        raise AssertionError(f"不正入力を受理した: {str(bad)[:40]}")


if __name__ == "__main__":
    selftest()
