"""Build or render the 1080p Scene 2 master with Blender 4.5 and OptiX.

Run with Blender's --python option. After -- use:
    <work_dir> build <tripo_dir> <EBGaramond12-Regular.otf>
    <work_dir> proof <frame> [<frame> ...]
    <work_dir> interval <first> <last>

Use a new work directory after changing scene assets or render settings.
"""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import struct
import sys
from time import monotonic

import bpy

SETTINGS = {
    'samples': 24,
    'threshold': 0.043,
    'minimum_samples': 8,
    'volume_step': 2.65,
    'time_limit': 0.0,
    'underpass_time_limit': 23.0,
    'gravel_shutter': {
        '453': 0.055, '454': 0.075, '455': 0.085, '456': 0.085, '457': 0.08,
        '458': 0.065, '459': 0.05, '460': 0.04, '461': 0.025,
    },
}


def _visible_in_render(obj, frames):
    track = obj.animation_data
    if track and track.action and track.action_slot:
        for layer in track.action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(track.action_slot)
                curve = bag.fcurves.find('hide_render') if bag else None
                if curve is not None:
                    return any(curve.evaluate(f) < 0.5 for f in frames)
    return not obj.hide_render


def _prune_hidden(scene, frames):
    # The ground and performers are hidden as the planet ignites. Prune only those
    # dedicated hierarchies, and effects outside the emitted range for this pass.
    scenery = bpy.data.objects.get('Savanna • reveal below the horizon')
    effect_prefixes = ('Contact plume ', 'Earth clast ', 'Straw lifted by the hoof ')
    unneeded = {
        obj for obj in scene.objects
        if obj.name.startswith(effect_prefixes) and not _visible_in_render(obj, frames)
    }
    if scenery and not any(_visible_in_render(obj, frames) for obj in scenery.children):
        unneeded.update(scenery.children_recursive)
    for name in ('Woolly Mammoth', 'Hunter A', 'Hunter B', 'Hunter C'):
        actor = bpy.data.objects.get(name)
        if actor is None:
            continue
        meshes = [o for o in actor.children_recursive if o.type in ('MESH', 'CURVES')]
        if meshes and not any(_visible_in_render(mesh, frames) for mesh in meshes):
            unneeded.update(actor.children_recursive)
    bpy.data.batch_remove(ids=list(unneeded))
    return len(unneeded)


def _prepare_render(scene, settings):
    render = scene.render
    render.resolution_x, render.resolution_y = 1920, 1080
    render.resolution_percentage = 100
    render.use_border = False
    render.use_persistent_data = True
    render.use_motion_blur = False
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '8'
    render.image_settings.compression = 10

    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    gpus = [dev for dev in prefs.devices if dev.type == 'OPTIX']
    assert gpus, 'No OptiX device'
    for dev in prefs.devices:
        dev.use = dev in gpus
    cycles = scene.cycles
    cycles.device = 'GPU'
    cycles.samples = settings['samples']
    cycles.adaptive_threshold = settings['threshold']
    cycles.adaptive_min_samples = settings['minimum_samples']
    cycles.use_denoising = True
    cycles.denoising_use_gpu = True
    cycles.use_light_tree = False
    cycles.volume_bounces = 1
    cycles.volume_step_rate = settings['volume_step']
    cycles.time_limit = settings['time_limit']
    for material in bpy.data.materials:
        if material.name.startswith(('Grass •', 'Mammoth •')):
            material.cycles.emission_sampling = 'NONE'

    # Preserve the sharp grass and surface details from the accepted review.
    tree = scene.node_tree
    for node in tuple(tree.nodes):
        if node.type == 'KUWAHARA' and node.inputs['Image'].is_linked:
            incoming = node.inputs['Image'].links[0].from_socket
            destinations = [link.to_socket for output in node.outputs for link in output.links]
            for destination in destinations:
                tree.links.new(incoming, destination)
            tree.nodes.remove(node)
    composite = next(node for node in tree.nodes if node.type == 'COMPOSITE')
    blend = composite.inputs['Image'].links[0].from_node
    if blend.type == 'MIX_RGB' and blend.inputs[1].is_linked and blend.inputs[2].is_linked:
        if blend.inputs[2].links[0].from_node.label == 'Lateral travel in the near grass':
            tree.links.new(blend.inputs[1].links[0].from_socket, composite.inputs['Image'])
    return render, cycles, gpus


