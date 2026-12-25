#!/usr/bin/env python3
"""inspect_render_01s.py の単体・統合テスト（標準ライブラリのみ）。"""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

VERIFY_DIR = Path(__file__).resolve().parent
if str(VERIFY_DIR) not in sys.path:
    sys.path.insert(0, str(VERIFY_DIR))

import inspect_render_01s as mod


# ---------------------------------------------------------------------------
# 合成フレーム生成ヘルパ（96x54 等の 8bit グレースケール）
# ---------------------------------------------------------------------------
W = 48
H = 27
FPS = 24.0


def make_gradient_frame(t: float, width: int = W, height: int = H, phase: float = 0.0) -> bytes:
    """ゆっくり動く斜めグラデーション（低速カメラ移動の模擬）。"""
    buf = bytearray(width * height)
    idx = 0
    for y in range(height):
        for x in range(width):
            val = (
                128.0
                + 60.0 * math.sin((x + t * 0.8) * 0.18 + phase)
                + 45.0 * math.cos((y + t * 0.4) * 0.22 - phase * 0.5)
            )
            buf[idx] = max(25, min(230, int(val)))
            idx += 1
    return bytes(buf)


def make_alt_scene_frame(t: float, width: int = W, height: int = H) -> bytes:
    """グラデーションと全く別絵柄（同心円リング＋暗め基調）で滑らかに動く別シーン模擬。"""
    buf = bytearray(width * height)
    cx = width * 0.5 + math.sin(t * 0.08) * 3.0
    cy = height * 0.5 + math.cos(t * 0.08) * 2.0
    idx = 0
    for y in range(height):
        for x in range(width):
            dist = math.hypot(x - cx, y - cy)
            val = 85.0 + 55.0 * math.sin(dist * 0.55 - t * 0.15)
            buf[idx] = max(25, min(220, int(val)))
            idx += 1
    return bytes(buf)


def make_solid_frame(luma: int, width: int = W, height: int = H) -> bytes:
    return bytes([luma]) * (width * height)


def _find_ffmpeg_or_none() -> str | None:
    try:
        return mod.find_ffmpeg()
    except mod.FfmpegNotFound:
        return None


