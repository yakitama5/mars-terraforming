"""単一露光の主光路。入口と発射側は必ず別のクリーン起動を使う。"""
import sys,time,inspect
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from orbit05 import *
from transfer04 import optics
from transfer03 import array_hash
def source_set(mode):
    paths=[SRC/f'{name}.py' for name in ('base05','launch05','shoot05','orbit05','inspect05')]
    if mode!='entry':
        paths.extend([SRC/'smoke05.py',SRC/'effects05.py'])
        paths.extend([V3/f'{name}.py'for name in ('mobile','retime','liftoff','plume','pressure','boil_grid','weather_grid','spray',
            'skirt','backlight','blackout','optical_flare','sound_water','materials','flight','look','camera_path','projection')])
    paths.extend([V3/'pyro.swift',SRC.parent/'camera_c1.py',SRC.parent/'camera_trace.py',LOCAL/'bridge04.py'])
    return {str(p.relative_to(BASE)):sha(p)for p in paths}
def rig(sc,folder,mode):
    assert bpy.app.version_string=='5.3.1' and mode in ('entry','launch','transfer')
    shot,state=link.inherit(sc,folder,LAST)
    seal(folder/'incoming.json',state)
    print('STEP inherited',len(state['actions']),flush=True)
    bake(shot,folder)
    timing(shot)
    sc.camera=shot.cam
    shot.settings=shot.config
    shot.mode=mode
    shot.input=sha(HERE/'input.json')
    shot.scripts=source_set(mode)
    shot.order_launch=shot.order
    shot.reference05={r['frame']:r for r in read(HERE/'motion02/trace.json')}
    if mode!='entry':
        import effects05
        effects05.mount(shot,folder)
    shot.build_id=seal(folder/f'{mode}_source.json',dict(inputs=shot.input,camera=sha(folder/'keys.json'),scripts=shot.scripts,
        settings=shot.config,previous=sha(LAST/'handoff.json'),order=shot.order_launch,mode=mode))
    return shot
def witness(shot,group,f):
    sc=shot.sc;cy=sc.cycles;r=sc.render
    assert (cy.device,cy.denoiser,cy.denoising_use_gpu)==('GPU','OPENIMAGEDENOISE',True)
    assert cy.use_denoising and not r.use_persistent_data and r.fps==30 and r.fps_base==1
    assert r.use_motion_blur and r.motion_blur_shutter==.5 and r.motion_blur_position=='CENTER'
    assert cy.use_light_tree==(shot.mode!='entry')
    assert sc.view_settings.view_transform=='AgX'and sc.view_settings.look=='AgX - Medium High Contrast'
    c=camera_trace.sample(sc,f,END,G5)
    c['global_frame']=G5+f
    if sc.camera==shot.cam:
        ref=shot.reference05[f]
        for k in ('camera_world','position_m','focus_m','lens_mm','fstop','exposure_ev','clip_m','global_time_s','shift'):
            assert c[k]==ref[k],(f,k,c[k],ref[k])
        assert np.max(np.abs(np.subtract(c['projection'],ref['projection'])))<2e-5
    lamps={o.name:dict(power=o.data.energy,color=list(o.data.color),kind=o.data.type,pose=[list(r)for r in o.matrix_world])
           for o in shot.dawn.objects if o.type=='LIGHT' and not o.hide_render and not o.hide_viewport}
    assert [k for k in lamps if k in link.SUN]==link.SUN
    return dict(frame=f,n=f+97,K=f+636,G=G5+f,group=group,mode=shot.mode,source=shot.build_id,camera=c,
        layers=[l.name for l in sc.view_layers if l.use],lights=lamps,seed=cy.seed,animated=cy.use_animated_seed,
        size=[r.resolution_x,r.resolution_y],samples=cy.samples,minimum=cy.adaptive_min_samples,adaptive=cy.use_adaptive_sampling,
        threshold=cy.adaptive_threshold,tree=cy.use_light_tree,persistent=r.use_persistent_data,denoise=cy.denoiser,
        device=cy.device,gpu_oidn=cy.denoising_use_gpu,volume=[cy.volume_bounces,cy.volume_step_rate,cy.volume_max_steps],
        clamp=[cy.sample_clamp_direct,cy.sample_clamp_indirect],bounces=[cy.max_bounces,cy.diffuse_bounces,cy.glossy_bounces],
        registration=shot.order_launch,settings=shot.config,inputs=shot.input,film=optics(shot))
def update(shot,group,f):
    sc=shot.sc
    sc.camera=shot.cam
    sc.frame_set(f)
    state,sea=link.set_time(shot,f)
    shot.dawn.update()
    if f<=16:sea['horizon']=shot.cape.channel.skyline(shot.cape.root.evaluated_get(shot.dawn.depsgraph),shot.cam.evaluated_get(shot.dawn.depsgraph))
    data=dict(assembly=state,sea=sea)
    if shot.mode=='entry':
        if f<=16:
            rec=read(LAST/'transfer02/native.json')[128+8*f]
            assert state==rec['launch'] and sea==rec['sea']
            if not shot.preview:assert optics(shot)==rec['optics']
    else:
        import effects05
        data['vfx']=effects05.update(shot,group,f)
    if group.startswith('macro'):
        import macro05
        data['detail']=macro05.point(shot,group,f)
    return dict(witness(shot,group,f),**data)
def sequence(spec):
    for entry in spec.split(';'):
        group,times=entry.split(':')
        assert group.isidentifier()
        for t in times.split(','):
            if '..'in t:
                a,b=map(int,t.split('..'))
                for f in range(a,b+1):yield group,f
            else:yield group,int(t)
def shoot(shot,folder,spec):
    sc=shot.sc
    for group,f in sequence(spec):
        sub=folder/group
        sub.mkdir(exist_ok=True)
        path=sub/f'{f:04}.png'
        record=path.with_suffix('.json')
        if path.exists() and record.exists():
            old=read(record)
            assert old['source']==shot.build_id and old['sha256']==sha(path)and old['mode']==shot.mode
            print('VERIFIED RESUME',group,f,flush=True)
            continue
        print('BEGIN_FRAME',group,f,flush=True)
        start=time.monotonic()
        row=update(shot,group,f)
        sc.render.filepath=str(path)
        assert 'FINISHED'in bpy.ops.render.render(write_still=True)
        row.update(sha256=sha(path),seconds=time.monotonic()-start)
        if getattr(shot,'archive',None):row.update(shot.archive(shot,path,row))
        dump(record,row)
        print('SHOT',group,f,round(row['seconds'],3),flush=True)
if __name__=='__main__':
    i=sys.argv.index('--')
    folder,mode,spec=Path(sys.argv[i+1]),sys.argv[i+2],sys.argv[i+3]
    driver=rig(bpy.context.scene,folder,mode)
    shoot(driver,folder,spec)
