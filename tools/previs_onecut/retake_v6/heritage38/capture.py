"""原板の記録を再現し、草原の材質のみを撮影直前に変更する。"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
OLD = BASE/'assets/v4_retake_assets'
LOAM = HERE.parent/'sward37/loam.py'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(16777216),b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text())


def encode(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,default=lambda v:v.item())


def freeze(path,data):
    if path.exists():
        assert read(path)==json.loads(encode(data)), f'入力に変更あり。別テイクが必要 {path}'
    else:
        path.write_text(encode(data))


def dry_setup(sc):
    # v4 の設定検査用の値だけ用意する。デバイスの列挙・選択や描画は行わない。
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'GPU'
    cy.use_denoising = cy.denoising_use_gpu = cy.use_adaptive_sampling = True
    cy.denoiser = 'OPENIMAGEDENOISE'


class Chase:
    def __init__(self,sc,dry):
        import final_frames as shot
        self.shot = shot
        self.restore = []
        self.patch = OLD/'scene02/final02/qa/handles.json'
        cfg = read(OLD/'scene02/final02/settings.json')
        assert digest(self.patch)==cfg['handle_record']
        assert digest(OLD/'scene02/final01/settings.json')==cfg['parent_settings']
        assert digest(Path(bpy.data.filepath))==cfg['source'] and digest(shot.look.SKY)==cfg['sky']
        for name,h in cfg['scripts'].items():
            assert digest(BASE/name)==h,name
        (dry_setup if dry else shot.metal)(sc)
        rd = sc.render
        rd.fps,rd.fps_base = 30,1
        rd.resolution_x,rd.resolution_y,rd.resolution_percentage = 1280,720,100
        rd.pixel_aspect_x,rd.pixel_aspect_y = 1,1
        rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position = True,.5,'CENTER'
        rd.use_persistent_data = False
        rd.image_settings.file_format = 'PNG'
        rd.image_settings.color_mode,rd.image_settings.color_depth = 'RGB','8'
        rd.image_settings.compression = 15
        sc.view_settings.view_transform = 'AgX'
        shot.make(sc)
        shot.rims(sc)
        shot.relight.configure(sc,'chosen')
        assert sc.cycles.seed==cfg['seed']
        self.field = shot.fields.Fields(sc)
        self.grain = shot.look.optics(sc)

    def put(self,sc,n):
        import camera_c1
        shot = self.shot
        for obj,r,v in self.restore:
            obj.hide_render,obj.hide_viewport = r,v
        sc.frame_set(n)
        if n==756:
            # F756以外は final01 のまま。F756 は最後に撮影する。
            handles = read(self.patch)
            camera_c1.restore(sc.camera,handles,n)
            for key,curve in camera_c1.controls(sc.camera).items():
                assert [curve.evaluate(t) for t in handles['frames']]==handles['output'][key],key
            sc.frame_set(n)
        self.field.update(sc,n)
        self.restore = [(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        shot.hunt.cull(sc,n)
        cy = sc.cycles
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold = 32,8,.031
        self.grain(n+360)
        pose = shot.camera_trace.sample(sc,n,shot.END,360)
        groups = ('Cloud ','Basin cloud ','Acacia ','Steppe ','Wool undercoat','Ankle wool')
        return dict(frame=n,camera=pose,lighting=shot.relight.state(sc),
                    field_block=self.field.block,layer_counts=[len(layer[0].data.vertices) for layer in self.field.layers],
                    visible=[o.name for o,r,v in self.restore if not o.hide_render and o.name.startswith(groups)],
                    culled=[o.name for o,r,v in self.restore if not r and o.hide_render],
                    samples=cy.samples,min_samples=cy.adaptive_min_samples,threshold=cy.adaptive_threshold,
                    motion_blur=sc.render.use_motion_blur,persistent=sc.render.use_persistent_data,
                    light_tree=cy.use_light_tree,oidn_gpu=cy.denoising_use_gpu)


def main(folder,frames,mode):
    chapter = int(folder.name[1:])
    dry = mode!='final'
    assert bpy.app.version_string=='5.3.1' and mode in ('dry','check','final')
    assert dry or os.environ['MARS_SERIAL_LOCK']==str(BASE/'assets/v6_retake_assets/cycles.lock')
    sys.path.insert(0,str(BASE/f'retake_v4/scene0{chapter}'))
    sc = bpy.context.scene
    source = OLD/f'scene0{chapter}'
    if chapter==2:
        assert 756 not in frames[:-1]
        take = Chase(sc,dry)
        config = source/'final02/settings.json'
    else:
        import still03,rail03
        if dry:
            rail03.metal = dry_setup
        take = still03.Take(sc,folder)
        config = source/'final01/settings.json'
        assert take.config==digest(config)
        assert digest(folder/'shared.json')==digest(source/'final01/shared.json')
    from final_frames import settings_valid
    settings = dict(mode=mode,chapter=chapter,v4_settings=digest(config),blender=bpy.app.version_string,
                    scripts={p.name:digest(p) for p in (Path(__file__),HERE/'run.py')},
                    resolution=[1280,720],fps=30,shutter=.5,position='CENTER',samples=32,min_samples=8,
                    threshold=.031,view='AgX',device=None if dry else 'Apple M5 Pro Metal',oidn_gpu=not dry)
    if mode!='dry':
        sys.path.insert(0,str(LOAM.parent))
        settings['loam_sha256'] = digest(LOAM)
        import loam
        assert Path(loam.__file__).resolve()==LOAM
        settings['loam'] = loam.install(sc,chapter)
        assert isinstance(settings['loam'],dict) and digest(LOAM)==settings['loam_sha256']
    marker = folder/'heritage.json'
    freeze(marker,settings)
    out = folder/('audit' if dry else 'frames')
    out.mkdir(exist_ok=True)
    for n in frames:
        start = time.monotonic()
        ref = source/('final02' if chapter==2 and n==756 else 'final01')/f'frames/{n:04}.json'
        old = read(ref)
        assert digest(ref.with_suffix('.png'))==old['sha256']
        row = take.put(sc,n) if chapter==2 else take.put(n,'frames')
        assert settings_valid(sc.render,sc.cycles) and sc.view_settings.view_transform=='AgX'
        row = json.loads(encode(row))
        for key,value in row.items():
            assert old[key]==value,(n,key)
        print('MATCH',n,ref,flush=True)
        row.update(reference_path=str(ref.relative_to(BASE)),reference_sha256=digest(ref),
                   source_png=old['sha256'],heritage_sha256=digest(marker),
                   loam_sha256=settings.get('loam_sha256'))
        record = out/f'{n:04}.json'
        if dry:
            freeze(record,row)
            print('DRY',n,flush=True)
            continue
        path = record.with_suffix('.png')
        if record.exists():
            existing = read(record)
            assert digest(path)==existing['sha256'] and all(existing[k]==v for k,v in row.items())
            print('RESUME',n,flush=True)
            continue
        sc.render.filepath = str(path)
        print('BEGIN_FRAME',n,flush=True)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        row.update(sha256=digest(path),seconds=time.monotonic()-start)
        record.with_suffix('.pending').write_text(encode(row))
        print('SHOT',n,round(row['seconds'],3),flush=True)


if __name__=='__main__':
    i = sys.argv.index('--')
    main(Path(sys.argv[i+1]),list(map(int,sys.argv[i+2].split(','))),sys.argv[i+3])
