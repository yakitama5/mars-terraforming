#!/usr/bin/env python3
"""Scene 4 only: gated 1280x720, 12 fps preview from 216 distinct odd frames.

The gate reads the actual first frame of the same Blender process used for the
remaining frames. A dim process exits with status 3 and must be started afresh.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

V4_DIR = Path(__file__).resolve().parent
PREVIS_ROOT = V4_DIR.parent
sys.path.insert(0, str(PREVIS_ROOT))

import bpy  # type: ignore[import-not-found]  # noqa: E402
from v4.blender_common import reset_scene  # noqa: E402
from v4.scenes.s04_workshop_to_pad import build_scene  # noqa: E402
from v4.s04_stills_qa import _configure_render, _glint_luma  # noqa: E402


def _quality_for_frame(frame: int) -> tuple[int, float, str]:
    """Match still quality around both joins, easing toward the ordinary preview profile."""
    if frame <= 31 or 303 <= frame <= 351:
        return 96, 0.01, 'ACCURATE'
    if 31 < frame < 63:
        weight = (63 - frame) / 32
    elif 271 < frame < 303:
        weight = (frame - 271) / 32
    elif 351 < frame < 383:
        weight = (383 - frame) / 32
    else:
        weight = 0.0
    return round(16 + 80 * weight), 0.04 - 0.03 * weight, 'ACCURATE' if weight else 'FAST'


def main() -> None:
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--tripo-dir', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--start-frame', type=int, default=1)
    p.add_argument('--end-frame', type=int, default=431)
    opt = p.parse_args(args)
    if not (1 <= opt.start_frame <= opt.end_frame <= 431 and opt.start_frame % 2 == opt.end_frame % 2 == 1):
        raise ValueError('preview range must contain odd Scene 4 frames')
    for tool in ('ffmpeg', 'ffprobe'):
        if shutil.which(tool) is None:
            raise RuntimeError(f'required executable not found: {tool}')
    if os.environ.get('S04_CHARACTER', 'v40') != 'v40':
        raise RuntimeError('Scene 4 preview requires S04_CHARACTER=v40')
    threshold = float(os.environ.get('S04_QA_REQUIRE_GLINT', '0.47'))
    if not math.isfinite(threshold) or threshold < 0.47:
        raise RuntimeError('Scene 4 preview requires S04_QA_REQUIRE_GLINT >= 0.47')
    out = Path(opt.out)
    frames = out / 'frames'
    frames.mkdir(parents=True, exist_ok=False)
    scene = reset_scene('previs_12fps')
    if scene.cycles.device != 'GPU':
        raise RuntimeError('Scene 4 preview requires an active Cycles GPU')
    info = build_scene(scene, tripo_dir=Path(opt.tripo_dir), previs_root=PREVIS_ROOT)
    if os.environ.get('S04_QA_MOTION_SCAN') == '1':
        from v4.s04_motion_scan import scan
        from v4.s04_stills_qa import _arm_desk_scan, _drafting_sequence_metrics, _measure_frame
        times = sorted({float(f) for f in range(140, 281)} | {f + .5 for f in range(140, 280)} |
                       {f + d for f in (154, 155, 156, 170, 171, 172, 215, 216, 245, 246, 247, 248) for d in (.25, .75)})
        motion = scan(info, times_override=times)
        desk = _arm_desk_scan(info)
        contacts = _drafting_sequence_metrics(info)
        (out / 'motion_scan.json').write_text(json.dumps(motion, indent=2))
        body_desk = {str(f): _measure_frame(info, f).get('desk_penetration') for f in (216, 231, 246, 251)}
        (out / 'drafting_metrics.json').write_text(json.dumps({'desk': desk, 'body_desk': body_desk, 'contacts': contacts, 'match_cut': info['match_metrics']}, indent=2))
        bad = any(row['left_right_overlap_pairs'] or any(row[side]['crossings_by_region'][part] for side in ('L', 'R') for part in ('forearm', 'hand_fingers'))
                  for row in motion['frames'].values())
        bad |= any(data[side]['depth_m'] > 0.0 for data in desk.values() for side in ('L', 'R'))
        bad |= any(row['R']['hand_rotation_speed_deg_s'] > 720.0 for row in motion['frames'].values())
        drawing = [contacts[str(f)] for f in (216, 220, 224, 228, 232, 236, 240, 244, 246)]
        start, end = drawing[0]['pencil_tip_xyz'], drawing[-1]['pencil_tip_xyz']
        distance = math.dist(start, end)
        bad |= not (0.150 <= distance <= 0.166)
        bad |= any(abs(row['pencil_tip_above_sheet_m'] - 0.00121) > 0.00015 or
                   not (0.0003 <= row['pencil_tip_to_ruler_m'] <= 0.0012) or
                   row['left_finger_to_ruler_m'] > 0.002 or
                   row['right_finger_to_pencil_m'] > 0.020 or
                   row['ruler_xyz'] != drawing[0]['ruler_xyz'] or
                   row['ruler_yaw_deg'] != drawing[0]['ruler_yaw_deg'] for row in drawing)
        bad |= any(row['R']['elbow_flex_deg'] < 25.0 for f, row in motion['frames'].items() if 216 <= float(f) <= 246)
        if bad:
            raise RuntimeError('drafting motion diagnostic failed; no clip was rendered')
        print('[PREVIEW QA] drafting motion and contacts saved', flush=True)
    if (scene.render.resolution_x, scene.render.resolution_y, scene.frame_step) != (1280, 720, 2):
        raise RuntimeError('unexpected preview profile')
    selected = {1, 39, 47, 61, 73, 91, 139, 145, 155, 171, 255, 331, 333, 403, 431}
    clip_frames = list(range(opt.start_frame, opt.end_frame + 1, 2))
    seam_frames = [f for f in (331, 332) if f not in clip_frames] if os.environ.get('S04_QA_EXTRA_SEAM') == '1' else []
    render_frames = ([] if opt.start_frame == 1 else [1]) + clip_frames + seam_frames
    for f in render_frames:
        seam = f in seam_frames
        png = (out / f'seam_f{f:03d}.png') if seam else ((out / 'f001_gate.png') if f == 1 and opt.start_frame != 1 else (frames / f'frame_{f:04d}.png'))
        samples, adaptive, prefilter = _quality_for_frame(f)
        _configure_render(scene, (640, 360) if seam else (1280, 720), 12 if seam else samples)
        scene.cycles.adaptive_threshold = adaptive
        if hasattr(scene.cycles, 'denoising_prefilter'):
            scene.cycles.denoising_prefilter = prefilter
        scene.frame_set(f)
        scene.render.filepath = str(png)
        bpy.ops.render.render(write_still=True)
        if f == 1:
            luma = _glint_luma(png)
            print(f'[PREVIEW GLINT] f001={luma} threshold={threshold}', flush=True)
            (out / 'glint.json').write_text(json.dumps({'frame': 1, 'luma': luma, 'threshold': threshold}, indent=2))
            if luma is None or not math.isfinite(luma) or luma < threshold:
                print('[PREVIEW GLINT] dim or unreadable: stop and start a fresh process', flush=True)
                sys.stdout.flush()
                sys.stderr.flush()
                os._exit(3)
        if f in selected:
            shutil.copy2(png, out / f'f{f:03d}.png')
        print(f'[PREVIEW] rendered {f}/431 samples={samples}', flush=True)
    expected = {f'frame_{f:04d}.png' for f in clip_frames}
    actual = {p.name for p in frames.glob('frame_*.png')}
    if actual != expected:
        raise RuntimeError('rendered preview frames do not match the requested range')
    clip_name = 'dear_mars_scene4_720p_12fps_previs.mp4' if opt.start_frame == 1 and opt.end_frame == 431 else 'dear_mars_scene4_drafting_720p_12fps.mp4'
    clip = out / clip_name
    subprocess.run(['ffmpeg', '-y', '-framerate', '12', '-pattern_type', 'glob', '-i', str(frames / 'frame_*.png'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', str(clip)], check=True)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(clip)],
                           check=True, capture_output=True, text=True)
    (out / 'ffprobe.json').write_text(probe.stdout)
    md5 = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(clip), '-f', 'framemd5', '-'], check=True, capture_output=True, text=True)
    (out / 'framemd5.txt').write_text(md5.stdout)
    rows = [line.split(',') for line in md5.stdout.splitlines() if line and not line.startswith('#')]
    hashes = [row[-1].strip() for row in rows]
    pts = [int(row[2].strip()) for row in rows]
    repeated = [[clip_frames[i - 1], clip_frames[i]] for i in range(1, len(hashes)) if hashes[i] == hashes[i - 1]]
    stream = next(s for s in json.loads(probe.stdout)['streams'] if s['codec_type'] == 'video')
    facts = {'decoded_frames': len(hashes), 'unique_decoded_hashes': len(set(hashes)), 'source_frames': len(list(frames.glob('frame_*.png'))),
             'width': stream['width'], 'height': stream['height'], 'frame_rate': stream['r_frame_rate'],
             'duration': float(stream['duration']), 'codec': stream['codec_name'], 'pixel_format': stream['pix_fmt'],
             'start_frame': opt.start_frame, 'end_frame': opt.end_frame,
             'pts_contiguous': pts == list(range(len(clip_frames))),
             'pts_contiguous_0_to_215': pts == list(range(216)), 'adjacent_duplicate_source_frames': repeated}
    (out / 'preview_verify.json').write_text(json.dumps(facts, indent=2))
    print('[PREVIEW VERIFY]', json.dumps(facts), flush=True)
    if (facts['decoded_frames'], facts['source_frames'], facts['width'], facts['height'], facts['frame_rate'], facts['codec'], facts['pixel_format']) != (len(clip_frames), len(clip_frames), 1280, 720, '12/1', 'h264', 'yuv420p') or not facts['pts_contiguous'] or abs(facts['duration'] - len(clip_frames) / 12.0) > 0.01:
        raise RuntimeError('preview verification failed')


if __name__ == '__main__':
    main()
