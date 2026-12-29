"""見送り。船を等速で慣性飛行させ、カメラと遠景を移動座標系へ移す。"""
import sys
from pathlib import Path
import json
import math
import time
import bpy
from mathutils import Matrix
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V3 = HERE.parents[1]/'v3'
sys.path[:0] = [str(V3), str(V3.parent), str(HERE)]
import look, metrics, inspect_ship
from aperture import Aperture
from render import digest, metal, visibility
from flight import build, axis, basis, coast, curve, key, SKY

D = axis(51, 25)


def distance(t):
    return 9000*(t-coast(t, 6.5, 4.5))


def gaze(t):
    pan = .5+.5*math.tanh((t-5.38)/1.92)
    tail = curve(t, .2, 5.8)
    return axis(-29+75*pan+14*tail, -8+32*pan+6*tail)


def retake(sc):
    ship = build(sc)
    cam = sc.camera
    lights = [sc.objects[n].data for n in ('Sun_Ship','Cold_fill','Mars_bounce','Rim_ship')]
    energies = [lamp.energy for lamp in lights]
    for f in range(-10, 372):
        t = (f-1)/30
        sc.frame_set(f)
        offset = D*distance(t)
        for o in (ship, sc.objects['Cold_fill'], sc.objects['Mars_bounce']):
            key(o, f, location=o.location+offset)
        delta = gaze(t-2/30)-gaze(t)
        cap = math.radians(.12)
        lag = math.tanh(delta.length/cap)*cap*curve(t,1.5,1.3)*(1-curve(t,5.3,1.8))
        aim = gaze(t)+delta.normalized()*lag
        aim.z += math.radians(.019)*math.sin(1.21*t)*(1-curve(t,1,1)+curve(t,4.7,1.6)-curve(t,7,1.5))
        aim.normalize()
        pan = .5+.5*math.tanh((t-5.38)/1.92)
        r, u = basis(aim, math.radians(2*(1-pan)))
        key(cam, f, rotation_quaternion=Matrix((r,u,-aim)).transposed().to_quaternion())
        rel = ship.location-cam.location
        depth = max(13, rel.dot(aim)+10*(1-pan))
        key(cam.data.dof, f, focus_distance=depth/(1-.54*curve(t,6.5,5.5)))
        for lamp, energy in zip(lights, energies):
            key(lamp, f, energy=energy*(1-.08*curve(rel.length,2000,28000)))
    return ship


