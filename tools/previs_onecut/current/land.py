"""第2〜4章の採用カメラを1コマずつ、元の仕込みと照合してから再露光する。

tools/previs_onecut から既存の撮影機ロックとログ検査を通す例
python3 -B retake_v6/serial.py python3 -B current/land.py 2 1920 OUTPUT --samples 8

OUTPUT は既存の試写先。出力は新規のテイク別フォルダに限る。
元の撮影票は仕込み時の設定を記す。実露光の寸法と標本数は capture.json を使う。
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import runpy
import struct
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ASSETS = BASE / 'assets'
V6 = ASSETS / 'v6_retake_assets'
V8 = ASSETS / 'v8_retake_assets'
# 上映G（V8）、章F、Blenderの時計、採用した生原板。第3章の演技時計は前章末756に続く。
PICKS = {
    2: (820, 460, 460, 'v7_retake_assets/basin/Tension02'),
    3: (1288, 204, 960, 'v4_retake_assets/scene03/final01'),
    4: (1634, 250, 250, 'v8_retake_assets/workshop/Book01'),
}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def select(chapter, frame=None, clear=False, layer=None):
    g, f, clock, relative = PICKS[chapter]
    if clear:
        assert chapter == 3 and frame is None and not layer
        frame = 124
    if frame is not None:
        g, f, clock = g + frame - f, frame, clock + frame - f
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))
        import cues
        chapter_id, actual, name = cues.select(g + 1320*(g > 1230), layer)
        if layer == 'final01':
            assert chapter == 3 and 97 <= f <= 102
            name = 'Sable02'
        assert (chapter_id, actual) == (chapter, f)
        assert chapter == 4 or name == ('Tension02' if chapter == 2 else 'Sable02')
        if chapter == 4:
            shelves = {'final01': 'v4_retake_assets/scene04', 'still86B': 'v6_retake_assets/scene04',
                       'Cloth02': 'v7_retake_assets/workshop'}
            relative = ('v7_retake_assets/cape/Jetty01/S4' if name == 'Jetty01' else
                        shelves.get(name, 'v8_retake_assets/workshop') + '/' + name)
            clock = f+87 if f >= 424 else f
    return g, f, clock, relative, 'clear_moon' if clear else 'frames'


def approved(chapter, pick):
    g, f, clock, relative, group = pick
    source = ASSETS / relative
    original = source if group == 'frames' else source.with_name('final01_tests')
    raw = read(original / group / f'{f:04}.json')
    assert raw['frame'] == (clock if chapter == 4 else f) and raw['settings'] == sha(source / 'settings.json')
    dept = 'workshop' if chapter == 4 else 'landscape'
    item, = [r for r in read(V8 / dept / 'order.json') if r['G'] == g]
    previous = read(ASSETS / 'v7_retake_assets/prints/RunA/order.json')[g-1]
    assert (previous['scene'], previous['F'], previous['G']) == (chapter, f, g)
    assert previous['source'] == item['from_sha']
    if chapter == 4 and source.name in ('S4', 'Paper01', 'Prior01') and f >= 506:
        assert item['take'] == 'Keel01' and previous['take'] == 'Jetty01'
        assert (source.name == 'Paper01') == (f <= 542)
        if source.name == 'S4':
            assert sha(source/'recipe.json') == raw['recipe'] and raw['output_frame'] == f
            for key, digest in read(source/'recipe.json')['sources'].items():
                assert sha(BASE / key) == digest, key
            return raw, item
    elif chapter == 4 and not relative.startswith('v8_'):
        assert previous['take'] == {'final01': 'Sable02', 'still86B': 'V6', 'Cloth02': 'Cloth02'}[source.name]
        if 58 <= f <= 248:
            # 書斎の被写界深度差分。主役と同時刻の、元の絞りで撮った窓の外。
            assert source.name == ('Cloth02' if f <= 177 else 'still86B')
            assert item['take'] in ('Book01', 'Lining01')
        else:
            assert item['take'] == ('coast' if g <= 1435 else 'V7')
        if source.name != 'final01':
            recipe = source / 'recipe.json'
            assert sha(recipe) == raw['recipe'] and raw['output_frame'] == f
            for key, digest in read(recipe)['sources'].items():
                assert sha(BASE / key) == digest, key
        return raw, item
    else:
        assert (item if chapter == 4 else previous)['take'] == (
            'Sable02' if chapter == 3 else source.name)
    if chapter == 2:
        assert raw['source'] == raw['actual_frame'] == clock
        assert sha(V6 / 'scene02/oat05/rail.json') == read(source / 'changes.json')['rail_sha']
    elif chapter == 3:
        assert raw['camera']['stage'] == clock and raw['variant'] == group
        if group == 'clear_moon':
            assert raw['sha256'] == sha(original / group / '0124.png')
    else:
        assert raw['output_frame'] == f and raw['assembly_clock'] == clock
        assert raw['focus8' if f < 424 else 'lift8']['take'] == source.name
        hand = ASSETS / 'v4_retake_assets/scene04/hand02'
        assert sha(hand / 'surfaces.dylib') == read(hand / 'complete_spec.json')['core']
        for key, digest in read(source / 'settings8.json').items():
            assert sha(BASE / key) == digest, key
    return raw, item


def at_resolution(construct, width):
    """夜明けの投影と被覆率を新しい寸法で初期化し、撮影票用の設定を直ちに戻す。"""
    def setup(instance, scene, *layers):
        render = scene.render
        width0, height0 = render.resolution_x, render.resolution_y
        try:
            render.resolution_x, render.resolution_y = width, width*9//16
            construct(instance,scene,*layers)
        finally:
            render.resolution_x, render.resolution_y = width0, height0
    return setup


@contextmanager
def morning(active, width):
    if not active:
        yield
        return
    sys.path.insert(0, str(BASE/'retake_v6/scene04'))
    import studio
    assert Path(studio.__file__) == BASE/'retake_v6/scene04/studio.py'
    module = studio.frame04.erection
    assert module.DAY_CUT == 634
    exposure = module.Exposure
    previous = exposure.__init__
    try:
        exposure.__init__ = at_resolution(previous,width)
        yield
    finally:
        exposure.__init__ = previous


def dawn_mask(scene, clock, width):
    """旧レンズの中央だけに朝の景色が切り取られないよう、合成に使う画像を実測する。"""
    import numpy as np
    image, = [node.image for node in scene.compositing_node_group.nodes
              if node.bl_idname == 'CompositorNodeImage' and node.image
              and node.image.name.startswith('Dawn progress')]
    height = width*9//16
    assert 575 <= clock <= 633 and tuple(image.size)==(width,height) and image.is_float
    rgba = np.empty((height,width,4),dtype="f")
    image.pixels.foreach_get(rgba.ravel())
    gate = np.ascontiguousarray(rgba[:,:,0])
    assert np.isfinite(gate).all() and gate.min() >= -1.e-5 and gate.max() <= 1.00001
    assert np.array_equal(gate,rgba[:,:,1]) and np.array_equal(gate,rgba[:,:,2])
    return dict(stage=clock,width=width,height=height,mean=float(gate.mean()),
                gate_sha256=hashlib.sha256(gate.data).hexdigest())


def before_daylight(put):
    """書斎が消える最初の画でも、その直前まで描かれていた線の終値を維持する。"""
    def place(shot, clock, group='frames'):
        if 634 <= clock <= 636 and group == 'frames':
            # 朝の層だけに替わると室内の紙のマテリアルは評価されない。
            # 連続撮影と同じく最後の両層を一度評価する。露光・書き出しは行わない。
            previous = put(shot, 633, group)
            assert previous['frame'] == 633 and previous['room'][0]
        return put(shot, clock, group)
    return place


@contextmanager
def graphite(active):
    if not active:
        yield
        return
    sys.path.insert(0, str(BASE/'retake_v6/scene04'))
    import studio
    assert Path(studio.__file__) == BASE/'retake_v6/scene04/studio.py'
    fixed = studio.fixed04.Fixed
    original = fixed.put
    try:
        fixed.put = before_daylight(original)
        yield
    finally:
        fixed.put = original


def run_take(chapter, folder, frame, group):
    """元の入口でレール・演技・光・材質・時刻を決め、元の検査も実行する。"""
    if chapter == 2:
        # basin/forefield.py と同じ補正表を、書込み先の隣に複製する。
        rail = V6 / 'scene02/oat05/rail.json'
        target = folder.parent / 'oat05/rail.json'
        target.parent.mkdir()
        shutil.copyfile(rail, target)
        assert sha(target) == sha(rail)
        sys.path.insert(0, str(BASE / 'retake_v7/basin'))
        import reeds
        reeds.expose(folder, str(frame))
    elif chapter == 3:
        import bpy
        sys.path.insert(0, str(BASE / 'retake_v4/scene03'))
        import still03
        still03.capture(bpy.context.scene, folder, f'{group}:{frame}')
    elif folder.name == 'final01':
        import bpy
        sys.path.insert(0, str(BASE / 'retake_v4/scene04'))
        import fixed04
        # 最初の16コマは窓外。書斎の光を切る採用済みの入口と光源登録順を保つ。
        fixed04.still04.Shot = fixed04.Fixed
        fixed04.still04.take(bpy.context.scene, folder, f'{group}:{frame}')
    elif folder.name == 'S4':
        sys.path.insert(0, str(BASE / 'retake_v7/cape'))
        import recede
        recede.drawing(folder, f'frames:{frame}')
    elif folder.name in ('Cloth02', 'still86B'):
        entry = 'retake_v7/workshop/cloth/soft_capture.py' if folder.name == 'Cloth02' else 'retake_v6/still86/leader25.py'
        argv = sys.argv
        try:
            sys.argv = [str(BASE/entry), '--', str(folder), '7', f'frames:{frame}', '--cycles-device', 'METAL']
            runpy.run_path(str(BASE/entry), run_name='__main__')
        finally:
            sys.argv = argv
    else:
        sys.path.insert(0, str(BASE / 'retake_v8/workshop'))
        import relay8
        # 既存の照明・手の更新と絞りを経由する。入力の深度と袖の判定は元の位置から読む。
        prior, argv = relay8.OUT, sys.argv
        try:
            relay8.OUT = folder.parent
            sys.argv = argv[:argv.index('--') + 1] + [
                str(folder), '7', f'frames:{frame}', '--cycles-device', 'METAL']
            if folder.name == 'Book01':
                relay8.main()
            elif folder.name == 'Lining01':
                import lining8
                lining8.expose()
            elif folder.name == 'Fibre01':
                import fibre8
                fibre8.expose()
            else:
                import takeoff8
                import closing8
                from neutral8 import Prior
                from reveal8 import Foreshortened
                lift, stay = takeoff8.Lift, closing8.STAY
                try:
                    if folder.name == 'Prior01':
                        closing8.STAY = 'Prior01'
                    takeoff8.Lift = {'Paper01': lift, 'Keel01': closing8.Held, 'Prior01': Prior,
                                     'Emerge01': Foreshortened}[folder.name]
                    takeoff8.expose(folder, folder.name)
                finally:
                    takeoff8.Lift, closing8.STAY = lift, stay
        finally:
            relay8.OUT, sys.argv = prior, argv


def lens_image(scene, width, height, seed):
    """v3/look.py の周辺減光と粒状の式を旧画寸で照合し、新画寸で評価する。"""
    import numpy as np
    image, = [node.image for node in scene.compositing_node_group.nodes
              if node.bl_idname == 'CompositorNodeImage' and node.image
              and node.image.name.startswith('Lens response')]

    def values(w, h):
        y, x = np.ogrid[-1:1:h*1j, -1:1:w*1j]
        edge = 1 - .032*(x*x + .78*y*y)**2
        return (edge + np.random.default_rng(seed).normal(0, .016, (h, w))).astype('f')

    assert tuple(image.size) == (1280, 720) and image.is_float
    old = np.empty((720, 1280, 4), dtype='f')
    image.pixels.foreach_get(old.ravel())
    assert np.allclose(old[:, :, 0], values(1280, 720), rtol=0, atol=1.e-6)
    rgba = np.ones((height, width, 4), dtype='f')
    rgba[:, :, :3] = values(width, height)[:, :, None]
    image.scale(width, height)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    assert tuple(image.size) == (width, height)


def expose(scene, camera, clock, seed, width, samples):
    import bpy
    import numpy as np
    r, c = scene.render, scene.cycles
    assert (r.resolution_x, r.resolution_y, r.resolution_percentage) == (1280, 720, 100)
    assert r.fps == 30 and r.fps_base == 1 and r.pixel_aspect_x == r.pixel_aspect_y == 1
    assert r.use_motion_blur and r.motion_blur_position == 'CENTER' and r.motion_blur_shutter == .5
    assert r.engine == 'CYCLES' and c.device == 'GPU' and c.use_denoising
    assert c.denoising_use_gpu and c.denoiser == 'OPENIMAGEDENOISE'
    assert abs(scene.frame_current_final - clock) < .0001
    height = width * 9 // 16
    initial = [c.samples, c.adaptive_min_samples]
    lens_image(scene, width, height, seed)
    r.resolution_x, r.resolution_y = width, height
    if samples is not None:
        c.samples = samples
        c.adaptive_min_samples = min(initial[1], samples)
        assert c.samples == samples
    graph = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.evaluated_get(graph)
    matrix = cam.calc_matrix_camera(graph, x=width, y=height, scale_x=1, scale_y=1)
    live = dict(camera_world=[list(row) for row in cam.matrix_world],
                projection=[list(row) for row in matrix], lens_mm=cam.data.lens,
                focus_m=cam.data.dof.focus_distance, fstop=cam.data.dof.aperture_fstop,
                exposure_ev=scene.view_settings.exposure)
    assert cam.name == camera['camera']
    for key, value in live.items():
        assert np.allclose(value, camera[key], rtol=0, atol=2.e-5), (key, value, camera[key])
    return dict(width=width, height=height, samples=c.samples, minimum=c.adaptive_min_samples,
                original_samples=initial, adaptive_threshold=c.adaptive_threshold,
                camera=live, grain=seed, shutter=r.motion_blur_shutter, position=r.motion_blur_position,
                engine=r.engine, device=c.device, denoiser=c.denoiser, oidn_gpu=c.denoising_use_gpu,
                blender=bpy.app.version_string, build=bpy.app.build_hash.decode())


def sky_map():
    import bpy
    # 原板の絶対参照を別の制作機へ持ち込まない。再保存せずメモリ上で解決する。
    sky = ASSETS / 'cosmos/eso0932a_milky_way.jpg'
    sig = read(ASSETS / 'v4_retake_assets/scene03/final01/settings.json')['inputs']
    assert sha(sky) == sig[sky.relative_to(BASE).as_posix()]
    galaxy = bpy.data.images[sky.name]
    if Path(bpy.path.abspath(galaxy.filepath)).resolve() != sky.resolve():
        galaxy.filepath = str(sky)
        galaxy.reload()
    assert tuple(galaxy.size) == (6000, 3000)


@contextmanager
def at_shutter(change):
    import bpy
    # 呼出側の露光前検査をそのまま通し、実際のオペレーター直前で画寸を変更する。
    # bpy.ops.render はアクセスごとに生成されるため、1回の呼出しの間だけ保持する。
    original = bpy.ops.__dict__.get('render')
    module = bpy.ops.render
    native = module.render

    def render(*pos, **kw):
        change(bpy.context.scene, kw)
        return native(*pos, **kw)

    module.render = render
    bpy.ops.render = module
    try:
        yield
    finally:
        module.render = native
        if original is None:
            del bpy.ops.render
        else:
            bpy.ops.render = original


@contextmanager
def aperture(active, width):
    """原画と窓枠・袖・棚の被覆率を同じ画寸で測る。周期やリグは変更しない。"""
    if not active:
        yield
        return
    module = BASE/'retake_v6/master'
    sys.path.insert(0, str(module))
    try:
        import blocker
    finally:
        sys.path.pop(0)
    assert Path(blocker.__file__) == module/'blocker.py'
    coverage = blocker.coverage
    def sample(camera, points, triangles):
        return coverage(camera, points, triangles, width, width*9//16)
    blocker.coverage = sample
    try:
        yield
    finally:
        blocker.coverage = coverage


def window_gate(scene, record, width, height):
    """窓外と室内を線形合成する別の開口。前景の16標本マットより前に使う。"""
    import numpy as np
    import aperture04 as window
    assert Path(window.__file__).resolve() == BASE/'retake_v4/scene04/aperture04.py'
    images = [node.image for node in scene.compositing_node_group.nodes
              if node.bl_idname == 'CompositorNodeImage' and node.image
              and node.image.name.startswith('Measured workshop aperture')]
    image, = images
    assert tuple(image.size) == (1280,720) and image.is_float
    f = record['frame']
    assert window.START < f < window.FINISH
    guide, = [r for r in read(window.SURVEY/'trace.json')['rows'] if r['frame'] == f]
    mask = window.portal(guide,1280,720)
    assert hashlib.sha256(mask.tobytes()).hexdigest() == record['gate_sha256']
    fraction = 1.-window.curve(f,window.START,window.FINISH-window.START)
    assert abs(fraction-record['exterior_weight']) < 1.e-10
    old = np.empty((720,1280,4),dtype='f')
    image.pixels.foreach_get(old.ravel())
    assert np.allclose(old[:,:,0],mask*fraction,rtol=0,atol=1.e-6)
    gate = window.portal(guide,width,height)
    rgba = np.ones((height,width,4),dtype='f')
    rgba[:,:,:3] = (gate*fraction)[:,:,None]
    image.scale(width,height)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    assert tuple(image.size) == (width,height)
    image.pixels.foreach_get(rgba.ravel())
    assert np.allclose(rgba[:,:,0],gate*fraction,rtol=0,atol=1.e-6)
    opened = float(np.mean(gate>.99999))
    assert abs(opened-record['fully_open']) < .003
    return dict(resolution=[width,height], exterior_weight=fraction, fully_open=opened,
                gate_sha256=hashlib.sha256(gate.tobytes()).hexdigest())


def shoot(args, blend, supervised):
    import bpy
    pick = select(args.chapter, args.frame, args.clear_moon, args.layer)
    g, f, clock, relative, group = pick
    raw, item = approved(args.chapter, pick)
    assert Path(bpy.data.filepath).resolve() == blend.resolve()
    assert sha(blend) == read(ASSETS / relative / 'settings.json')['source']
    sky_map()
    root = args.output / f'G{g:04}_{args.width}_{args.samples or "native"}'
    root.mkdir()
    folder = root / Path(relative).name
    folder.mkdir()
    target = folder / group / f'{f:04}.png'
    seed = raw.get('grain', g)
    calls = []

    def resize(scene, kw):
        assert not calls and kw.get('write_still') and Path(scene.render.filepath) == target
        actual = expose(scene, raw['camera'], clock, seed, args.width, args.samples)
        if args.chapter == 4 and 17 <= f <= 56:
            assert raw['path'] == 'split'
            actual['window'] = window_gate(scene, raw, actual['width'], actual['height'])
        if dawn:
            actual['dawn'] = dawn_mask(scene, clock, args.width)
        calls.append(actual)

    dawn = args.chapter == 4 and 575 <= clock <= 633
    room = args.chapter == 4 and 17 <= f <= 248
    with morning(dawn,args.width), graphite(args.chapter == 4 and clock >= 634), \
            aperture(room, args.width), at_shutter(resize):
        run_take(args.chapter, folder, f, group)
    actual, = calls
    with target.open('rb') as src:
        header = src.read(24)
    assert header[:8] == b'\x89PNG\r\n\x1a\n'
    assert struct.unpack('>II', header[16:]) == (actual['width'], actual['height'])
    row = read(target.with_suffix('.json'))
    assert row['sha256'] == sha(target) and row['frame'] == raw['frame']
    assert row['settings'] == sha(folder / 'settings.json') == raw['settings']
    assert row['camera'] == raw['camera'], '採用時のカメラと不一致'
    for key in ('grain', 'lamps', 'lights', 'focus8', 'graphite', 'knuckle40', 'graphite8', 'fibre8', 'lift8', 'quay',
                'assembly_clock', 'output_frame', 'actual_frame', 'sea'):
        if key in raw:
            assert row[key] == raw[key], key
    if room:
        import numpy as np
        matte = folder/f'mattes/{f:04}.npz'
        assert sha(matte) == row['foreground']['sha256']
        for key in ('triangles','points','mesh','parts','subpixels','program','engine','union','inventory'):
            assert row['foreground'][key] == raw['foreground'][key], key
        with np.load(matte, allow_pickle=False) as data:
            coverage = data['coverage']
            assert coverage.shape == (actual['height'], actual['width'])
            assert int(np.count_nonzero(coverage)) == row['foreground']['pixels']
    if args.chapter == 4 and folder.name == 'final01':
        assert raw['path'] == row['path'] == 'exterior'
        for key in ('room','texture_limit','bounces','entrance','registration'):
            assert row[key] == raw[key], key
    v9 = g + (1320 if g > 1230 else 0)
    report = dict(chapter=args.chapter, G_v8=g, F=f, G_v9=v9, fps=30, stage=clock,
                  pts_v9=(v9-1)*512, timebase=15360, audio_sample_v9=(v9-1)*1600,
                  original=relative, variant=group, original_png=raw['sha256'], original_camera=raw['camera'],
                  v8_plate_sha256=item['source'], png=str(target.relative_to(root)),
                  sha256=row['sha256'], exposure=actual, launch04=supervised,
                  scope='生撮影のみ。framesの仕込み票は旧設定。実露光はexposure。合成・現像・上映検査は別工程。')
    with (root / 'capture.json').open('x', encoding='utf8') as dst:
        json.dump(report, dst, ensure_ascii=False, allow_nan=False, indent=2)
    print('VERIFIED', root / 'capture.json', flush=True)


def main():
    direct = '--' in sys.argv
    tail = sys.argv[sys.argv.index('--')+1:] if direct else sys.argv[1:]
    supervised = direct and tail[1:2] == ['--via-launch04']
    if supervised:
        tail = [*tail[2:4], tail[0], *tail[4:]]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('chapter', type=int, choices=PICKS)
    parser.add_argument('width', type=int)
    parser.add_argument('output', type=Path)
    parser.add_argument('--samples', type=int)
    parser.add_argument('--layer', choices=['final01', 'Prior01', 'Paper01', 'Jetty01', 'Cloth02', 'still86B'])
    pick = parser.add_mutually_exclusive_group()
    pick.add_argument('--frame', type=int, help='採用テイク内の章F。Tension02、Sable02の元セット、書斎')
    pick.add_argument('--clear-moon', action='store_true', help='第3章の月面投影用に雲だけを外したF124')
    parser.add_argument('--cycles-device', choices=['METAL'], default='METAL')
    args = parser.parse_args(tail)
    args.output = args.output.resolve(strict=True)
    if not __debug__ or not args.output.is_dir() or args.width <= 0 or args.width % 16:
        parser.error('検査を有効化し、既存の出力先と16の倍数の正の幅を指定してください')
    if args.samples is not None and args.samples < 1:
        parser.error('標本数は1以上を指定してください')
    if os.environ.get('MARS_SERIAL_LOCK') != str(V6 / 'cycles.lock'):
        parser.error('retake_v6/serial.py 経由で実行してください')
    blend = ASSETS / 'v4_retake_assets' / (
        'scene02/motion01/stage.blend' if args.chapter == 2 else 'scene03/motion01/land.blend')
    if args.layer and args.frame is None:
        parser.error('別テイクには --frame を指定')
    select(args.chapter, args.frame, args.clear_moon, args.layer)
    if direct:
        shoot(args, blend, supervised)
    else:
        sys.path.insert(0, str(BASE / 'retake_v4/scene04'))
        import launch04
        launch04.LOCAL = HERE
        command = ['--via-launch04', str(args.chapter), str(args.width)]
        if args.clear_moon:
            command.append('--clear-moon')
        elif args.frame is not None:
            command += ['--frame', str(args.frame)]
        if args.layer:
            command += ['--layer', args.layer]
        if args.samples is not None:
            command += ['--samples', str(args.samples)]
        launch04.work('land', blend, args.output, command)


if __name__ == '__main__':
    main()
