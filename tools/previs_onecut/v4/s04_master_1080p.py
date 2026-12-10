#!/usr/bin/env python3
"""Scene 4 clean 1080p/24fps master, gated by the actual first frame."""
from __future__ import annotations

import argparse
import hashlib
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
import numpy as np  # noqa: E402
from v4.blender_common import reset_scene  # noqa: E402
from v4.scenes.s04_workshop_to_pad import build_scene  # noqa: E402
from v4.s04_stills_qa import _configure_render  # noqa: E402


def _quality_for_frame(frame: int) -> tuple[int, float]:
    """Still quality at the two joins; ease into the 48-sample master profile."""
    if frame <= 31 or 303 <= frame <= 351:
        return 96, 0.01
    if frame < 63:
        weight = (63 - frame) / 32
    elif 271 < frame < 303:
        weight = (frame - 271) / 32
    elif 351 < frame < 383:
        weight = (383 - frame) / 32
    else:
        weight = 0.0
    return round(48 + 48 * weight), 0.015 - 0.005 * weight


def _ocean_blur_weight(frame: int) -> float:
    """Keep the native 1080 sea-to-previous-scene join soft, then ease to zero."""
    if frame <= 16:
        return 1.0
    if frame >= 32:
        return 0.0
    t = (frame - 16) / 16.0
    return 1.0 - t * t * (3.0 - 2.0 * t)


def _smooth_opening_ocean(path: Path, frame: int) -> None:
    """Filter only the lower sea on this rendered RGB frame, never replace a frame."""
    weight = _ocean_blur_weight(frame)
    if weight <= 0.0:
        return
    tmp = path.with_name(path.stem + '.ocean.png')
    # The mask is zero above y=648, ramps to one by y=700, and is applied in
    # 1080p RGB. A single smooth temporal weight avoids a visible transition.
    mask = f'{weight:.9f}*clip((Y-648)/52,0,1)'
    expr = f'A*(1-{mask})+B*{mask}'
    filt = f"[0:v]format=gbrp,split=2[raw][copy];[copy]gblur=sigma=1.3[blur];[raw][blur]blend=all_expr='{expr}'[out]"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(path), '-filter_complex', filt,
                    '-map', '[out]', '-frames:v', '1', str(tmp)], check=True)
    os.replace(tmp, path)


def _glint_luma_1080(path: Path) -> float | None:
    """Same normalized f001 moon-road region as the 720p gate, on the native PNG."""
    img = bpy.data.images.load(str(path), check_existing=False)
    try:
        img.colorspace_settings.name = 'Non-Color'
        w, h = img.size
        if (w, h) != (1920, 1080):
            return None
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)[::-1]
        reg = px[660:1080, 780:1200, :3].astype(np.float64)
        return float((0.2126 * reg[..., 0] + 0.7152 * reg[..., 1] + 0.0722 * reg[..., 2]).mean())
    finally:
        bpy.data.images.remove(img)