# ---------------------------------------------------------------------------
# 解析コア単体テスト（ffmpeg 不要）
# ---------------------------------------------------------------------------
class AnalyzeFramesTests(unittest.TestCase):
    def test_smooth_gradient_has_zero_fail(self) -> None:
        """ゆっくり動くグラデーションでは FAIL=0 かつカット検出 0。"""
        frames = [make_gradient_frame(i) for i in range(96)]
        res = mod.analyze_frames(frames, W, H, FPS)
        s = res["summary"]
        self.assertEqual(s["verdict"], "PASS")
        self.assertEqual(s["fail_count"], 0)
        self.assertEqual(s["cut_count"], 0)
        self.assertEqual(s["freeze_count"], 0)
        self.assertEqual(len(res["metrics"]), 96)
        self.assertEqual(len(res["deciseconds"]), 40)

    def test_hard_cut_detected_once(self) -> None:
        """途中に別絵柄へのハードカットを挿入すると hard_cut を 1 件検出する。"""
        cut_frame = 48
        frames = [make_gradient_frame(i) for i in range(cut_frame)] + [
            make_alt_scene_frame(i) for i in range(cut_frame, 96)
        ]
        res = mod.analyze_frames(frames, W, H, FPS)
        s = res["summary"]
        self.assertEqual(s["verdict"], "FAIL")
        self.assertEqual(s["cut_count"], 1)
        cuts = [e for e in res["events"] if e["type"] == "hard_cut"]
        self.assertEqual(len(cuts), 1)
        self.assertEqual(cuts[0]["frame"], cut_frame)
        self.assertEqual(cuts[0]["severity"], mod.FAIL)
        self.assertAlmostEqual(cuts[0]["time_s"], 2.0, places=1)

    def test_freeze_12_frames_detected(self) -> None:
        """途中に同一フレーム 12 連続（フリーズ）を挿入すると freeze FAIL を検出する。"""
        freeze_start = 30
        freeze_len = 12
        frames: list[bytes] = []
        for i in range(freeze_start):
            frames.append(make_gradient_frame(i))
        held = make_gradient_frame(freeze_start)
        for _ in range(freeze_len):
            frames.append(held)
        for i in range(freeze_start + 1, 80):
            frames.append(make_gradient_frame(i))

        res = mod.analyze_frames(frames, W, H, FPS)
        s = res["summary"]
        self.assertEqual(s["verdict"], "FAIL")
        self.assertEqual(s["freeze_fail_count"], 1)
        freezes = [e for e in res["events"] if e["type"] == "freeze"]
        self.assertEqual(len(freezes), 1)
        self.assertEqual(freezes[0]["frame"], freeze_start)
        self.assertEqual(freezes[0]["frame_end"], freeze_start + freeze_len - 1)
        self.assertEqual(freezes[0]["duration_frames"], freeze_len)
        self.assertEqual(freezes[0]["severity"], mod.FAIL)

    def test_cut_inside_declared_wipe_becomes_warn(self) -> None:
        """宣言済みワイプ区間内の急変は FAIL ではなく WARN に格下げされる。"""
        cut_frame = 48
        frames = [make_gradient_frame(i) for i in range(cut_frame)] + [
            make_alt_scene_frame(i) for i in range(cut_frame, 96)
        ]
        wipes = [mod.Wipe(frame_start=45, frame_end=52, occluder="window_frame")]
        res = mod.analyze_frames(frames, W, H, FPS, wipes=wipes)
        s = res["summary"]
        self.assertEqual(s["verdict"], "PASS")
        self.assertEqual(s["fail_count"], 0)
        self.assertEqual(s["cut_count"], 0)
        self.assertEqual(s["cut_count_in_wipes"], 1)
        cuts = [e for e in res["events"] if e["type"] == "hard_cut"]
        self.assertEqual(len(cuts), 1)
        self.assertEqual(cuts[0]["severity"], mod.WARN)
        self.assertEqual(cuts[0]["wipe"], "window_frame")

    def test_black_and_white_flash_and_head_tail_black(self) -> None:
        """途中の黒/白フラッシュは FAIL、先頭/末尾の黒フレームは INFO（FAIL にならない）。"""
        frames = (
            [make_solid_frame(0)] * 3
            + [make_gradient_frame(i) for i in range(30)]
            + [make_solid_frame(0)] * 2  # 黒フラッシュ (f33-34)
            + [make_gradient_frame(i) for i in range(30, 60)]
            + [make_solid_frame(250)] * 2  # 白フラッシュ (f65-66)
            + [make_gradient_frame(i) for i in range(60, 85)]
            + [make_solid_frame(0)] * 3
        )
        res = mod.analyze_frames(frames, W, H, FPS)
        types = {(e["type"], e["severity"]) for e in res["events"]}
        self.assertIn(("black_head", mod.INFO), types)
        self.assertIn(("black_tail", mod.INFO), types)
        self.assertIn(("black_flash", mod.FAIL), types)
        self.assertIn(("white_flash", mod.FAIL), types)
        self.assertEqual(res["summary"]["flash_count"], 2)
        self.assertEqual(res["summary"]["verdict"], "FAIL")

    def test_glitch_single_frame_detected(self) -> None:
        """1フレームだけ別絵になって戻る異常は glitch_frame として 1 件検出。"""
        frames = [make_gradient_frame(i) for i in range(72)]
        frames[36] = make_alt_scene_frame(36)
        res = mod.analyze_frames(frames, W, H, FPS)
        glitches = [e for e in res["events"] if e["type"] == "glitch_frame"]
        self.assertEqual(len(glitches), 1)
        self.assertEqual(glitches[0]["frame"], 36)
        self.assertEqual(glitches[0]["severity"], mod.FAIL)


