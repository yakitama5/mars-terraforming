"""共有露光・時計転写・射場の全親子行列・波と溶接の実測をまとめる。"""
from release04 import *
from boards04 import Board
from collections import Counter
import ast
G=2052
def verify_shift(take,tests):
    qa=take/'qa'
    log=(tests/'transfer04.log').read_text()
    r=read(tests/'probe/0000.json')
    assert r['settings']==sha(take/'settings.json') and r['registration']==sha(take/'registration.json')
    assert r['sha256']==sha(tests/'probe/0000.png')
    assert r['transfer']==sha(LOCAL/'transfer04.py') and r['bridge']==sha(LOCAL/'bridge04.py')
    part=log.split('BEGIN_FRAME probe 0')[-1].split('SHOT probe 0')[0]
    assert 'Type: OpenImageDenoise'in part and 'SHOT probe 0'in log
    for key in ('Path tracing on:','Denoising on:'):
        lines=[s for s in part.splitlines()if key in s]
        assert len(lines)==1 and 'Apple M5 Pro' in lines[0]and '(Metal)' in lines[0]
    assert 'Rendered 32 samples' in part
    assert read(tests/'native.json')==read(tests/'shifted.json')
    assert read(tests/'shifted_keys.json')['camera']['rates']==read(SURVEY/'controls.json')['post']['rates']
    for k,v in r['camera'].items():
        if k not in ('time_s','relative_frame','frame','camera'):assert v==T[636][k],k
    a=image(take,636)
    b=image(tests,0,'probe')
    err=stats(a,b)
    assert err['mae']<.15 and abs(err['bias'])<.05
    sheet(qa/'transfer.png','G2052　未締結の同時刻を時計0へ戻して再撮影',[
       ('S4 K636',a),('guard F0',b),('difference x16',delta_image(a,b,16)),
       ('K636 decoded',image(take,636,'decoded'))],2,(720,405))
    result=dict(**err,stage=tests.name,actual_camera=True,reference=sha(take/'frames/0636.png'),probe=r['sha256'],
        metadata=sha(tests/'probe/0000.json'),log=sha(tests/'transfer04.log'),matrix=read(tests/'errors.json'),
        shifted=sha(tests/'shifted.json'),native=sha(tests/'native.json'),steps=257,probe_seconds=r['seconds'])
    dump(qa/'transfer.json',result)
    print('REBASE',result,flush=True)
    return result
def proper(m):
    u,s,v=np.linalg.svd(m[...,:3,:3])
    R=u@v
    # 一部の固定メッシュにある鏡映は時間的に不変。姿勢の差分では同一の軸に集める。
    R[...,0]*=np.sign(np.linalg.det(R))[...,None]
    return R
def angle(a,b):
    rot=b@np.swapaxes(a,-1,-2)
    v=np.stack([rot[...,2,1]-rot[...,1,2],rot[...,0,2]-rot[...,2,0],rot[...,1,0]-rot[...,0,1]],axis=-1)
    length=norm(v)
    arc=np.arctan2(length,np.trace(rot,axis1=-2,axis2=-1)-1)
    return v*(arc/np.maximum(1.e-30,length))[...,None]
def path_velocities(x,vis):
    t=128
    q=proper(x)
    result={}
    for k,d in [('left',-1),('right',1)]:
        active=(vis[t]&vis[t+d])
        linear=(x[t+d,:,:3,3]-x[t,:,:3,3])*240*d
        angular=angle(q[t],q[t+d])*240*d
        result[k]=dict(linear=linear,angular=angular,matrix=(x[t+d]-x[t])*240*d,active=active)
    return result
