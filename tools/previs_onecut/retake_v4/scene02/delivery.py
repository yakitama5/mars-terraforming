"""引き継ぎ用の運動・投影・演者・舞台と本番の全記録を検証し、Scene 2の終端へ固定する。"""
from replay import *
from score import norm
import shutil


def tail(folder,camera,rig):
    qa=folder/'qa'
    rows=[r for r in camera['rows']if 740.5<=r['frame']<=771.5]
    t=np.array([r['frame']for r in rows])
    assert len(rows)==249 and np.all(np.diff(t)==.125)
    arr=lambda k:np.array([r[k]for r in rows])
    vec=lambda a:dict(X=a[:,0],Y=a[:,1],Z=a[:,2],norm=norm(a))
    diff=lambda a:np.gradient(a,axis=0,edge_order=2)*240
    p,v,w=arr('position_m'),arr('velocity_world_m_s'),np.degrees(arr('angular_velocity_world_rad_s'))
    heights=np.array([r['animal']['tripo::Head_1']['px'][:2]for r in rows])
    screen=diff(heights)
    lens=np.degrees(np.stack([arr('fov_x_rad'),arr('fov_y_rad')],axis=1))
    field=np.degrees(np.stack([arr('fov_x_rad_s'),arr('fov_y_rad_s')],axis=1))
    a,alpha=diff(v),diff(w)
    previous=np.where((t>=741)&(t<=756))[0]
    extrema={}
    for key,x in [('velocity',v),('acceleration',a),('rotation_deg_s',w),('angular_accel_deg_s2',alpha),('head_px_s',screen)]:
        data=norm(x)
        i=previous[data[previous].argmin()]
        j=previous[data[previous].argmax()]
        extrema[key]=dict(low=[t[i],data[i]],high=[t[j],data[j]])
    plot(qa/'outgoing.png','Scene 2 ／ F756が共有時刻。右側は運動延長の参照値。Scene 3との比較は未実施。',t,[
        ('position m',vec(p)),('velocity m/s',vec(v)),('acc m/s2',vec(a)),('deg/s',vec(w)),('deg/s2',vec(alpha)),
        ('fov deg',dict(x=lens[:,0],y=lens[:,1])),('fov deg/s',dict(x=field[:,0],y=field[:,1])),
        ('head px',dict(x=heights[:,0],y=heights[:,1])),('head px/s',dict(x=screen[:,0],y=screen[:,1],norm=norm(screen)))],
        [741,749,755.75,756,756.25,758.86559,771])
    tangent=rig['analytical']
    rates=['velocity_world_m_s','angular_velocity_world_rad_s','lens_mm_s','fov_x_rad_s','fov_y_rad_s','focus_m_s','fstop_s','exposure_ev_s']
    deltas={}
    for label,source in dict(**camera['one_sided'],center=camera['terminal'],last_interval=camera['last_interval']).items():
        deltas[label]={k:float(np.linalg.norm(np.subtract(source[k],tangent[k])))for k in rates}
    save(qa/'outgoing.json',dict(f=t.tolist(),xyz=p.tolist(),velocity=v.tolist(),acceleration=a.tolist(),rotation_deg_s=w.tolist(),
         angular_accel_deg_s2=alpha.tolist(),head_px=heights.tolist(),head_px_s=screen.tolist(),fov_deg=lens.tolist(),fov_deg_s=field.tolist(),
         tangent_deviation=deltas,outgoing=extrema))
    print('TAIL',extrema,'analytical delta',deltas['center'],flush=True)
    return rows


