"""S5本番の移動光路と別の月面測光を、再現できる個別の状態として渡す。"""
from audit_final05 import *
from bridge05 import verify_master,combine
import shutil
def checksum(base,files):return {str(p.relative_to(base)):sha(p)for p in sorted(set(files))}
def compare_lightpaths(take):
    proof=take/'proof'
    qa=take/'qa'
    folder=take/'clamp'
    assert sha(folder/'guard.json')==sha(LAB/'guard.json')==sha(proof/'guard.json')
    evidence=collect(folder)
    assert list(evidence)==['isolated/0263.png']
    specimen=read(folder/'isolated/0263.json')
    master=read(take/'frames/0263.json')
    assert specimen['state']['front']==master['vfx']['front']
    assert all(master[k]==v for k,v in specimen['settings'].items())
    primary=read(LAB/'primary_b/0263.json')
    assert specimen['state']['components']==primary['state']['components']
    for p in (specimen,primary):
        for key,h in p['sources'].items():assert sha(BASE/key)==h
    signed=read(proof/'transfer.json')
    assert signed['code']==sha(SRC/'transfer_test05.py')and signed['bridge']==sha(SRC/'bridge05.py')
    assert len(signed['rows'])==40
    for r in signed['rows']:
        assert r['reference']==sha(LAB/f"survey_b/{r['f']:04}.json")
        if r['t']<=0:assert read(take/f"frames/{r['f']:04}.json")['film']['grain']==r['hash']
    with np.load(folder/'isolated/0263.npz')as a,np.load(LAB/'primary_b/0263.npz')as b:
        linear={}
        for k in ['F','combined']:
            d=a[k][:,:,:3]-b[k][:,:,:3]
            linear[k]=dict(abs_mean=np.abs(d).mean(),abs_peak=np.abs(d).max(),bias=d.mean(),quantiles=np.percentile(np.abs(d),[50,95,99,99.99]).tolist())
    integrals=read(LAB/'qa/integral.json')
    tests=integrals['primary']
    path=LAB/'qa/primary_beer/0263.npz'
    assert sha(path)==tests['output']
    with np.load(path)as data:
        x=combine(data['F'],data['T'],data['L'])
        assert np.array_equal(data['result'],x)
        assert not tests['exceeds'] and np.max(data['T'])==tests['world']['maximum']
    A=image(take,263);B=image(folder,263,'isolated');C=image(LAB,263,'primary_b')
    D=image(STILL,263,'masked');E=image(take,263,'restart');M=decoded(take,263)
    results=dict(exposure=specimen['settings'],source=evidence,log=sha(folder/'proof_clamp05.log'),transfer=sha(proof/'transfer.json'),
        master_isolated=pair(A,B),master_fixed=pair(A,C),masked_isolated=pair(D,B),isolated_fixed=pair(B,C),
        master_masked=pair(A,D),repeat=pair(A,E),encoded=pair(A,M),linear_isolated_minus_fixed=linear,
        analytic=tests,guard=integrals['coverage'],same_ray=read(LAB/'qa/flux.json')['primary'],
        moving=sha(LAB/'guard.json'),fixed=sha(LAB/'lunar.json'),clamp_state=sha(folder/'isolated/0263.json'))
    sheet(qa/'lightpaths.png','G2315の同じ時刻　上限32と直接光クランプ13、右下だけは測光用の固定32・クランプなし',[
        ('f263 master',A),('repeat',E),('movie',M),('masked pad',D),('t0 isolated',B),('t0 fixed',C)],3,(625,352))
    sheet(qa/'lightpaths_diff.png','上は本線、別光路、測光用　下は各画像間の絶対差16倍',[
        ('f263',A),('t0 isolated',B),('t0 fixed',C),('master to isolated',delta(A,B,16)),('isolated to fixed',delta(B,C,16)),('master to fixed',delta(A,C,16))],3,(625,352))
    dump(qa/'lightpaths.json',results)
    print('LIGHTPATHS',[(k,round(v['luma']['mae'],5))for k,v in results.items()if isinstance(v,dict)and 'luma'in v],flush=True)
    return results
def origin(take):
    qa=take/'qa';center=read(MEASURE/'edges.json')['263'];terminal=center['terminal']
    guard=read(LAB/'guard.json')
    assert len(guard['rows'])==257 and len(center['samples'])==255
    patch=read(take/'outgoing.json');post=patch['post']
    assert all(terminal[k]==v for k,v in patch['terminal'].items())
    assert not any(post['delta'].values()) and post['rates']['left']==post['rates']['right']==guard['rates']['right']
    assert guard['rates']==post['rates'] and guard['source']==sha(take/'track.json') and guard['handles']==sha(take/'outgoing.json')
    assert all(r['frame']==END+r['relative_frame'] and r['global_time_s']==(2314+r['relative_frame'])/30 for r in center['samples'])
    assert {262,262.75,263,263.25} <=set(r['frame']for r in center['samples'])
    actual=post['rates']['left']
    errors={tag:{key:float(np.linalg.norm(np.atleast_1d(np.subtract(row[key],v))))for key,v in actual.items()}for tag,row in center['one_sided'].items()}
    for i,r in enumerate(guard['rows']):
        t=(i-128)/8
        ref=T[END+t]
        assert t==r['frame']
        for k in ('camera_world','position_m','rotation_quaternion_wxyz','projection','fov_x_rad','fov_y_rad','focus_m','fstop','clip_m','lens_mm','exposure_ev','global_time_s'):
            assert r[k]==ref[k],(k,t)
    clean=[T[END+i/8] for i in range(-128,129)]
    assert all(r['pad']==terminal['pad']for r in clean)
    seal(take/'camera.json',dict(rows=list(T.values()),edges=read(MEASURE/'edges.json'),patch=patch['sha256']))
    for key in ('handles','track','shift'):
        p=take/('outgoing.json'if key=='handles'else key+'.json')
        target=qa/(key+'.json')
        if not target.exists():shutil.copyfile(p,target)
        assert sha(p)==sha(target)
    return center,post,patch,actual,errors