def stage(take,tests):
    qa=take/'qa'
    layouts=read(tests/'equipment.json')
    guard=read(tests/'native.json')
    old=read(STILL/'launch_guard.json')
    with np.load(tests/'kinematics.npz')as z:
        arrays={k:z[k]for k in z}
    names=arrays['names'].tolist()
    assert len(names)==len(layouts['objects'])==len(set(names))
    registered=read(take/'registration.json')
    for title in ('Apollo flight hardware','Atlantic launch site','Paper construction'):
        assert set(registered['order'][title])<=set(names)
    rig=arrays['world'].astype(float)
    root=names.index(layouts['root'])
    stage=rig[:,root]
    assert np.array_equal(stage,[r['pad_to_world']for r in guard])
    inv=np.linalg.inv(stage)
    vis=arrays['visible']
    matrix={key:arrays[key].astype(float)for key in ('basis','local','world')}
    matrix['pad']=inv[:,None]@rig
    fields={k:path_velocities(mx,vis)for k,mx in matrix.items()}
    pos=128
    held=list(layouts['sockets'])
    assert len(held)==38 and set(held)==set(old['rows'][pos]['parts'])
    for name in held:
        j=names.index(name)
        assert vis[pos,j]==(not old['rows'][pos]['parts'][name]['hide_render'])
        if vis[pos,j]:assert np.array_equal(matrix['basis'][pos,j],old['rows'][pos]['parts'][name]['local']),name
    all_parts={}
    for j,name in enumerate(names):
        obj=layouts['objects'][name]
        timed=dict(parent=obj['parent'],type=obj['type'],geometry=obj['data'],enabled=bool(vis[pos,j]),
            start=layouts['actions'].get(name),materials=obj['material_slots'],sides={})
        for label,data in matrix.items():
            timed[label]=data[pos,j].tolist()
            timed['sides'][label]={side:dict(v_m_s=v['linear'][j].tolist(),omega_rad_s=v['angular'][j].tolist(),
                visible_pair=bool(v['active'][j]),dM_s=v['matrix'][j].tolist())for side,v in fields[label].items()}
        all_parts[name]=timed
    dump(qa/'terminal_objects.json',dict(frame=636,global_frame=G,count=len(names),step_f=.125,
        axes='basis, parent local, pad, world. dM_s includes scale. Finite differences at K636 +/- 0.125f. Exclude hidden intervals.',
        parts=all_parts))
    # 全身の左右差分を別記。移動舞台の拡大量は世界速度に含め、pad座標では除く。
    derivative={}
    for label,mx in matrix.items():
        v=np.diff(mx[:,:,:3,3],axis=0)*240
        R=proper(mx)
        derivative[label+'_m_s']=v
        derivative[label+'_rad_s']=angle(R[:-1],R[1:])*240
    derivative['active_pair']=vis[1:]&vis[:-1]
    np.savez_compressed(qa/'intervals.npz',names=arrays['names'],start=np.arange(620,652,.125),**derivative)
    scale=read(tests/'shifted_keys.json')['scale']
    assert scale==old['scale']
    s=scale['0']['value']
    ds=scale['0']['left']
    assert all(p['left']==p['right']==ds and p['value']==s for p in scale.values())
    K=np.arange(620,652.125,.125)
    camera=np.array([T[t]['camera_world']for t in K])
    pad=inv@camera
    body=pad[:,:3,3]
    vel=np.gradient(body,axis=0)*240
    speed=np.linalg.norm(vel,axis=-1)
    turns=proper(pad)
    omega=angle(turns[:-1],turns[1:])*240
    actual=read(SURVEY/'controls.json')['post']['rates']['left']
    a=actual['velocity_world_m_s']
    local_v=inv[pos,:3,:3]@a-body[pos]*ds/s
    local_w=proper(stage[pos]).T@actual['angular_velocity_world_rad_s']
    pushing=stage[pos,:3,:3]@body[pos]*ds/s
    values=[]
    for i,k in enumerate(K):
        g=guard[i]
        assert g['frame']==k and g['G']==k+1416 and g['n']==k-539
        c=T[k]
        q=dict(frame=k,f=k-636,G=g['G'],n=g['n'],time_s=c['global_time_s'],scale=g['scale'],
            pad_to_world=g['pad_to_world'],world_to_pad=inv[i].tolist(),position_m=body[i].tolist(),
            pose=turns[i].tolist(),v_center_m_s=vel[i].tolist(),radius_m=float(norm(body[i,:2])),
            focus_pad=c['focus_m']/g['scale'],lens=c['lens_mm'],fstop=c['fstop'],EV=c['exposure_ev'],targets=c['targets'])
        if i:q['omega_prev_rad_s']=omega[i-1].tolist()
        values.append(q)
    plot(qa/'pad_camera.png','射場座標の軌道と世界速度　K636が次の時計0、前後16f',K,[
        ('m',dict(zip('XYZ',body.T))),('m',dict(radius=norm(body[:,:2]))),
        ('m/s',{**dict(zip('XYZ',vel.T)),'speed':speed}),('m/s2',dict(zip('XYZ',(np.gradient(vel,axis=0)*240).T))),
        ('m/s',dict(zip('XYZ',(np.gradient(camera[:,:3,3],axis=0)*240).T))),
        ('scale',dict(scale=[v['scale']for v in values])),('focus m',dict(focus_pad=[v['focus_pad']for v in values]))],
        [629,630,632,634,635.75,636,636.25,642,652])
    out=dict(name=layouts['root'],rotation=proper(stage[pos]).tolist(),origin=stage[pos,:3,3].tolist(),scale=s,
        derivative_s=ds,scale_handles=scale,world_velocity_due_to_scale=pushing.tolist(),
        actual_pad_velocity_m_s=local_v.tolist(),actual_pad_omega_rad_s=local_w.tolist(),
        actual_world_velocity_m_s=a,world_from_pad=stage[pos].tolist(),pad_from_world=inv[pos].tolist(),
        position=body[pos].tolist(),guard=values,scale_formula='exp(log(0.42553125/110.54)*(1-curve(K,634,47))) + local handle correction near K636',
        pose_rule='p_world = FOOT + scale * ORBIT @ p_pad. v_world = scale * ORBIT @ v_pad + ds/dt * ORBIT @ p_pad.',
        closed=False,attachment_count=len(held),object_count=len(names),reference_only=layouts['sockets'])
    dump(qa/'pad.json',out)
    summary={name:all_parts[name]for name in held}
    print('EQUIPMENT',len(names),body[pos],local_v,body[-1],speed.min(),flush=True)
    return layouts,out,summary

