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
sys.path.insert(1,str(HERE.parent))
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
    from run import dimensions
    mode, directory, selection, height = sys.argv[sys.argv.index('--')+1:][:4]
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    metal(sc)
    rd, cy = sc.render, sc.cycles
    rd.fps, rd.fps_base = 30, 1
    rd.resolution_x, rd.resolution_y = dimensions(mode,height)
    rd.resolution_percentage = 100
    rd.use_motion_blur = True
    rd.motion_blur_shutter = .5
    rd.use_persistent_data = True
    rd.image_settings.file_format = 'PNG'
    rd.image_settings.color_mode = 'RGB'
    rd.image_settings.color_depth = '8'
    rd.image_settings.compression = 15
    sc.view_settings.view_transform = 'AgX'
    cy.samples = {'preview':16,'inspect':24,'limbs':24,'keys':32,'final':32}[mode]
    cy.adaptive_threshold = .025 if mode != 'preview' else .08
    source = Path(bpy.data.filepath)
    if source.stem=="scene01":
        flight.build(sc)
    elif source.stem=="scene02":
        import hunt
        import fields
        field=fields.Fields(sc)
        if mode=='inspect':
            import inspect_grip
            hunt.NEED_COAT=False
        if mode=='limbs':
            import column,inspect_legs,groom
            hunt.optimize(sc)
            hunt.retime(sc)
            hunt.hoof_light(sc)
            column.bake(sc)
            hunt.pelt(sc)
            fur=sc.objects['Mammoth • weighted guard hairs']
            groom.ankle_coat(sc,fur.parent,fur)
        else:
            hunt.build(sc)
            if mode!='inspect':
                import rail
                rail.extend(sc)
        import column_check
        stats=column_check.inspect(sc,folder)
        import contact_audit
        if not contact_audit.measure(folder):
            raise ValueError('実際に地表と触れた足底の滑り、傾き、接地順のいずれかに不合格')
        if mode=='limbs':
            inspect_legs.prepare(sc)
        if mode=='inspect' and selection=='718':
            sc.frame_set(718)
            field.update(sc,718)
            hunt.cull(sc,718)
            fields.inspect_layers(sc)
        elif mode=='inspect':
            sc.frame_set(692)
            inspect_grip.prepare(sc)
        cy.samples=10 if mode=='preview' else 4 if mode=='inspect' and selection=='718' else 24
        cy.adaptive_min_samples=4 if mode=='preview' else 8
        cy.adaptive_threshold=.075 if mode=='preview' else .042
    else:
        raise ValueError(source.stem)
    grain = look.optics(sc)
    settings = dict(source=digest(source), scripts={p.name:digest(p) for p in map(Path,[__file__,look.__file__,flight.__file__,inspect_ship.__file__,metrics.__file__])},
                    sky=digest(look.SKY),mode=mode,size=[rd.resolution_x,rd.resolution_y],fps=rd.fps,samples=cy.samples,shutter=rd.motion_blur_shutter)
    if source.stem=="scene02":
        if mode in ('keys','preview','final'):
            settings['scripts']['rail.py']=digest(HERE/'rail.py')
        settings['scripts']['contact_audit.py']=digest(HERE/'contact_audit.py')
        for name in ('resistance.py','run_cycle.py','action_sample.py','acting_report.py','wrist_check.py','wrist_seam.py'):
            settings['scripts'][name]=digest(HERE/name)
        for name in ("hunt.py","groom.py","fields.py","retime.py","grip.py","grip_skin.py","leather.py","huntqa.py","inspect_grip.py","stride.py","motion2.py","load_transfer.py","column.py","carry.py","column_math.py","column_check.py","inspect_legs.py"):
            settings["scripts"][name]=digest(HERE/name)
    marker = folder/'settings.json'
    if marker.exists() and json.loads(marker.read_text()) != settings:
        raise RuntimeError('設定または入力が異なるので別の版番号を使用してください')
    marker.write_text(json.dumps(settings,indent=2))
    if mode in ("preview","final") and source.stem=="scene01":
        metrics.flight_metrics(sc,folder,flight.SKY,settings["sky"])
    if source.stem=="scene02" and (mode in ("preview","final") or
            (mode=="keys" and len(selection.split(','))>=10)):
        import huntqa
        import motion2
        huntqa.scan(sc,folder,True)
        motion2.analyze(folder)
        import acting_report
        if not acting_report.analyze(folder):
            raise RuntimeError('マンモスの抵抗と狩人の演技の検査に不合格')
        rail.verify(folder)
        rail.envelope(sc,folder)
        contacts=json.loads((folder/'contacts.json').read_text())
        m=contacts['measurements']
        if (m['hits'] or contacts['shutters']!=[.5] or m['wrist_mm']>.1 or m['wrist_angle_deg']>.2 or
                m['axial_mm']>.1 or m['min_samples']<1 or m['grip_tests']!=1612):
            raise RuntimeError('槍の交差またはシャッター設定の不一致')
    frames = range(1,sc.frame_end+1,2 if mode=='preview' else 1) if selection=='all' else list(map(int,selection.split(',')))
    check_light=source.stem=='scene02' and mode in ('preview','final','keys')
    if check_light:
        from grass_compare import check_one
        # 先に接地と草の陰影を確認。出力順はPNG番号で決める。
        refs=[f for f in (341,361,400,553,565,703,707,718) if f in frames]
        frames=refs+[f for f in frames if f not in refs]
    objects = [sc.objects[name] for name in ('Mars','Mars_atmosphere')]
    for f in frames:
        path = folder/f'{f:04d}.png'
        record = path.with_suffix('.json')
        if path.exists() and record.exists() and digest(path)==json.loads(record.read_text())['sha256']:
            continue
        start = time.monotonic()
        if mode=='limbs':
            inspection=inspect_legs.aim(sc,stats,f)
        elif mode!='inspect':
            sc.frame_set(f)
        elif source.stem=='scene01':
            sc.frame_set(142)
            inspect_ship.setup(sc,f)
        elif source.stem=='scene02' and selection!='718':
            inspect_grip.aim(sc,f)
        if source.stem=="scene01":
            visibility(sc,f,objects)
        if source.stem=="scene02" and mode not in ("limbs","inspect"):
            field.update(sc,f)
            prior=[(o,o.hide_render) for o in sc.objects]
            hunt.cull(sc,f)
            excluded=[o.name for o,shown in prior if not shown and o.hide_render]
        elif mode not in ("limbs","inspect"):
            title = sc.objects['title']
            title.hide_render = title.hide_viewport = f < 257
            for part in sc.objects['AURORA_ROOT'].children_recursive:
                if part.type in ('MESH','LIGHT'):
                    part.hide_render = part.hide_viewport = f < 56
        grain(f)
        if mode not in ('limbs','inspect') and (not rd.use_motion_blur or abs(rd.motion_blur_shutter-.5)>1e-6 or rd.fps!=30):
            raise RuntimeError('時刻または露光のアニメーションが描画設定を上書きしました')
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
        if source.stem=="scene02" and mode not in ("limbs","inspect"):
            for o,v in prior:
                if o.hide_render!=v:
                    o.hide_render=v
        tmp.replace(path)
        row = dict(frame=f,sha256=digest(path),seconds=round(time.monotonic()-start,3),hidden=[o.name for o in objects if o.hide_render])
        if source.stem=="scene02" and mode not in ("limbs","inspect"):
            row.update(field_block=field.block,tufts=field.active,culled=excluded)
        if mode=='limbs':
            row.update(inspection)
        record.write_text(json.dumps(row))
        print('FRAME_DONE',row,flush=True)
        if check_light and f in refs:
            check_one(folder,f)


if __name__=='__main__':
    main()