def freeze(take,qa):
    signed=read(qa/'validation.json')
    code=dict(signed['sources'])
    code.update(read(STILL/'qa/references.json'))
    code.update(checksum(BASE,[p for p in SRC.glob('*.py')]+list(SRC.glob('*.sh'))))
    code.update(read(take/'launch_source.json')['scripts'])
    code.update(read(LAB/'lunar.json')['inputs'])
    code.update(read(take/'settings.json')['scripts'])
    code.update(read(take/'ocean03/settings.json')['scripts'])
    code.update(checksum(BASE,[LOCAL/'launch04.py',LOCAL/'gallery04.py',SRC.parent/'scene03/bridge03.py',V3/'render.py']))
    scripts={p:v for p,v in code.items()if Path(p).suffix in ['.py','.cpp','.sh','.swift']}
    for path,value in scripts.items():
        target=take/'sources'/path
        target.parent.mkdir(exist_ok=True,parents=True)
        if not target.exists():shutil.copyfile(BASE/path,target)
        assert sha(target)==sha(BASE/path)==value,path
        if target.suffix=='.py':ast.parse(target.read_text())
        if target.suffix=='.sh':subprocess.run(['bash','-n',str(target)],check=True)
    input_data=read(HERE/'input.json')
    inputs={**scripts,**input_data['sources'],**read(take/'settings.json')['inputs'],**read(take/'ocean03/settings.json')['inputs'],
            str(LAND.relative_to(BASE)):sha(LAND),str((HERE/'input.json').relative_to(BASE)):sha(HERE/'input.json')}
    for r in input_data['volumes']:
        inputs[r['path']]=r['record']['sha256']
        inputs[str(Path(r['path']).with_suffix('.json'))]=r['meta_sha']
    for k,v in {**inputs,**input_data['files']}.items():assert sha(BASE/k)==v,k
    return scripts,inputs
