"""本番のカメラキーと流体格子を白背景に置き、直達光の減衰だけを求める。"""
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
OUT = BASE / 'assets/v6_retake_assets'
MASTER = OUT / 'scene05/masterV6_01'
sys.path[:0] = [str(BASE / 'retake_v4/scene05'), str(HERE.parent / 'scene05')]
from base05 import read, dump, sha
import bpy
import numpy as np
import pressure
import backlight
import reflux
import scud
from camera_path import linear
from flight import key

W, H = 1280, 720


def provenance():
    negative = read(MASTER / 'negative.json')
    launch = read(MASTER / 'launch_source.json')
    assert sha(MASTER / 'launch_source.json') == negative['base']
    assert sha(MASTER / 'keys.json') == launch['camera']
    assert sha(MASTER / 'launch_order.json') == launch['order']
    for name in ('backlight', 'materials', 'flight', 'camera_path', 'pressure'):
        path = f'v3/{name}.py'
        assert sha(BASE / path) == launch['scripts'][path], path
    for name in ('reflux.py', 'scud.py', 'blast.py', 'measured.py'):
        assert sha(HERE.parent / 'scene05' / name) == negative['programs'][name], name
    return dict(source=sha(MASTER / 'negative.json'), script=sha(Path(__file__)),
                blender=bpy.app.version_string, size=[W, H])


def camera(sc, ref):
    lens = bpy.data.cameras.new('C01')
    cam = bpy.data.objects.new('C01 camera', lens)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = 'QUATERNION'
    lens.sensor_fit = ref['sensor_fit']
    lens.sensor_width, lens.sensor_height = ref['sensor_mm'], ref['sensor_height_mm']
    lens.shift_x, lens.shift_y = ref['shift']
    lens.clip_start, lens.clip_end = ref['clip_m']
    lens.dof.use_dof = ref['dof_enabled']
    # 保管された 1/8 コマ刻みのキーをシャッターの外まで復元。
    tracks = read(MASTER / 'keys.json')
    for channel, points in tracks.items():
        if channel == 'ev':
            continue
        prop, index = channel[:-1].split('[')
        owner = cam if prop in ('location', 'rotation_quaternion') else lens
        for frame, value in points:
            if 697 <= frame <= 731:
                if owner == cam:
                    getattr(cam, prop)[int(index)] = value
                    cam.keyframe_insert(prop, index=int(index), frame=frame)
                else:
                    setattr(lens.dof if prop.startswith('dof.') else lens, prop.split('.')[-1], value)
                    lens.keyframe_insert(prop, frame=frame)
    linear(cam)
    linear(lens)


def absorption(obj):
    tree = obj.data.materials[0].node_tree
    vol, = [n for n in tree.nodes if n.bl_idname == 'ShaderNodeVolumePrincipled']
    assert not vol.inputs['Density Attribute'].default_value
    density = vol.inputs['Density'].links[0].from_socket
    output = vol.outputs[0].links[0].to_socket
    # 黒なら吸収係数は (1 - Color) * Density = Density。
    node = tree.nodes.new('ShaderNodeVolumeAbsorption')
    node.inputs['Color'].default_value = (0., 0., 0., 1.)
    tree.links.new(density, node.inputs['Density'])
    tree.links.new(node.outputs[0], output)
    tree.nodes.remove(vol)
    assert output.links[0].from_node == node


