"""被写界の測定用。照明の描画、Metalの設定、既存のblendへの保存は行わない。"""
import ctypes as ct
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sys
import time

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ROOT = BASE/'assets/v8_retake_assets/landscape'
OUT = ROOT/'projection'
W, H = 1280, 720
V6 = BASE/'retake_v6'
BASIN = BASE/'retake_v7/basin'
sys.path[:0] = [str(BASE), str(BASIN)]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def install(group):
    sc = bpy.context.scene
    stage = OUT/'rig'/group
    stage.mkdir(parents=True, exist_ok=True)
    if group in ('oat', 'run'):
        rail = stage.parent/'oat05/rail.json'
        rail.parent.mkdir(exist_ok=True)
        shutil.copyfile(BASE/'assets/v6_retake_assets/scene02/oat05/rail.json', rail)
    if group == 'ridge':
        import valley
        valley.set_scene(sc, True)
    elif group == 'oat':
        import reeds
        reeds.expose(stage, 'layout')
    elif group == 'run':
        scene = runpy.run_path(str(V6/'sward37/plate.py'))
        scene['prepare'](stage)
        c = scene['c']
        c.metal = lambda sc: None
        # 組み立てたカメラと演技の時計を測定するところで撮影を終了。
        class Ready(Exception):
            pass

        save = c.write

        def record(path, data):
            save(path, data)
            if path == stage/'trajectory.json':
                raise Ready

        c.write = record
        try:
            scene['inside']['host']['plate'].main(stage, '620', 'final', '1234')
        except Ready:
            pass
        else:
            raise RuntimeError('投影用のリグを組み立てられない')
    return sc


def category(o):
    if o.type != 'MESH':
        return 0
    name = o.name
    if name.startswith('Serengeti basin'):
        return 1
    if name.startswith('Acacia '):
        return 3
    if o.parent and o.parent.name == 'Savanna • reveal below the horizon' and o.active_material:
        from strata import STONE
        if o.active_material.name in STONE:
            return 2
    if name.startswith('Wild oat'):
        return 4
    if name.startswith(('Steppe ', 'Wind oat ', 'Short sward • seedbed')):
        return 5
    if o.parent and o.parent.type == 'ARMATURE':
        return {'Armature':6, 'Armature.001':7, 'Armature.002':8, 'Armature.003':9}[o.parent.name]
    if name.startswith('tripo_node_01a28d7b'):
        return 10
    return 0


def vertices(mesh):
    pts = np.empty((len(mesh.vertices), 3), 'f')
    mesh.vertices.foreach_get('co', pts.ravel())
    return pts


def triangles(mesh):
    mesh.calc_loop_triangles()
    tri = np.empty((len(mesh.loop_triangles), 3), 'i')
    mesh.loop_triangles.foreach_get('vertices', tri.ravel())
    return tri


def engine(name):
    fn = ct.CDLL(str(ROOT/'cpu'/name)).raster
    flt = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
    idx = np.ctypeslib.ndpointer(np.int32, flags='C_CONTIGUOUS')
    rgb = np.ctypeslib.ndpointer(np.uint8, flags='C_CONTIGUOUS')
    fn.argtypes = [flt, ct.c_int, idx, ct.c_int, flt, ct.c_int, ct.c_int, ct.c_int, flt, rgb, rgb]
    fn.restype = None
    return fn


def visible(obj, matrix, lens):
    # 小枝が全て画面外にある木は計測不要。斜面の稜線は細くても残す。
    box = np.asarray(obj.bound_box)
    q = box @ matrix[:, :3].T + matrix[:, 3]
    if np.max(q[:, 2]) < .02:
        return False
    if np.min(q[:, 2]) < .02:
        return True
    xy = lens*q[:, :2]/q[:, 2:]
    small = xy.min(axis=0)
    large = xy.max(axis=0)
    return min(W/2-small[0], W/2+large[0], H/2-small[1], H/2+large[1]) >= 0.


