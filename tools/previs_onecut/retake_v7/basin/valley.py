"""V6と同じフレーム時刻・姿勢・焦点・シャッターでサバンナの降下を撮り直す。"""
from pathlib import Path
import json
import sys
import time

import bpy
import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path[:0]=[str(HERE),str(BASE/'retake_v4/scene02'),str(BASE)]
import shoot as ref
import strata
import reveal

SOURCE=BASE/'assets/v4_retake_assets/scene02/final02'
PREVIOUS=BASE/'assets/v6_retake_assets/C/01/log'


def record(path,data):
    text=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if path.exists():
        assert path.read_text()==text, f'撮影条件が変化。別テイクを使用 {path.name}'
    else:
        tmp=path.with_suffix('.part')
        tmp.write_text(text)
        tmp.replace(path)


def choose(spec):
    for part in spec.split(','):
        a,b=map(int,(part.split('..')+[part])[:2])
        assert 218<=a<=b<=370
        yield from range(a,b+1)


def set_scene(sc,check):
    rd,cy=sc.render,sc.cycles
    if not check:
        ref.metal(sc)
    rd.fps,rd.fps_base=30,1.
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=1280,720,100
    rd.pixel_aspect_x,rd.pixel_aspect_y=1,1
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.use_persistent_data=False
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    ref.make(sc)
    ref.rims(sc)
    ref.relight.configure(sc,'chosen')
    changes=strata.build(sc)
    changes['reveal']=reveal.anchor(sc)
    fields=ref.fields.Fields(sc)
    optics=ref.look.optics(sc)
    return changes,fields,optics


def expose(folder,spec,check):
    sc=bpy.context.scene
    rd,cy=sc.render,sc.cycles
    changes,fields,optics=set_scene(sc,check)
    src=Path(bpy.data.filepath)
    prior=json.loads((SOURCE/'settings.json').read_text())
    digest=ref.digest
    assert digest(src)==prior['source']
    assert digest(ref.look.SKY)==prior['sky']
    config=dict(scene=str(src.relative_to(BASE)),original=prior['source'],sky=prior['sky'],
                reference=digest(SOURCE/'settings.json'),changes=changes,blender=bpy.app.version_string,
                samples=40,min_samples=10,threshold=.024,shutter=[.5,'CENTER'],fps=30,
                metal=cy.device,denoise=cy.denoiser,gpu=cy.denoising_use_gpu,
                programs={p.name:digest(p) for p in [Path(__file__),HERE/'strata.py',HERE/'reveal.py']})
    path=folder/'settings.json'
    if not check:
        assert cy.device=='GPU' and cy.denoiser=='OPENIMAGEDENOISE' and cy.denoising_use_gpu
        record(path,config)
        (folder/'frames').mkdir(exist_ok=True)
    print('STEP OUTCROPS',changes['outcrops'],flush=True)
    for f in choose(spec):
        start=time.monotonic()
        origin=SOURCE/f'frames/{f:04}.png'
        meta=json.loads(origin.with_suffix('.json').read_text())
        evidence=json.loads((PREVIOUS/f'{f+360:04}.json').read_text())
        assert digest(origin)==meta['sha256']==evidence['receipt']
        dest=folder/f'frames/{f:04}.png'
        receipt=dest.with_suffix('.json')
        if not check and receipt.exists():
            old=json.loads(receipt.read_text())
            assert digest(dest)==old['sha256'] and old['F']==f and digest(path)==old['setup']
            continue
        sc.frame_set(f)
        fields.update(sc,f)
        before=[(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        ref.hunt.cull(sc,f)
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=40,10,.024
        optics(f+360)
        camera=ref.camera_trace.sample(sc,f,ref.END,360)
        previous=meta['camera']
        for key in ('camera_world','lens_mm','focus_m','fstop','exposure_ev',
                    'shutter_frames','shutter_position','global_time_s'):
            assert camera[key]==previous[key],(f,key,camera[key],previous[key])
        assert np.max(abs(np.subtract(camera['projection'],previous['projection'])))<2.e-5
        assert rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
        assert meta['lighting']==ref.relight.state(sc)
        assert meta['field_block']==fields.block
        assert [len(t[0].data.vertices) for t in fields.layers]==meta['layer_counts']
        if not check:
            rd.filepath=str(dest)
            print('BEGIN_FRAME',f,flush=True)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            assert cy.device=='GPU' and cy.denoising_use_gpu and cy.use_denoising
            elapsed=time.monotonic()-start
            record(receipt,dict(F=f,G=360+f,sha256=digest(dest),setup=digest(path),camera=camera,
                                 reference=digest(origin.with_suffix('.json')),seconds=elapsed))
            print('SHOT basin',f,round(elapsed,2),flush=True)
        else:
            print('VERIFIED',f,camera['lens_mm'],camera['focus_m'],flush=True)
        for o,r,v in before:
            if o.hide_render!=r:
                o.hide_render=r
            if o.hide_viewport!=v:
                o.hide_viewport=v


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    expose(Path(args[0]),args[1],'--check' in args)
