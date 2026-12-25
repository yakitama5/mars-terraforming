#!/usr/bin/env python3
"""ワンカット・プリビズ MP4 を 0.1 秒単位で検品する CLI（標準ライブラリのみ）。

Colab で Blender レンダリングした MP4（24fps・約70〜85秒）を ffmpeg で
縮小グレースケール rawvideo に展開し、フレーム間の

- 平均絶対輝度差（diff）
- 輝度ヒストグラム距離（hist_dist, 全変動距離 0..1）
- 平均輝度（mean_luma）/ 空間標準偏差（std_luma）

を算出して、以下を検出する。

- ``hard_cut``      : 単発の急変（局所中央値比）。ハードカット疑い → FAIL
- ``glitch_frame``  : 1フレームだけ別絵になって戻る → FAIL
- ``freeze``        : 同一フレームが N 連続（カクつき）→ FAIL（先頭/末尾の保持は WARN）
- ``stutter``       : 1秒内に重複フレームが多発（コマ落ち的なカクつき）→ WARN
- ``black_flash`` / ``white_flash`` : 途中の短い黒/白フレーム → FAIL
- ``black_segment`` / ``white_segment`` : 途中の長い黒/白区間（暗転/白転）→ WARN
- ``luma_jump``     : 平均輝度の跳ね → WARN
- ``jolt``          : カットほどではない急な動き（ガクつき/急加速）→ WARN

``--allow-wipes`` で宣言済み前景ワイプ区間を渡すと、区間内の急変
（hard_cut / glitch_frame / flash / luma_jump / jolt）は FAIL → WARN に格下げする。

解析コアは :func:`analyze_frames` （bytes のフレーム列, width, height, fps を
受け取る純粋関数）で、ffmpeg 無しでテストできる。

使用例::

    python3 tools/previs_onecut/verify/inspect_render_01s.py render.mp4 \\
        --out out/inspect --allow-wipes docs/opening-previs/blender-onecut/camera_master_spec.json

終了コード: 0 = FAIL なし, 1 = FAIL あり, 2 = ffmpeg 不在・入力エラー。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field, fields
from typing import Any, Iterable, Sequence

# ---------------------------------------------------------------------------
# 調整用の既定値（すべて CLI 引数で上書き可能）
# ---------------------------------------------------------------------------
ANALYSIS_WIDTH = 96
ANALYSIS_HEIGHT = 54
HIST_BINS = 32
LOCAL_WINDOW = 12  # 局所中央値の片側フレーム数
MEDIAN_FLOOR = 0.5  # 局所中央値の下限（静止区間で比が発散しないように）

CUT_RATIO = 4.0  # diff / 局所中央値 がこれ以上でカット疑い
CUT_MIN_DIFF = 8.0  # カット疑いに必要な最小 diff（0..255）
CUT_MIN_HIST = 0.30  # ヒストグラム側の判定に必要な最小 hist_dist（0..1）
JOLT_RATIO = 2.5  # カット未満の急な動き（WARN）
JOLT_MIN_DIFF = 4.0

FREEZE_MAX_DIFF = 0.25  # これ以下の diff を「同一フレーム」とみなす
FREEZE_MIN_FRAMES = 6  # 同一フレームがこの枚数以上連続でフリーズ
LOWDETAIL_STD = 6.0  # 空間標準偏差がこれ未満の区間は静止判定が不確か → WARN
STUTTER_MIN_DUPS = 3  # 1秒内の重複フレーム（短い同一列）がこの回数以上で stutter

BLACK_LUMA_MAX = 16.0
WHITE_LUMA_MIN = 239.0
FLASH_MAX_FRAMES = 6  # 途中の黒/白区間がこの枚数以下ならフラッシュ（FAIL）
LUMA_JUMP_MIN = 20.0  # 平均輝度の1フレーム変化がこれ以上
LUMA_JUMP_RATIO = 4.0  # かつ局所中央値比がこれ以上で luma_jump

WIPE_MARGIN_FRAMES = 3  # ワイプ区間の前後に許容するフレーム数

SHEET_FPS = 10  # 0.1 秒刻み
SHEET_COLS = 10
SHEET_ROWS = 6  # 1枚 = 60 コマ = 6 秒
SHEET_SCALE_WIDTH = 320
MAX_EVENT_THUMBS = 30

FAIL = "FAIL"
WARN = "WARN"
INFO = "INFO"

# ワイプ区間内で FAIL → WARN に格下げする種別（フリーズは格下げしない）
WIPE_EXCUSABLE = {
    "hard_cut",
    "glitch_frame",
    "black_flash",
    "white_flash",
    "black_segment",
    "white_segment",
    "luma_jump",
    "jolt",
}

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_ERROR = 2


@dataclass
class Thresholds:
    local_window: int = LOCAL_WINDOW
    median_floor: float = MEDIAN_FLOOR
    cut_ratio: float = CUT_RATIO
    cut_min_diff: float = CUT_MIN_DIFF
    cut_min_hist: float = CUT_MIN_HIST
    jolt_ratio: float = JOLT_RATIO
    jolt_min_diff: float = JOLT_MIN_DIFF
    freeze_max_diff: float = FREEZE_MAX_DIFF
    freeze_min_frames: int = FREEZE_MIN_FRAMES
    lowdetail_std: float = LOWDETAIL_STD
    stutter_min_dups: int = STUTTER_MIN_DUPS
    black_luma_max: float = BLACK_LUMA_MAX
    white_luma_min: float = WHITE_LUMA_MIN
    flash_max_frames: int = FLASH_MAX_FRAMES
    luma_jump_min: float = LUMA_JUMP_MIN
    luma_jump_ratio: float = LUMA_JUMP_RATIO
    wipe_margin_frames: int = WIPE_MARGIN_FRAMES
    hist_bins: int = HIST_BINS


@dataclass
class Wipe:
    """動画フレーム番号（0始まり）で表したワイプ区間（両端含む）。"""

    frame_start: int
    frame_end: int
    occluder: str = ""

    def contains(self, frame: int, margin: int = 0) -> bool:
        return self.frame_start - margin <= frame <= self.frame_end + margin


@dataclass
class Event:
    frame: int
    time_s: float
    type: str
    severity: str
    value: float
    frame_end: int | None = None
    duration_frames: int = 1
    ratio: float | None = None
    note: str = ""
    timecode: str = ""
    wipe: str | None = None


# ---------------------------------------------------------------------------
# 時刻表記
# ---------------------------------------------------------------------------
def round1(seconds: float) -> float:
    """秒を小数1桁へ（0.1秒単位の検品用、切り捨て）。"""
    return math.floor(seconds * 10 + 1e-9) / 10


def timecode(frame: int, fps: float) -> str:
    """``MM:SS.d (fNNNN)`` 形式。"""
    t = frame / fps
    minutes = int(t // 60)
    sec = t - minutes * 60
    return f"{minutes:02d}:{math.floor(sec * 10 + 1e-9) / 10:04.1f} (f{frame})"


def _mmss(seconds: float) -> str:
    minutes = int(seconds // 60)
    sec = seconds - minutes * 60
    return f"{minutes:02d}:{sec:04.1f}"


# ---------------------------------------------------------------------------
# 解析コア（純粋関数）
# ---------------------------------------------------------------------------
def _median(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2:
        return float(s[mid])
    return (s[mid - 1] + s[mid]) / 2.0


def _local_median(series: Sequence[float], index: int, window: int, start: int = 0) -> float:
    """index 自身を除いた ±window の中央値（start 未満は除外）。"""
    lo = max(start, index - window)
    hi = min(len(series), index + window + 1)
    neigh = [series[j] for j in range(lo, hi) if j != index]
    return _median(neigh)


def _mean_abs_diff(a: bytes, b: bytes) -> float:
    if not a:
        return 0.0
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def _histogram(frame: bytes, bins: int) -> list[float]:
    counts = [0] * 256
    for v in frame:
        counts[v] += 1
    width = 256 / bins
    hist = [0.0] * bins
    for v, c in enumerate(counts):
        if c:
            hist[min(bins - 1, int(v / width))] += c
    total = float(len(frame)) or 1.0
    return [h / total for h in hist]


def _luma_stats(frame: bytes) -> tuple[float, float]:
    n = len(frame)
    if n == 0:
        return 0.0, 0.0
    s = sum(frame)
    mean = s / n
    sq = sum(v * v for v in frame)
    var = max(0.0, sq / n - mean * mean)
    return mean, math.sqrt(var)


def compute_metrics(
    frames: Sequence[bytes], width: int, height: int, hist_bins: int = HIST_BINS
) -> list[dict[str, float]]:
    """各フレームの mean_luma / std_luma / diff / hist_dist / luma_delta を返す。"""
    size = width * height
    metrics: list[dict[str, float]] = []
    prev: bytes | None = None
    prev_hist: list[float] | None = None
    prev_mean = 0.0
    for i, frame in enumerate(frames):
        if len(frame) != size:
            raise ValueError(f"frame {i}: expected {size} bytes, got {len(frame)}")
        mean, std = _luma_stats(frame)
        hist = _histogram(frame, hist_bins)
        if prev is None:
            diff = 0.0
            hdist = 0.0
            ldelta = 0.0
        else:
            diff = _mean_abs_diff(frame, prev)
            hdist = 0.5 * sum(abs(p - q) for p, q in zip(hist, prev_hist or hist))
            ldelta = mean - prev_mean
        metrics.append(
            {
                "mean_luma": mean,
                "std_luma": std,
                "diff": diff,
                "hist_dist": hdist,
                "luma_delta": ldelta,
            }
        )
        prev, prev_hist, prev_mean = frame, hist, mean
    return metrics


def _runs(flags: Sequence[bool]) -> list[tuple[int, int]]:
    """True の連続区間 (start, end) を両端含みで返す。"""
    out: list[tuple[int, int]] = []
    start = None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(flags) - 1))
    return out


def _find_wipe(wipes: Sequence[Wipe], frame: int, margin: int) -> Wipe | None:
    for w in wipes:
        if w.contains(frame, margin):
            return w
    return None


def analyze_frames(
    frames: Sequence[bytes],
    width: int,
    height: int,
    fps: float,
    wipes: Sequence[Wipe] = (),
    thresholds: Thresholds | None = None,
) -> dict[str, Any]:
    """フレーム列を解析して ``{"metrics", "events", "summary", ...}`` を返す純粋関数。

    frames: 8bit グレースケール（width*height バイト）のフレーム列。
    wipes: 動画フレーム番号（0始まり）のワイプ区間。
    """
    th = thresholds or Thresholds()
    n = len(frames)
    metrics = compute_metrics(frames, width, height, th.hist_bins)
    diffs = [m["diff"] for m in metrics]
    hists = [m["hist_dist"] for m in metrics]
    abs_ldelta = [abs(m["luma_delta"]) for m in metrics]
    means = [m["mean_luma"] for m in metrics]
    stds = [m["std_luma"] for m in metrics]

    events: list[Event] = []

    def add(frame: int, etype: str, severity: str, value: float, **kw: Any) -> Event:
        ev = Event(
            frame=frame,
            time_s=round1(frame / fps),
            type=etype,
            severity=severity,
            value=round(value, 3),
            timecode=timecode(frame, fps),
            **kw,
        )
        events.append(ev)
        return ev

    # 局所中央値比（frame 0 は差分なしのため除外）
    diff_ratio = [0.0] * n
    hist_ratio = [0.0] * n
    luma_ratio = [0.0] * n
    for i in range(1, n):
        md = max(th.median_floor, _local_median(diffs, i, th.local_window, start=1))
        mh = max(0.01, _local_median(hists, i, th.local_window, start=1))
        ml = max(th.median_floor, _local_median(abs_ldelta, i, th.local_window, start=1))
        diff_ratio[i] = diffs[i] / md
        hist_ratio[i] = hists[i] / mh
        luma_ratio[i] = abs_ldelta[i] / ml
    for i, m in enumerate(metrics):
        m["diff_ratio"] = diff_ratio[i]

    consumed: set[int] = set()  # 他イベントに吸収済みの急変フレーム

    # --- 黒/白フラッシュ・区間 ---
    for kind, flags in (
        ("black", [v <= th.black_luma_max for v in means]),
        ("white", [v >= th.white_luma_min for v in means]),
    ):
        for s, e in _runs(flags):
            length = e - s + 1
            avg = sum(means[s : e + 1]) / length
            if s == 0 or e == n - 1:
                where = "head" if s == 0 else "tail"
                if s == 0 and e == n - 1:
                    where = "all"
                add(
                    s,
                    f"{kind}_{where}",
                    INFO if where != "all" else WARN,
                    avg,
                    frame_end=e,
                    duration_frames=length,
                    note="先頭/末尾の暗転・白転（フェード想定）",
                )
            elif length <= th.flash_max_frames:
                add(
                    s,
                    f"{kind}_flash",
                    FAIL,
                    avg,
                    frame_end=e,
                    duration_frames=length,
                    note=f"途中の{length}フレームだけの{'黒' if kind == 'black' else '白'}フレーム",
                )
            else:
                add(
                    s,
                    f"{kind}_segment",
                    WARN,
                    avg,
                    frame_end=e,
                    duration_frames=length,
                    note="途中の暗転/白転区間（カット代わりの暗転になっていないか確認）",
                )
            consumed.update({s, e + 1})

    # --- カット候補 ---
    def is_cut(i: int) -> bool:
        if diffs[i] >= th.cut_min_diff and diff_ratio[i] >= th.cut_ratio:
            return True
        return (
            hists[i] >= th.cut_min_hist
            and hist_ratio[i] >= th.cut_ratio
            and diffs[i] >= th.cut_min_diff / 2
            and diff_ratio[i] >= th.cut_ratio / 2
        )

    candidates = [i for i in range(1, n) if is_cut(i) and i not in consumed]
    cand_set = set(candidates)
    handled: set[int] = set()
    for i in candidates:
        if i in handled:
            continue
        # 1フレームだけ別絵 → 戻る（i と i+1 が両方急変で、i-1 と i+1 が近い）
        if i + 1 in cand_set and i + 1 < n:
            back = _mean_abs_diff(frames[i - 1], frames[i + 1])
            if back < th.cut_min_diff or back < diffs[i] / th.cut_ratio:
                add(
                    i,
                    "glitch_frame",
                    FAIL,
                    diffs[i],
                    ratio=round(diff_ratio[i], 2),
                    note=f"1フレームだけ別絵（前後の差 {back:.2f}）",
                )
                handled.update({i, i + 1})
                continue
        add(
            i,
            "hard_cut",
            FAIL,
            diffs[i],
            ratio=round(diff_ratio[i], 2),
            note=f"hist_dist={hists[i]:.3f} (x{hist_ratio[i]:.1f})",
        )
        handled.add(i)
    consumed.update(handled)

    # --- 輝度の跳ね / ガクつき（WARN）---
    for i in range(1, n):
        if i in consumed:
            continue
        if abs_ldelta[i] >= th.luma_jump_min and luma_ratio[i] >= th.luma_jump_ratio:
            add(
                i,
                "luma_jump",
                WARN,
                metrics[i]["luma_delta"],
                ratio=round(luma_ratio[i], 2),
                note="平均輝度の急変",
            )
            consumed.add(i)
        elif diffs[i] >= th.jolt_min_diff and diff_ratio[i] >= th.jolt_ratio:
            add(
                i,
                "jolt",
                WARN,
                diffs[i],
                ratio=round(diff_ratio[i], 2),
                note="カット未満の急な画面変化（急加速・ガクつき）",
            )

    # --- フリーズ / スタッター ---
    same = [False] * n  # same[i]: frame i が frame i-1 と同一
    for i in range(1, n):
        same[i] = diffs[i] <= th.freeze_max_diff
    dup_runs: list[tuple[int, int]] = []  # (最初の同一フレーム, 最後の同一フレーム)
    for s, e in _runs(same):
        first = s - 1  # 同一列の先頭（基準フレーム）
        length = e - first + 1  # 同一フレームの枚数
        if length >= th.freeze_min_frames:
            avg_std = sum(stds[first : e + 1]) / length
            at_edge = first == 0 or e == n - 1
            severity = FAIL
            notes = [f"同一フレーム {length} 枚（{length / fps:.2f} 秒）"]
            if at_edge:
                severity = WARN
                notes.append("先頭/末尾の静止保持")
            if avg_std < th.lowdetail_std:
                severity = WARN
                notes.append(f"低ディテール（std={avg_std:.1f}）で静止判定が不確か")
            add(
                first,
                "freeze",
                severity,
                float(length),
                frame_end=e,
                duration_frames=length,
                note="・".join(notes),
            )
        else:
            dup_runs.append((first, e))
    # 1秒窓内の短い重複列の多発
    win = max(1, int(round(fps)))
    reported_until = -1
    for idx, (first, _e) in enumerate(dup_runs):
        if first <= reported_until:
            continue
        group = [r for r in dup_runs[idx:] if r[0] < first + win]
        if len(group) >= th.stutter_min_dups:
            last = group[-1][1]
            add(
                first,
                "stutter",
                WARN,
                float(len(group)),
                frame_end=last,
                duration_frames=last - first + 1,
                note=f"1秒内に重複フレーム列 {len(group)} 回（コマ落ち的なカクつき）",
            )
            reported_until = last

    # --- ワイプ区間での格下げ ---
    for ev in events:
        if not wipes:
            break
        w = _find_wipe(wipes, ev.frame, th.wipe_margin_frames)
        if w is None or ev.type not in WIPE_EXCUSABLE:
            continue
        ev.wipe = w.occluder or f"{w.frame_start}-{w.frame_end}"
        if ev.severity == FAIL:
            ev.severity = WARN
            ev.note = (ev.note + "・" if ev.note else "") + f"宣言済みワイプ区間内（{ev.wipe}）"

    events.sort(key=lambda e: (e.frame, e.type))
    summary = summarize(events, n, fps)
    return {
        "frame_count": n,
        "fps": fps,
        "duration_s": round(n / fps, 3) if fps else 0.0,
        "analysis_width": width,
        "analysis_height": height,
        "thresholds": asdict(th),
        "wipes": [asdict(w) for w in wipes],
        "metrics": metrics,
        "events": [asdict(e) for e in events],
        "summary": summary,
        "deciseconds": decisecond_timeline(metrics, events, fps),
    }


def summarize(events: Sequence[Event], frame_count: int, fps: float) -> dict[str, Any]:
    def count(pred) -> int:
        return sum(1 for e in events if pred(e))

    cut_types = {"hard_cut", "glitch_frame"}
    fail_count = count(lambda e: e.severity == FAIL)
    return {
        "verdict": "FAIL" if fail_count else "PASS",
        "fail_count": fail_count,
        "warn_count": count(lambda e: e.severity == WARN),
        "info_count": count(lambda e: e.severity == INFO),
        "cut_count": count(lambda e: e.type in cut_types and e.wipe is None),
        "cut_count_in_wipes": count(lambda e: e.type in cut_types and e.wipe is not None),
        "freeze_count": count(lambda e: e.type == "freeze"),
        "freeze_fail_count": count(lambda e: e.type == "freeze" and e.severity == FAIL),
        "flash_count": count(lambda e: e.type.endswith("_flash")),
        "stutter_count": count(lambda e: e.type == "stutter"),
        "luma_jump_count": count(lambda e: e.type == "luma_jump"),
        "jolt_count": count(lambda e: e.type == "jolt"),
        "frame_count": frame_count,
        "duration_s": round(frame_count / fps, 3) if fps else 0.0,
    }


_SYMBOL = {
    "hard_cut": "C",
    "glitch_frame": "G",
    "freeze": "F",
    "stutter": "s",
    "black_flash": "B",
    "white_flash": "W",
    "black_segment": "b",
    "white_segment": "w",
    "black_head": "_",
    "black_tail": "_",
    "black_all": "_",
    "white_head": "^",
    "white_tail": "^",
    "white_all": "^",
    "luma_jump": "L",
    "jolt": "j",
}


def decisecond_timeline(
    metrics: Sequence[dict[str, float]], events: Sequence[Event], fps: float
) -> list[dict[str, Any]]:
    """0.1 秒ごとの集計（最大 diff・最大比・平均輝度・記号）。"""
    if not metrics or fps <= 0:
        return []
    buckets = int(math.ceil(len(metrics) / fps * 10 - 1e-9))
    out: list[dict[str, Any]] = []
    for b in range(buckets):
        f0 = int(math.ceil(b * fps / 10 - 1e-9))
        f1 = min(len(metrics), int(math.ceil((b + 1) * fps / 10 - 1e-9)))
        if f1 <= f0:
            f1 = min(len(metrics), f0 + 1)
        seg = metrics[f0:f1]
        out.append(
            {
                "t": round(b / 10, 1),
                "frame_start": f0,
                "frame_end": f1 - 1,
                "max_diff": round(max(m["diff"] for m in seg), 3),
                "max_diff_ratio": round(max(m.get("diff_ratio", 0.0) for m in seg), 2),
                "mean_luma": round(sum(m["mean_luma"] for m in seg) / len(seg), 2),
                "symbols": "",
            }
        )
    for e in events:
        sym = _SYMBOL.get(e.type, "?")
        end = e.frame_end if e.frame_end is not None else e.frame
        b0 = int(e.frame / fps * 10 + 1e-9)
        b1 = int(end / fps * 10 + 1e-9)
        for b in range(max(0, b0), min(len(out), b1 + 1)):
            if sym not in out[b]["symbols"]:
                out[b]["symbols"] += sym
    return out


# ---------------------------------------------------------------------------
# ワイプ定義の読み込み
# ---------------------------------------------------------------------------
_START_KEYS = ("frame_start", "start_frame", "start")
_END_KEYS = ("frame_end", "end_frame", "end")
_TSTART_KEYS = ("time_start", "start_s", "t_start", "start_sec")
_TEND_KEYS = ("time_end", "end_s", "t_end", "end_sec")
_SCENE_START_KEYS = ("frame_start", "FRAME_START", "scene_frame_start")
_FPS_KEYS = ("fps", "FPS", "source_fps", "master_fps")


def _first(d: dict, keys: Iterable[str]) -> Any:
    for k in keys:
        if k in d and isinstance(d[k], (int, float)) and not isinstance(d[k], bool):
            return d[k]
    return None


def _collect_wipe_dicts(node: Any, in_wipe: bool, out: list[dict]) -> None:
    if isinstance(node, dict):
        has_range = (_first(node, _START_KEYS) is not None and _first(node, _END_KEYS) is not None) or (
            _first(node, _TSTART_KEYS) is not None and _first(node, _TEND_KEYS) is not None
        )
        is_transition = "effect_type" in node or "occluder" in node
        if has_range and (in_wipe or is_transition):
            # single_space_pullback has zero set switch, so hard cuts must NOT be excused there
            if str(node.get("effect_type", "")).lower() != "single_space_pullback":
                out.append(node)
            return
        for k, v in node.items():
            kl = str(k).lower()
            _collect_wipe_dicts(v, in_wipe or "wipe" in kl or "transition" in kl, out)
    elif isinstance(node, list):
        for v in node:
            _collect_wipe_dicts(v, in_wipe, out)


def _extract_source_fps(data: Any) -> float | None:
    if not isinstance(data, dict):
        return None
    val = _first(data, _FPS_KEYS)
    if val is not None and float(val) > 0:
        return float(val)
    for key in ("timeline", "scene", "meta", "render"):
        sub = data.get(key)
        if isinstance(sub, dict):
            val = _first(sub, _FPS_KEYS)
            if val is not None and float(val) > 0:
                return float(val)
    return None


def load_wipes(
    path: str,
    fps: float,
    frame_base: int | None = None,
    source_fps: float | None = None,
) -> list[Wipe]:
    """ワイプ/トランジション JSON を読み、動画フレーム番号（0始まり・動画fps基準）の区間に変換する。

    受け付ける形式:
      - ``[{"frame_start":..,"frame_end":..}, ...]``（トップレベルの配列は全件ワイプ扱い）
      - ``{"wipes": [...]}`` / ``{"WIPES": [...]}`` / ``{"transitions": [...]}``
      - camera_master_spec.json 等: キー名に ``wipe`` / ``transition`` を含む配下、または
        ``occluder`` / ``effect_type`` を持つ dict を再帰的に収集（``single_space_pullback`` は除外）。
      - 秒指定（``time_start``/``time_end`` 等）も可。
    可変 FPS 換算:
      JSON に記録された ``fps``（例: 24fps）と検品対象動画の ``fps``（例: 12fps / 16fps）が
      異なる場合、``(frame - frame_base) * (fps / source_fps)`` で正確に動画側フレーム番号へ換算する。
    """
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    raw: list[dict] = []
    if isinstance(data, list):
        raw = [d for d in data if isinstance(d, dict)]
    else:
        _collect_wipe_dicts(data, False, raw)
    if frame_base is None:
        base = None
        if isinstance(data, dict):
            base = _first(data, _SCENE_START_KEYS)
            if base is None and isinstance(data.get("frame_range"), list) and data["frame_range"]:
                if isinstance(data["frame_range"][0], int):
                    base = data["frame_range"][0]
            if base is None:
                for key in ("scene", "timeline", "meta", "render"):
                    sub = data.get(key)
                    if isinstance(sub, dict):
                        base = _first(sub, _SCENE_START_KEYS)
                        if base is None and isinstance(sub.get("frame_range"), list) and sub["frame_range"]:
                            if isinstance(sub["frame_range"][0], int):
                                base = sub["frame_range"][0]
                        if base is not None:
                            break
        frame_base = int(base) if base is not None else 0
    resolved_source_fps = source_fps if (source_fps and source_fps > 0) else _extract_source_fps(data)
    fps_scale = (float(fps) / float(resolved_source_fps)) if (resolved_source_fps and resolved_source_fps > 0 and fps > 0) else 1.0
    wipes: list[Wipe] = []
    for d in raw:
        fs = _first(d, _START_KEYS)
        fe = _first(d, _END_KEYS)
        if fs is not None and fe is not None:
            s_raw = (float(fs) - frame_base) * fps_scale
            e_raw = (float(fe) - frame_base) * fps_scale
            s = int(math.floor(s_raw + 1e-9))
            e = int(math.ceil(e_raw - 1e-9))
        else:
            ts = float(_first(d, _TSTART_KEYS))
            te = float(_first(d, _TEND_KEYS))
            s, e = int(math.floor(ts * fps)), int(math.ceil(te * fps))
        if e < s:
            s, e = e, s
        occ = d.get("occluder") or d.get("effect_type") or d.get("name") or d.get("id") or ""
        wipes.append(Wipe(frame_start=s, frame_end=e, occluder=str(occ)))
    wipes.sort(key=lambda w: w.frame_start)
    return wipes


# ---------------------------------------------------------------------------
# ffmpeg 連携
# ---------------------------------------------------------------------------
class FfmpegNotFound(RuntimeError):
    pass


def find_ffmpeg(explicit: str | None = None) -> str:
    """``--ffmpeg`` > 環境変数 FFMPEG > PATH > imageio_ffmpeg の順に探索。"""
    tried: list[str] = []
    for label, cand in (("--ffmpeg", explicit), ("FFMPEG", os.environ.get("FFMPEG"))):
        if cand:
            resolved = shutil.which(cand) or (cand if os.path.isfile(cand) else None)
            if resolved:
                return resolved
            tried.append(f"{label}={cand}（見つからない）")
    path = shutil.which("ffmpeg")
    if path:
        return path
    tried.append("PATH 上の ffmpeg（無し）")
    try:
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.isfile(exe):
            return exe
        tried.append("imageio_ffmpeg（バイナリ無し）")
    except Exception as exc:  # noqa: BLE001
        tried.append(f"imageio_ffmpeg（{type(exc).__name__}）")
    raise FfmpegNotFound(
        "ffmpeg が見つかりません。--ffmpeg /path/to/ffmpeg か環境変数 FFMPEG を指定するか、"
        "Colab では `apt-get install -y ffmpeg` / `pip install imageio-ffmpeg` を実行してください。"
        " 探索: " + " / ".join(tried)
    )


def probe_video(ffmpeg: str, path: str) -> dict[str, Any]:
    """``ffmpeg -i`` の stderr から fps / 解像度 / 尺を読む（ffprobe 不要）。"""
    proc = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", path], capture_output=True, text=True, errors="replace"
    )
    text = proc.stderr
    info: dict[str, Any] = {"fps": None, "width": None, "height": None, "duration_s": None}
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if m:
        info["duration_s"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    for line in text.splitlines():
        if "Video:" not in line:
            continue
        r = re.search(r"(\d{2,5})x(\d{2,5})", line)
        if r:
            info["width"], info["height"] = int(r.group(1)), int(r.group(2))
        f = re.search(r"([\d.]+)\s*fps", line) or re.search(r"([\d.]+)\s*tbr", line)
        if f:
            info["fps"] = float(f.group(1))
        break
    if info["width"] is None:
        raise RuntimeError(f"動画ストリームを読めません: {path}\n{text[-800:]}")
    return info


def read_gray_frames(
    ffmpeg: str, path: str, width: int, height: int
) -> list[bytes]:
    """ffmpeg で縮小グレースケール rawvideo を stdout パイプで読み込む。"""
    size = width * height
    vf = f"scale={width}:{height}:flags=area,format=gray"
    last_err = ""
    for sync in (["-fps_mode", "passthrough"], ["-vsync", "passthrough"]):
        cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", path, "-an", "-sn",
               "-vf", vf, *sync, "-f", "rawvideo", "-pix_fmt", "gray", "-"]
        with tempfile.TemporaryFile() as err:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err)
            frames: list[bytes] = []
            assert proc.stdout is not None
            while True:
                buf = proc.stdout.read(size)
                if not buf or len(buf) < size:
                    break
                frames.append(buf)
            proc.stdout.close()
            code = proc.wait()
            err.seek(0)
            last_err = err.read().decode("utf-8", "replace")
        if code == 0 and frames:
            return frames
    raise RuntimeError(f"ffmpeg でのデコードに失敗しました: {last_err[-800:]}")


def write_contact_sheets(ffmpeg: str, path: str, out_dir: str) -> list[str]:
    """0.1 秒刻み（fps=10）・10x6 タイル（1枚6秒）の検品シートを書き出す。"""
    os.makedirs(out_dir, exist_ok=True)
    pattern = os.path.join(out_dir, "sheet_%03d.jpg")
    vf = f"fps={SHEET_FPS},scale={SHEET_SCALE_WIDTH}:-2,tile={SHEET_COLS}x{SHEET_ROWS}"
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-an",
           "-vf", vf, "-q:v", "3", pattern]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"検品シートの書き出しに失敗: {proc.stderr[-800:]}")
    return sorted(
        os.path.join(out_dir, f) for f in os.listdir(out_dir)
        if f.startswith("sheet_") and f.endswith(".jpg")
    )


def write_event_thumbs(
    ffmpeg: str, path: str, out_dir: str, events: Sequence[dict], limit: int
) -> dict[int, str]:
    """FAIL/WARN イベントの直前・当該フレームを横並び JPG にする（events の添字をキーに返す）。"""
    os.makedirs(out_dir, exist_ok=True)
    out: dict[int, str] = {}
    written = 0
    for idx, e in enumerate(events):
        if written >= limit:
            break
        if e["severity"] not in (FAIL, WARN):
            continue
        f = int(e["frame"])
        a = max(0, f - 1)
        name = f"event_{written + 1:03d}_f{f}_{e['type']}.jpg"
        dst = os.path.join(out_dir, name)
        vf = (f"select='eq(n\\,{a})+eq(n\\,{f})',scale={SHEET_SCALE_WIDTH}:-2,"
              f"tile={2 if a != f else 1}x1")
        for sync in (["-fps_mode", "passthrough"], ["-vsync", "0"]):
            cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-an",
                   "-vf", vf, *sync, "-frames:v", "1", "-q:v", "3", dst]
            proc = subprocess.run(cmd, capture_output=True)
            if proc.returncode == 0 and os.path.isfile(dst):
                out[idx] = name
                written += 1
                break
    return out


# ---------------------------------------------------------------------------
# レポート出力
# ---------------------------------------------------------------------------
_TYPE_JA = {
    "hard_cut": "ハードカット疑い",
    "glitch_frame": "1フレーム異常",
    "freeze": "フリーズ",
    "stutter": "カクつき（重複多発）",
    "black_flash": "黒フラッシュ",
    "white_flash": "白フラッシュ",
    "black_segment": "暗転区間",
    "white_segment": "白転区間",
    "black_head": "先頭黒",
    "black_tail": "末尾黒",
    "black_all": "全編黒",
    "white_head": "先頭白",
    "white_tail": "末尾白",
    "white_all": "全編白",
    "luma_jump": "輝度の跳ね",
    "jolt": "急な画面変化",
}


def build_report_json(result: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    fps = result["fps"]
    frames = []
    for i, m in enumerate(result["metrics"]):
        frames.append(
            {
                "frame": i,
                "time_s": round1(i / fps),
                "mean_luma": round(m["mean_luma"], 3),
                "std_luma": round(m["std_luma"], 3),
                "diff": round(m["diff"], 3),
                "diff_ratio": round(m.get("diff_ratio", 0.0), 3),
                "hist_dist": round(m["hist_dist"], 4),
                "luma_delta": round(m["luma_delta"], 3),
            }
        )
    return {
        "tool": "inspect_render_01s",
        "schema_version": 1,
        "source": source,
        "fps": fps,
        "frame_count": result["frame_count"],
        "duration_s": result["duration_s"],
        "analysis_size": [result["analysis_width"], result["analysis_height"]],
        "thresholds": result["thresholds"],
        "wipes": result["wipes"],
        "summary": result["summary"],
        "events": result["events"],
        "sheets": source.get("sheets", []),
        "deciseconds": result["deciseconds"],
        "frames": frames,
    }


def build_report_md(report: dict[str, Any]) -> str:
    s = report["summary"]
    fps = report["fps"]
    src = report["source"]
    lines = [
        "# ワンカット・プリビズ 0.1秒検品レポート",
        "",
        f"- 入力: `{src.get('input', '-')}`",
        f"- 判定: **{s['verdict']}**（FAIL {s['fail_count']} / WARN {s['warn_count']} / INFO {s['info_count']}）",
        f"- 総尺: {report['duration_s']:.2f} 秒（{_mmss(report['duration_s'])}）",
        f"- フレーム数: {report['frame_count']}（{fps:g} fps）",
    ]
    if src.get("source_width"):
        lines.append(f"- 元解像度: {src['source_width']}x{src['source_height']}"
                     f" / 解析解像度: {report['analysis_size'][0]}x{report['analysis_size'][1]}")
    if src.get("container_duration_s"):
        lines.append(f"- コンテナ記載の尺: {src['container_duration_s']:.2f} 秒")
    cut_ok = "はい ✅" if s["cut_count"] == 0 else "いいえ ❌"
    lines += [
        f"- 検出カット数: {s['cut_count']}（カット 0 か: {cut_ok}）"
        f"／ワイプ区間内の急変: {s['cut_count_in_wipes']}",
        f"- フリーズ: {s['freeze_count']}（FAIL {s['freeze_fail_count']}）／カクつき: {s['stutter_count']}"
        f"／フラッシュ: {s['flash_count']}／輝度の跳ね: {s['luma_jump_count']}／急な画面変化: {s['jolt_count']}",
        f"- 宣言済みワイプ: {len(report['wipes'])} 区間",
        "",
        "## イベント一覧",
        "",
    ]
    events = report["events"]
    if not events:
        lines.append("検出イベントなし。")
    else:
        lines.append("| # | 重大度 | 秒 | フレーム | 種別 | 値 | 比 | 長さ | 備考 |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        thumbs = report.get("event_thumbs", {})
        for idx, e in enumerate(events, 1):
            ratio = "" if e.get("ratio") is None else f"x{e['ratio']}"
            frame = str(e["frame"]) if e.get("frame_end") in (None, e["frame"]) else f"{e['frame']}–{e['frame_end']}"
            note = e.get("note", "")
            thumb = thumbs.get(str(idx - 1)) or thumbs.get(idx - 1)
            if thumb:
                note += f" [前後](events/{thumb})"
            lines.append(
                f"| {idx} | {e['severity']} | {e['time_s']:.1f} | {frame} | "
                f"{_TYPE_JA.get(e['type'], e['type'])} (`{e['type']}`) | {e['value']} | {ratio} | "
                f"{e.get('duration_frames', 1)}f | {note} |"
            )
    if report["wipes"]:
        lines += ["", "## 宣言済みワイプ（動画フレーム番号・0始まり）", ""]
        for w in report["wipes"]:
            lines.append(
                f"- f{w['frame_start']}–f{w['frame_end']}（{round1(w['frame_start'] / fps):.1f}–"
                f"{round1(w['frame_end'] / fps):.1f} 秒） {w.get('occluder', '')}"
            )
    # 0.1 秒タイムライン
    lines += [
        "",
        "## 0.1秒タイムライン",
        "",
        "1行=1秒、1文字=0.1秒。`.`=異常なし, `C`=カット, `G`=1フレーム異常, `F`=フリーズ, "
        "`s`=カクつき, `B`/`W`=黒/白フラッシュ, `b`/`w`=暗転/白転, `_`/`^`=先頭末尾の黒/白, "
        "`L`=輝度の跳ね, `j`=急な画面変化（複数該当時は先頭の記号）。",
        "",
        "```",
    ]
    ds = report["deciseconds"]
    for sec in range(0, int(math.ceil(len(ds) / 10))):
        row = ds[sec * 10 : sec * 10 + 10]
        cells = "".join((d["symbols"][:1] or ".") for d in row)
        peak = max(d["max_diff_ratio"] for d in row) if row else 0
        lines.append(f"{_mmss(sec)} |{cells:<10}| peak_ratio={peak:.1f}")
    lines.append("```")
    sheets = report.get("sheets", [])
    lines += ["", "## 0.1秒検品シート（1枚=10列x6行=6秒、左上から0.1秒刻み）", ""]
    if not sheets:
        lines.append("（検品シートは生成していません）")
    else:
        per_sheet = SHEET_COLS * SHEET_ROWS / SHEET_FPS
        for k, name in enumerate(sheets):
            t0 = k * per_sheet
            t1 = min(report["duration_s"], (k + 1) * per_sheet)
            evs = [e for e in events if t0 <= e["frame"] / fps < t0 + per_sheet
                   and e["severity"] in (FAIL, WARN)]
            marks = ""
            if evs:
                cells = []
                for e in evs:
                    cell = int(e["frame"] / fps * SHEET_FPS + 1e-9) - k * SHEET_COLS * SHEET_ROWS
                    cells.append(f"{e['type']}@行{cell // SHEET_COLS + 1}列{cell % SHEET_COLS + 1}")
                marks = " ← " + ", ".join(cells)
            lines.append(f"- [{os.path.basename(name)}](sheets/{os.path.basename(name)}) "
                         f"{_mmss(t0)}–{_mmss(t1)}{marks}")
    lines.append("")
    return "\n".join(lines)


def write_reports(out_dir: str, report: dict[str, Any]) -> tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    jpath = os.path.join(out_dir, "report.json")
    mpath = os.path.join(out_dir, "report.md")
    with open(jpath, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    with open(mpath, "w", encoding="utf-8") as fh:
        fh.write(build_report_md(report))
    return jpath, mpath


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _parse_size(text: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d+)[xX](\d+)", text.strip())
    if not m:
        raise argparse.ArgumentTypeError(f"WxH 形式で指定してください: {text}")
    return int(m.group(1)), int(m.group(2))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="inspect_render_01s",
        description="ワンカット・プリビズ MP4 を 0.1 秒単位で検品する（カット/フリーズ/フラッシュ検出）。",
    )
    p.add_argument("input", nargs="?", help="検品する動画（MP4 等）")
    p.add_argument("--out", default="inspect_out", help="出力ディレクトリ（既定: inspect_out）")
    p.add_argument("--ffmpeg", help="ffmpeg 実行ファイル（未指定時は FFMPEG 環境変数 > PATH > imageio_ffmpeg）")
    p.add_argument("--fps", type=float, help="fps を明示（未指定時は動画から取得、取れなければ 24）")
    p.add_argument("--analysis-size", type=_parse_size, default=(ANALYSIS_WIDTH, ANALYSIS_HEIGHT),
                   help=f"解析用縮小解像度 WxH（既定 {ANALYSIS_WIDTH}x{ANALYSIS_HEIGHT}）")
    p.add_argument("--raw-gray", help="ffmpeg を使わず 8bit グレースケール rawvideo ファイルを解析（--analysis-size と --fps が必要）")
    p.add_argument("--allow-wipes", help="宣言済み前景ワイプ/トランジション区間の JSON（camera_master_spec.json も可）")
    p.add_argument("--wipe-frame-base", type=int,
                   help="ワイプ JSON のフレーム番号で動画先頭に当たる番号（既定: JSON の frame_start、無ければ 0）")
    p.add_argument("--wipe-source-fps", type=float,
                   help="ワイプ JSON のフレーム番号基準 fps（未指定時は JSON 内の fps、無ければ動画 fps と同じ）")
    p.add_argument("--no-sheets", action="store_true", help="0.1秒検品シートを生成しない")
    p.add_argument("--no-event-thumbs", action="store_true", help="イベント前後のサムネイルを生成しない")
    p.add_argument("--max-event-thumbs", type=int, default=MAX_EVENT_THUMBS)
    p.add_argument("--quiet", action="store_true")
    g = p.add_argument_group("閾値")
    defaults = Thresholds()
    for f in fields(Thresholds):
        flag = "--" + f.name.replace("_", "-")
        g.add_argument(flag, dest=f"th_{f.name}", type=type(getattr(defaults, f.name)),
                       default=getattr(defaults, f.name),
                       help=f"既定 {getattr(defaults, f.name)}")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    th = Thresholds(**{f.name: getattr(args, f"th_{f.name}") for f in fields(Thresholds)})
    width, height = args.analysis_size
    log = (lambda *a: None) if args.quiet else (lambda *a: print(*a, file=sys.stderr))

    source: dict[str, Any] = {}
    ffmpeg: str | None = None
    if args.raw_gray:
        fps = args.fps or 24.0
        with open(args.raw_gray, "rb") as fh:
            data = fh.read()
        size = width * height
        frames = [data[i : i + size] for i in range(0, len(data) - size + 1, size)]
        source.update({"input": args.raw_gray, "mode": "raw_gray"})
    else:
        if not args.input:
            parser.print_usage(sys.stderr)
            print("エラー: 入力動画を指定してください（または --raw-gray）", file=sys.stderr)
            return EXIT_ERROR
        if not os.path.isfile(args.input):
            print(f"エラー: 入力が見つかりません: {args.input}", file=sys.stderr)
            return EXIT_ERROR
        try:
            ffmpeg = find_ffmpeg(args.ffmpeg)
        except FfmpegNotFound as exc:
            print(f"エラー: {exc}", file=sys.stderr)
            return EXIT_ERROR
        try:
            info = probe_video(ffmpeg, args.input)
            fps = args.fps or info["fps"] or 24.0
            log(f"[inspect] decode {args.input} -> {width}x{height} gray @ {fps:g}fps")
            frames = read_gray_frames(ffmpeg, args.input, width, height)
        except RuntimeError as exc:
            print(f"エラー: {exc}", file=sys.stderr)
            return EXIT_ERROR
        source.update({
            "input": args.input,
            "mode": "ffmpeg",
            "ffmpeg": ffmpeg,
            "source_width": info["width"],
            "source_height": info["height"],
            "container_duration_s": info["duration_s"],
            "container_fps": info["fps"],
        })
    if not frames:
        print("エラー: フレームを1枚も読めませんでした", file=sys.stderr)
        return EXIT_ERROR

    wipes: list[Wipe] = []
    if args.allow_wipes:
        try:
            wipes = load_wipes(args.allow_wipes, fps, args.wipe_frame_base, args.wipe_source_fps)
        except (OSError, ValueError, TypeError) as exc:
            print(f"エラー: ワイプ JSON を読めません: {exc}", file=sys.stderr)
            return EXIT_ERROR
        source["allow_wipes"] = args.allow_wipes

    result = analyze_frames(frames, width, height, fps, wipes, th)
    os.makedirs(args.out, exist_ok=True)

    if ffmpeg and not args.no_sheets:
        try:
            sheets = write_contact_sheets(ffmpeg, args.input, os.path.join(args.out, "sheets"))
            source["sheets"] = [os.path.relpath(s, args.out) for s in sheets]
        except RuntimeError as exc:
            log(f"[inspect] 警告: {exc}")
    report = build_report_json(result, source)
    if ffmpeg and not args.no_event_thumbs and args.max_event_thumbs > 0:
        thumbs = write_event_thumbs(ffmpeg, args.input, os.path.join(args.out, "events"),
                                    report["events"], args.max_event_thumbs)
        report["event_thumbs"] = {str(k): v for k, v in thumbs.items()}
    jpath, mpath = write_reports(args.out, report)

    s = report["summary"]
    log(f"[inspect] {s['verdict']}: frames={s['frame_count']} duration={s['duration_s']:.2f}s "
        f"cuts={s['cut_count']} freeze_fail={s['freeze_fail_count']} fail={s['fail_count']} "
        f"warn={s['warn_count']}")
    for e in report["events"]:
        if e["severity"] == FAIL:
            log(f"  FAIL {e['time_s']:.1f}s f{e['frame']} {e['type']} value={e['value']} {e['note']}")
    log(f"[inspect] {jpath}\n[inspect] {mpath}")
    return EXIT_FAIL if s["fail_count"] else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
