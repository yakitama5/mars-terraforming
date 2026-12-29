"""Scene 2 本番。承認された静止ゲートの軌道・時刻と原画ごとに照合する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from shoot import *
import shutil
import numpy as np

SAMPLES=32


def metadata(folder,rd,cy):
    review=json.loads((HERE/'review.json').read_text())['stills'][-1]
    assert review['verdict']=='PASS' and review['cuts']==['PASS']*6
    approved=folder.parent/review['take']
    assert digest(approved/'qa/validation.json')==review['validation_sha256']
    assert digest(approved/'qa/capture.json')==review['capture_sha256']
    audited=json.loads((approved/'qa/validation.json').read_text())['files']
    root=HERE.parents[1]
    for key in ['camera.json','settings.json','qa/descent.json','qa/background.json']:
        assert digest(approved/key)==audited[str((approved/key).relative_to(root))]
    descent=json.loads((approved/'qa/descent.json').read_text())
    assert descent['corrected_sha256']==digest(approved/'camera.json')
    assert not descent['integer_checks']['now']['failed_frames']
    assert not descent['subframe']['frozen_after_60']
    assert descent['subframe']['speed_m_s']['value']<16
    config=json.loads((approved/'settings.json').read_text())
    for name,checksum in config['scripts'].items():assert digest(root/name)==checksum,name
    for name in ('final_run.py','final_frames.py','cache_guard.py'):
        config['scripts'][str((HERE/name).relative_to(root))]=digest(HERE/name)
    assert digest(Path(bpy.data.filepath))==config['source']
    assert digest(look.SKY)==config['sky']
    assert digest(OUT.parent/'scene01/final01/handoff.json')==config['entry']
    assert digest(REF/'run.npz')==config['motion']
    assert digest(REF/'african-elephant-bull-rigged-animated.glb')==config['donor']
    assert bpy.app.version_string==config['blender'] and cy.denoiser==config['denoiser']
    assert rd.use_persistent_data==config['persistent']==False
    assert cy.use_light_tree==config['light_tree']==False
    assert cy.device=='GPU' and cy.denoising_use_gpu and cy.use_denoising
    assert cy.seed==config['seed'] and cy.denoiser=='OPENIMAGEDENOISE'
    assert settings_valid(rd,cy)
    assert approved.name=='still06' and folder.name=='final01'
    assert digest(approved/'qa/repeat.json')==review['repeat_sha256']
    assert digest(approved/'lamps.npz')==audited[str((approved/'lamps.npz').relative_to(root))]
    config.update(lamps_sha256=digest(approved/'lamps.npz'),repeat_sha256=review['repeat_sha256'],
                  checked_at_start=dict(light_tree=cy.use_light_tree,persistent=rd.use_persistent_data,
                    gpu=cy.device,oidn_gpu=cy.denoising_use_gpu,active=cy.use_denoising),
                  size=[rd.resolution_x,rd.resolution_y],pixel_aspect=[rd.pixel_aspect_x,rd.pixel_aspect_y],
                  approved_take=approved.name,approval=review['validation_sha256'],camera_reference_size=[1280,720],
                  camera_reference_sha256=digest(approved/'camera.json'),samples=SAMPLES,min_samples=8,threshold=.031)
    guard=json.loads((folder/'cache.json').read_text())
    preview=json.loads((HERE/'review.json').read_text())['previews'][-1]
    assert preview['verdict']=='PASS' and preview['cuts']==['PASS']*6
    assert guard['preflight']==preview['validation_sha256'] and guard['preview']==preview['mp4_sha256']
    assert guard['static']==config['approval'] and guard['approved_settings']==digest(approved/'settings.json')
    assert guard['source_log']==digest(approved/'cycles.log') and guard['guard_sha']==digest(HERE/'cache_guard.py')
    assert guard['repeat_log']['cycles_sha256']==digest(folder/'spot/cycles.log')
    assert len(guard['candidates'])==188 and len(guard['comparisons'])==9
    config.update(guard=digest(folder/'cache.json'),preview=guard['preflight'])
    marker=folder/'settings.json' 
    if marker.exists():assert json.loads(marker.read_text())==config
    else:marker.write_text(json.dumps(config,indent=2))
    reference=folder/'camera.json'
    if not reference.exists():shutil.copyfile(approved/'camera.json',reference)
    assert digest(reference)==config['camera_reference_sha256']
    return {r['frame']:r for r in json.loads(reference.read_text())['rows']}


def settings_valid(rd,cy):
    return (rd.fps==30 and rd.fps_base==1 and rd.use_motion_blur and rd.motion_blur_shutter==.5 and
            rd.motion_blur_position=='CENTER' and not rd.use_persistent_data and not cy.use_light_tree and
            cy.use_denoising and cy.denoising_use_gpu and cy.device=='GPU' and cy.denoiser=='OPENIMAGEDENOISE' and
            rd.resolution_x==1280 and rd.resolution_y==720 and rd.resolution_percentage==100 and
            abs(rd.resolution_x*rd.pixel_aspect_x/(rd.resolution_y*rd.pixel_aspect_y)-16/9)<1.e-6)


def sequence(folder):
    assert folder.name=='final01'
    last=int(sys.argv[sys.argv.index('--')+2])
    cache=json.loads((folder/'cache.json').read_text())['candidates']
    sc=bpy.context.scene
    metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=1280,720,100
    rd.pixel_aspect_x,rd.pixel_aspect_y=1,1280*9/(720*16)
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.use_persistent_data=False
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    make(sc)
    rims(sc)
    relight.configure(sc,"chosen")
    reference=metadata(folder,rd,cy)
    lamps=np.load(folder.parent/'still06/lamps.npz')
    lamp_names=lamps['names'].tolist()
    rows=lamps['data']
    print('CHECKED',rd.use_persistent_data,cy.use_light_tree,cy.device,cy.denoiser,cy.denoising_use_gpu,flush=True)
    field=fields.Fields(sc)
    grain=look.optics(sc)
    images=folder/'frames'
    images.mkdir(exist_ok=True)
    resumed=0
    for n in range(1,last+1):
        path=images/f'{n:04}.png'
        record=path.with_suffix('.json')
        if path.exists() and record.exists():
            old=json.loads(record.read_text())
            assert old['frame']==n and old['samples']==SAMPLES and old['settings_hash']==digest(folder/'settings.json')
            assert old['sha256']==digest(path)
            resumed+=1
            continue
        if resumed:print('RESUMED',resumed,flush=True);resumed=0
        print('EVALUATE',n,flush=True)
        start=time.monotonic()
        sc.frame_set(n)
        field.update(sc,n)
        prior=[(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        hunt.cull(sc,n)
        cy.samples=SAMPLES
        cy.adaptive_min_samples=8
        cy.adaptive_threshold=.031
        grain(n+360)
        pose=camera_trace.sample(sc,n,END,360)
        target=reference[n]
        for k in ('camera_world','lens_mm','focus_m','fstop','exposure_ev','shutter_frames','shutter_position','global_time_s'):
            assert pose[k]==target[k],(n,k,pose[k],target[k])
        assert np.max(np.abs(np.subtract(pose['projection'],target['projection'])))<2.e-5,n
        assert rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
        cull=[o.name for o,r,v in prior if not r and o.hide_render]
        active=[o.name for o,r,v in prior if not o.hide_render and o.name.startswith(('Cloud ','Basin cloud ','Acacia ','Steppe ','Wool undercoat','Ankle wool'))]
        layers=[len(layer[0].data.vertices) for layer in field.layers]
        lighting=relight.state(sc)
        assert sorted(lighting)==lamp_names
        levels=np.array([[v['energy'],*v['color'],*sum(v['transform'],[])]for v in (lighting[k]for k in lamp_names)])
        assert np.max(abs(levels-rows[(n+1)*8]))<1.e-5,n
        assert settings_valid(rd,cy) and sc.view_settings.view_transform=='AgX'
        rd.filepath=str(path)
        item=cache.get(str(n))
        reused=False
        if item:
            src=folder.parent/'still06'/f'keys/{n:04}.png'
            meta=src.with_suffix('.json')
            original=json.loads(meta.read_text())
            reused=(digest(meta)==item['record_sha256'] and digest(src)==item['sha256'] and
                    original['camera']==pose and original['lighting']==lighting and original['field_block']==field.block and
                    original['layer_counts']==layers and original['samples']==SAMPLES and original['threshold']==cy.adaptive_threshold and
                    original['min_samples']==cy.adaptive_min_samples and original['motion_blur'])
        if reused:
            shutil.copyfile(src,path)
            assert digest(path)==item['sha256']
        else:
            if item:print('CACHE_MISS',n,flush=True)
            print('BEGIN_FRAME',n,flush=True)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        for o,r,v in prior:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        row=dict(frame=n,persistent=rd.use_persistent_data,light_tree=cy.use_light_tree,oidn_gpu=cy.denoising_use_gpu,lighting=lighting,sha256=digest(path),samples=cy.samples,min_samples=cy.adaptive_min_samples,
                 threshold=cy.adaptive_threshold,motion_blur=rd.use_motion_blur,seconds=time.monotonic()-start,
                 camera=pose,field_block=field.block,layer_counts=layers,visible=active,culled=cull)
        row.update(settings_hash=digest(folder/'settings.json'),origin='still06' if reused else 'final01',
                   task_seconds=row['seconds'],original_log_line=item['metal_log_line'] if reused else None)
        if reused:row['seconds']=item['seconds']
        pending=record.with_suffix('.pending')
        pending.write_text(json.dumps(row,ensure_ascii=False,allow_nan=False))
        pending.replace(record)
        print('CACHE frames' if reused else 'SHOT frames',n,round(row['seconds'],2),flush=True)
    if resumed:print('RESUMED',resumed,flush=True)


if __name__=='__main__':sequence(Path(sys.argv[sys.argv.index('--')+1]))
