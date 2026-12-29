"""Claude Code Opus 5.6 が作成した周期ごとの再出現検査。"""
import numpy as np


def check_absorption(frames):
    """打ち切られた粒が同じ発生中に再出現しないことを検証し、集計を返す。"""
    stats = dict(samples=0, live=0, removed=0, first_hits=0, restarts=0)
    last = prev_age = absorbed = None
    for index, *arrays in frames:
        if isinstance(index, (bool, np.bool_)) or not isinstance(index, (int, np.integer)):
            raise ValueError(f"indexが整数でない: {index!r}")
        index = int(index)
        if last is not None and index != last + 1:
            raise ValueError(f"コマ欠落または順序不正: {last} の次が {index}")
        if len(arrays) != 3:
            raise ValueError(f"コマ {index}: 配列は3つ必要")
        age, radius, adjusted = map(np.asarray, arrays)
        if absorbed is None:
            absorbed = np.zeros(age.size, dtype=bool)
        for name, a in (("age", age), ("radius", radius), ("adjusted", adjusted)):
            if a.dtype.kind != "f" or a.shape != absorbed.shape:
                raise ValueError(f"コマ {index}: {name} の型または長さが不正")
            if not (np.isfinite(a) & (a >= 0)).all():
                raise ValueError(f"コマ {index}: {name} に負値または非有限値")
        if (adjusted > radius).any():
            raise ValueError(f"コマ {index}: adjusted が radius を超過")
        if prev_age is None:
            prev_age = age.copy()  # 入力配列が再利用されても前コマの値を保持
        restarted = age < prev_age
        absorbed &= ~restarted
        revived = absorbed & (adjusted > 0)
        if revived.any():
            ids = np.flatnonzero(revived)[:5].tolist()
            raise ValueError(f"コマ {index}: 打ち切り後に再出現 ID={ids}")
        live = radius > 0
        hit = live & (adjusted == 0)
        stats["samples"] += age.size
        stats["live"] += int(np.count_nonzero(live))
        stats["removed"] += int(np.count_nonzero(hit))
        stats["first_hits"] += int(np.count_nonzero(hit & ~absorbed))
        stats["restarts"] += int(np.count_nonzero(restarted))
        absorbed |= hit
        prev_age[...] = age
        last = index
    return stats


def _self_test():
    # 列0: 半径0で開始、打切り後に周期更新で再利用 / 列1: 打切り後に半径0を経由
    age = np.array([[0, 0], [1, 1], [2, 2], [0, 3], [1, 4]]) / 30
    radius = np.array([[0, 1], [1, 1], [1, 0], [0, 1], [1, 1]], dtype=float)
    adjusted = np.array([[0, 1], [1, 0], [0, 0], [0, 0], [1, 0]], dtype=float)

    def stream(adj, rows=range(5)):
        buffers = np.empty((3, 2))  # 全コマで同じ配列を使い回す
        for i in rows:
            buffers[:] = age[i], radius[i], adj[i]
            yield (10 + i, *buffers)

    def expect_error(frames, *parts):
        try:
            check_absorption(frames)
        except ValueError as e:
            assert all(p in str(e) for p in parts), str(e)
        else:
            raise AssertionError("ValueErrorが発生しなかった")

    expected = dict(samples=10, live=7, removed=4, first_hits=2, restarts=1)
    assert check_absorption(stream(adjusted)) == expected
    bad = adjusted.copy()
    bad[3, 1] = 0.5  # 半径0のコマを挟んだ再出現
    expect_error(stream(bad), "コマ 13", "ID=[1]")
    expect_error(stream(adjusted, [0, 1, 3, 4]), "欠落")  # 行欠落


if __name__ == "__main__":
    _self_test()
    print("OK")