def _valid_png(path):
    if not path.is_file() or path.stat().st_size < 48:
        return False
    with path.open('rb') as f:
        front = f.read(24)
        f.seek(-12, 2)
        trailer = f.read(12)
    return (
        front[:16] == b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
        and struct.unpack('>II', front[16:]) == (1920, 1080)
        and trailer[4:8] == b'IEND'
    )


def _build(root, tripo_dir, font):
    previs = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(previs))
    from v4 import blender_common
    from v4.scenes.s02_mars_sun_savanna import build_scene

    if not font.is_file():
        raise FileNotFoundError(font)
    blender_common._find_classical_serif_font = lambda: font
    scene = blender_common.reset_scene('previs_24fps')
    build_scene(scene, tripo_dir=tripo_dir, previs_root=previs)
    scene.frame_set(1)
    root.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(root / 'scene.blend'), compress=True)


def _render_frames(root, frames):
    settings_file = root / 'render-settings.json'
    settings = json.loads(settings_file.read_text()) if settings_file.is_file() else SETTINGS
    bpy.ops.wm.open_mainfile(filepath=str(root / 'scene.blend'))
    scene = bpy.context.scene
    assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 636, 24)
    pruned = _prune_hidden(scene, frames)
    render, cycles, gpus = _prepare_render(scene, settings)
    out = root / 'native'
    out.mkdir(exist_ok=True)
    print('MASTER_GPU', [dev.name for dev in gpus], 'pruned', pruned, settings, flush=True)
    for n in frames:
        file = out / f'{n:04d}.png'
        if _valid_png(file):
            print('FRAME_REUSED', n, flush=True)
            continue
        scene.frame_set(n)
        shutter = settings["gravel_shutter"].get(str(n), 0.0)
        render.use_motion_blur = shutter > 0.0
        if shutter:
            render.motion_blur_shutter = shutter
        # The camera is inside two volumes during the passage under the body.
        # Bound that overlap while retaining the same adaptive sampling and denoiser.
        cycles.time_limit = settings["underpass_time_limit"] if 449 <= n <= 525 else settings["time_limit"]
        pending = file.with_name('.'+file.name)
        render.filepath = str(pending)
        started = monotonic()
        bpy.ops.render.render(write_still=True)
        if not _valid_png(pending):
            raise RuntimeError(f'Invalid still at frame {n}')
        pending.replace(file)
        with file.open('rb') as source:
            digest = file_digest(source, 'sha256').hexdigest()
        print('FRAME_READY', n, round(monotonic() - started, 2),digest,flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('work_dir', type=Path)
    modes = parser.add_subparsers(dest='mode', required=True)
    build_parser = modes.add_parser('build')
    build_parser.add_argument('tripo_dir', type=Path)
    build_parser.add_argument('font', type=Path)
    proof_parser = modes.add_parser('proof')
    proof_parser.add_argument('frames', type=int, nargs='+')
    interval_parser = modes.add_parser('interval')
    interval_parser.add_argument('first', type=int)
    interval_parser.add_argument('last', type=int)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    root = args.work_dir.resolve()
    if args.mode == 'build':
        _build(root, args.tripo_dir.resolve(), args.font.resolve())
        return
    frames = range(args.first, args.last + 1) if args.mode == 'interval' else args.frames
    if not frames or min(frames) < 1 or max(frames) > 636:
        parser.error('frames must be between 1 and 636')
    _render_frames(root, frames)


if __name__ == '__main__':
    main()
