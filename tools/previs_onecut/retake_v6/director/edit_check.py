"""複数カット納品の編集整合性を、本番前に検出する独立検証モジュール(標準ライブラリのみ、I/Oなし)。

【検証する規則】(k は 0 起算の全体位置)
  G = k + 1、scene / frame は lengths から導出(frame は章境界で 1 に戻る)
  pts = k * (video_rate / rate)、sample = k * (audio_rate / rate)
  original_G = G        … replace_scene の先頭 lead コマまで(それ以前の章も含む)
  original_G = G + lag  … その次のコマから最終章の末尾まで

【仕様上の解釈】
  - 飛びは指定章の内部に置く。このため 1 <= lead < 指定章の長さ、lag >= 1 とする。
  - 1 コマ当たりの音声数・映像 tick 数が整数にならないレートは、丸めずに拒否する。
  - 整数は厳密に int 型のみ。bool、float、int の派生型は拒否する。
  - 必須キー以外の追加キーは許容し、検証しない。
  - 異常はすべて ValueError とし、最初に見つかった 1 件を報告する。
  - source は書式と重複だけを検証する。実ファイルとのハッシュ照合は対象外。

【テスト実行】ファイルとして保存し、python3 ファイル名.py を実行する。
  (このコードは作成時点では未実行)
"""

import re
import unittest

_INT_KEYS = ("scene", "frame", "G", "k", "pts", "sample", "original_G")
_REQUIRED_KEYS = _INT_KEYS + ("source",)
_HASH_PATTERN = re.compile(r"[0-9a-f]{64}")


def _require_int(value, name, minimum=None):
    """厳密な int であることと下限を確認する。"""
    if type(value) is not int:
        raise ValueError(f"{name}: 型誤り(int が必要、実際は {type(value).__name__})")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name}: {minimum} 以上が必要(実際は {value})")
    return value


def verify_edits(rows, lengths, replace_scene, lead, lag,
                 rate=30, audio_rate=48000, video_rate=15360):
    """編集表を検証し、正常なら集計を返す。異常なら ValueError を送出する。

    rows:          各コマ 1 辞書の list または tuple(表示順)
    lengths:       表示側の各章のコマ数の list または tuple
    replace_scene: 原版の飛びを含む章(1 起算)
    lead:          指定章のうち、飛びの前に置くコマ数
    lag:           飛ばす原版のコマ数
    rate, audio_rate, video_rate: 毎秒のコマ数、音声サンプル数、映像 tick 数
    """
    # --- 1. 引数の検証 ---
    if not isinstance(lengths, (list, tuple)):
        raise ValueError("lengths: list または tuple が必要")
    if not lengths:
        raise ValueError("lengths: 空")
    for i, length in enumerate(lengths, 1):
        _require_int(length, f"lengths の第{i}章", 1)

    _require_int(replace_scene, "replace_scene", 1)
    if replace_scene > len(lengths):
        raise ValueError(
            f"replace_scene: 章数 {len(lengths)} を超過(実際は {replace_scene})")
    _require_int(lead, "lead", 1)
    if lead >= lengths[replace_scene - 1]:
        raise ValueError(
            f"lead: 指定章の長さ {lengths[replace_scene - 1]} 未満が必要(実際は {lead})")
    _require_int(lag, "lag", 1)

    _require_int(rate, "rate", 1)
    _require_int(audio_rate, "audio_rate", 1)
    _require_int(video_rate, "video_rate", 1)
    if audio_rate % rate:
        raise ValueError("audio_rate: rate で割り切れない")
    if video_rate % rate:
        raise ValueError("video_rate: rate で割り切れない")
    samples_per_frame = audio_rate // rate
    ticks_per_frame = video_rate // rate

    # --- 2. 全体の長さの検証 ---
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows: list または tuple が必要")
    if not rows:
        raise ValueError("rows: 空")
    total = sum(lengths)
    if len(rows) != total:
        raise ValueError(f"rows: 長さ不整合(期待 {total}、実際 {len(rows)})")

    # 飛びの直前のコマの G。この位置までは original_G == G となる。
    cut_g = sum(lengths[:replace_scene - 1]) + lead

    # --- 3. 各コマの検証 ---
    seen_sources = {}
    k = 0
    for scene, length in enumerate(lengths, 1):
        for frame in range(1, length + 1):
            row = rows[k]
            where = f"rows[{k}]"
            if not isinstance(row, dict):
                raise ValueError(f"{where}: 辞書が必要")
            for key in _REQUIRED_KEYS:
                if key not in row:
                    raise ValueError(f"{where}.{key}: 必須キーの欠落")
            for key in _INT_KEYS:
                _require_int(row[key], f"{where}.{key}")

            g = k + 1
            expected = {
                "scene": scene,
                "frame": frame,
                "G": g,
                "k": k,
                "pts": k * ticks_per_frame,
                "sample": k * samples_per_frame,
                "original_G": g if g <= cut_g else g + lag,
            }
            for key in _INT_KEYS:
                if row[key] != expected[key]:
                    raise ValueError(
                        f"{where}.{key}: 不整合(期待 {expected[key]}、実際 {row[key]})")

            source = row["source"]
            if type(source) is not str or not _HASH_PATTERN.fullmatch(source):
                raise ValueError(f"{where}.source: 64 桁の小文字 hex が必要")
            if source in seen_sources:
                raise ValueError(
                    f"{where}.source: ハッシュ重複(rows[{seen_sources[source]}] と同一)")
            seen_sources[source] = k
            k += 1

    # --- 4. 集計 ---
    transitions = []
    accumulated = 0
    for length in lengths[:-1]:
        accumulated += length
        transitions.append(accumulated)

    return {
        "count": total,
        "transitions": transitions,
        "samples": total * samples_per_frame,
        "ticks": total * ticks_per_frame,
        "cut": [cut_g, cut_g + 1 + lag],
    }


