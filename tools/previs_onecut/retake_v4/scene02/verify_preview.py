"""Scene 2 動画QA。承認済み静止ゲートと試写の露光・画角・照明・演技時刻を突合する。"""
from replay import *
from score import capture,norm
from evidence import match_cut


def verify_match(folder,shared):
    outgoing=read(S1/'handoff.json')
    assert digest(S1/'handoff.json')==read(folder/'settings.json')['entry']
    earlier=outgoing['terminal']
    trace=read(shared/'match.json')
    assert trace['previous_sha256']==digest(S1/'handoff.json')
    assert trace['sample_png_sha256']==digest(shared/'keys/0000.png')
    assert trace['sampler_sha256']==digest(HERE/'prologue.py')
    assert digest(S1/'frames/0360.png')==outgoing['end_png_sha256']
    logs=capture(shared)
    assert [r['frame']for r in logs['frames']]==[0,34,35,36,37,38,55,56,57,58]
    qa=folder/'qa'
    zero=qa/'shared'
    zero.mkdir(exist_ok=True)
    montage(zero/'title.png','検査専用の露光 ／ F35.5付近の誤移動とタイトル後の再始動。',[(f'F{r["frame"]}',image(shared/'keys',r['frame'])) for r in logs['frames']],576,324,2)
    match_cut(zero,np.asarray(image(S1/'frames',360),float),np.asarray(image(shared/'keys',0),float))
    terminal=trace['terminal']
    approved={r['frame']:r for r in read(folder/'camera.json')['rows']}
    for item in logs['frames']:
        f=item['frame']
        actual=read(shared/f'keys/{f:04}.json')['camera']
        for k in ['camera_world','lens_mm','focus_m','fstop','exposure_ev','projection']:
            assert terminal[k]==approved[0][k],k
            assert actual[k]==approved[f][k],(f,k)
    contrast={}
    for frame in (0,1):
        now=next(r for r in trace['samples']if r['frame']==frame)
        change={}
        for k in ('camera_world','projection','lens_mm','focus_m','fstop','exposure_ev','sun_direction',
                  'mars_center_px','mars_diameter_px','title_bounds_px','title_alpha','terminator_px'):
            a,b=np.array(earlier[k]),np.array(now[k])
            if a.shape==b.shape:change[k]=float(np.max(abs(a-b)))
            elif k=='terminator_px':
                distance=norm(a[:,None,:]-b[None,:,:])
                change[k]=max(distance.min(axis=0).max(),distance.min(axis=1).max())
            else:raise ValueError(k)
        contrast[frame]=change
    save(zero/'timing.json',dict(source=str(shared.relative_to(HOME)),match=digest(shared/'match.json'),capture=logs,delta_max=contrast,
         physical_reference=earlier['global_time_s'],shared=terminal['global_time_s'],first=approved[1]['global_time_s']))
    print('SHARED',contrast,flush=True)


