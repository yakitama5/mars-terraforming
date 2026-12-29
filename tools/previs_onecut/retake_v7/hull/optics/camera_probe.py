"""同じG番号の撮影前後で、デノイズ前後、サンプル、星、火星の寄与を分けて測る。"""
from pathlib import Path
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lens_run import OUT, HULL, REF, BASE
from leaving import silver, finish

import bpy
import numpy as np

sys.path.insert(0, str(BASE/'retake_v4/scene02'))
from linear import layers


def setup(out, scene):
    silver.metal(scene)
    silver.clothe = finish
    subject, grain, info = silver.prepare(scene, out)
    assert info == silver.read(HULL/'recipe.json')['silver']
    assert silver.digest(out/'camera.json') == silver.digest(HULL/'camera.json')
    return subject, grain


def extract(sc, root, f):
    # PNG と同じ一度の露光。現像前の線形値を保存し、画素の変化が生じた段階を確かめる。
    path = root / f'{f:04}.exr'
    settings = sc.render.image_settings
    settings.media_type = 'MULTI_LAYER_IMAGE'
    settings.file_format = 'OPEN_EXR_MULTILAYER'
    settings.color_depth, settings.exr_codec = '32', 'NONE'
    bpy.data.images['Render Result'].save_render(str(path), scene=sc)
    settings.media_type, settings.file_format = 'IMAGE', 'PNG'
    settings.color_depth, settings.color_mode, settings.compression = '8', 'RGB', 15
    fields = layers(path)
    print('VERIFIED', 'passes', list(fields), flush=True)
    return dict(exr=silver.digest(path), channels=list(fields))


def main(out, frames):
    sc = bpy.context.scene
    cy, rd = sc.cycles, sc.render
    ship, grain = setup(out, sc)
    layer = sc.view_layers[0]
    layer.cycles.denoising_store_passes = True
    layer.cycles.pass_debug_sample_count = True
    layer.use_pass_z = True
    bodies = [sc.objects[name] for name in ('Mars', 'Mars_atmosphere')]
    parts = [o for o in ship.children_recursive if o.type in ('MESH', 'LIGHT')]
    modes = ('native', 'fixed', 'without')
    silver.seal(out/'settings.json', dict(source=silver.digest(HULL/'recipe.json'),
                camera=silver.digest(HULL/'camera.json'), script=silver.digest(Path(__file__)),
                frames=frames, modes=list(modes)))
    for mode in modes:
        root = out / mode
        root.mkdir(exist_ok=True)
        cy.use_adaptive_sampling = mode != 'fixed'
        cy.samples = 96 if mode == 'fixed' else 32
        cy.adaptive_min_samples = 4
        cy.adaptive_threshold = .025
        for f in frames:
            assert 220 <= f <= 252
            sc.frame_set(f)
            path = root/f'{f:04}.png'
            metadata = path.with_suffix('.json')
            if metadata.exists():
                assert silver.read(metadata)['sha256'] == silver.digest(path)
                continue
            silver.visibility(sc, f, bodies)
            assert not any(o.hide_render for o in bodies)
            if mode == 'without':
                for o in bodies:
                    o.hide_render = True
            for part in parts:
                part.hide_render = False
            sc.objects['title'].hide_render = True
            grain(f)
            rd.filepath = str(path)
            start = time.monotonic()
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            delta = time.monotonic() - start
            diagnostic = extract(sc,root,f) if mode != 'without' else {}
            proof = dict(frame=f, G=f, seconds=delta, samples=cy.samples, sha256=silver.digest(path),
                         iris=sc.camera.data.dof.aperture_fstop, focus=sc.camera.data.dof.focus_distance,
                         adaptive=cy.use_adaptive_sampling, threshold=cy.adaptive_threshold,
                         mars=not bodies[0].hide_render, shutter=rd.motion_blur_shutter,
                         filter=[cy.pixel_filter_type, rd.filter_size], **diagnostic)
            silver.seal(metadata, proof)
            print('SHOT', mode, f, round(delta, 3), flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    assert os.environ['MARS_SERIAL_LOCK'] == str(REF/'cycles.lock')
    dest = Path(args[0])
    assert dest.parent == OUT and args[2:] == ['--cycles-device', 'METAL']
    main(dest, [int(n) for n in args[1].split(',')])