def main() -> None:
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--tripo-dir', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--join-test', action='store_true', help='render only the opening join and fade checks; do not encode a master')
    opt = parser.parse_args(args)
    for tool in ('ffmpeg', 'ffprobe'):
        if shutil.which(tool) is None:
            raise RuntimeError(f'required executable not found: {tool}')
    filters = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], check=True, capture_output=True, text=True)
    if not any(' zscale ' in line for line in filters.stdout.splitlines()):
        raise RuntimeError('Scene 4 master requires FFmpeg zscale')
    if os.environ.get('S04_CHARACTER', 'v40') != 'v40':
        raise RuntimeError('Scene 4 master requires S04_CHARACTER=v40')
    threshold = float(os.environ.get('S04_QA_REQUIRE_GLINT', '0.47'))
    if not math.isfinite(threshold) or threshold < 0.47:
        raise RuntimeError('Scene 4 master requires S04_QA_REQUIRE_GLINT >= 0.47')

    out = Path(opt.out)
    frames = out / 'frames'
    frames.mkdir(parents=True, exist_ok=False)
    scene = reset_scene('master_1080p')
    if scene.cycles.device != 'GPU':
        raise RuntimeError('Scene 4 master requires an active Cycles GPU')
    info = build_scene(scene, tripo_dir=Path(opt.tripo_dir), previs_root=PREVIS_ROOT)
    if (scene.render.resolution_x, scene.render.resolution_y, scene.render.fps, scene.frame_step) != (1920, 1080, 24, 1):
        raise RuntimeError('unexpected Scene 4 master profile')
    (out / 'endpoint.json').write_text(json.dumps(info['endpoint'], indent=2) + '\n')
    (out / 'match_cut_metrics.json').write_text(json.dumps(info['match_metrics'], indent=2) + '\n')
    selected = {1, 16, 31, 32, 33, 39, 40, 46, 47, 60, 61, 72, 73, 92, 110, 138, 139, 140, 144, 145,
                150, 154, 155, 172, 256, 280, 290, 300, 304, 328, 331, 332, 404, 432}
    hashes = []
    frame_numbers = (1, 16, 31, 32, 33) if opt.join_test else range(1, 433)
    for f in frame_numbers:
        png = frames / f'frame_{f:04d}.png'
        samples, adaptive = _quality_for_frame(f)
        _configure_render(scene, (1920, 1080), samples)
        scene.cycles.adaptive_threshold = adaptive
        if hasattr(scene.cycles, 'denoising_prefilter'):
            scene.cycles.denoising_prefilter = 'ACCURATE'
        scene.frame_set(f)
        scene.render.filepath = str(png)
        bpy.ops.render.render(write_still=True)
        if f == 1:
            shutil.copy2(png, out / 'f001_raw.png')
            luma = _glint_luma_1080(png)
            print(f'[MASTER GLINT] f001={luma} threshold={threshold}', flush=True)
            if luma is None or not math.isfinite(luma) or luma < threshold:
                (out / 'glint.json').write_text(json.dumps({'frame': 1, 'raw_luma': luma, 'threshold': threshold,
                    'resolution': [1920, 1080], 'region_xyxy': [780, 660, 1200, 1080]}, indent=2) + '\n')
                print('[MASTER GLINT] dim or unreadable: stop and start a fresh process', flush=True)
                sys.stdout.flush()
                sys.stderr.flush()
                os._exit(3)
        if opt.join_test and f in (16, 31, 32, 33):
            shutil.copy2(png, out / f'f{f:03d}_raw.png')
        _smooth_opening_ocean(png, f)
        if f == 1:
            output_luma = _glint_luma_1080(png)
            (out / 'glint.json').write_text(json.dumps({'frame': 1, 'raw_luma': luma, 'output_luma': output_luma,
                'threshold': threshold, 'resolution': [1920, 1080], 'region_xyxy': [780, 660, 1200, 1080]}, indent=2) + '\n')
            if output_luma is None or not math.isfinite(output_luma) or output_luma < threshold:
                raise RuntimeError('filtered first frame failed the moon-glint check')
        if f in selected:
            shutil.copy2(png, out / f'f{f:03d}.png')
        hashes.append(hashlib.sha256(png.read_bytes()).hexdigest())
        print(f'[MASTER] rendered {f}/432 samples={samples} adaptive={adaptive:.5f}', flush=True)
    if opt.join_test:
        (out / 'join_test.json').write_text(json.dumps({'frames': list(frame_numbers), 'sigma': 1.3,
            'fade_frames': [16, 32], 'region_y': [648, 700]}, indent=2) + '\n')
        return
    (out / 'source_frame_sha256.json').write_text(json.dumps(hashes, indent=2) + '\n')
    clip = out / 'dear_mars_scene4_1080p_24fps_clean.mp4'
    color_filter = ('format=gbrp,zscale=matrixin=gbr:matrix=709:primariesin=709:primaries=709:'
                    'transferin=iec61966-2-1:transfer=iec61966-2-1:rangein=full:range=full:'
                    'filter=spline36,format=yuv420p')
    subprocess.run(['ffmpeg', '-y', '-framerate', '24', '-start_number', '1', '-i', str(frames / 'frame_%04d.png'),
                    '-frames:v', '432', '-vf', color_filter, '-c:v', 'libx264', '-crf', '8',
                    '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-colorspace', 'bt709', '-color_range', 'pc',
                    '-movflags', '+faststart', str(clip)], check=True)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(clip)],
                           check=True, capture_output=True, text=True)
    (out / 'ffprobe.json').write_text(probe.stdout)
    md5 = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(clip), '-f', 'framemd5', '-'], check=True, capture_output=True, text=True)
    (out / 'framemd5.txt').write_text(md5.stdout)
    rows = [line.split(',') for line in md5.stdout.splitlines() if line and not line.startswith('#')]
    decoded = [row[-1].strip() for row in rows]
    pts = [int(row[2].strip()) for row in rows]
    durations = [int(row[3].strip()) for row in rows]
    time_base = next((line.split(':', 1)[1].strip() for line in md5.stdout.splitlines() if line.startswith('#tb 0:')), None)
    stream = next(s for s in json.loads(probe.stdout)['streams'] if s['codec_type'] == 'video')
    with clip.open('rb') as fh:
        header = fh.read(1048576)
    facts = {'decoded_frames': len(decoded), 'unique_decoded_hashes': len(set(decoded)),
             'source_frames': len(list(frames.glob('frame_*.png'))), 'unique_source_hashes': len(set(hashes)),
             'width': stream['width'], 'height': stream['height'], 'frame_rate': stream['r_frame_rate'],
             'duration': float(stream['duration']), 'codec': stream['codec_name'], 'pixel_format': stream['pix_fmt'],
             'color_range': stream.get('color_range'), 'color_space': stream.get('color_space'),
             'color_transfer': stream.get('color_transfer'), 'color_primaries': stream.get('color_primaries'),
             'pts_contiguous_0_to_431': pts == list(range(432)),
             'framemd5_time_base': time_base, 'frame_durations_one_tick': durations == [1] * 432,
             'faststart': 0 <= header.find(b'moov') < header.find(b'mdat')}
    (out / 'master_verify.json').write_text(json.dumps(facts, indent=2) + '\n')
    print('[MASTER VERIFY]', json.dumps(facts), flush=True)
    expected = (432, 432, 432, 432, 1920, 1080, '24/1', 'h264',
                'pc', 'bt709', 'iec61966-2-1', 'bt709')
    actual = tuple(facts[k] for k in ('decoded_frames', 'unique_decoded_hashes', 'source_frames', 'unique_source_hashes',
                                      'width', 'height', 'frame_rate', 'codec',
                                      'color_range', 'color_space', 'color_transfer', 'color_primaries'))
    if (actual != expected or facts['pixel_format'] not in ('yuv420p', 'yuvj420p')
            or not facts['pts_contiguous_0_to_431'] or not facts['frame_durations_one_tick']
            or facts['framemd5_time_base'] != '1/24' or not facts['faststart'] or abs(facts['duration'] - 18.0) > 0.01):
        raise RuntimeError('Scene 4 master verification failed')


if __name__ == '__main__':
    main()