def audit(folder):
    qa=folder/'qa'
    movie=read(folder/'movie.json')
    capture_file=qa/'capture.json'
    decoded=qa/'decoded.json'
    settings=read(folder/'settings.json')
    logs=read(capture_file)
    approved=folder.parent/settings['approved_take']
    reference=read(folder/'camera.json')
    assert settings['approval']==digest(approved/'qa/validation.json')
    assert digest(approved/'settings.json')==read(approved/'qa/validation.json')['files'][str((approved/'settings.json').relative_to(HOME))]
    for key in ('camera.json','settings.json','cycles.log'):
        assert digest(folder/key)==logs[{'camera.json':'camera','settings.json':'settings','cycles.log':'log'}[key]]
    assert digest(folder/'camera.json')==digest(approved/'camera.json')==settings['camera_reference_sha256']
    assert settings['source']==digest(MOTION/'stage.blend')
    assert digest(capture_file)==movie['capture_sha256']
    assert digest(decoded)==movie['decode_sha256']
    assert digest(folder/movie['mp4'])==movie['sha256']
    assert len(read(decoded))==logs['frame_count']==movie['count']==movie['unique']==END
    assert movie['duration_s']==END/30 and movie['pts_contiguous']
    poses={r['frame']:r for r in reference['rows']}
    fields=['camera_world','lens_mm','focus_m','fstop','exposure_ev','fps','shutter_frames','shutter_position','global_time_s','view_transform','look']
    aggregate={}
    visible=[]
    count=len(logs['frames'])
    assert count==END and len(set(r['sha256']for r in logs['frames']))==END
    for n,row in enumerate(logs['frames'],1):
        pose=row['camera']
        assert n==row['frame']==pose['frame']
        assert pose['shutter_frames']==.5 and pose['fps']==30 and pose['view_transform']=='AgX' and pose['shutter_position']=='CENTER'
        assert row['samples']==settings['samples']==20 and row['min_samples']==8 and row['threshold']==float(np.float32(.031))
        assert not row['light_tree'] and not row['persistent'] and row['oidn_gpu'] and row['motion_blur']
        assert pose['pixel_aspect']==settings['pixel_aspect']
        assert abs(pose['global_time_s']-(359+n)/30)<1.e-7
        for k in fields:assert pose[k]==poses[n][k],(n,k)
        for k in ('projection','fov_x_rad','fov_y_rad'):
            error=float(np.max(abs(np.subtract(pose[k],poses[n][k]))))
            aggregate[k]=max(aggregate.get(k,0),error)
            assert error<2.e-5,(n,k,error)
        if n in (1,246,249,250,251,292,306,354,421,490,541,551,590,620,661,665,694,720,723,741,756):
            visible.append(dict(frame=n,added=row['visible'],removed=row['culled'],layers=row['layer_counts']))
    assert reference['tripod_samples']==77 and reference['tripod_max_change']==0
    prior_motion=read(approved/'qa/motion.json')
    assert prior_motion['tripod']==[77,0.0] and prior_motion['cast']['release_f']==720
    assert max(prior_motion['intersections'].values())==0
    visual=read(qa/'playback.json')
    assert visual['previous_sha256']==digest(OLD.with_suffix('.mp4'))
    for name,item in visual['videos'].items():assert digest(qa/(name+'.mp4'))==item['sha256']
    assert digest(qa/'edge.mp4')==read(qa/'edge_movie.json')['sha256']
    assert read(qa/'edge_movie.json')['frames']==30
    full=read(qa/'light_source_1_756.json')['samples']
    stream=read(qa/'light_decoded_1_756.json')['samples']
    assert len(full)==len(stream)==END
    for p,q,row in zip(full,stream,read(decoded)):
        assert p['f']==q['f']==row['frame']
        assert abs(p['mean']-row['src_mean'])<.0003 and abs(q['mean']-row['mean'])<.0003
    assert settings['blender']=='5.3.1' and settings['denoiser']=='OPENIMAGEDENOISE'
    assert settings['checked_at_start']==dict(light_tree=False,persistent=False,gpu='GPU',oidn_gpu=True,active=True)
    assert not settings['light_tree'] and not settings['persistent'] and settings['size']==[854,480]
    assert read(qa/'edge_calibration.json')['head_count']==15
    assert read(qa/'edge_calibration.json')['source']==str(previous(folder).relative_to(HOME))
    assert read(qa/'edge_movie.json')['sar']=='1280/1281'
    for key,h in read(qa/'phase_files.json').items():assert digest(HOME/key)==h
    assert read(qa/'timed.json')['unique']==END
    assert len(read(qa/'light_motion.json')['checks'])==END
    assert len(read(qa/'actors.json')['rows'])==197
    assert len(read(qa/'image_review.json')['stills'])==188
    files=[folder/k for k in ('movie.json','settings.json','camera.json','cycles.log',movie['mp4'])]
    files.extend(approved/k for k in ['qa/validation.json','qa/motion.json','camera.json','hands.json','near.json','clearance.json','ballistic.json'])
    files.extend([S1/'handoff.json',S1/'movie.json'])
    files.extend([p for p in qa.rglob('*') if p.is_file() and p.suffix in ('.json','.png','.md','.mp4','.framemd5') and p.name!='validation.json'])
    files.extend([HERE/k for k in ['series.py','sequence_run.py','rushes.py','comparison.py','replay.py','verify_preview.py','match_run.py','prologue.py']])
    files.extend([previous(folder)/k for k in ('movie.json','camera.json','qa/capture.json','qa/decoded.json')])
    files.extend([approved/'lamps.npz',HERE.parent/'movie.py',folder/'actors.log'])
    files.extend(HERE/k for k in ['actors_check.py','preview_checks.py','preview02.sh','phase_screen.py','score.py','sheets.py','illumination.py','light_motion.py'])
    import shutil
    for k in settings['scripts']:files.append(HOME/k)
    for script in set(files):
        if script.suffix not in ('.py','.sh'):continue
        saved=folder/'sources'/script.relative_to(HOME)
        saved.parent.mkdir(parents=True,exist_ok=True)
        if not saved.exists():shutil.copyfile(script,saved)
        assert digest(saved)==digest(script)
        files.append(saved)
    index={str(p.relative_to(HOME)):digest(p)for p in sorted(files)}
    save(qa/'validation.json',dict(hashes=index,settings=digest(folder/'settings.json'),movie=movie,static=settings['approval'],
         optics_error=aggregate,device='Apple M5 Pro Metal / GPU OpenImageDenoise',tripod=[77,0],culling=visible,
         evaluated=fields,elapsed_seconds=sum(r['seconds']for r in logs['frames'])))
    print('VERIFIED',count,'indexed',len(index),'seconds',movie['seconds_per_frame'],'error',aggregate,flush=True)


if __name__=='__main__':
    folder=OUT/sys.argv[1]
    verify_match(folder,OUT/sys.argv[2])
    audit(folder)
