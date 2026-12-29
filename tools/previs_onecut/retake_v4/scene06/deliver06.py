"""次の撮影が同一の月面と支持姿勢から始まるように署名付きで引き渡す。"""
from master06 import *
from bridge06 import verify_master
import ledger06
def recompute(take):
    ref=take/'original';out=take/'relocated'
    assert len(read(ref/'cached.json'))==187
    a=read(ref/'phase.json')
    assert a==read(out/'phase.json')and len(a['poses'])==257
    raw=(out/'phase.json').read_text()
    canonical=raw.replace('"Damped mode 1": -0.0}', '"Damped mode 1": 0.0}')
    assert canonical==(ref/'phase.json').read_text()
    dump(take/'qa/signed_zero.json',dict(key='Damped mode 1',negative=raw.count('"Damped mode 1": -0.0}'),
         input_sha256=sha(out/'phase.json'),normalized_sha256=hashlib.sha256(canonical.encode()).hexdigest(),
         reference_sha256=sha(ref/'phase.json'),equal_numeric=True))
    world=read(ref/'world.json')
    assert world==read(out/'world.json')
    states=a['poses'];assert len(a['discrete'])==33
    for i,r in enumerate(states):
        assert r['relative']==(i-128)/8 and r['G']==r['t']+G0 and len(r['bones'])==65
        assert r['clock']==r['discrete']+G0 and all(z[0]==0 for z in r['gone'])
    cap=capture(out)
    item=cap['shifted/0360.png']
    orig=image(take,360,'frames');moved=image(out,360,'shifted')
    d=pair(orig,moved)
    assert d['luma']['mae']<.1
    sheet(take/'qa/reconstruction.png','同一時刻 G2675　承認候補の末尾、別起動の時刻0、絶対差32倍',
         [('t360',orig),('f0',moved),('32x',diff(orig,moved,32))],3,(562,316))
    ranges0=np.array([r['target']['range_m']for r in states])
    assert np.all(np.diff(ranges0)<0)
    pix=np.array([r['target']['px']for r in states])
    phase=np.arange(-128,129)/8
    plot(take/'qa/approach.png','移植した実レンズと金面の頂点重心　前後16コマ',phase,[
        ('local m',dict(distance=ranges0)),('m/s',dict(approach=-np.gradient(ranges0)*240)),
        ('px',dict(x=pix[:,0],y=pix[:,1])),('mm',dict(lens=[r['camera']['lens_mm']for r in states])),
        ('m',dict(focus=[r['camera']['focus_m']/S for r in states]))],[-.25,0,.25])
    dump(take/'qa/reconstruction.json',dict(render=item,difference=d,hashes=signature(*[folder/name for folder in (ref,out)for name in ('phase.json','world.json')]),
        all_states_equal=True,count=len(states),min_range=abs(np.diff(ranges0)).min()*240,max_range=abs(np.diff(ranges0)).max()*240,
        center=states[128]['target'],exposure=[states[j]['target']for j in [126,128,130]]))
    print('VERIFIED stage',d['luma'],states[128]['target'])
    return world,states[128]
def freeze(take,cfg):
    files=set(SRC6.glob('*.py'))
    for x in [cfg,read(ATM/'front.json'),read(ATM/'screen.json'),read(HIGH/'screen.json'),read(take/'relocated/camera.json')]:
        for k,v in x['sources'].items():assert sha(BASE/k)==v;files.add(BASE/k)
    files.update([SRC6.parent/p for p in ('camera_trace.py','camera_c1.py','movie.py','scene05/bridge05.py','scene04/launch04.py')])
    for m in list(sys.modules.values()):
        p=getattr(m,'__file__',None)
        if p and p.endswith('.py')and Path(p).resolve().is_relative_to(BASE):files.add(Path(p).resolve())
    scripts=signature(*files)
    for k,v in scripts.items():
        dst=take/'sources'/k
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():shutil.copyfile(BASE/k,dst)
        assert sha(dst)==v,k
        if dst.suffix=='.py':compile(dst.read_text(),str(dst),'exec')
    defs=read(HOME/'input.json')
    inputs={**scripts,**cfg['inputs'],**{version(ASSET/k):v for k,v in defs['v3'].items()},
            version(RAW):defs['source'],version(LAST5/'handoff.json'):defs['prior'],version(HOME/'input.json'):sha(HOME/'input.json')}
    for k,v in inputs.items():assert sha(BASE/k)==v,k
    return inputs