def checksum(base,files):
    return {str(p.relative_to(base)):sha(p)for p in sorted(set(files))}
def handoff(take,tests):
    qa=take/'qa'
    delta=verify_shift(take,tests)
    furniture,system,sites=stage(take,tests)
    cfg=read(take/'settings.json')
    mov=read(take/'movie.json')
    dec=read(qa/'decoded.json')
    before=read(PREVIOUS/'handoff.json')
    guard=read(tests/'native.json')
    central=guard[128]
    assert central['frame']==END and central['G']==G and central['f']==0
    assert not central['optics']['night']and central['optics']['day']and central['mask']is None
    for a,b in [(SURVEY/'trace.json',take/'camera.json'),(SURVEY/'controls.json',qa/'handles.json'),
             (SURVEY/'track.json',qa/'track.json'),(SURVEY/'derivatives.json',qa/'derivatives.json'),
             (SURVEY/'shift.json',qa/'shift.json'),(SURVEY/'exit_exposure.json',qa/'exit_exposure.json')]:
        shutil.copyfile(a,b)
        assert sha(a)==sha(b)
    trace=read(take/'camera.json')
    edge=trace['edges'][str(END)]
    terminal=edge['terminal']
    assert terminal['frame']==END and terminal['global_time_s']==(G-1)/30
    assert {635,635.75,636,636.25}<=set(r['frame']for r in edge['samples'])
    control=read(qa/'handles.json')
    post=control['post']
    assert not any(post['delta'].values())and post['rates']['left']==post['rates']['right']
    actual=post['rates']['left']
    for k,v in control['terminal'].items():assert v==terminal[k],k
    divergence={label:{k:float(norm(np.atleast_1d(np.subtract(value[k],actual[k]))))for k in actual}
        for label,value in edge['one_sided'].items()}
    derivative=read(qa/'derivatives.json')['exit']
    assert derivative['tangent']==actual
    assert read(qa/'track.json')['handles']==control['sha256']==trace['patch']
    rotation=system['rotation']
    expected=read(STILL/'launch_guard.json')
    assert np.array_equal(expected['origin'],system['origin'])
    pad_names=set(sites)
    assert len([k for k in pad_names if k.startswith('pad_shoe')])==4
    assert len([k for k in pad_names if k.startswith('F1 port')])==5
    assert len([k for k in pad_names if k.startswith('floodlight')])==8
    assert len([k for k in pad_names if k.startswith('Swing arm')])==3
    active=read(take/'frames/0636.json')
    assert active['channel']==central['sea']
    assert all(furniture['lights'][k]['energy']==v for k,v in active['lights'].items()if k in furniture['lights'])
    assert list(furniture['lights'])==read(take/'registration.json')['day']
    releases={str(i):dict(K=780-30*i,f=144-30*i,n=241-30*i,G=2196-30*i)for i in range(5,-1,-1)}
    assert releases['5']['K']==630 and releases['0']['n']==241
    assembly=dict(closed=False,progress=central['launch'],sockets=sites,completed_pose_reference='qa/pad.json#reference_only',
        weld=central['weld'],ribs=central['ribs'],shells_visible_from=furniture['closure'],
        shell_opposite_delay=3,weld_duration=19,close_duration=26,close_start_after=3,
        tower_close=[610,632,652],tower_duration=29,engine_bell_visibility=[642,643,644,645,646],
        collection_order=read(take/'registration.json')['order'],
        status='Unlatched. Retain the working rig. Recheck only after closure. Never snap to the completed reference.',
        all_terminal='qa/terminal_objects.json',intervals='qa/intervals.npz',raw=f'{tests.name}/kinematics.npz',
        states=f'{tests.name}/native.json',animated=f'{tests.name}/shifted_keys.json',
        action_starts=furniture['actions'],stations=furniture['stations'])
    sky=dict(name=furniture['sky'],angles=furniture['sky_angles'],clock_K=636,
        sun_order=read(take/'registration.json')['day'],lights=furniture['lights'],registration=sha(take/'registration.json'))
    sea=dict(central['sea'],channel='coastal.Channel.update(K)',phase='swell.seconds(K+420) = 1 + (K+420-220)/30',
        waves=12,displacement='z=0.61*base.z+0.57*wave_height+sag',seed_source='v3/swell.py',
        pose='Pad_MorningSea in qa/terminal_objects.json',surface_code='v3/ocean_edge.py',post=guard[136]['sea'])
    # 出力台帳と引渡し自体の相互参照を避ける。軌道と参照元を個別照合する。
    control_files=['handles.json','track.json','shift.json','derivatives.json','transfer.json','continuity.json',
                    'exit_exposure.json','pad.json','intervals.npz','terminal_objects.json','phase.json','poses.json',
                    'lineage.json','trial.json','angles.json','hands.json']
    locations=[qa/k for k in control_files]+[take/'camera.json',take/'reuse.json',take/'settings.json',
        take/'registration.json',take/'entrance.json',take/'fixed04.log',take/'movie.json']
    locations+=[p for p in tests.rglob('*')if p.is_file()]
    trajectory=checksum(BASE,locations)
    checked=read(qa/'validation.json')
    all_sources=[BASE/k for k in checked['sources']if k.endswith(('.py','.cpp','.sh'))]
    all_sources+=list(LOCAL.glob('*.py'))+list(LOCAL.glob('*.sh'))
    all_sources.extend(BASE/k for k in read(take/'ocean03/settings.json')['scripts'])
    code=checksum(BASE,all_sources)
    for path,expected_sha in code.items():
        target=take/'sources'/path
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():shutil.copyfile(BASE/path,target)
        assert sha(target)==expected_sha
        if target.suffix=='.py':ast.parse(target.read_text())
        elif target.suffix=='.sh':subprocess.run(['bash','-n',str(target)],check=True)
    hand_inputs=read(qa/'angles.json')['sources']
    mesh=PREVIOUS.parent/'motion01/land.blend'
    assert sha(mesh)==cfg['source']
    inputs={**cfg['inputs'],**read(take/'ocean03/settings.json')['inputs'],**furniture['inputs'],**hand_inputs,
            **code,str(mesh.relative_to(BASE)):cfg['source']}
    for k,v in {**inputs,**trajectory}.items():assert sha(BASE/k)==v,k
    station=dict(edition='retake_v4',scene=4,next_scene=5,take=take.name,transition='continuous',count=END,
        global_start_index=1416,global_last_index=G-1,global_last_frame=G,
        fps=30,shutter_frames=.5,shutter_position='CENTER',size=cfg['resolution'],pixel_aspect=cfg['pixel'],mp4=mov['mp4'],
        mp4_sha256=sha(take/mov['mp4']),end_png_sha256=sha(take/'frames/0636.png'),decoded_end_sha256=sha(take/'decoded/0635.png'),
        decoded_end_rgb_sha256=dec[-1]['rgb_sha256'],source_sha256=cfg['source'],camera_sha256=sha(take/'camera.json'),
        capture_sha256=sha(qa/'capture.json'),settings_sha256=sha(take/'settings.json'),decode_sha256=sha(qa/'decoded.json'),
        trace_sha256=sha(SURVEY/'trace.json'),trace_source_sha256=sha(LOCAL/'survey04.py'),sampler_sha256=sha(LOCAL.parent/'camera_trace.py'),
        trajectory=trajectory,inputs=inputs,source_root='tools/previs_onecut',frozen_sources='sources',units=before['units'],
        origin_formula=system['pose_rule'],stage_rotation=rotation,stage_origin=system['origin'],stage_velocity=[0.]*3,
        stage_angular_velocity=[0.]*3,stage_scale=system['scale'],stage_scale_per_s=system['derivative_s'],stage=system,
        camera_name=terminal['camera'],path='direct to Cape, no interior after K633',
        projection_max_error=max(max(v['projection_error_rad'])for v in trace['rows']),
        terminal=terminal,samples=edge['samples'],analytic=control['analytic'],one_sided=edge['one_sided'],
        one_sided_error_vs_actual=divergence,last_interval=edge['last_interval'],keyed_intervals=control['pre']['rates'],
        tangent_notes='Use actual at T. terminal and samples have 1/8f centered rates. one_sided uses three samples at h and 2h. See derivatives for near-T convergence. Actual scale is separately differentiated.',
        rail=control['plan'],handles=post['channels'],handle_sha256=control['sha256'],curve='qa/handles.json',
        actual=actual,actual_one_sided=post['rates'],actual_delta=post['delta'],centered={k:terminal[k]for k in actual},
        time=dict(next_f0=(G-1)/30,next_f1=G/30,source_map='K=636+f, old VFX n=97+f',global_map='G=2052+f, PTS=(G-1)/30'),
        grain=dict(before['grain'],last_seed=G,next_seed=G+1,plate_rgba=central['optics']['grain']),
        glare=dict(before['glare'],strength=central['optics']['glare']),color=cfg['view'],look=cfg['look'],
        sea=sea,sky=sky,lights=furniture['lights'],assembly=assembly,environment=[t for t in guard if 'optics'in t],
        layers=dict(night=False,dawn=True,aperture_mask=None,paper_mask=None,ribs=central['ribs'],reveal='K575..633, dawn only from K634'),
        countdown=releases,track='qa/track.json',track_sha256=sha(qa/'track.json'),transfer=delta,
        guard='K620..652, shifted f=-16..16 inclusive. K636=f0 is not repeated in the next film.',
        restore='bridge04.inherit(scene, new_work_folder, approved_final). bridge04.set_time(shot,f). Extend actual camera track and preserve FREE handles.',
        continuity_source='S4 final01 and local K636→f0 transfer including sunlight, paper transition, 38 assembly checkpoints and coast.',
        transition_checked=False)
    assert station['mp4_sha256']==mov['sha256']and station['end_png_sha256']==mov['end_sha256']
    dump(take/'handoff.json',station)
    checked['sources'].update(code)
    checked['files']=checksum(take,[p for p in qa.rglob('*')if p.is_file()and p.name!='validation.json']+locations+
           [take/'handoff.json',take/'camera.json',take/mov['mp4']])
    checked['handoff']=sha(take/'handoff.json')
    checked['code']=len(code)
    checked['probe']=delta['probe']
    checked['trial']=sha(qa/'trial.json')
    checked['equipment']=system['object_count']
    dump(qa/'validation.json',checked)
    print('HANDOFF',checked['handoff'],len(inputs),len(trajectory),len(code),len(checked['files']),sha(qa/'validation.json'),flush=True)
if __name__=='__main__':
    handoff(FINAL,FINAL/sys.argv[1])