def package(folder):
    qa=folder/'qa'
    shared=OUT/'still06'
    cfg=read(folder/'settings.json')
    movie=read(folder/'movie.json')
    camera=read(folder/'camera.json')
    rig=read(qa/'continuity.json')
    decoded=read(qa/'decoded.json')
    final=camera['terminal']
    assert final['frame']==756 and final['global_time_s']==1115/30 and final['relative_frame']==0
    assert rig['source']==cfg['source']==digest(MOTION/'stage.blend')
    assert len(rig['layers'])==30 and rig['field_block']==7
    last=next(r for r in rig['samples']if r['f']==756)
    assert not last['staff']['B']['held'] and last['staff']['A']['held'] and last['staff']['C']['held']
    assert last['lamps']==read(folder/'frames/0756.json')['lighting']
    assert len(last['lamps'])==27
    contact=read(shared/'ballistic.json')
    check=read(shared/'clearance.json')
    shot=read(MOTION/'cast.json')
    assert abs(check['crossing']-contact['ground_f'])<.0001
    assert abs(rig['first_crossing_bracket'][0]-contact['ground_f'])<.002
    assert rig['probe'][0]['minimum_m']>0 and rig['probe'][1]['minimum_m']>0
    import rail_limit
    rail_limit.inspect(folder)
    trace=tail(folder,camera,rig)
    assert final==next(r for r in trace if r['frame']==756)
    dependencies=[MOTION/k for k in ['stage.blend','cast.json','target.json','load.json','dust.json','footprints.json']]
    dependencies.extend([REF/'run.npz',REF/'african-elephant-bull-rigged-animated.glb',qa/'continuity.json',qa/'outgoing.json',qa/'tangent_limit.json',
                         shared/'lamps.npz',shared/'ballistic.json',shared/'clearance.json',S1/'handoff.json'])
    material={str(k.relative_to(HOME)):digest(k)for k in dependencies}
    world=rig['analytical']
    exact={k:world[k]for k in ['velocity_world_m_s','angular_velocity_world_rad_s','lens_mm_s','fov_x_rad_s','fov_y_rad_s','focus_m_s','fstop_s','exposure_ev_s']}
    limit=read(qa/'tangent_limit.json')
    manifest=dict(edition='retake_v4',scene='scene02',next_scene='scene03',take=folder.name,transition='continuous',
         count=END,global_start_index=360,global_last_index=1115,global_last_frame=1116,fps=30,shutter_frames=.5,
         shutter_position='CENTER',size=[1280,720],mp4=movie['mp4'],mp4_sha256=movie['sha256'],end_png_sha256=movie['end_sha256'],
         decoded_end_sha256=digest(folder/'decoded/0755.png'),decoded_end_rgb_sha256=decoded[-1]['rgb_sha256'],
         source_sha256=cfg['source'],camera_sha256=digest(folder/'camera.json'),capture_sha256=movie['capture_sha256'],
         settings_sha256=digest(folder/'settings.json'),decode_sha256=movie['decode_sha256'],trace_sha256=digest(qa/'continuity.json'),
         trace_source_sha256=digest(HERE/'continuity.py'),sampler_sha256=digest(HERE.parent/'camera_trace.py'),
         trajectory=cfg['scripts'],inputs=material,source_root='tools/previs_onecut',frozen_sources='sources/',
         units='m, s, rad, Z-up, -Z camera, +Y up. camera_world maps column vectors from camera to world.',
         origin_formula='固定世界座標。草原ローカルを共通世界へ写す固定行列はstage_rotation、原点はstage_origin。原点速度と角速度は0。',
         stage_rotation=world['stage_rotation'],stage_origin=world['stage_origin'],stage_velocity=[0,0,0],stage_angular_velocity=[0,0,0],
         camera_name=final['camera'],path='direct',projection_max_error=max(max(r['projection_error_rad']) for r in trace),
         terminal=final,samples=trace,analytic=exact,one_sided=camera['one_sided'],last_interval=camera['last_interval'],
         keyed_intervals=dict(before=limit['linear_interval_before'],after=limit['linear_interval_after']),
         tangent_notes='analytic は終端PCHIPと地形の全微分。terminal は1/8f両側差分。one_sided は2次の片側差分。再生時は同じキー列を共有。',
         rail={k:world[k]for k in ['rail','derivatives_per_frame','forward','right','target_speed']},
         time=dict(next_f0=1115/30,next_f1=1116/30,source_map='Scene 2 F = Scene 3 F + 756',global_map='G = 1116 + Scene 3 F',guard_only_after=756),
         grain=dict(seed='integer G',last_seed=1116,next_seed=1117,sigma=.016,edge='1-.032*(x*x+.78*y*y)^2'),
         glare=dict(type='Fog Glow',quality='High',threshold=1.35,strength=.14,size=.32),
         color='AgX',look=final['look'],sky_texture_sha256=cfg['sky'],lights=last['lamps'],
         actors=last['rigs'],contacts=rig['controls'],staff=last['staff'],fur=last['fur'],support=last['support'],
         elephant_source_k=last['elephant_source_k'],grass=dict(time=last['grass_time'],layers=rig['layers'],field_limit=rig['field_limit'],block=7),
         dust=dict(launches=rig['dust_launch'],active=last['grit'],seed=51633),
         spear=dict(owner='B',held=False,released_f=720,initial_m=shot['initial'],v_m_s=shot['v'],acceleration_m_s2=[0,0,-9.81],
             first_ground_f=contact['ground_f'],scene03_contact_f=contact['ground_f']-END,world_contact=contact['ground'][2],
             vertex=contact['ground'][1],independent_crossing=check['crossing'],mesh_crossing_bracket=rig['first_crossing_bracket'],
             minimum_world_m=rig['probe'][0]['minimum_m'],after_shutter_m=rig['probe'][1]['minimum_m'],
             validity='自由飛行の延長は初接地まで。接地後は新しい物理応答を解く。Bの手に槍を戻さない。'),
         continuity='qa/continuity.json',transition_checked=False)
    save(folder/'handoff.json',manifest)
    print('HANDOFF',digest(folder/'handoff.json'),manifest['spear'],flush=True)