def main(folder):
    sc = bpy.context.scene
    metal(sc)
    rd, cy = sc.render, sc.cycles
    preview = folder.name.startswith('preview')
    sequence = preview or folder.name.startswith('final')
    rd.fps, rd.fps_base = 30, 1
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1280,720,100
    if preview:
        rd.resolution_x, rd.resolution_y = 854,480
        rd.pixel_aspect_x, rd.pixel_aspect_y = 1,854*9/(480*16)
    rd.use_motion_blur, rd.motion_blur_shutter, rd.motion_blur_position = True,.5,'CENTER'
    rd.use_persistent_data = True
    rd.image_settings.file_format = 'PNG'
    rd.image_settings.color_mode, rd.image_settings.color_depth = 'RGB','8'
    rd.image_settings.compression = 15
    sc.view_settings.view_transform = 'AgX'
    ship = retake(sc)
    grain = look.optics(sc)
    expected = json.loads((V3.parent/'assets/v2_gallery_models/_pipeline_runs/v3/scene01_720p30_mb_v3/settings.json').read_text())
    inputs = dict(source=digest(Path(bpy.data.filepath)), sky=digest(look.SKY))
    assert all(expected[k]==v for k,v in inputs.items())
    scripts = [HERE.parent/'capture.py', HERE/'aperture.py', HERE/'shoot.py', HERE/'run.py', *(V3/name for name in expected['scripts'])]
    config = dict(**inputs, scripts={str(p.relative_to(V3.parent)):digest(p) for p in scripts},
                  pixel_aspect=[rd.pixel_aspect_x,rd.pixel_aspect_y],size=[rd.resolution_x,rd.resolution_y], fps=30, shutter=.5, position='CENTER',
                  color='AgX', device='Metal M5 Pro', denoiser=cy.denoiser, blender=bpy.app.version_string)
    marker = folder/'settings.json'
    if marker.exists() and json.loads(marker.read_text()) != config:
        raise RuntimeError('入力が変化。別テイクを使用')
    marker.write_text(json.dumps(config, indent=2))
    metrics.flight_metrics(sc, folder, SKY, inputs['sky'])
    bodies = [sc.objects[name] for name in ('Mars','Mars_atmosphere')]
    parts = [o for o in ship.children_recursive if o.type in ('MESH','LIGHT')]
    import shutil
    previous = folder.parent/'still01'
    if sequence:
        review = json.loads((HERE/'review.json').read_text())['stills'][-1]
        evidence = review['evidence']
        approved = folder.parent/review['take']
        assert digest(folder/'camera.json') == evidence['camera_sha256']
        assert digest(approved/'settings.json') == evidence['settings_sha256']
        assert digest(approved/'qa/validation.json') == evidence['validation_sha256']
        assert digest(approved/'keys/0360.png') == evidence['end_png_sha256']
        aperture = None
        bounds = {r['frame']:r['bounds'] for r in json.loads((folder/'camera.json').read_text())['rows'] if r['frame']>=255}
        groups = [('frames',range(1,361))]
    elif folder == previous:
        aperture = None
        groups = [('keys',[42,56,85,100,117,132,160,*range(196,361)]),
                  ('control',range(300,361)), ('inspect',range(1,10))]
    else:
        assert (previous/'camera.json').read_bytes()==(folder/'camera.json').read_bytes()
        for group, ids in [('keys',[42,56,85,100,117,132,160,*range(196,255)]), ('inspect',range(1,10))]:
            (folder/group).mkdir(exist_ok=True)
            for n in ids:
                src = previous/group/f'{n:04}.png'
                meta = json.loads(src.with_suffix('.json').read_text())
                assert digest(src)==meta['sha256']
                meta.update(source='still01',settings=digest(previous/'settings.json'))
                dst = folder/group/src.name
                shutil.copyfile(src,dst)
                dst.with_suffix('.json').write_text(json.dumps(meta))
        bounds = {r['frame']:r['bounds'] for r in json.loads((folder/'camera.json').read_text())['rows'] if r['frame']>=255}
        aperture = Aperture(sc)
        groups = [('keys',[318,323,360,*range(255,361)]), ('control',range(300,361))]
    for group, frames in groups:
        (folder/group).mkdir(exist_ok=True)
        for n in frames:
            path = folder/group/f'{n:04}.png'
            record = path.with_suffix('.json')
            if path.exists() and record.exists() and digest(path)==json.loads(record.read_text())['sha256']:
                continue
            start = time.monotonic()
            inspect = group=='inspect'
            f = 142 if inspect else n
            sc.frame_set(f)
            if inspect:
                inspect_ship.setup(sc,n)
            visibility(sc,f,bodies)
            sc.objects['title'].hide_render = f < 257
            for part in parts:
                part.hide_render = group=='control' or f<56
            cy.samples = 96 if f>=255 else 32
            cy.adaptive_threshold = .016 if f>=255 else .025
            cy.adaptive_min_samples = 16 if f>=255 else 4
            grain(f)
            assert inspect or (rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER')
            info = {}
            if sequence and f>=255 and aperture is None:
                aperture = Aperture(sc)
            if aperture:
                area = path.with_suffix('.exr')
                info['area'] = aperture.integrate(area, bounds[f])
                info['area']['sha256'] = digest(area)
            rd.filepath = str(path)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            row = dict(**info,frame=f, sha256=digest(path), samples=cy.samples, min_samples=cy.adaptive_min_samples,
                       threshold=cy.adaptive_threshold, motion_blur=rd.use_motion_blur, seconds=time.monotonic()-start)
            record.write_text(json.dumps(row))
            print('SHOT', group, n, round(row['seconds'],2), flush=True)


if __name__=='__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]))