# ---------------------------------------------------------------------------
# ワイプ JSON 読込・ffmpeg 探索・CLI（raw-gray）テスト
# ---------------------------------------------------------------------------
class WipesAndCliTests(unittest.TestCase):
    def test_load_wipes_formats(self) -> None:
        """配列・wipesキー・camera_master_spec形式のいずれも読み込める。"""
        with tempfile.TemporaryDirectory() as tmp:
            p_list = Path(tmp) / "list.json"
            p_list.write_text(
                json.dumps([{"frame_start": 40, "frame_end": 50, "occluder": "sun"}]),
                encoding="utf-8",
            )
            w1 = mod.load_wipes(str(p_list), FPS)
            self.assertEqual(len(w1), 1)
            self.assertEqual((w1[0].frame_start, w1[0].frame_end, w1[0].occluder), (40, 50, "sun"))

            p_dict = Path(tmp) / "wipes.json"
            p_dict.write_text(
                json.dumps({"wipes": [{"frame_start": 100, "frame_end": 110}]}),
                encoding="utf-8",
            )
            w2 = mod.load_wipes(str(p_dict), FPS)
            self.assertEqual((w2[0].frame_start, w2[0].frame_end), (100, 110))

            # Blender camera_master_spec.json 形式（scene frame_start=1 の 1 始まり）
            p_spec = Path(tmp) / "camera_master_spec.json"
            p_spec.write_text(
                json.dumps(
                    {
                        "timeline": {"frame_start": 1, "frame_end": 1800, "fps": 24},
                        "foreground_wipes": [
                            {"frame_start": 121, "frame_end": 131, "occluder": "steam"}
                        ],
                    }
                ),
                encoding="utf-8",
            )
            w3 = mod.load_wipes(str(p_spec), FPS)
            self.assertEqual((w3[0].frame_start, w3[0].frame_end, w3[0].occluder), (120, 130, "steam"))

            # 可変 FPS 換算: 24fps マスター仕様のフレーム番号を 12fps / 16fps 動画へ正確に換算する
            w_12fps = mod.load_wipes(str(p_spec), 12.0)
            self.assertEqual((w_12fps[0].frame_start, w_12fps[0].frame_end), (60, 65))
            w_16fps = mod.load_wipes(str(p_spec), 16.0)
            self.assertEqual((w_16fps[0].frame_start, w_16fps[0].frame_end), (80, 87))

            # v3 transitions 配列: dual_layer_* は換算取込し、single_space_pullback は除外する
            p_v3 = Path(tmp) / "v3_spec.json"
            p_v3.write_text(
                json.dumps(
                    {
                        "fps": 24,
                        "frame_start": 1,
                        "transitions": [
                            {"id": "T1", "frame_start": 229, "frame_end": 289, "effect_type": "dual_layer_light_sweep"},
                            {"id": "T3", "frame_start": 649, "frame_end": 793, "effect_type": "single_space_pullback"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            w_v3_12 = mod.load_wipes(str(p_v3), 12.0)
            self.assertEqual(len(w_v3_12), 1)
            self.assertEqual(
                (w_v3_12[0].frame_start, w_v3_12[0].frame_end, w_v3_12[0].occluder),
                (114, 144, "dual_layer_light_sweep"),
            )

    def test_missing_ffmpeg_exits_with_code_2(self) -> None:
        """ffmpeg が見つからない場合は明確なメッセージで exit 2 を返す。"""
        with tempfile.TemporaryDirectory() as tmp:
            dummy_mp4 = Path(tmp) / "dummy.mp4"
            dummy_mp4.write_bytes(b"not a real mp4")
            err = io.StringIO()
            with (
                mock.patch.dict(os.environ, {}, clear=True),
                mock.patch.object(mod.shutil, "which", return_value=None),
                mock.patch.dict(sys.modules, {"imageio_ffmpeg": None}),
                contextlib.redirect_stderr(err),
            ):
                code = mod.main([str(dummy_mp4), "--out", str(Path(tmp) / "out")])
            self.assertEqual(code, mod.EXIT_ERROR)
            self.assertIn("ffmpeg が見つかりません", err.getvalue())

    def test_cli_raw_gray_pass_and_fail_reports(self) -> None:
        """--raw-gray モードで report.json / report.md と exit code (0/1) を検証。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # 1) 滑らかな動画 -> exit 0
            smooth = b"".join(make_gradient_frame(i) for i in range(72))
            raw_ok = tmp_path / "ok.raw"
            raw_ok.write_bytes(smooth)
            out_ok = tmp_path / "out_ok"
            code = mod.main(
                [
                    "--raw-gray",
                    str(raw_ok),
                    "--analysis-size",
                    f"{W}x{H}",
                    "--fps",
                    "24",
                    "--out",
                    str(out_ok),
                    "--quiet",
                ]
            )
            self.assertEqual(code, mod.EXIT_OK)
            rep_ok = json.loads((out_ok / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep_ok["summary"]["verdict"], "PASS")
            md_ok = (out_ok / "report.md").read_text(encoding="utf-8")
            self.assertIn("カット 0 か: はい", md_ok)

            # 2) ハードカット入り -> exit 1
            cut_frames = [make_gradient_frame(i) for i in range(36)] + [
                make_alt_scene_frame(i) for i in range(36, 72)
            ]
            raw_cut = tmp_path / "cut.raw"
            raw_cut.write_bytes(b"".join(cut_frames))
            out_cut = tmp_path / "out_cut"
            code = mod.main(
                [
                    "--raw-gray",
                    str(raw_cut),
                    "--analysis-size",
                    f"{W}x{H}",
                    "--fps",
                    "24",
                    "--out",
                    str(out_cut),
                    "--quiet",
                ]
            )
            self.assertEqual(code, mod.EXIT_FAIL)
            rep_cut = json.loads((out_cut / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep_cut["summary"]["cut_count"], 1)
            md_cut = (out_cut / "report.md").read_text(encoding="utf-8")
            self.assertIn("カット 0 か: いいえ", md_cut)
            self.assertIn("hard_cut", md_cut)


# ---------------------------------------------------------------------------
# ffmpeg 統合テスト（ffmpeg が使える環境でのみ実行）
# ---------------------------------------------------------------------------
class FfmpegIntegrationTests(unittest.TestCase):
    @unittest.skipUnless(_find_ffmpeg_or_none() is not None, "ffmpeg が見つからないためスキップ")
    def test_cli_with_generated_mp4_smooth_and_cut(self) -> None:
        ffmpeg = _find_ffmpeg_or_none()
        assert ffmpeg is not None

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            smooth_mp4 = tmp_path / "smooth.mp4"
            # testsrc の連続映像（3秒・24fps・320x180）
            subprocess.run(
                [
                    ffmpeg,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc=duration=3:size=320x180:rate=24",
                    "-c:v",
                    "mpeg4",
                    "-q:v",
                    "4",
                    str(smooth_mp4),
                ],
                check=True,
            )

            out_smooth = tmp_path / "out_smooth"
            code = mod.main(
                [str(smooth_mp4), "--ffmpeg", ffmpeg, "--out", str(out_smooth), "--quiet"]
            )
            self.assertEqual(code, mod.EXIT_OK)
            report = json.loads((out_smooth / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["verdict"], "PASS")
            self.assertEqual(report["frame_count"], 72)
            self.assertTrue((out_smooth / "report.md").is_file())
            sheets = sorted((out_smooth / "sheets").glob("sheet_*.jpg"))
            self.assertGreaterEqual(len(sheets), 1)
            md_text = (out_smooth / "report.md").read_text(encoding="utf-8")
            self.assertIn("sheet_001.jpg", md_text)

            # 1.5秒地点で testsrc -> smptebars へハードカットする MP4
            cut_mp4 = tmp_path / "cut.mp4"
            subprocess.run(
                [
                    ffmpeg,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc=duration=1.5:size=320x180:rate=24",
                    "-f",
                    "lavfi",
                    "-i",
                    "smptebars=duration=1.5:size=320x180:rate=24",
                    "-filter_complex",
                    "[0:v][1:v]concat=n=2:v=1:a=0[v]",
                    "-map",
                    "[v]",
                    "-c:v",
                    "mpeg4",
                    "-q:v",
                    "4",
                    str(cut_mp4),
                ],
                check=True,
            )

            out_cut = tmp_path / "out_cut"
            code_cut = mod.main(
                [str(cut_mp4), "--ffmpeg", ffmpeg, "--out", str(out_cut), "--quiet"]
            )
            self.assertEqual(code_cut, mod.EXIT_FAIL)
            rep_cut = json.loads((out_cut / "report.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(rep_cut["summary"]["cut_count"], 1)

            # ワイプ区間を宣言すれば WARN に格下げされ PASS（exit 0）になる
            wipes_json = tmp_path / "wipes.json"
            wipes_json.write_text(
                json.dumps({"wipes": [{"frame_start": 34, "frame_end": 38, "occluder": "cloud"}]}),
                encoding="utf-8",
            )
            out_wipe = tmp_path / "out_wipe"
            code_wipe = mod.main(
                [
                    str(cut_mp4),
                    "--ffmpeg",
                    ffmpeg,
                    "--allow-wipes",
                    str(wipes_json),
                    "--out",
                    str(out_wipe),
                    "--quiet",
                ]
            )
            self.assertEqual(code_wipe, mod.EXIT_OK)
            rep_wipe = json.loads((out_wipe / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep_wipe["summary"]["cut_count"], 0)
            self.assertGreaterEqual(rep_wipe["summary"]["cut_count_in_wipes"], 1)


if __name__ == "__main__":
    unittest.main()
