"""本番01の未変更755枚の来歴を保持して、終端だけを交換する。"""
from replay import *
from score import capture
import shutil,movie

BASE=OUT/'final01'
TAKE=OUT/'final02'


def copy_checked(src,p,h):
    assert digest(src)==h
    if not p.exists():shutil.copyfile(src,p)
    assert digest(p)==h


def audit(folder,count):
    assert folder==TAKE and count==756
    qa=folder/'qa'
    validation=read(BASE/'qa/validation.json')
    review=read(HERE/'review.json')['finals'][0]
    assert digest(BASE/'qa/validation.json')==review['validation_sha256']
    for key,sha in validation['hashes'].items():assert digest(HOME/key)==sha,key
    prior=read(BASE/'qa/capture.json')
    assert digest(BASE/'qa/capture.json')==review['capture_sha256']
    for item in prior['logs'].values():assert digest(HOME/item['file'])==item['sha']
    settings=read(BASE/'settings.json')
    for name in [HERE/'patch_run.py',HERE/'patch_frame.py',HERE.parent/'camera_c1.py',HERE/'continuity.py']:
        settings['scripts'][str(name.relative_to(HOME))]=digest(name)
    for k,v in settings['scripts'].items():assert digest(HOME/k)==v,k
    for k in ['camera.json','actors.log','continuity.log','qa/actors.json','qa/continuity.json']:
        copy_checked(BASE/k,folder/k,validation['hashes'][str((BASE/k).relative_to(HOME))])
    handles=read(qa/'handles.json')
    assert handles['source']==digest(HERE/'patch_frame.py') and handles['module_sha']==digest(HERE.parent/'camera_c1.py')
    assert handles['sha256']==read(folder/'test.json')['sha256']
    assert not any(handles['post']['delta'].values()) and not any(handles['shift']['max_eval_error'].values())
    assert handles['shift']['measured']['rates']==handles['post']['rates']
    assert handles['exposure_ev_range']==[0.,0.]
    settings.update(parent=BASE.name,parent_approval=review['validation_sha256'],parent_capture=review['capture_sha256'],
           parent_settings=digest(BASE/'settings.json'),handle_record=digest(qa/'handles.json'),
           interpolation='F755.875..756.125 camera only, two Bezier spans',changed_exposures=[756])
    save(folder/'settings.json',settings)
    shots=capture(folder)
    assert sorted([r['frame']for r in shots['frames']])==[754,755,756]
    log=(folder/'cycles.log').read_text()
    assert log.count('CHECKED False False GPU OPENIMAGEDENOISE True')==1
    part=log.split('BEGIN_FRAME ')[1:]
    assert len(part)==3
    evidence={}
    for r in shots['frames']:
        n=r['frame']
        rec=read(folder/r['group']/f'{n:04}.json')
        before=read(BASE/f'frames/{n:04}.json')
        assert rec['handles']==settings['handle_record']
        assert rec['reference']==settings['parent_settings']
        for k in ['samples','min_samples','threshold','camera','lighting','field_block','visible','culled','layer_counts','persistent','light_tree','motion_blur','oidn_gpu']:
            assert rec[k]==before[k],(n,k)
        verify=part[n-754]
        assert int(verify.splitlines()[0])==n
        for label in ('Denoising on:','Path tracing on:','Type: OpenImageDenoise'):assert label in verify
        assert 'Rendered 32 samples in' in verify
        ref=captured(BASE,n,False)
        fresh=image(folder/r['group'],n)
        diff=abs(luma(ref)-luma(fresh))
        evidence[n]=dict(comparison=before['sha256'],old_seconds=before['seconds'],actual=r,
            mae=float(diff.mean()),p95=float(np.quantile(diff,.95)),maximum=float(diff.max()))
        if n<756:assert diff.mean()<.25
    frames=[]
    for r in prior['frames'][:755]:
        n=r['frame']
        assert (n+.25)<755.875
        for ext,key in [('json','metadata_sha256'),('png','sha256')]:
            p=BASE/f'frames/{n:04}.{ext}'
            copy_checked(p,folder/'frames'/p.name,r[key])
        r.update(inherited_take=BASE.name,prior_task_seconds=r['task_seconds'],task_seconds=0.)
        frames.append(r)
    last=read(folder/'frames/0756.json')
    last.update(log_source=str((folder/'cycles.log').relative_to(HOME)),log_line=evidence[756]['actual']['metal_log_line'],
        settings_hash=digest(folder/'settings.json'),metadata_sha256=digest(folder/'frames/0756.json'),task_seconds=last['seconds'])
    lines=log.splitlines()
    last['gpu']={k:next(i for i in range(last['log_line']-1,0,-1) if phrase in lines[i-1])for k,phrase in [('path','Path tracing on:'),('denoise','Denoising on:'),('oidn','Type: OpenImageDenoise')]}
    last['gpu'].update(samples=32,log_line=last['log_line'],cycles_s=float(re.findall(r'Total render time: ([\d.]+)',part[-1])[-1]))
    frames.append(last)
    assert len({r['sha256']for r in frames})==len(list((folder/'frames').glob('*.png')))==END
    assert last['sha256']!=prior['frames'][-1]['sha256']
    logs=prior['logs']
    logs[folder.name]=dict(file=last['log_source'],sha=digest(folder/'cycles.log'))
    save(qa/'capture.json',dict(settings=digest(folder/'settings.json'),log=digest(folder/'cycles.log'),camera=digest(folder/'camera.json'),
         frame_count=count,area_count=0,frames=frames,logs=logs,controls=shots,base=digest(BASE/'qa/capture.json')))
    def cost(rows):
        a=np.array([r['seconds']for r in rows])
        return dict(count=len(a),sum=a.sum(),mean=a.mean(),p95=np.quantile(a,.95),maximum=a.max())
    times={name:cost([r for r in frames if r['origin']==name])for name in ('still06','final01','final02')}
    times.update(all=cost(frames),controls=cost([r for r in shots['frames']if r['group']=='spot']))
    save(qa/'devices.json',dict(times=times,comparison=evidence,base=logs,
        data=[dict(frame=r['frame'],origin=r['origin'],log=r['log_source'],sha256=r['sha256'],gpu=r['gpu'])for r in frames]))
    print('CACHE',evidence,times,flush=True)
    return settings,frames


if __name__=='__main__':
    original=movie.audit
    try:
        movie.audit=audit
        movie.encode(TAKE,756)
    finally:movie.audit=original
