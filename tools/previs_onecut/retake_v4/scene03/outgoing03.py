"""同じ海の主光路に対する受渡し記録。部屋の実演技と実接続の検査は別工程。"""
from source03 import *
from join03 import stats,image,Image,tile
from lab import plot
from receipt03 import APPROVED,TRIAL
import numpy as np
import math,shutil

N=300
S=1056
G=1416
SURVEY=CACHE/'survey01'
def fingerprint(paths):
    return {str(p.relative_to(BASE)):sha(p) for p in sorted(set(paths))}

def transfer(take,tests):
    qa=take/'qa'
    rec=read(tests/'probe/0000.json')
    assert rec['sha256']==sha(tests/'probe/0000.png') and rec['settings']==sha(take/'settings.json')
    assert rec['G']==G and rec['samples']==32 and rec['device']=='GPU' and rec['oidn_gpu']
    assert not rec['light_tree'] and not rec['persistent'] and rec['shutter']==.5
    assert sha(tests/'shift.json')==rec['shift']
    log=(tests/'transfer03.log').read_text()
    block=log.split('BEGIN_FRAME probe 0')[-1]
    assert 'SHOT probe 0 ' in block and 'Type: OpenImageDenoise' in block
    for k in ('Path tracing on:','Denoising on:'):
        line=next(v for v in block.splitlines() if k in v)
        assert 'Apple M5 Pro' in line and '(Metal)' in line
    s=read(tests/'shift.json')
    assert s['track']==sha(tests/'track.json') and s['test_sha']==sha(LOCAL/'transfer03.py')
    assert s['bridge_sha']==sha(LOCAL/'bridge03.py')
    assert not any(s['projection_difference'].values())
    assert not any(s['shared']['delta'].values())
    assert len(s['motion'])==257 and len(s['environment'])==33
    assert s['shared']['rates']==read(SURVEY/'controls.json')['post']['rates']
    main=image(take,300,'frames')
    probe=image(tests,0,'probe')
    delta=stats(probe,main)
    delta.update(settings=rec['settings'],probe=rec['sha256'],end=sha(take/'frames/0300.png'),
                 probe_seconds=rec['seconds'],motion=s['projection_difference'],weather=s['weather_difference'],
                 tracking=sha(tests/'track.json'),measurement=rec['shift'],one_sided=s['shared']['rates'])
    dump(qa/'transfer.json',delta)
    diff=Image.fromarray(np.clip(16*abs(np.subtract(np.asarray(probe,int),np.asarray(main,int))),0,255).astype('uint8'))
    tile(qa/'transfer.png','G1416　実キーと海を時刻0へ移して同じ露光で再撮影　窓は未追加',[
        ('F300',main),('S1056 to F0',probe),('difference x16',diff)],3,640,360)
    assert delta['mae']<.15 and abs(delta['bias'])<.05,delta
    print('TRANSFER',delta['mae'],s['weather_difference'],flush=True)
    return s

def to_local(origin,R,rows):
    samples=[]
    for q in rows:
        pos=(np.array(q['position_m'])-origin)@R
        rot=np.array(q['camera_world'])[:3,:3]
        forward=R.T@(-rot[:,2])
        yaw=math.degrees(math.atan2(forward[0],forward[1]))
        tilt=math.degrees(math.asin(forward[2]))
        r=dict(frame=q['relative_frame'],position_m=pos.tolist(),yaw=yaw,tilt=tilt,lens_mm=q['lens_mm'],
            focus_m=q['focus_m'],fstop=q['fstop'],EV=q['exposure_ev'])
        if 'velocity_world_m_s'in q:r.update(velocity_m_s=(np.asarray(q['velocity_world_m_s'])@R).tolist())
        samples.append(r)
    return samples