class VerifyEditsTest(unittest.TestCase):
    """3 章 [3, 5, 4]、第 2 章の 2 コマ目の後で原版を 3 コマ飛ばす例を使う。"""

    def setUp(self):
        self.lengths = [3, 5, 4]
        # 期待値は実装の計算に頼らず、手書きの表で与える。
        scenes = [1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3]
        frames = [1, 2, 3, 1, 2, 3, 4, 5, 1, 2, 3, 4]
        originals = [1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 14, 15]
        self.rows = [
            {"scene": s, "frame": f, "G": k + 1, "k": k,
             "pts": k * 512, "sample": k * 1600,
             "original_G": o, "source": f"{o:064x}"}
            for k, (s, f, o) in enumerate(zip(scenes, frames, originals))
        ]

    def verify(self, **overrides):
        args = {"rows": self.rows, "lengths": self.lengths,
                "replace_scene": 2, "lead": 2, "lag": 3}
        args.update(overrides)
        return verify_edits(**args)

    def assert_rejected(self, pattern, **overrides):
        with self.assertRaisesRegex(ValueError, pattern):
            self.verify(**overrides)

    def test_valid_summary(self):
        self.assertEqual(self.verify(), {
            "count": 12, "transitions": [3, 8],
            "samples": 19200, "ticks": 6144, "cut": [5, 9]})

    def test_single_scene_has_no_transitions(self):
        rows = [
            {"scene": 1, "frame": k + 1, "G": k + 1, "k": k,
             "pts": k * 512, "sample": k * 1600,
             "original_G": o, "source": f"{o:064x}"}
            for k, o in enumerate([1, 3])
        ]
        result = self.verify(rows=rows, lengths=[2], replace_scene=1, lead=1, lag=1)
        self.assertEqual(result["transitions"], [])
        self.assertEqual(result["cut"], [1, 3])

    def test_custom_rates(self):
        for k, row in enumerate(self.rows):
            row["pts"] = k * 1000
            row["sample"] = k * 2000
        result = self.verify(rate=24, video_rate=24000)
        self.assertEqual((result["samples"], result["ticks"]), (24000, 12000))

    def test_empty_inputs(self):
        self.assert_rejected("rows: 空", rows=[])
        self.assert_rejected("lengths: 空", lengths=[])

    def test_missing_row(self):
        del self.rows[6]
        self.assert_rejected("長さ不整合")

    def test_extra_row(self):
        self.rows.append(dict(self.rows[-1]))
        self.assert_rejected("長さ不整合")

    def test_swapped_rows(self):
        self.rows[6], self.rows[7] = self.rows[7], self.rows[6]
        self.assert_rejected(r"rows\[6\]\.frame: 不整合")

    def test_bool_is_rejected_for_every_integer_key(self):
        for key in _INT_KEYS:
            with self.subTest(key=key):
                original = self.rows[0][key]
                self.rows[0][key] = bool(original)
                self.assert_rejected(rf"rows\[0\]\.{key}: 型誤り")
                self.rows[0][key] = original

    def test_float_is_rejected(self):
        self.rows[1]["pts"] = 512.0
        self.assert_rejected(r"rows\[1\]\.pts: 型誤り")

    def test_timing_drift(self):
        for key in ("pts", "sample"):
            with self.subTest(key=key):
                self.rows[7][key] += 1
                self.assert_rejected(rf"rows\[7\]\.{key}: 不整合")
                self.rows[7][key] -= 1

    def test_frame_not_reset_at_boundary(self):
        self.rows[3]["frame"] = 4
        self.assert_rejected(r"rows\[3\]\.frame: 不整合")

    def test_scene_not_advanced_at_boundary(self):
        self.rows[8]["scene"] = 2
        self.assert_rejected(r"rows\[8\]\.scene: 不整合")

    def test_cut_one_frame_early_or_late(self):
        self.rows[4]["original_G"] = 8
        self.assert_rejected(r"rows\[4\]\.original_G: 不整合")
        self.rows[4]["original_G"] = 5
        self.rows[5]["original_G"] = 6
        self.assert_rejected(r"rows\[5\]\.original_G: 不整合")

    def test_lag_must_continue_into_later_scenes(self):
        self.rows[8]["original_G"] = 9
        self.assert_rejected(r"rows\[8\]\.original_G: 不整合")

    def test_hidden_duplicate_original_number(self):
        self.rows[7]["original_G"] = self.rows[6]["original_G"]
        self.assert_rejected(r"rows\[7\]\.original_G: 不整合")

    def test_duplicate_hash(self):
        self.rows[10]["source"] = self.rows[2]["source"]
        self.assert_rejected(r"rows\[10\]\.source: ハッシュ重複")

    def test_invalid_hash_format(self):
        for bad in ("A" * 64, "a" * 63, "g" * 64, "a" * 64 + "\n", None):
            with self.subTest(source=bad):
                self.rows[0]["source"] = bad
                self.assert_rejected(r"rows\[0\]\.source: 64 桁")

    def test_missing_key_and_non_dict_row(self):
        del self.rows[2]["sample"]
        self.assert_rejected(r"rows\[2\]\.sample: 必須キーの欠落")
        self.rows[2] = None
        self.assert_rejected(r"rows\[2\]: 辞書が必要")

    def test_invalid_containers(self):
        self.assert_rejected("rows: list", rows=iter(self.rows))
        self.assert_rejected("lengths: list", lengths=12)

    def test_invalid_parameters(self):
        cases = [
            ("lengths", [3, 0, 9]), ("lengths", [3, True, 8]),
            ("replace_scene", 0), ("replace_scene", 4), ("replace_scene", True),
            ("lead", 0), ("lead", 5), ("lead", True),
            ("lag", 0), ("lag", -1), ("lag", True),
            ("rate", 0), ("rate", True),
            ("audio_rate", 44101), ("video_rate", 15361),
        ]
        for name, value in cases:
            with self.subTest(name=name, value=value):
                self.assert_rejected(f"^{name}", **{name: value})

    def test_input_is_not_modified(self):
        before = [dict(row) for row in self.rows]
        self.verify()
        self.assertEqual(self.rows, before)
        self.assertEqual(self.lengths, [3, 5, 4])


if __name__ == "__main__":
    unittest.main()
