#!/usr/bin/env python3
"""Scene 5 review: actual cut boundaries, input identity and true 12 fps preview."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import bpy  # type: ignore  # noqa: E402
from v4.blender_common import reset_scene  # noqa: E402
from v4.scenes.s05_launch_multicut import build_scene  # noqa: E402


def main() -> None:
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--tripo-dir', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--mode', choices=('stills', 'preview'), required=True)
    opt = p.parse_args(args)
    out = Path(opt.out)
    out.mkdir(parents=True, exist_ok=True)
    tripo = Path(opt.tripo_dir)
    from v4.spec import S05_DETAIL
    names = (*S05_DETAIL, 'char_astronaut_apollo_female_4k.glb', 'char_astronaut_apollo_male_4k.glb')
    source = {}
    def imported(op, context):
        path = Path(op['s05_import'])
        if path.parent.resolve() == tripo.resolve():
            source[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            print('[S05 IMPORT]', path, source[path.name], flush=True)
    scene = reset_scene('previs_12fps')
    if scene.cycles.device != 'GPU':
        raise RuntimeError('GPU required')
    # Avoid the OptiX kernel stall on the switch to the coastal shader set.
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'CUDA' and 'L4' in device.name
    if not any(device.use for device in prefs.devices):
        raise RuntimeError('L4 CUDA device required')
    print('S05 CUDA L4',flush=True)
    scene['s05_audit'] = True
    scene.render.use_persistent_data = True
    info = build_scene(scene, tripo_dir=tripo, previs_root=ROOT)
    for obj in scene.objects:
        if 's05_import' in obj:
            imported(obj, None)
    if set(names) - source.keys():
        raise RuntimeError(f'Missing imports: {set(names) - source.keys()}')
    assets = {}
    for name in ('Cockpit_AstroFemale', 'Cockpit_AstroMale', 'Asset_s05_rocket_engines_f1'):
        root = bpy.data.objects[name]
        children = list(root.children_recursive)
        armatures = [x for x in children if x.type == 'ARMATURE']
        used_images = {}
        for obj in children:
            if obj.type != 'MESH':
                continue
            for slot in obj.material_slots:
                mat = slot.material
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'TEX_IMAGE' and node.image:
                            used_images[node.image.name] = list(node.image.size)
        assets[name] = {'bones': [len(x.data.bones) for x in armatures], 'images': used_images}
        if name != 'Asset_s05_rocket_engines_f1' and assets[name]['bones'] != [78]:
            raise RuntimeError(f'{name} bone count mismatch: {assets[name]}')
        if sum(size == [4096, 4096] for size in used_images.values()) < 2:
            raise RuntimeError(f'{name} expected two linked 4K textures: {used_images}')
    source_files = [ROOT / 'v4' / 'scenes' / 's05_launch_multicut.py', ROOT / 'v4' / 'scenes' / 's04_workshop_to_pad.py', ROOT / 'v4' / 's04_launchpad.py', ROOT / 'v4' / 'blender_common.py', ROOT / 'v4' / 'spec.py', Path(__file__).resolve()]
    source_files += sorted((ROOT / 'assets' / 'forma_s05').glob('*.glb'))
    code_sha = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}
    (out / 'input_verify.json').write_text(json.dumps({'sha256': source, 'code_sha256': code_sha, 'loaded_assets': assets}, indent=2))
    environment = {}
    for f in (60, 61, 120, 121, 179, 180, 181, 240):
        scene.frame_set(f)
        environment[str(f)] = {'world': scene.world.name, 'pad_suns_hidden': {n: bpy.data.objects[n].hide_render for n in ('Pad_Sun_SunriseKey', 'Pad_Sun_CobaltSkyFill', 'Pad_Sun_WarmBounce')}}
        if ('S05_B3_S04_Dawn' in scene.world.name) != (121 <= f <= 180):
            raise RuntimeError(f'world isolation mismatch at {f}: {scene.world.name}')
        if any(hidden == (121 <= f <= 180) for hidden in environment[str(f)]['pad_suns_hidden'].values()):
            raise RuntimeError(f'pad light isolation mismatch at {f}: {environment[str(f)]}')
    # Simulate a later scene in the same Blender process; the S05 handler must not change its world.
    owner_camera = scene.camera
    other_data = bpy.data.cameras.new("S05_QA_OtherCameraData")
    other_camera = bpy.data.objects.new("S05_QA_OtherCamera", other_data)
    scene.collection.objects.link(other_camera)
    other_world = bpy.data.worlds.new("S05_QA_OtherWorld")
    scene.camera = other_camera
    scene.world = other_world
    scene.frame_set(121)
    environment['other_scene_world_unchanged'] = scene.world == other_world
    if not environment['other_scene_world_unchanged']:
        raise RuntimeError('S05 world handler changed another scene')
    scene.camera = owner_camera
    scene.frame_set(1)
    (out / 'environment_verify.json').write_text(json.dumps(environment, indent=2))
    # Inspect evaluated transforms, including even frames absent from the 12 Hz edit.
    from bpy_extras.object_utils import world_to_camera_view
    ascent, coast = [], []
    for f in range(121, 241):
        scene.frame_set(f)
        if f <= 180:
            ascent.append(info['rocket'].matrix_world.translation.z)
        else:
            ship = info['stack'].matrix_world.translation
            stage = info['sivb']['root'].matrix_world.translation
            a, b = (world_to_camera_view(scene, scene.camera, p) for p in (ship, stage))
            coast.append([(ship-stage).length, a.x, a.y, b.x, b.y])
    increments = [b-a for a,b in zip(ascent, ascent[1:])]
    if min(increments) <= 0 or any(b <= a for a,b in zip(increments, increments[1:])):
        raise RuntimeError('F21 ascent stalled or decelerated')
    if any(b[0] <= a[0] or b[1] <= a[1] or b[3] >= a[3] for a,b in zip(coast, coast[1:])):
        raise RuntimeError('F22 separation reversed')
    (out / 'motion.json').write_text(json.dumps({
        'rocket_z_m': ascent, 'range_m_ship_xy_stage_xy': coast,
        'flight_seconds_per_screen_second': [3.5, 4]}, indent=2))
    frames = list(range(1, 240, 2)) if opt.mode == 'preview' else [1, 30, 59, 61, 67, 75, 91, 120, 60, 121, 153, 179, 180, 181, 211, 239, 240]
    frames_dir = out / 'frames'
    frames_dir.mkdir(exist_ok=False)
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = str(frames_dir / f'frame_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'[S05] {opt.mode} f{f:03d}', flush=True)
    def state(obj):
        return {'location_local': list(obj.location), 'rotation_mode': obj.rotation_mode,
                'world_quaternion_wxyz': list(obj.matrix_world.to_quaternion()),
                'matrix_world': [list(row) for row in obj.matrix_world]}
    endpoints = {}
    for frame in (239, 240):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        cam = info['camera']
        endpoints[str(frame)] = {'camera': state(cam), 'lens_mm': cam.data.lens,
                                 'shift': [cam.data.shift_x, cam.data.shift_y],
                                 'csm': state(info['csm']['root']), 'lm': state(info['lm']['root']),
                                 'sivb': state(info['sivb']['root'])}
    (out / 'endpoints_f239_f240.json').write_text(json.dumps({
        'coordinates': 'Blender world coordinates, metres; Z up; matrix_world and quaternion are authoritative',
        'frames': endpoints}, indent=2))
    if opt.mode == 'preview':
        clip = out / 'dear_mars_scene5_720p_12fps_previs.mp4'
        subprocess.run(['ffmpeg', '-y', '-framerate', '12', '-pattern_type', 'glob', '-i', str(frames_dir / 'frame_*.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', str(clip)], check=True)
        probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(clip)], check=True, capture_output=True, text=True)
        (out / 'ffprobe.json').write_text(probe.stdout)
        md5 = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(clip), '-f', 'framemd5', '-'], check=True, capture_output=True, text=True)
        (out / 'framemd5.txt').write_text(md5.stdout)
        rows = [x.split(',') for x in md5.stdout.splitlines() if x and not x.startswith('#')]
        hashes = [x[-1].strip() for x in rows]
        pts = [int(x[2]) for x in rows]
        stream = next(x for x in json.loads(probe.stdout)['streams'] if x['codec_type'] == 'video')
        facts = {'decoded_frames': len(hashes), 'unique_decoded_hashes': len(set(hashes)), 'source_frames': len(frames), 'width': stream['width'], 'height': stream['height'], 'frame_rate': stream['r_frame_rate'], 'duration': float(stream['duration']), 'pts_contiguous': pts == list(range(120)), 'adjacent_duplicate_indices': [i for i in range(1, len(hashes)) if hashes[i] == hashes[i-1]]}
        (out / 'preview_verify.json').write_text(json.dumps(facts, indent=2))
        if (facts['decoded_frames'], facts['unique_decoded_hashes'], facts['width'], facts['height'], facts['frame_rate'], facts['duration'], facts['pts_contiguous']) != (120, 120, 1280, 720, '12/1', 10.0, True):
            raise RuntimeError(f'preview verification failed: {facts}')

if __name__ == '__main__':
    main()
