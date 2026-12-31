"""旧版の撮影器で第5・6章の代表原画を新解像度に直接露光する試作。"""
from argparse import ArgumentParser
import hashlib
import importlib.util
import json
import os
import runpy
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"current"))
from projection_check import pose_equal
ASSETS = BASE / 'assets'
V8 = BASE / 'retake_v8'
V6 = BASE / 'retake_v6'
V7 = BASE / 'retake_v7'
BLENDS = {
    5: ASSETS / 'v4_retake_assets/scene03/motion01/land.blend',
    6: ASSETS / 'v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend',
}


def load(name, source):
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def json_value(item):
    if isinstance(item, Path):
        return str(item)
    return item.item()


def write_receipt(path, data):
    with path.open('x', encoding='utf-8') as target:
        json.dump(data, target, ensure_ascii=False, indent=2, default=json_value)
        target.write('\n')


def size(scene, width, samples):
    rd = scene.render
    assert rd.fps == 30 and rd.fps_base == 1 and rd.motion_blur_shutter == .5
    assert rd.motion_blur_position == 'CENTER' and rd.use_motion_blur
    assert rd.resolution_x == 1280 and rd.resolution_y == 720
    assert rd.pixel_aspect_x == rd.pixel_aspect_y == 1
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = width, width * 9 // 16, 100
    if samples is not None:
        scene.cycles.samples = samples
        scene.cycles.adaptive_min_samples = min(samples, scene.cycles.adaptive_min_samples)
    assert scene.cycles.device == 'GPU' and scene.cycles.use_denoising
    assert scene.cycles.denoiser == 'OPENIMAGEDENOISE' and scene.cycles.denoising_use_gpu


def adoption(path, camera, checks):
    assert path.is_file(), f"採用撮影票の不足 {path}"
    expected = json.loads(path.read_text())
    errors = pose_equal(expected['camera'], camera)
    for field, value in checks.items():
        comparable = json.loads(json.dumps(value, default=json_value))
        assert comparable == expected[field], field
    return dict(receipt=str(path.relative_to(ASSETS)), checked=True, sha256=digest(path), camera_error=errors, fields=list(checks))


def photograph(scene, path):
    import bpy
    start = time.monotonic()
    render = scene.render
    render.filepath = str(path)
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    assert 'FINISHED' in bpy.ops.render.render(write_still=True, scene=scene.name)
    assert path.is_file()
    # PNGのIHDRを直接確認。原画を再読込み・加工しない。
    with path.open('rb') as stream:
        header = stream.read(24)
    actual = (int.from_bytes(header[16:20], 'big'), int.from_bytes(header[20:24], 'big'))
    assert header[:8] == b'\x89PNG\r\n\x1a\n' and actual == (render.resolution_x, render.resolution_y)
    return dict(sha256=digest(path), size=actual, seconds=time.monotonic()-start, samples=scene.cycles.samples,
                device=scene.cycles.device, denoiser=scene.cycles.denoiser, fps=render.fps,
                shutter=render.motion_blur_shutter, position=render.motion_blur_position)


def lunar(args, output):
    import bpy
    sys.path[:0] = [str(V7/'lunar'), str(V6/'life31'), str(V6), str(V8/'lunar')]
    import seam31
    setup = seam31.setup
    selected = args.frame
    name = args.layer or ('Regolith01' if selected <= 343 else 'Landing01')
    version = 8 if name == 'Regolith01' else 7
    dest = output/'lunar/scene06'/name
    dest.mkdir(parents=True, exist_ok=False)
    # eva8/slide_stage による全ての従来組み立て・接地・光学監査を通した後にだけ差し替える。
    def install(original, entry):
        scope = setup(original, entry)
        shot = scope[entry]

        def one(folder, quality, spec):
            assert quality == 'native' and list(shot.sequence(spec)) == [('frames', selected)]
            sc = shot.lunar_stage.prepare(bpy.context.scene)
            shot.configure(sc, False)
            stage = shot.surface06.Mare(sc, shot.read(shot.DIR/'geometry.json')['z'])
            main = shot.camera06.bake(sc, folder)
            lens = shot.gate06.Sensor(sc, shot.HOME/'atmosphere01')
            # 原寸の衣装・地表・テイク入力署名およびカメラ適合を、既存の proof で検査。
            native = shot.proof(sc, folder, stage, shot.HOME/'atmosphere01')
            sc.camera = main
            stage.update(selected, 'main')
            optics = lens.update(selected, 'main')
            sc.view_layers[0].update()
            camera = shot.camera_trace.sample(sc, selected, 0, shot.G0)
            body = stage.update(selected, 'main')
            page = ASSETS/f'v{version}_retake_assets/lunar/scene06/{name}/frames/{selected:04}.json'
            accepted = adoption(page, camera, {'body': body})
            assert camera == shot.camera_trace.sample(sc, selected, 0, shot.G0)
            samples = [shot.camera_trace.sample(sc, selected + dt, 0, shot.G0) for dt in (-.25, 0., .25)]
            sc.frame_set(selected)
            stage.update(selected, 'main')
            # レンズのノードと画素配列を新寸法で再構成。V8の露光曲線の処理も旧Sensorを通す。
            size(sc, args.width, args.samples)
            high_lens = shot.gate06.Sensor(sc, shot.HOME/'atmosphere01')
            actual_optics = high_lens.update(selected, 'main')
            sc.view_layers[0].update()
            actual_camera = shot.camera_trace.sample(sc, selected, 0, shot.G0)
            errors = pose_equal(camera, actual_camera)
            actual = stage.update(selected, 'main')
            assert actual == body
            path = folder/f'F{selected:04}.png'
            rendered = photograph(sc, path)
            write_receipt(path.with_suffix('.json'), dict(chapter=6, F=selected, G=2264+selected,
                original_take=name, adoption=accepted, native=native, camera=camera, shutter_camera=samples,
                G_v9=3584+selected, sample=(3583+selected)*1600,
                optics=optics, resized_camera=actual_camera, camera_error=errors, resized_optics=actual_optics,
                body=body, render=rendered, layer='月面の原撮。色調補正と蒸気の合成は現像で行う。'))

        shot.run = one
        return scope

    seam31.setup = install
    sys.argv = [str(V8/'lunar/eva8.py'), '--', str(dest), 'native', f'frames:{selected}', '--cycles-device', 'METAL']
    if name == 'Regolith01':
        eva = load('current_eva8', V8/'lunar/eva8.py')
        eva.OUT = output
        eva.configure(dest)
    else:
        script = V7/'lunar'/('traverse_stage.py' if name == 'Traverse01' else 'stage.py')
        sys.argv[0] = str(script)
        runpy.run_path(str(script), run_name='__main__')


