"""Blender 5.3.1 のバックグラウンド描画。run.py から直列起動する。"""
import bpy
import hashlib
import json
import sys
import time
import struct
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import look
import flight
import inspect_ship
import metrics


def digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def metal(sc):
    if bpy.app.version != (5,3,1):
        raise RuntimeError(bpy.app.version)
    pref = bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type = 'METAL'
    pref.refresh_devices()
    for d in pref.devices:
        d.use = d.type == 'METAL' and 'Apple M5 Pro' in d.name
    devices = [d.name for d in pref.devices if d.use]
    if not devices:
        raise RuntimeError('M5 Pro Metal 必須')
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'GPU'
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_use_gpu = True
    cy.use_adaptive_sampling = True
    sc.render.compositor_device = 'GPU'
    print('METAL_ONLY', devices, flush=True)


def visibility(sc, f, objects):
    # 投影錐台の各面で境界箱を検査。影と反射が必要な物体は候補から除く。
    camera = sc.camera
    mat = camera.matrix_world.inverted()
    corners = camera.data.view_frame(scene=sc)
    sx, sy = [max(abs(v[i]/v.z) for v in corners)*1.12 for i in (0,1)]
    for o in objects:
        local = mat @ o.matrix_world
        pts = [local @ Vector(x) for x in o.bound_box]
        outside = all(p.z>0 for p in pts) or any(
            all(sign*p[i] > -p.z*s for p in pts)
            for i,s in enumerate((sx,sy)) for sign in (-1,1))
        o.hide_render = o.hide_viewport = outside


def main():
    mode, directory, selection = sys.argv[sys.argv.index('--')+1:][:3]
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    metal(sc)
    rd, cy = sc.render, sc.cycles
    rd.fps, rd.fps_base = 30, 1
    rd.resolution_x, rd.resolution_y = (854,480) if mode=='preview' else (1280,720)
    rd.resolution_percentage = 100
    rd.use_motion_blur = True
    rd.motion_blur_shutter = .5
    rd.use_persistent_data = True
    rd.image_settings.file_format = 'PNG'
    rd.image_settings.color_mode = 'RGB'
    rd.image_settings.color_depth = '8'
    rd.image_settings.compression = 15
    sc.view_settings.view_transform = 'AgX'
    cy.samples = {'preview':16,'inspect':24,'keys':32,'final':32}[mode]
    cy.adaptive_threshold = .025 if mode != 'preview' else .08
    source = Path(bpy.data.filepath)
    assert source.stem == 'scene01'
    flight.build(sc)
    grain = look.optics(sc)
    settings = dict(source=digest(source), scripts={p.name:digest(p) for p in map(Path,[__file__,look.__file__,flight.__file__,inspect_ship.__file__,metrics.__file__])},
                    sky=digest(look.SKY),mode=mode,size=[rd.resolution_x,rd.resolution_y],fps=rd.fps,samples=cy.samples,shutter=rd.motion_blur_shutter)
    marker = folder/'settings.json'
    if marker.exists() and json.loads(marker.read_text()) != settings:
        raise RuntimeError('設定または入力が異なるので別の版番号を使用してください')
    marker.write_text(json.dumps(settings,indent=2))
    if mode in ("preview","final"):
        metrics.flight_metrics(sc,folder,flight.SKY,settings["sky"])
    frames = range(1,sc.frame_end+1,2 if mode=='preview' else 1) if selection=='all' else list(map(int,selection.split(',')))
    objects = [sc.objects[name] for name in ('Mars','Mars_atmosphere')]
    for f in frames:
        path = folder/f'{f:04d}.png'
        record = path.with_suffix('.json')
        if path.exists() and record.exists() and digest(path)==json.loads(record.read_text())['sha256']:
            continue
        start = time.monotonic()
        sc.frame_set(142 if mode == 'inspect' else f)
        if mode=='inspect':
            inspect_ship.setup(sc,f)
        visibility(sc,f,objects)
        if mode != 'inspect':
            title = sc.objects['title']
            title.hide_render = title.hide_viewport = f < 257
            for part in sc.objects['AURORA_ROOT'].children_recursive:
                if part.type in ('MESH','LIGHT'):
                    part.hide_render = part.hide_viewport = f < 56
        grain(f)
        tmp = folder/'pending.png'
        rd.filepath = str(tmp)
        if tmp.exists():
            tmp.unlink()
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f)
        with tmp.open('rb') as stream:
            header = stream.read(24)
            stream.seek(-12,2)
            assert stream.read()[4:8]==b'IEND' and struct.unpack('>II',header[16:24]) == tuple(settings['size'])
        tmp.replace(path)
        row = dict(frame=f,sha256=digest(path),seconds=round(time.monotonic()-start,3),hidden=[o.name for o in objects if o.hide_render])
        record.write_text(json.dumps(row))
        print('FRAME_DONE',row,flush=True)


main()