def release(take):
    world,center=recompute(take)
    qa=take/'qa';cfg=read(take/'camera.json')
    inputs=freeze(take,cfg)
    seq=read(HOME/'optics720/exit.json')
    rows=[r for r in seq['samples']if -16<=r['relative_frame']<=16]
    assert len(rows)==257 and rows[128]==seq['terminal']
    patch=read(take/'handles.json');post=patch['post']
    actual=post['rates']['left']
    assert actual==post['rates']['right']and not any(post['delta'].values())
    terminal=rows[128]
    assert all(terminal[k]==v for k,v in center['camera'].items())
    assert terminal['global_time_s']==2674/30
    movie_record=read(take/'movie.json');m=movie_record
    assert m['count']==m['unique']==360 and m['size']==[1280,720]
    trace=HOME/'optics720/exit.json'
    controls=read(take/'frames/0360.json')
    shifted=take/'relocated'
    data=['track.json','shift.json','handles.json','camera.json','frames/0360.json','movie.json','reuse.json','approved.json','shoot06.log',
         'qa/decoded.json','qa/cost.json','qa/lineage.json','qa/codec/comparison.json','qa/codec/copy.json','qa/codec/test_only.json','qa/contact.json',
         'qa/boundaries.json','qa/edge.json','qa/entry_exposure.json','qa/exit_exposure.json','qa/capture.json','qa/planet.json','qa/restarted.json',
         'qa/reconstruction.json','qa/film.json','qa/preview.json','original/cached.json','original/phase.json','original/world.json',
         'relocated/phase.json','relocated/world.json','relocated/channels.json','relocated/shifted/0360.png','relocated/qa/capture.json']
    locations=signature(*[take/key for key in data],trace,HOME/'optics720/fixed.json',PRE/'movie.json',STILL/'qa/validation.json')
    delta={s:{k:np.subtract(row[k],actual[k]).tolist()for k in actual}for s,row in seq['one_sided'].items()}
    state=dict(edition='retake_v4',scene=6,next_scene=7,take=take.name,transition='continuous',count=N,
      global_start_index=G0,global_last_index=G0+N-1,global_last_frame=G0+N,fps=30,shutter_frames=.5,shutter_position='CENTER',size=m['size'],
      pixel_aspect=cfg['pixel'],mp4=m['mp4'],mp4_sha256=m['sha256'],end_png_sha256=m['end_sha256'],decoded_end_sha256=sha(take/'decoded/0359.png'),
      decoded_end_rgb_sha256=read(qa/'decoded.json')[-1]['rgb_sha256'],source_sha256=sha(RAW),camera_sha256=sha(take/'camera.json'),
      capture_sha256=m['capture_sha256'],settings_sha256=sha(take/'camera.json'),decode_sha256=m['decode_sha256'],trace_sha256=sha(trace),
      trace_source_sha256=sha(SRC6/'mist_trace06.py'),sampler_sha256=sha(SRC6.parent/'camera_trace.py'),
      trajectory=locations,inputs=inputs,source_root='tools/previs_onecut',frozen_sources='sources',units=read(LAST5/'handoff.json')['units'],
      origin_formula='world = 14.5 * local_m. The same scale multiplies local focus distance. f-number = local_aperture / 14.5.',
      stage=dict(world_from_lunar=world['objects']['Selenographic datum']['world']),stage_origin=[0.]*3,stage_rotation=np.eye(3).tolist(),
      stage_velocity=[0.]*3,stage_angular_velocity=[0.]*3,stage_scale=S,stage_scale_per_s=0.,camera_name=terminal['camera'],path='lunar',
      projection_max_error=max(max(r['projection_error_rad'])for r in rows),terminal=terminal,samples=rows,analytic=patch['analytic'],
      one_sided=seq['one_sided'],one_sided_error_vs_actual=delta,last_interval=seq['last_interval'],keyed_intervals=patch['pre']['rates'],
      handles=post['channels'],handle_sha256=patch['sha256'],curve='handles.json',curve_sha256=sha(take/'handles.json'),actual=actual,
      actual_one_sided=post['rates'],actual_delta=post['delta'],centered={k:terminal[k]for k in actual},
      tangent_notes='Use actual for derivatives. Terminal and samples carry centered differences. Restore the FREE handles at zero.',
      time=dict(next_f0=2674/30,next_f1=2675/30,source_map='t=360+f',global_map='G=2675+f, PTS=(G-1)/30'),
      grain=dict(final=controls['optics']['film'],function='bridge06.film(f,1280,720)',ordinary=420,ordinary_f=60),
      glare=cfg['glare'],color=cfg['view'],look=cfg['look'],lights=world['lighting'],
      lunar=dict(camera=terminal,state=controls['body'],optics=controls['optics'],channels_sha256=sha(shifted/'channels.json'),terminal= center,
          ground=world['ground'],clumps=world['surface'],phase='relocated/phase.json',objects='relocated/world.json',sky=world['env'],
          guard='relocated/channels.json',scale=S,grain_state=world['debris'],sun=world['lighting'],visor_proof=world['proof']),
      track='track.json',track_sha256=sha(take/'track.json'),guard='f=-16..+16 at 1/8 frame. f0 for comparison only.',
      restore='bridge06.verify_master / restore_guard / film. See extension.md.',continuity_source='Scene 6 final01',transition_checked=False)
    dump(take/'handoff.json',state)
    verify_master(take,False)
    print('HANDOFF',sha(take/'handoff.json'),len(inputs),len(locations))
def seal_all(take):
    assert read(take/'reader/report.json')['handoff']==sha(take/'handoff.json')
    verify_master(take,False)
    ledger06.verify(take)
    v=take/'qa/validation.json';d=read(v)
    d.update(handoff=sha(take/'handoff.json'),cost=read(take/'qa/cost.json')['all'],cached=len(read(take/'reuse.json')),reader=sha(take/'reader/report.json'))
    dump(v,d)
    print('SEALED',len(d['files']),sha(v))
if __name__=='__main__':
    (release if sys.argv[2]=='publish'else seal_all)(HOME/sys.argv[1])