def setup(ref):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_end = 747
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.pixel_aspect_x, r.pixel_aspect_y = ref['pixel_aspect']
    r.fps, r.fps_base = 30, 1.
    r.use_motion_blur = True
    r.motion_blur_shutter, r.motion_blur_position = .5, 'CENTER'
    r.use_compositing = r.use_sequencer = r.film_transparent = False
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '32'
    r.image_settings.exr_codec = 'NONE'
    sc.view_settings.view_transform = 'Raw'
    sc.view_settings.exposure = 0.
    world = sc.world = bpy.data.worlds.new('Unit radiance')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (1., 1., 1., 1.)
    bg.inputs['Strength'].default_value = 1.
    camera(sc, ref)
    state = read(MASTER / 'launch_order.json')['root']
    root = bpy.data.objects.new('Smoke reference', None)
    sc.collection.objects.link(root)
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = state['orientation']
    root.location = state['origin']
    v = bpy.data.volumes.new('Metal fluid')
    v.filepath = str(pressure.volume(323))
    v.grids.load()
    v.velocity_grid, v.velocity_unit, v.velocity_scale = 'velocity', 'SECOND', 1.
    v.render.space, v.render.step_size = 'WORLD', .47
    sheet = bpy.data.objects.new('Steam front', v)
    sheet.parent = root
    sc.collection.objects.link(sheet)
    for t in range(322, 394):
        key(sheet, t + 387, location=backlight.motion(t))
    linear(sheet)
    mat, weight, _, clock = backlight.turbulent(root)
    v.materials.append(mat)
    ash = SimpleNamespace(root=root, sheet=sheet, weight=weight, clock=clock)
    shot = SimpleNamespace(sc=sc, eclipse=SimpleNamespace(ash=ash))
    shot.reflux = reflux.Bank(shot)
    scud.cooling(shot)
    absorption(sheet)
    absorption(shot.reflux.bank)
    assert len(sc.objects) == 4
    return shot


def update(shot, f, trace):
    row = read(MASTER / f'frames/{f:04}.json')
    assert row['frame'] == f and row['source'] == trace['source'] and row['size'] == [W, H]
    sc, ash = shot.sc, shot.eclipse.ash
    bank, front = row['vfx']['return'], row['vfx']['front']
    shot.reflux.bank.hide_viewport = ash.sheet.hide_viewport = False
    bpy.context.view_layer.update()
    sc.frame_set(f)
    result = shot.reflux.update(f, True)
    assert all(result[k] == bank[k] for k in ('mass', 'hash', 't'))
    t = front['frame']
    assert t == f - 387 and front['active'] == (f >= 714)
    ash.sheet.hide_render = ash.sheet.hide_viewport = not front['active']
    ash.sheet.data.render.step_size = front['step']
    ash.weight.default_value = front['actual_density']
    ash.clock.default_value = (t - 360) / 30.
    shot.cooling.default_value = front['water_scatter']
    if front['active']:
        assert pressure.validate(t)
        ash.sheet.data.filepath = str(pressure.volume(t))
        ash.sheet.data.grids.load()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cam = sc.camera.evaluated_get(dg)
    ref = row['camera']
    np.testing.assert_allclose(cam.matrix_world, ref['camera_world'], rtol=0, atol=1e-6)
    np.testing.assert_allclose(cam.calc_matrix_camera(dg, x=W, y=H), ref['projection'], rtol=0, atol=1e-6)
    assert [cam.data.lens, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop] == [
        ref['lens_mm'], ref['focus_m'], ref['fstop']]
    np.testing.assert_allclose(ash.root.matrix_world, front['reference'], rtol=0, atol=1e-6)
    np.testing.assert_allclose(shot.reflux.bank.location, bank['position'], rtol=0, atol=1e-6)
    if front['active']:
        np.testing.assert_allclose(ash.sheet.location, backlight.motion(t), rtol=0, atol=1e-6)
    for obj in (shot.reflux.bank, ash.sheet):
        if not obj.hide_render:
            assert {'density', 'mist', 'velocity'} <= {g.name for g in obj.data.grids}
    return dict(trace, frame=f, record=sha(MASTER / f'frames/{f:04}.json'),
                bank=bank['t'], bank_hash=bank['hash'], mass=bank['mass'],
                sheet=t if front['active'] else None, weight=front['actual_density'],
                sheet_hash=sha(pressure.volume(t)) if front['active'] else None,
                mix=front['water_scatter'], volume=row['volume'], samples=row['samples'])


