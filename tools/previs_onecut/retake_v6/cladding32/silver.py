"""第1章のAURORAに第7章と同じ断熱材を着せる。軌道と光学系は原板のまま。"""
from pathlib import Path
import json
import os
import sys
import time

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
PREVIOUS = BASE/'assets/v4_retake_assets/scene01/final01'
OUT = BASE/'assets/v6_retake_assets'
NAME = 'AUR_silver_MLI'
sys.path[:0] = [str(BASE/'retake_v4/scene01'), str(HERE), str(HERE.parent/'scene06'),
                str(HERE.parent/'scene07')]
import shoot as original
from render import digest, metal, visibility
import shuttle
from base06 import read, seal
sys.path.append(str(HERE.parent))
from cladding32.run import FIRST, LAST


def clothe(sc):
    ob = sc.objects[NAME]
    mat = ob.active_material
    assert mat.name == NAME
    assert [o.name for o in sc.objects if any(slot.material == mat for slot in o.material_slots)] == [NAME]
    # 第7章は月面の14.5倍の座標系。flight_materials は weather だけを拡大し、
    # 元の円筒の Bump は 0.08 のまま。第1章側で換算すべきなのは原型と追加の折返し。
    reference = read(OUT/'scene07/exchange15/aurora.json')
    assert reference['kit'] == shuttle.PIN and reference['parts'][NAME]['unit'] == NAME
    seed = 622 + list(reference['parts']).index(NAME)
    assert seed == 628 and shuttle.S == 14.5
    bs = shuttle.craft.principled(mat)

    def normal(node):
        n = node.inputs['Normal'].links[0].from_node
        assert n.type == 'BUMP'
        return n

    weather = normal(bs)
    base = normal(weather)
    assert abs(weather.inputs['Distance'].default_value - .00019) < 1e-8
    assert abs(base.inputs['Distance'].default_value - .08) < 1e-7
    shuttle.protect(mat, True, seed)
    welt = normal(bs)
    assert normal(welt) == weather
    for layer in (base, welt):
        layer.inputs['Distance'].default_value /= shuttle.S
    return dict(unit=NAME, seed=seed, kit=shuttle.PIN, scale=shuttle.S,
                bump_m=[n.inputs['Distance'].default_value for n in (base, weather, welt)])


def bounds(sc, ship, rows):
    """元のカメラ・機体行列で銀箔自体を投影。翼などの遮蔽前の外接矩形。"""
    ob = sc.objects[NAME]
    xyz = np.array([tuple(v.co) + (1.,) for v in ob.data.vertices])
    local = np.array(ship.matrix_world.inverted() @ ob.matrix_world)
    result = []
    for r in rows:
        if not FIRST <= r['frame'] <= LAST:
            continue
        m = np.linalg.solve(r['camera_world'], r['ship_world']) @ local
        view = xyz @ m.T
        if view[:, 2].max() >= 0:
            continue
        uv = [640., 360.] + view[:, :2] / view[:, 2:3] * [-1., 1.] * (1280*r['lens_mm']/r['sensor_mm'])
        lo = np.maximum(uv.min(axis=0), 0.)
        hi = np.minimum(uv.max(axis=0), [1280., 720.])
        if np.all(hi > lo):
            result.append([r['frame'], *np.round(np.r_[lo, hi], 3).tolist()])
    return result


def prepare(sc, folder):
    rd, cy = sc.render, sc.cycles
    rd.fps, rd.fps_base = 30, 1
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1280, 720, 100
    rd.use_motion_blur, rd.motion_blur_shutter, rd.motion_blur_position = True, .5, 'CENTER'
    rd.use_persistent_data = True
    rd.image_settings.file_format = 'PNG'
    rd.image_settings.color_mode, rd.image_settings.color_depth = 'RGB', '8'
    rd.image_settings.compression = 15
    sc.view_settings.view_transform = 'AgX'
    cy.samples, cy.adaptive_threshold, cy.adaptive_min_samples = 32, .025, 4
    ref = read(PREVIOUS/'settings.json')
    assert bpy.app.version_string == ref['blender'] == '5.3.1'
    assert digest(Path(bpy.data.filepath)) == ref['source']
    assert digest(original.look.SKY) == ref['sky']
    assert all(digest(BASE/k) == v for k, v in ref['scripts'].items())
    ship = original.retake(sc)
    silver = clothe(sc)
    grain = original.look.optics(sc)
    original.metrics.flight_metrics(sc, folder, original.SKY, ref['sky'])
    for name in ('camera.json', 'end_state.json'):
        assert digest(folder/name) == digest(PREVIOUS/name), name
    rows = read(folder/'camera.json')['rows']
    projection = bounds(sc, ship, rows)
    seal(folder/'bounds.json', projection)
    print('VERIFIED', len(rows), silver, 'first', projection[0], flush=True)
    return ship, grain, silver


def render(sc, folder, sequence):
    metal(sc)
    ship, grain, silver = prepare(sc, folder)
    rd, cy = sc.render, sc.cycles
    settings = seal(folder/'settings.json', dict(
        blender=bpy.app.version_string, device=cy.device, denoiser=cy.denoiser,
        oidn_gpu=cy.denoising_use_gpu, shutter=rd.motion_blur_shutter,
        position=rd.motion_blur_position, fps=rd.fps, samples=cy.samples,
        min_samples=cy.adaptive_min_samples, threshold=cy.adaptive_threshold,
        resolution=[rd.resolution_x, rd.resolution_y], preview=False,
        camera=digest(folder/'camera.json'), original=digest(PREVIOUS/'settings.json')))
    paths = [HERE/'run.py', HERE/'silver.py', Path(shuttle.__file__), BASE/'v3/materials.py',
             HERE.parent/'scene06/canvas.py', OUT/'scene07/exchange15/aurora.json']
    recipe = seal(folder/'recipe.json', dict(silver=silver, settings=settings,
                  scripts={str(p.relative_to(BASE)): digest(p) for p in paths}))
    bodies = [sc.objects[name] for name in ('Mars', 'Mars_atmosphere')]
    parts = [o for o in ship.children_recursive if o.type in ('MESH', 'LIGHT')]
    (folder/'frames').mkdir(exist_ok=True)
    for f in sequence:
        assert FIRST <= f <= LAST
        path = folder/f'frames/{f:04}.png'
        record = path.with_suffix('.json')
        if record.exists() and path.exists():
            old = read(record)
            assert old['recipe'] == recipe and old['G'] == f and old['sha256'] == digest(path)
            continue
        start = time.monotonic()
        sc.frame_set(f)
        visibility(sc, f, bodies)
        sc.objects['title'].hide_render = True
        for part in parts:
            part.hide_render = False
        grain(f)
        rd.filepath = str(path)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        seconds = time.monotonic() - start
        row = dict(frame=f, G=f, settings=settings, recipe=recipe, sha256=digest(path),
                   samples=cy.samples, motion_blur=rd.use_motion_blur, seconds=seconds)
        record.write_text(json.dumps(row))
        print('SHOT frames', f, round(seconds, 3), flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    if args == ['verify']:
        folder = OUT/'cladding32/probe'
        folder.mkdir(parents=True, exist_ok=True)
        prepare(bpy.context.scene, folder)
    else:
        assert os.environ['MARS_SERIAL_LOCK'] == str(OUT/'cycles.lock')
        folder = Path(args[0])
        assert folder.parent == OUT/'cladding32' and args[2:] == ['--cycles-device', 'METAL']
        render(bpy.context.scene, folder, list(map(int, args[1].split(','))))