def pad_take(p):
    if 1 <= p <= 49:
        return 8, "Inshore02"
    if 195 <= p <= 218 or 230 <= p <= 443:
        return 7, "Flight02"
    if 219 <= p <= 223:
        return 8, "Strike02"
    if 224 <= p <= 229:
        return 7, "Flash01"
    if 444 <= p <= 473:
        return 8, "Rise01"
    raise ValueError(p)


def film_response(base, shot, f):
    """露光番号に従って粒子と周辺減光を再作成。旧寸法での粒子照合は元の update が実施済み。"""
    import numpy as np
    sc = shot.sc
    width, height = sc.render.resolution_x, sc.render.resolution_y
    image, = [n.image for n in shot.exposure.tree.nodes if n.type == 'IMAGE' and n.image and
              n.image.name.startswith('Lens response')]
    image.scale(width, height)
    if f <= 243:
        # この範囲では smoke05.film が書込みをせず、前段が作った値を全画素照合する。
        grain, _ = base.smoke05.grain(base.smoke05.G5+f, width, height)
        rgba = np.ones((height, width, 4), dtype='f')
        rgba[:, :, :3] = grain[:, :, None]
        image.pixels.foreach_set(rgba.ravel())
        image.update()
    return base.blast.development(shot, f)


def prior_pad(args, output):
    """G3303〜3319の移行前の光。上映番号と撮影番号の差はV6の上映短縮で生じる。"""
    sys.path[:0] = [str(V6/'scene05'), str(V6)]
    import measured as base
    n = args.frame
    g = n+3207
    dest = output/'masterV6_01'
    dest.mkdir()
    origin = ASSETS/f'v6_retake_assets/scene05/masterV6_01/frames/{n:04}.json'

    def one(shot, folder, spec):
        assert list(base.driver.sequence(spec)) == [('frames', n)]
        sc = shot.sc
        native = base.driver.update(shot, 'frames', n)
        camera = native['camera']
        approved = adoption(origin, camera, {k: native[k] for k in ('frame', 'sim', 'sea', 'lights')})
        assert digest(origin.with_suffix('.png')) == json.loads(origin.read_text())['sha256']
        size(sc, args.width, args.samples)
        film = film_response(base, shot, n)
        actual = base.camera_trace.sample(sc, n, base.sim.END, base.sim.OFFSET)
        delta = pose_equal(camera, actual)
        shot.dawn.update()
        image = folder/f'F{n:04}.png'
        photo = photograph(sc, image)
        write_receipt(image.with_suffix('.json'), dict(chapter=5, G_v9=g, sample=(g-1)*1600,
            original_take='masterV6_01', F=n, mechanical=n, native=native, exposure=film,
            resized_camera=actual, camera_error=delta, adoption=approved, render=photo))

    base.driver.shoot = one
    base.run(dest, f'frames:{n}')


