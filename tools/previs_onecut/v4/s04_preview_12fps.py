#!/usr/bin/env python3
"""Scene 4 only: gated 1280x720, 12 fps preview from 216 distinct odd frames.

The gate reads the actual first frame of the same Blender process used for the
remaining frames. A dim process exits with status 3 and must be started afresh.
"""
from __future__ import annotations

import argparse
import json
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
    opt = p.parse_args(args)
    for tool in ('ffmpeg', 'ffprobe'):
        if shutil.which(tool) is None:
            raise RuntimeError(f'required executable not found: {tool}')
    if os.environ.get('S04_CHARACTER', 'v40') != 'v40':
        raise RuntimeError('Scene 4 preview requires S04_CHARACTER=v40')
    threshold = float(os.environ.get('S04_QA_REQUIRE_GLINT', '0.47'))
    if threshold < 0.47:
        raise RuntimeError('Scene 4 preview requires S04_QA_REQUIRE_GLINT >= 0.47')
    out = Path(opt.out)
    frames = out / 'frames'
    frames.mkdir(parents=True, exist_ok=False)
    scene = reset_scene('previs_12fps')
    if scene.cycles.device != 'GPU':
        raise RuntimeError('Scene 4 preview requires an active Cycles GPU')
    build_scene(scene, tripo_dir=Path(opt.tripo_dir), previs_root=PREVIS_ROOT)
    if (scene.render.resolution_x, scene.render.resolution_y, scene.frame_step) != (1280, 720, 2):
        raise RuntimeError('unexpected preview profile')
    selected = {1, 39, 47, 61, 73, 91, 139, 145, 155, 171, 255, 331, 333, 403, 431}
    for f in range(1, 433, 2):
        png = frames / f'frame_{f:04d}.png'
        samples, adaptive, prefilter = _quality_for_frame(f)
        _configure_render(scene, (1280, 720), samples)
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
            if luma is None or luma < threshold:
                print('[PREVIEW GLINT] dim or unreadable: stop and start a fresh process', flush=True)
                sys.stdout.flush()
                sys.stderr.flush()
                os._exit(3)
        if f in selected:
            shutil.copy2(png, out / f'f{f:03d}.png')
        print(f'[PREVIEW] rendered {f}/431 samples={samples}', flush=True)
    clip = out / 'dear_mars_scene4_720p_12fps_previs.mp4'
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
    repeated = [[1 + 2 * (i - 1), 1 + 2 * i] for i in range(1, len(hashes)) if hashes[i] == hashes[i - 1]]
    stream = next(s for s in json.loads(probe.stdout)['streams'] if s['codec_type'] == 'video')
    facts = {'decoded_frames': len(hashes), 'unique_decoded_hashes': len(set(hashes)), 'source_frames': len(list(frames.glob('frame_*.png'))),
             'width': stream['width'], 'height': stream['height'], 'frame_rate': stream['r_frame_rate'],
             'duration': float(stream['duration']), 'codec': stream['codec_name'], 'pixel_format': stream['pix_fmt'],
             'pts_contiguous_0_to_215': pts == list(range(216)), 'adjacent_duplicate_source_frames': repeated}
    (out / 'preview_verify.json').write_text(json.dumps(facts, indent=2))
    print('[PREVIEW VERIFY]', json.dumps(facts), flush=True)
    if (facts['decoded_frames'], facts['source_frames'], facts['width'], facts['height'], facts['frame_rate'], facts['codec'], facts['pixel_format']) != (216, 216, 1280, 720, '12/1', 'h264', 'yuv420p') or not facts['pts_contiguous_0_to_215'] or abs(facts['duration'] - 18.0) > 0.01:
        raise RuntimeError('preview verification failed')


if __name__ == '__main__':
    main()
