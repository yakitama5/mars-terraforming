#!/usr/bin/env python3
"""Consistency checks for the storyboard-v5 scene split (tools/previs_onecut/v4/spec_v5.py)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PREVIS_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PREVIS_ROOT.parents[1]
if str(PREVIS_ROOT) not in sys.path:
    sys.path.insert(0, str(PREVIS_ROOT))

from v4 import spec  # noqa: E402
from v4 import spec_v5  # noqa: E402

STORYBOARD_V5 = REPO_ROOT / "docs/opening-previs/storyboard-v5"


class SpecV5Test(unittest.TestCase):
    def test_scenes_cover_frames_1_to_31_once_in_order(self) -> None:
        frames = [n for s in spec_v5.SCENES_V5 for n in s.storyboard_frames]
        self.assertEqual(frames, list(range(1, 32)))

    def test_scene_times_are_contiguous(self) -> None:
        scenes = spec_v5.SCENES_V5
        self.assertEqual(scenes[0].start_s, 0.0)
        for prev, cur in zip(scenes, scenes[1:]):
            self.assertEqual(prev.end_s, cur.start_s, cur.scene_id)
            self.assertGreater(cur.duration_s, 0.0, cur.scene_id)
        self.assertEqual(scenes[-1].end_s, spec_v5.TOTAL_DURATION_S_V5)

    def test_transitions_match_neighbours(self) -> None:
        scenes = spec_v5.SCENES_V5
        for prev, cur in zip(scenes, scenes[1:]):
            self.assertEqual(prev.transition_out, cur.transition_in, cur.scene_id)
            self.assertEqual(cur.continuous_from_prev, cur.transition_in == "continuous", cur.scene_id)
        self.assertEqual(scenes[4].transition_out, "whiteout")
        self.assertEqual(scenes[-1].transition_out, "fade_out")

    def test_adopted_scenes_1_to_4_keep_v4_timing(self) -> None:
        for sid in ("s01_space_aurora_mars", "s02_mars_sun_savanna", "s03_hunt_moon_sea", "s04_workshop_to_pad"):
            v4, v5 = spec.SCENE_BY_ID[sid], spec_v5.SCENE_V5_BY_ID[sid]
            self.assertEqual((v4.start_s, v4.end_s, v4.storyboard_frames), (v5.start_s, v5.end_s, v5.storyboard_frames))
        for n in range(1, 18):
            self.assertEqual(spec_v5.KEYFRAMES_31[n - 1].local_t, spec.KEYFRAMES_32[n - 1].local_t, n)

    def test_v4_spec_is_unchanged(self) -> None:
        self.assertEqual(len(spec.SCENES), 8)
        self.assertEqual(len(spec.KEYFRAMES_32), 32)
        self.assertEqual(spec.SCENE_BY_ID["s04_workshop_to_pad"].transition_out, "hard_cut")

    def test_keyframes_point_to_existing_v5_frames_inside_their_scene(self) -> None:
        self.assertEqual([k.frame_num for k in spec_v5.KEYFRAMES_31], list(range(1, 32)))
        for k in spec_v5.KEYFRAMES_31:
            scene = spec_v5.SCENE_V5_BY_ID[k.scene_id]
            self.assertIn(k.frame_num, scene.storyboard_frames, k.label)
            self.assertTrue(0.0 < k.local_t < 1.0, k.label)
            self.assertTrue((STORYBOARD_V5 / k.storyboard_relpath).is_file(), k.storyboard_relpath)

    def test_keyframe_times_increase_within_each_scene(self) -> None:
        for scene in spec_v5.SCENES_V5:
            times = [spec_v5.KEYFRAMES_31[n - 1].local_t for n in scene.storyboard_frames]
            self.assertEqual(times, sorted(times), scene.scene_id)

    def test_renumbered_frames_keep_v4_source(self) -> None:
        self.assertEqual(spec_v5.V4_FRAME_FOR_V5[26], 27)
        self.assertEqual(spec_v5.V4_FRAME_FOR_V5[31], 32)
        self.assertNotIn(18, spec_v5.V4_FRAME_FOR_V5)


if __name__ == "__main__":
    unittest.main()