def certify(folder):
    qa=folder/'qa'
    output=read(folder/'handoff.json')
    frames=read(qa/'capture.json')
    decoded=read(qa/'decoded.json')
    movie=read(folder/'movie.json')
    settings=read(folder/'settings.json')
    assert digest(folder/movie['mp4'])==movie['sha256']==output['mp4_sha256']
    assert movie['size']==[1280,720] and movie['fps']==30 and movie['duration_s']==25.2 and movie['pts_contiguous']
    assert len(decoded)==len(frames['frames'])==movie['count']==movie['unique']==END
    assert digest(qa/'decoded.json')==movie['decode_sha256']==output['decode_sha256']
    assert digest(qa/'capture.json')==movie['capture_sha256']==output['capture_sha256']
    for k in ['log','camera','settings']:
        path=folder/('cycles.log'if k=='log'else k+'.json')
        assert digest(path)==frames[k]
    assert digest(folder/'frames/0756.png')==output['end_png_sha256']
    assert digest(folder/'decoded/0755.png')==output['decoded_end_sha256']
    assert len(read(qa/'actors.json')['rows'])==197
    assert read(qa/'timed.json')['unique']==END
    assert (qa/'decode.framemd5').read_text()==(qa/'timed.framemd5').read_text()
    assert read(qa/'edge_calibration.json')['head_count']==15 and read(qa/'edge_calibration.json')['source']==str(S1.relative_to(HOME))
    assert read(qa/'edge_movie.json')['frames']==30 and digest(qa/'edge.mp4')==read(qa/'edge_movie.json')['sha256']
    assert read(qa/'edge_movie.json')['sar']=='1'
    playback=read(qa/'playback.json')
    for k,r in playback['videos'].items():
        assert digest(qa/(k+'.mp4'))==r['sha256'] and r['frames']==r['unique']
    assert playback['previous_sha256']==digest(OLD.with_suffix('.mp4'))
    approved=OUT/'still06'
    assert digest(approved/'qa/validation.json')==settings['approval']
    camera=read(folder/'camera.json')
    assert camera['tripod_samples']==77 and camera['tripod_max_change']==0
    assert digest(folder/'camera.json')==digest(approved/'camera.json')
    assert read(qa/'motion_eval.json')['cast']['release_f']==720
    assert max(read(approved/'qa/motion.json')['intersections'].values())==0
    samples={s['frame']:s for s in camera['rows']}
    raw,stream=(read(qa/f'light_{name}_1_756.json')['samples']for name in ('source','decoded'))
    illumination=read(qa/'light_motion.json')['checks']
    assert len(raw)==len(stream)==len(illumination)==END
    for n,(r,d,a,b,l) in enumerate(zip(frames['frames'],decoded,raw,stream,illumination),1):
        assert n==r['frame']==d['frame']==a['f']==b['f']==l['f'] and d['decoded']==n-1
        assert digest(folder/f'frames/{n:04}.json')==r['metadata_sha256']
        assert digest(folder/f'frames/{n:04}.png')==r['sha256']
        assert hashlib.sha256(captured(folder,n).tobytes()).hexdigest()==d['rgb_sha256']
        assert abs(a['mean']-d['src_mean'])<.0003 and abs(b['mean']-d['mean'])<.0003
        assert max(l['energy_rgb'],l['matrix'])<1e-5
        for k,x in r['camera'].items():assert samples[n][k]==x,(n,k)
        assert r['camera']['global_time_s']==(359+n)/30
    files=[folder/k for k in ['handoff.json','movie.json','settings.json','camera.json','cycles.log',movie['mp4'],'cache.json',
         'actors.log','continuity.log','spot/cycles.log','spot/settings.json']]
    files.extend(approved/k for k in ['qa/validation.json','qa/motion.json','qa/capture.json','cycles.log','lamps.npz','hands.json','near.json','clearance.json','ballistic.json'])
    files.extend(S1/k for k in ['handoff.json','movie.json','qa/capture.json','qa/decoded.json'])
    files.extend([OUT/'preview02/qa/validation.json',OUT/'shared06/match.json',OUT/'shared06/cycles.log'])
    files.extend(folder.glob('spot/keys/*'))
    files.extend(p for p in qa.rglob('*')if p.is_file() and p.name!='validation.json')
    for k,h in read(qa/'phase_files.json').items():
        assert digest(HOME/k)==h
    scripts={HOME/k for k in settings['scripts']}
    scripts.update([HERE.parent/'movie.py',HERE.parent/'capture.py'])
    scripts.update(HERE/k for k in ['final_movie.py','final_quality.py','rail_limit.py','final01.sh','delivery.py','continuity.py','replay.py',
         'actors_check.py','comparison.py','evidence.py','light_motion.py','illumination.py','linear.py','phase_screen.py',
         'prologue.py','preview_checks.py','rushes.py','score.py','sheets.py','lab.py','verify_preview.py','load_check.py',
         'clearance.py','tunnel.py','light_report.py','pickup.py'])
    for script in scripts:
        copy=folder/'sources'/script.relative_to(HOME)
        copy.parent.mkdir(parents=True,exist_ok=True)
        if not copy.exists():shutil.copyfile(script,copy)
        assert digest(copy)==digest(script)
        files.extend([script,copy])
    hashes={str(k.relative_to(HOME)):digest(k)for k in sorted(files)}
    save(qa/'validation.json',dict(hashes=hashes,settings=digest(folder/'settings.json'),movie=movie,
         static=settings['approval'],preview=settings['preview'],handoff=digest(folder/'handoff.json'),
         device='M5 Pro Metal / GPU OpenImageDenoise',frames=END,tripod=[77,0],timing=read(qa/'devices.json')['times'],
         contact=output['spear'],checked_next_scene=False))
    print('VERIFIED',len(hashes),digest(qa/'validation.json'),flush=True)


if __name__=='__main__':
    package(OUT/'final01')
    certify(OUT/'final01')