def metal(sc):
    assert os.environ['MARS_SERIAL_LOCK'] == str(OUT / 'cycles.lock')
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'METAL' and 'M5 Pro' in device.name
    assert any(device.use for device in prefs.devices)
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'GPU'
    cy.seed, cy.use_animated_seed = 0, False
    cy.use_adaptive_sampling = cy.use_denoising = False
    cy.volume_biased = True
    cy.film_exposure = 1.
    cy.transparent_max_bounces = 8
    print('METAL', [d.name for d in prefs.devices if d.use], flush=True)


def expose(sc, meta, exr):
    cy = sc.cycles
    cy.volume_bounces, cy.volume_step_rate, cy.volume_max_steps = meta['volume']
    cy.samples = meta['samples']
    sc.render.filepath = str(exr)
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(exr)
    return read_exr(exr)


def read_exr(exr):
    # EXR はシーンリニア。Blender の pixels は左下始まり。
    image = bpy.data.images.load(str(exr), check_existing=False)
    try:
        assert image.colorspace_settings.name == 'Linear Rec.709'
        image.colorspace_settings.name = 'Non-Color'
        assert image.is_float and tuple(image.size) == (W, H)
        data = np.empty((H, W, image.channels), dtype=np.float32)
        image.pixels.foreach_get(data.ravel())
    finally:
        bpy.data.images.remove(image)
    assert data.shape[2] >= 3
    np.testing.assert_allclose(data[:, :, 1], data[:, :, 0], atol=1e-5)
    np.testing.assert_allclose(data[:, :, 2], data[:, :, 0], atol=1e-5)
    values = data[::-1, :, 0]
    assert np.isfinite(values).all() and -1e-5 <= values.min() <= values.max() <= 1.00001
    return np.ascontiguousarray(values.clip(0., 1.))


def stats(values, f):
    assert values.shape == (H, W) and values.dtype == np.float32
    assert 0 <= values.min() <= values.max() <= 1
    if f == 698:
        assert values.mean() > .95
    if 716 <= f <= 730:
        assert values.std() > .0001, '煙の濃淡なし'
    return dict(mean=float(values.mean()), std=float(values.std()),
                quantiles=np.percentile(values, [0, 5, 50, 95, 100]).tolist())


def main(folder, mode, todo):
    assert bpy.app.version_string == '5.3.1'
    trace = provenance()
    shot = setup(read(MASTER / 'frames/0698.json')['camera'])
    if mode == 'final':
        metal(shot.sc)
    else:
        assert mode == 'check'
    for f in todo:
        start = time.monotonic()
        meta = update(shot, f, trace)
        if mode == 'check':
            print('CHECK', f, meta['bank'], meta['sheet'], flush=True)
            continue
        path = folder / f'{f:04}.npy'
        record = path.with_suffix('.json')
        if path.exists() and record.exists():
            old = read(record)
            assert old['input'] == meta and old['sha256'] == sha(path)
            assert old['stats'] == stats(np.load(path, allow_pickle=False), f)
            print('RESUME', f, flush=True)
            continue
        print('BEGIN', f, flush=True)
        with TemporaryDirectory(dir=folder) as work:
            tmp = Path(work) / path.name
            values = expose(shot.sc, meta, tmp.with_suffix('.exr'))
            np.save(tmp, values, allow_pickle=False)
            assert np.array_equal(values, np.load(tmp, allow_pickle=False))
            summary = stats(values, f)
            elapsed = time.monotonic() - start
            dump(tmp.with_suffix('.json'), dict(input=meta, stats=summary, seconds=elapsed, sha256=sha(tmp)))
            tmp.replace(path)
            tmp.with_suffix('.json').replace(record)
        print('SHOT', f, round(elapsed, 2), summary, flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    if '--cycles-device' in args:
        args = args[:args.index('--cycles-device')]
    main(Path(args[0]), args[1], list(map(int, args[2:])))