def corridor(qa,scene,reference):
    # 次作のセットは追加せず、共通世界から窓を見る局所座標だけを渡す。
    R=np.array(scene['environment'][16]['world'])[:3,:3]
    angle=math.radians(63.)
    exact=np.array([[math.cos(angle),-math.sin(angle),0],[math.sin(angle),math.cos(angle),0],[0.,0.,1.]])
    assert np.max(abs(R-exact))<1e-6
    origin=np.array(reference['position_m'])-exact@np.array([0.,2.35,1.62])
    samples=to_local(origin,exact,scene['motion'])
    t=np.asarray([s['frame']for s in samples])
    select=(t>=-15)&(t<=15)
    y=np.array([s['position_m'][1]for s in samples])
    lens=np.array([s['lens_mm']for s in samples])
    gradient=lambda a:np.gradient(np.asarray(a),axis=0)*240.
    rate=gradient(y)
    dl=gradient(lens)
    assert np.max(rate[select])<-2. and np.max(dl[select])<-4.
    plot(qa/'retreat_guard.png','共有時計G1416　窓を見る局所軸での後退　空間の基準だけを検査',t[select],[
          ('m',{'local Y':y[select]}),('m/s',{'local Y':rate[select]}),
          ('mm',{'lens':lens[select]}),('mm/s',{'lens':dl[select]}),
          ('deg/s',{'yaw':gradient([s['yaw']for s in samples])[select],'altitude':gradient([s['tilt']for s in samples])[select]})],
          [-.25,0,.25,15])
    result=dict(local_reference=[0.,2.35,1.62],world_origin=origin.tolist(),local_to_world_rotation=exact.tolist(),
          samples=samples,guard_max_y_rate=float(np.max(rate[select])),guard_max_lens_rate=float(np.max(dl[select])),
          usage='窓越しの+Yを海の方位に合わせる座標変換。実カメラは世界で復元し、局所逆変換から再ベイクしない。')
    dump(qa/'corridor.json',result)
    return result

