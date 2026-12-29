"""映像の鉛直衝撃と足音の時刻を照合する検証モジュール(標準ライブラリのみ)。"""
import math


def _num(row, key, where, integer=False):
    """row[key] を有限数(integer=True なら整数)として取り出す。bool は拒否。"""
    if not isinstance(row, dict) or key not in row:
        raise ValueError(f"{where}: キー {key!r} がありません")
    v = row[key]
    kinds = int if integer else (int, float)
    try:
        ok = isinstance(v, kinds) and not isinstance(v, bool) and math.isfinite(v)
    except OverflowError:  # float に収まらない巨大整数
        ok = False
    if not ok:
        raise ValueError(f"{where}: {key}={v!r} は{'整数' if integer else '有限数'}ではありません")
    return v


def check_impacts(visual, sound, *, fps=30, sr=48000):
    """衝撃と足音の整合を検証し、行ごとの dict を返す。不整合は ValueError。"""
    for name, v in (("fps", fps), ("sr", sr)):
        if _num({name: v}, name, "引数") <= 0:
            raise ValueError(f"引数: {name}={v} は正の数が必要です")
    if len(visual) != len(sound):
        raise ValueError(f"点数不一致: visual={len(visual)}, sound={len(sound)}")
    if len(visual) < 3:
        raise ValueError(f"点数不足: {len(visual)} 点(3点以上必要)")
    frame_ms = 1000 / fps  # 1コマの長さ[ms]
    rows, prev, prev_gap = [], None, None
    for i, (v, s) in enumerate(zip(visual, sound), 1):
        g = _num(v, "G", f"visual {i}行目", integer=True)
        sg = _num(s, "G", f"sound {i}行目", integer=True)
        if g != sg:
            raise ValueError(f"{i}行目: G不一致 visual={g}, sound={sg}")
        at = f"G={g}({i}行目)"
        if g < 1:
            raise ValueError(f"{at}: コマ番号は1以上が必要です")
        # Gは1始まり、標本は0始まり。割り切れない場合は最近傍の標本とする
        sample = _num(v, "sample", at, integer=True)
        expected = round((g - 1) * sr / fps)
        if sample != expected:
            raise ValueError(f"{at}: 標本時刻不一致 sample={sample}, 期待値={expected}")
        amp = _num(v, "observed_mm", at)
        if amp <= 0:
            raise ValueError(f"{at}: 振幅 {amp} mm は正の値が必要です")
        peak = _num(s, "peak_ms", at)
        if not 0 <= peak < frame_ms:
            raise ValueError(f"{at}: 音ピーク {peak} ms が開始コマ外です(0以上{frame_ms:.3f}未満)")
        rms = _num(s.get("after"), "rms", f"{at} after")
        gap = None
        if prev is not None:
            pg, pamp, prms = prev
            gap = g - pg  # 丸め誤差を避け、間隔は整数コマで比較する
            if gap <= 0:
                raise ValueError(f"{at}: コマ番号が前の G={pg} から増加していません")
            if prev_gap is not None and gap >= prev_gap:
                raise ValueError(f"{at}: 間隔が短縮していません {prev_gap}→{gap} コマ")
            if amp <= pamp:
                raise ValueError(f"{at}: 振幅が上昇していません {pamp}→{amp} mm")
            if rms <= prms:
                raise ValueError(f"{at}: 音圧が上昇していません {prms}→{rms} dBFS")
        rows.append({"G": g, "interval_s": None if gap is None else gap / fps,
                     "observed_mm": amp, "rms_dbfs": rms,
                     "lead_ms": frame_ms - peak})  # 次のコマの代表振幅までの先行時間
        prev, prev_gap = (g, amp, rms), gap
    return rows


def selftest():
    """正常系1件と、1か所だけ壊した異常系を確認する。"""
    import copy
    vis = [{"G": g, "sample": (g - 1) * 1600, "observed_mm": a}
           for g, a in ((1, 1.0), (31, 2.0), (51, 3.5), (61, 5.0))]
    snd = [{"G": g, "peak_ms": 10.0, "after": {"rms": r}}
           for g, r in ((1, -40.0), (31, -34.0), (51, -28.0), (61, -20.0))]
    out = check_impacts(vis, snd)
    assert [r["G"] for r in out] == [1, 31, 51, 61] and out[0]["interval_s"] is None
    assert out[1]["interval_s"] == 1.0 and math.isclose(out[0]["lead_ms"], 1000 / 30 - 10)
    late = {"G": 81, "sample": 128000}  # 間隔が 20→30 コマに伸びる例
    cases = [(0, 1, {"sample": 48001}, "標本時刻"), (1, 1, {"G": 32}, "G不一致"),
             (0, 2, {"observed_mm": math.nan}, "有限数"), (0, 2, {"observed_mm": 2.0}, "振幅"),
             (1, 3, {"after": {"rms": -30.0}}, "音圧"), (1, 0, {"peak_ms": 34.0}, "開始コマ外"),
             (None, 2, late, "間隔"), (None, 0, {}, "点数不足")]
    for side, i, patch, word in cases:
        data = copy.deepcopy([vis, snd])
        for k in ((0, 1) if side is None else (side,)):
            data[k][i].update(patch)
        try:
            check_impacts(*([d[:2] for d in data] if word == "点数不足" else data))
        except ValueError as e:
            assert word in str(e), f"想定外の原因: {e}"
        else:
            raise AssertionError(f"異常を検出できません: {word}")


if __name__ == "__main__":
    selftest()
    print("selftest OK")