def pad(args, output):
    sys.path[:0] = [str(V7/'pad'), str(V6/'scene05'), str(V6), str(V8/'pad')]
    from clock8 import HEAD, OFFSET, physical, approach
    selected = args.frame
    version, take = pad_take(selected)
    coast = take == "Inshore02"
    frame = selected if coast else selected - OFFSET
    number = HEAD[4] + frame
    mechanical = round(approach(frame)) if coast else selected
    assert coast or physical(number) == selected
    dest = output/take
    dest.mkdir(exist_ok=False)
    if coast:
        import measured as base
    else:
        import camera7
        base = camera7.base
    driver = base.driver

    def one(shot, folder, spec):
        assert list(driver.sequence(spec)) == [('frames', selected)]
        sc = shot.sc
        native = driver.update(shot, 'frames', selected)
        camera = native['camera']
        assert native['frame'] == mechanical
        path = ASSETS/f'v{version}_retake_assets/pad/{take}/frames/{selected:04}.json'
        fields = {k: native[k] for k in ('sim', 'cut8', 'screening', 'quay') if k in native}
        accepted = adoption(path, camera, fields)
        trace = base.camera_trace
        samples = [trace.sample(sc, mechanical+dt, base.sim.END, base.sim.OFFSET)
                   for dt in (-.25, 0., .25)]
        center = driver.update(shot, 'frames', selected)
        pose_equal(camera, center['camera'])
        assert all(center[k] == native[k] for k in fields)
        size(sc, args.width, args.samples)
        film = film_response(base, shot, mechanical)
        actual_camera = trace.sample(sc, mechanical, base.sim.END, base.sim.OFFSET)
        errors = pose_equal(camera, actual_camera)
        shot.dawn.update()
        image = folder/f'{"F" if coast else "P"}{selected:04}.png'
        rendered = photograph(sc, image)
        write_receipt(image.with_suffix('.json'), dict(chapter=5, F=frame, G=number,
            G_v9=number+1320, sample=(number+1319)*1600, mechanical=mechanical, physical=None if coast else selected,
            original_take=take, adoption=accepted, native=native, shutter_camera=samples,
            resized_camera=actual_camera, camera_error=errors, resized_film=film,
            render=rendered, layer='発射の原撮。蒸気と光の散乱は現像で重ねる。'))

    spec = f'frames:{selected}'
    if coast:
        base.driver.shoot = one
        load('current_inshore', V8/'pad/approach.py').expose(dest, spec)
    else:
        camera7.rain.old_shoot = one
        if take == 'Rise01':
            load('current_rise', V8/'pad/rise.py').expose(dest, spec)
        elif take == 'Strike02':
            load('current_strike', V8/'pad/contact.py').expose(dest, spec)
        elif take == 'Flash01':
            load('current_flash', V7/'pad/first_light.py').pickup(dest, spec)
        else:
            camera7.rig.stream = camera7.water
            base.seal, base.driver.shoot = camera7.seal, camera7.install
            base.run(dest, spec)


def main():
    import bpy
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('chapter', type=int, choices=(5, 6))
    parser.add_argument('width', type=int)
    parser.add_argument('output', type=Path)
    parser.add_argument('--samples', type=int)
    parser.add_argument('--frame', type=int, help='Inshore02と月面は章F、散水以降は物理p')
    parser.add_argument('--layer', choices=['Landing01', 'Traverse01', 'masterV6_01'], help='発射台や月面に重ねる別露光')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.frame is None:
        args.frame = 444 if args.chapter == 5 else 212
    if args.layer == 'masterV6_01':
        if args.chapter != 5 or not 96 <= args.frame <= 112:
            parser.error('対照用の発射台は第5章の元F96〜112')
    elif args.chapter == 5:
        pad_take(args.frame)
    elif not 6 <= args.frame <= 360:
        parser.error('月面の採用範囲は6〜360')
    if args.layer in ('Landing01', 'Traverse01') and (args.chapter != 6 or not 337 <= args.frame <= 343):
        parser.error('重ねる月面は第6章 F337〜343 のみ')
    if args.width < 1280 or args.width % 16 or (args.samples is not None and args.samples < 1):
        parser.error('幅は1280以上で16の倍数、samplesは正整数')
    output = args.output.resolve(strict=True)
    assert output.is_dir() and bpy.app.version_string == '5.3.1'
    assert Path(bpy.data.filepath).resolve() == BLENDS[args.chapter].resolve(strict=True)
    # 親のserial.pyがV5・V6の両ロックを取得し、ここでは共有ロックを再取得しない。
    legacy = ASSETS/'v5_retake_assets/cycles.lock'
    serial = ASSETS/'v6_retake_assets/cycles.lock'
    if (os.environ.get('MARS_SERIAL_LOCK') != str(serial) or
            os.environ.get('MARS_LEGACY_LOCK') != str(legacy)):
        raise RuntimeError('retake_v6/serial.py 経由の起動が必要です')
    if args.chapter == 5:
        # 発射台でも海と同じ原板を開く。仕込み前に銀河の絶対参照を展開先へ戻す。
        from land import sky_map
        sky_map()
    sys.path.insert(0, str(V8))
    if args.layer == 'masterV6_01':
        prior_pad(args, output)
    elif args.chapter == 5:
        pad(args, output)
    else:
        lunar(args, output)


if __name__ == '__main__':
    main()
