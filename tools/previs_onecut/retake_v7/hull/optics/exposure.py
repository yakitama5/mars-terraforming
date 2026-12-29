"""機体周辺の入射光を16×16のフィルム面で積分し、同一露光の光学処理へ渡す。"""
from pathlib import Path
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from camera_probe import OUT, HULL, BASE, REF, silver, setup
from aperture import Aperture
import bpy
import numpy as np

FIRST, LAST = 221, 254
FACTOR = 16


def frame_box(bounds):
    # G255 以降と同じ面積積分を船が縮小する手前から導入する。実際の投影幅が駆動量。
    points = np.asarray(bounds)*[1280,720]
    ww, hh = np.ptp(points, axis=0)
    u = float(np.clip((86.-ww) / (86.-56.), 0., 1.))
    weight = u**3 * (10.-15.*u+6.*u*u)
    width = max(40, 18 + 2*int(np.ceil(ww*.5)))
    height = max(24, 14 + 2*int(np.ceil(hh*.5)))
    cx, cy = np.rint(points.mean(axis=0)).astype(int)
    x, y = int(cx)-width//2, int(cy)-height//2
    assert 0 <= x < x+width <= 1280 and 0 <= y < y+height <= 720
    assert np.all(points[0] >= [x+6,y+6]) and np.all(points[1] <= [x+width-6,y+height-6])
    return x, y, width, height, weight


class Sensor(Aperture):
    def insert(self, root, f, bounds):
        rd, cy = self.sc.render, self.sc.cycles
        w, h = self.width, self.height
        assert (w,h) == (1280,720)
        assert (rd.use_motion_blur,rd.motion_blur_position,rd.motion_blur_shutter) == (True,'CENTER',.5)
        a, top, width, height, gain = frame_box(bounds)
        b = h - top - height
        edge = .25 / FACTOR
        path = root / f'area/{f:04}.exr'
        stamp = path.with_suffix('.json')
        if not stamp.exists():
            rd.resolution_x, rd.resolution_y = w*FACTOR, h*FACTOR
            rd.use_border = rd.use_crop_to_border = True
            rd.border_min_x, rd.border_max_x = (a+edge)/w, (a+width+edge)/w
            rd.border_min_y, rd.border_max_y = (b+edge)/h, (b+height+edge)/h
            rd.use_compositing = False
            rd.image_settings.file_format = 'OPEN_EXR'
            rd.image_settings.color_depth, rd.image_settings.color_mode = '32','RGB'
            rd.filepath = str(path)
            original = cy.samples, cy.adaptive_min_samples, cy.adaptive_threshold
            cy.samples, cy.adaptive_min_samples, cy.adaptive_threshold = 48,12,.02
            start = time.monotonic()
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            seconds = time.monotonic() - start
            data = dict(G=f, frame=f, xywh=[a,top,width,height], factor=FACTOR, weight=gain,
                        samples=cy.samples, minimum=cy.adaptive_min_samples, threshold=cy.adaptive_threshold,
                        seconds=seconds, sha256=silver.digest(path))
            silver.seal(stamp, data)
            print('SHOT area', f, round(seconds, 3), flush=True)
            cy.samples, cy.adaptive_min_samples, cy.adaptive_threshold = original
            rd.use_compositing = True
            rd.use_border = rd.use_crop_to_border = False
            rd.resolution_x, rd.resolution_y = w,h
            rd.image_settings.file_format = 'PNG'
            rd.image_settings.color_mode, rd.image_settings.color_depth = 'RGB','8'
            rd.image_settings.compression = 15
        data = silver.read(stamp)
        assert data['sha256'] == silver.digest(path)
        assert data['xywh'] == [a,top,width,height] and data['weight'] == gain
        raster = bpy.data.images.load(str(path), check_existing=False)
        assert tuple(raster.size) == (width*FACTOR,height*FACTOR), tuple(raster.size)
        values = np.full((height*FACTOR,width*FACTOR,4), np.nan, dtype='f')
        raster.pixels.foreach_get(values.ravel())
        bpy.data.images.remove(raster)
        assert np.isfinite(values).all() and np.all(values[:,:,3] == 1.)
        assert np.all((values[:,:,:3].mean(axis=(0,1)) > .001) & (values[:,:,:3].mean(axis=(0,1)) < .24))
        # AgX・にじみ・フィルム粒子の前に、同じ時刻のセンサー応答だけを合成する。
        local = values.reshape(height,FACTOR,width,FACTOR,4).mean(axis=(1,3))
        yy, xx = np.indices((height,width))
        rim = np.minimum(np.minimum(yy,height-1-yy), np.minimum(xx,width-1-xx))
        local[:,:,3] = gain*np.clip(rim/5.,0.,1.)
        self.pixels.fill(0)
        self.pixels[b:b+height,a:a+width] = local
        self.image.pixels.foreach_set(self.pixels.ravel())
        self.image.update()
        return silver.digest(stamp)


def photograph(root, spec):
    frames = list(range(FIRST,LAST+1)) if spec == 'all' else [int(x) for x in spec.split(',')]
    assert frames == sorted(set(frames)) and FIRST <= min(frames) <= max(frames) <= LAST
    sc = bpy.context.scene
    ship, grain = setup(root,sc)
    view = root / 'camera.json'
    poses = {r['frame']:r for r in silver.read(view)['rows']}
    area = Sensor(sc)
    bodies = [sc.objects[n] for n in ('Mars', 'Mars_atmosphere')]
    parts = [o for o in ship.children_recursive if o.type in ('MESH','LIGHT')]
    source = [Path(__file__), *(Path(__file__).parent/p for p in ('camera_probe.py','lens_run.py')),
              BASE/'retake_v4/scene01/aperture.py']
    recipe = silver.seal(root/'settings.json', dict(
        reference=silver.digest(HULL/'recipe.json'), camera=silver.digest(view),
        scripts={str(p.relative_to(BASE)): silver.digest(p) for p in source},
        frames=frames, size=[1280,720], samples=32, area=FACTOR, shutter=.5))
    for field in ('area','frames'):
        (root/field).mkdir(exist_ok=True)
    for f in frames:
        path = root/f'frames/{f:04}.png'
        stamp = path.with_suffix('.json')
        if stamp.exists():
            done = silver.read(stamp)
            assert done['recipe'] == recipe and done['sha256'] == silver.digest(path)
            continue
        sc.frame_set(f)
        silver.visibility(sc, f, bodies)
        assert not any(o.hide_render for o in bodies)
        sc.objects['title'].hide_render = True
        for part in parts:
            part.hide_render = False
        grain(f)
        proof = area.insert(root,f,poses[f]['bounds'])
        rd, cy = sc.render, sc.cycles
        assert (cy.samples, cy.adaptive_min_samples, rd.resolution_x, rd.resolution_y) == (32,4,1280,720)
        rd.filepath = str(path)
        start = time.monotonic()
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        seconds = time.monotonic()-start
        silver.seal(stamp, dict(G=f, frame=f, area=proof, recipe=recipe, samples=cy.samples,
            motion_blur=rd.use_motion_blur, seconds=seconds, sha256=silver.digest(path)))
        print('SHOT frames', f, round(seconds,3), flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    assert os.environ['MARS_SERIAL_LOCK'] == str(REF/'cycles.lock')
    dest = Path(args[0])
    assert dest.parent == OUT and args[2:] == ['--cycles-device','METAL']
    photograph(dest,args[1])