def take(sc, members, row, draw, cache):
    g, t, cam = row['G'], row['stage'], row['camera']
    sc.frame_set(int(t), subframe=t-int(t))
    graph = bpy.context.evaluated_depsgraph_get()
    world = np.array(cam['camera_world'])
    lens = W * cam['lens_mm']/cam['sensor_mm']
    check = max(abs(np.array(sc.camera.matrix_world) - world).ravel())
    if 578 <= g <= 1081:
        assert check < .0002, (g, check)
    view = np.linalg.inv(world)[:3]
    view[2] *= -1.
    depth = np.zeros((H, W), 'f')
    masks = np.zeros((H, W), 'u1')
    keys = np.zeros_like(masks)
    counts = [0]*11
    lamps = {}
    for k in ('Savanna • warm sunlight', 'Actors • sunlight along the coat and shoulder',
              'Grass • low warm light across seed heads', 'Late sun through oats'):
        o = sc.objects.get(k)
        if o:
            lamps[k] = list(o.matrix_world.to_quaternion() @ __import__('mathutils').Vector((0.,0.,1.)))
    lights = list(lamps.values())
    assert lights
    for tag, ref in members:
        if tag >= 6 and g < 884 or tag == 5 and not 681 <= g <= 969:
            continue
        if tag == 4 and not 728 <= g <= 927:
            continue
        o = ref.evaluated_get(graph)
        if o.hide_render:
            continue
        m = np.array(o.matrix_world)
        r = view @ m
        if tag >= 3 and not visible(o, r, lens):
            continue
        key = o.data.name
        if tag < 4 and key in cache:
            v, tri = cache[key]
        else:
            v, tri = vertices(o.data), triangles(o.data)
            if tag < 4:
                cache[key] = v, tri
        light = lights[-1] if tag == 4 else lights[min(len(lights)-1, 1)] if tag >= 6 else lights[0]
        ray = np.linalg.solve(m[:3, :3], light)
        parameters = np.r_[r.ravel(), lens, cam['clip_m'], ray].astype('f')
        assert len(parameters) == 18
        draw(v, len(v), tri, len(tri), parameters, tag, W, H, depth, masks, keys)
        counts[tag] += 1
    assert counts[1] and counts[2] == 32, (g, counts)
    # 深度は投影軸方向。未交差の空は0。量子化前後で前後関係を保持。
    image = np.zeros_like(depth, 'f2')
    np.divide(1., depth, out=image, where=depth>0)
    assert np.isfinite(image).all()
    root = sc.objects['Savanna • reveal below the horizon']
    return (dict(depth=image, tag=masks, light=keys),
            dict(G=g, counts=counts, stage=t, replay_delta=float(check),
                 eye=world[:3, 3].tolist(), lift=root.matrix_world[2][3], lamps=lamps))


def main():
    cfg = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    assert sha(bpy.data.filepath) == cfg['source']
    draw = engine(cfg['library'])
    todo = []
    for row in cfg['rows']:
        path = OUT / f"{row['G']:04}.npz"
        if path.with_suffix('.json').exists():
            prev = json.loads(path.with_suffix('.json').read_text())
            assert prev['camera'] == row['reference'] and prev['code'] == cfg['code']
            assert prev['source'] == cfg['source'] and prev['pass_sha'] == sha(path)
        else:
            todo.append((path, row))
    if not todo:
        return
    sc = install(cfg['name'])
    members = [(category(o), o) for o in sc.objects if category(o)]
    static = {}
    print('RIG', cfg['name'], len(members), flush=True)
    for path, row in todo:
        start = time.monotonic()
        arrays, rec = take(sc, members, row, draw, static)
        np.savez_compressed(path, **arrays)
        rec.update(source=cfg['source'], code=cfg['code'], camera=row['reference'],
                   pass_sha=sha(path), seconds=time.monotonic()-start)
        path.with_suffix('.json').write_text(json.dumps(rec, ensure_ascii=False, indent=2)+'\n')
        print('PASS', rec['G'], rec['counts'], round(rec['seconds'], 3), flush=True)


if __name__ == '__main__':
    main()