def deliver(take,tests):
    qa=take/'qa'
    s=transfer(take,tests)
    cfg=read(take/'settings.json')
    mov=read(take/'movie.json')
    trace=read(SURVEY/'trace.json')
    edge=trace['edges'][str(N)]
    controls=read(SURVEY/'controls.json')
    assert controls['frame']==S and trace['patch']==controls['sha256']==s['handles']
    terminal=edge['terminal']
    assert terminal['global_frame']==G and terminal['frame']==N and terminal['stage']==S
    assert terminal['global_time_s']==(G-1)/30
    for k,v in controls['terminal'].items():assert terminal[k]==v,k
    assert edge['one_sided']==s['edge']['one_sided'] and edge['last_interval']==s['edge']['last_interval']
    assert controls['post']['rates']==s['shared']['rates']
    sides=controls['post']['rates']
    a=sides['left']
    centered={k:terminal[k]for k in a}
    deviation={name:{k:float(np.linalg.norm(np.subtract(v[k],controls['analytic'][k])))for k in a}
               for name,v in edge['one_sided'].items()}
    for d in deviation.values():
        assert d['velocity_world_m_s']<.003 and d['angular_velocity_world_rad_s']<.00018
        assert max(d['fov_x_rad_s'],d['fov_y_rad_s'])<.00018
    windows=corridor(qa,s,terminal)
    for source,destination in [(SURVEY/'trace.json',take/'camera.json'),(SURVEY/'controls.json',qa/'handles.json'),
             (SURVEY/'exit.png',qa/'outgoing.png'),(SURVEY/'pull.png',qa/'sea_profile.png'),
             (SURVEY/'rail.png',qa/'full_motion.png'),(BANK/'parallax.png',qa/'parallax.png'),
             (tests/'track.json',qa/'track.json'),(tests/'shift.json',qa/'shift.json')]:
        shutil.copyfile(source,destination)
        assert sha(source)==sha(destination)
    water=read(BANK/'water.json')
    legacy=water['source']['sea']
    surface=s['environment'][16]
    assert surface['n']==420 and surface['G']==1416 and surface['wave']['time_s']==1+(420-220)/30
    assert surface['world']==water['rows'][0]['world']
    sea=dict(legacy,origin=[r[3]for r in surface['world'][:3]],azimuth=-63.,matrix_world=surface['world'],
             legacy_origin=legacy['origin'],legacy_azimuth=legacy['azimuth'],legacy_camera=water['legacy_origin'],
             camera_H=water['origin'],turn_degrees=water['rotation'],grid_space='local before water matrix',
             frame=420,time_s=surface['wave']['time_s'],next_frame=421,next_time_s=s['environment'][17]['wave']['time_s'],
             clock='n=420+f, t=1+(n-220)/30, f is incoming local frame. Deform offsets +/- v/120 m for exposure.',
             grid_hashes=surface['grid'],probes_world=surface['probes'],material_offset=surface['drift'])
    sky=dict(sky=surface['sky'],center=surface['center'],radius=surface['radius'],transform=surface['orb'],
        cloud_matrices=surface['banks'],basis='clouds in world space, keyed local +Y normal, lower density by height',
        light=surface['light'],moon_px=surface['moon_px'],file_hashes=read(BANK/'clouds.json')['files'])
    inputs={**cfg['inputs'],**fingerprint([BANK/n for n in ('clouds.json','water.json','veil.json','wind_check.json','footprints.json')]+
            [qa/'track.json',qa/'shift.json',qa/'handles.json',qa/'corridor.json',qa/'transfer.json',qa/'outgoing.png',qa/'transfer.png',qa/'transfer.json'])}
    scripts={**cfg['scripts'],**fingerprint([LOCAL/n for n in ('bridge03.py','transfer03.py','receipt03.py','final03.py','outgoing03.py','final01.sh')]+
        [LOCAL.parent/n for n in ('camera_trace.py','camera_c1.py')]+[BASE/'v3'/n for n in ('retime.py','render.py')])}
    before=read(PAST/'handoff.json')
    scripts.update({p:v for p,v in before['trajectory'].items()if p.endswith('.py')})
    frozen=take/'sources'
    for name,d in (scripts|inputs).items():
        assert sha(BASE/name)==d,name
        if name in scripts:
            dest=frozen/name
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(BASE/name,dest)
            assert sha(dest)==d
    handles={k:controls[k]for k in ('post','frame','step','fps','sha256','module_sha','analytic_error','goal_per_second')}
    photos=read(qa/'decoded.json')
    lookup={r['frame']:r for r in edge['samples']}
    assert all(f in lookup for f in (299,299.75,300,300.25,301,315))
    info=dict(edition='retake_v4',scene='scene03',next_scene='scene04',take=take.name,transition='continuous',
         count=N,global_start_index=1116,global_last_index=G-1,global_last_frame=G,fps=30,
         shutter_frames=.5,shutter_position='CENTER',size=cfg['resolution'],pixel_aspect=cfg['pixel'],mp4=mov['mp4'],
         mp4_sha256=sha(take/mov['mp4']),end_png_sha256=sha(take/'frames/0300.png'),
         decoded_end_sha256=sha(take/'decoded/0299.png'),decoded_end_rgb_sha256=photos[-1]['rgb_sha256'],
         source_sha256=cfg['source'],camera_sha256=sha(take/'camera.json'),capture_sha256=sha(qa/'capture.json'),
         settings_sha256=sha(take/'settings.json'),decode_sha256=sha(qa/'decoded.json'),trace_sha256=sha(SURVEY/'trace.json'),
         trace_source_sha256=sha(LOCAL/'survey03.py'),sampler_sha256=sha(LOCAL.parent/'camera_trace.py'),
         trajectory=scripts,inputs=inputs,source_root='tools/previs_onecut',frozen_sources='sources',
         units=before['units'],origin_formula='固定世界座標。海の局所格子はsea.matrix_worldで世界へ変換。月・雲・光は世界系。窓用の座標変換はcorridorに分離。',
         stage_rotation=np.eye(3).tolist(),stage_origin=[0.,0.,0.],stage_velocity=[0.,0.,0.],stage_angular_velocity=[0.,0.,0.],
         camera_name=terminal['camera'],path='direct',projection_max_error=max(max(r['projection_error_rad'])for r in trace['rows']),
         terminal=terminal,samples=edge['samples'],analytic=controls['analytic'],one_sided=edge['one_sided'],one_sided_error=deviation,
         last_interval=edge['last_interval'],keyed_intervals=dict(before=controls['pre']['rates']['left'],after=controls['pre']['rates']['right']),
         tangent_notes=before['tangent_notes'].replace('本番02','本番01'),rail=controls['plan'],handles=handles,handle_sha256=controls['sha256'],curve='qa/handles.json',
         actual=a,actual_one_sided=sides,actual_delta=controls['post']['delta'],centered=centered,
         time=dict(next_f0=(G-1)/30,next_f1=G/30,source_map='Scene 3 F=300+f, S=1056+f, n=420+f',global_map='G=1416+f, PTS=(G-1)/30'),
         grain=dict(before['grain'],last_seed=G,next_seed=G+1,plate_rgba=surface['optics']['rgba_sha256']),
         glare=dict(before['glare'],strength=0.),color=cfg['view'],look=cfg['look'],sky_texture_sha256=before['sky_texture_sha256'],
         sea=sea,sky=sky,sky_next=s['environment'][17],lights=[surface['light']],environment=s['environment'],
         corridor=windows,clouds=surface['banks'],track='qa/track.json',track_sha256=s['track'],transfer=read(qa/'transfer.json'),
         guard='±16f on shifted clock. Air uses frame 300+f. Active light and moon bearing constant. Continue cloud wind beyond f=23.',
         restore='bridge03.rebuild(sc, folder, track, controls) calls camera_c1.restore with local center 0. Use bridge03.set_time(take,f) after bridge03.extend_air(take.sky,last).',
         continuity_source='Scene 3 final01 raw frames, restored world, key handles, VDB volumes, grid, foam and points. Actual window not included.',
         transition_checked=False)
    assert info['mp4_sha256']==mov['sha256'] and info['end_png_sha256']==mov['end_sha256']
    dump(take/'handoff.json',info)
    print('HANDOFF',sha(take/'handoff.json'),len(edge['samples']),len(scripts),len(inputs),flush=True)