def handoff(take):
    qa=take/'qa'
    mov=read(take/'movie.json')
    decoded_last=read(qa/'decoded.json')[-1]
    assert mov['unique']==mov['count']==263 and mov['size']==[1280,720]and mov['fps']==30
    assert read(qa/'results.json')['upper_skin_below_4']
    assert mov['sha256']==sha(take/mov['mp4']) and mov['end_sha256']==sha(take/'frames/0263.png') and decoded_last['png']==sha(take/'decoded/0262.png')
    assert sha(qa/'capture.json')==mov['capture_sha256'] and sha(qa/'decoded.json')==mov['decode_sha256']
    center,post,patch,actual,errors=origin(take)
    optics=compare_lightpaths(take)
    scripts,inputs=freeze(take,qa)
    end=center['terminal'];master=read(take/'frames/0263.json')
    components=read(LAB/'primary_b/0263.json')['state']
    moon=read(LAB/'lunar.json')
    assert moon['max_mm']==moon['max_px']==0 and len(moon['matches'])==261
    assert moon['camera']['global_time_s']==end['global_time_s']
    assert read(qa/'poses.json')['max_error']['projection']==0
    records=[take/k for k in ['final05.log','cache01.json','approved.json','registration.json','launch_order.json','entrance.json','entry_source.json',
             'launch_source.json','keys.json','settings.json','incoming.json','approach.json','outgoing.json','track.json','shift.json','camera.json','movie.json','frames/0263.json']]
    records.extend(qa/name for name in ['capture.json','control.json','decoded.json','handles.json','track.json','poses.json','lightpaths.json','boundaries.json','exit_exposure.json','film.json','results.json','trial.json','panel.json'])
    records.extend(take/'proof'/k for k in ['transfer_test05.log','transfer.json','guard.json'])
    records.extend(p for p in (take/'clamp').rglob('*')if p.is_file())
    records.extend([MEASURE/'trace.json',MEASURE/'edges.json',MEASURE/'track.json',MEASURE/'outgoing.json',LAB/'guard.json',LAB/'lunar.json',LAST/'handoff.json',
       LAB/'qa/flux.json',LAB/'qa/integral.json',LAB/'qa/primary_beer/0263.npz',LAB/'qa/primary.json',LAB/'qa/survey.json',STILL/'post_visibility.json',
       LAB/'primary_b/0263.json',LAB/'primary_b/0263.png',LAB/'primary_b/0263.npz',LAB/'qa/capture.json',STILL/'qa/capture.json'])
    records.extend(LAB/f'survey_b/{t+END:04}.json'for t in range(-16,17))
    records.extend(STILL/k for k in read(take/'cache01.json')['logs'])
    locations=checksum(BASE,records)
    transform=end['pad']
    light=master['vfx']['front']
    state=dict(edition='retake_v4',scene=5,next_scene=6,take=take.name,transition='continuous',count=263,
        global_start_index=2052,global_last_index=2314,global_last_frame=2315,fps=30,shutter_frames=.5,shutter_position='CENTER',
        size=[1280,720],pixel_aspect=[1.,1.],mp4=mov['mp4'],mp4_sha256=mov['sha256'],end_png_sha256=mov['end_sha256'],
        decoded_end_sha256=decoded_last['png'],decoded_end_rgb_sha256=decoded_last['rgb_sha256'],source_sha256=sha(LAND),
        camera_sha256=sha(take/'camera.json'),capture_sha256=mov['capture_sha256'],settings_sha256=sha(take/'settings.json'),decode_sha256=mov['decode_sha256'],
        trace_sha256=sha(MEASURE/'trace.json'),trace_source_sha256=sha(SRC/'inspect05.py'),sampler_sha256=sha(SRC.parent/'camera_trace.py'),
        trajectory=locations,inputs=inputs,source_root='tools/previs_onecut',frozen_sources='sources',units=read(LAST/'handoff.json')['units'],
        origin_formula='world_from_pad @ (x,y,z,1). Smoke anchor is fixed in world; do not parent to camera.',stage=dict(world_from_pad=transform),
        stage_origin=np.array(transform)[:3,3].tolist(),stage_rotation=np.array(transform)[:3,:3].tolist(),stage_velocity=[0.]*3,stage_angular_velocity=[0.]*3,
        stage_scale=1.,stage_scale_per_s=0.,camera_name=end['camera'],path='smoke',projection_max_error=max(max(r['projection_error_rad'])for r in T.values()),
        terminal=end,samples=center['samples'],analytic=patch['analytic'],one_sided=center['one_sided'],one_sided_error_vs_actual=errors,
        last_interval=center['last_interval'],keyed_intervals=patch['pre']['rates'],handles=post['channels'],handle_sha256=patch['sha256'],
        curve='qa/handles.json',actual=actual,actual_one_sided=post['rates'],actual_delta=post['delta'],centered={k:end[k]for k in actual},
        tangent_notes='Use actual (left and right exact). terminal and samples use 1/8 frame centered differences. Preserve FREE handles.',
        time=dict(next_f0=2314/30,next_f1=2315/30,source_map='t=f-263, n=t+360, K=899+t',global_map='G=2315+t, PTS=(G-1)/30'),
        grain=dict(master['vfx']['film'],next_seed=2316,function='smoke05.grain(G,w,h)'),glare=master['film']['glare'],color='AgX',look=end['look'],
        lights=master['lights'],sea=master['sea'],layers=master['layers'],lunar=dict(moon,role='fixed photometry only',contact_verified=False,
               hold='before first visible exposure through end of first contact exposure, then depart with zero tangent'),
        smoke=dict(camera=end,front=light,anchor=components['anchor'],components=components['components'],evaluated=master['evaluated'],
           guard_sha256=sha(LAB/'guard.json'),relative_guard='proof/guard.json',phase='proof/transfer.json',clamp=master['clamp'],samples=master['samples'],
           minimum=master['minimum'],threshold=master['threshold'],volume=master['volume'],bounces=master['bounces'],optical='qa/lightpaths.json',
           linear='F+T*L, scene-linear before film and AgX. T is RGB, separate background contribution only.',
           measurement=str((LAB/'qa/primary_beer/0263.npz').relative_to(BASE)),transmission_peak=optics['analytic']['world']['maximum'],
           lunar_contribution_peak=optics['analytic']['contribution']['maximum'],site_masked=False),
        track='qa/track.json',track_sha256=sha(qa/'track.json'),guard='t=-16..16, 1/8f, excludes enrolment of t=0 in the next film',
        restore='bridge05.verify_master; bridge05.restore_guard; bridge05.front/step. See extension.md.',
        continuity_source='Scene 5 final01 and transferred isolated smoke. Lunar set fixed for photometry only.',transition_checked=False)
    dump(take/'handoff.json',state)
    verify_master(take,approved=False)
    doc=read(qa/'validation.json')
    doc['sources'].update(scripts)
    doc.update(handoff=sha(take/'handoff.json'),trial=sha(qa/'trial.json'),smoke=sha(qa/'lightpaths.json'))
    doc['files']=checksum(take,[p for p in take.rglob('*') if p.is_file()and p not in (qa/'validation.json',take/'pack.txt')])
    dump(qa/'validation.json',doc)
    print('HANDOFF',doc['handoff'],len(inputs),len(locations),len(scripts),len(doc['files']),flush=True)
if __name__=='__main__':handoff(TAKE)
