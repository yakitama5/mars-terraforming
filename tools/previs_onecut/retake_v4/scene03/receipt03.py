"""承認済み静止の本線だけを照合し、入出力の原記録を変更せず採録する。"""
from source03 import *
import shutil,re,sys

APPROVED=CACHE/'still01d'
TRIAL=CACHE/'preview01'
DEST=CACHE/'final01'
CHECK=CACHE/'final01_test'
COUNT=300

def process(log,root,accept):
    setup=sha(root/'settings.json')
    blocks=log.read_text().split('BEGIN_FRAME ')[1:]
    shots=[]
    for n,block in enumerate(blocks):
        part=block.splitlines()
        group,f=part[0].split()
        f=int(f)
        if group not in accept:continue
        token=f'SHOT {group} {f} '
        if token not in block:continue
        bitmap=root/group/f'{f:04}.png'
        metadata=bitmap.with_suffix('.json')
        data=read(metadata)
        assert data['settings']==setup and data['sha256']==sha(bitmap)
        assert data['frame']==f and data['global_frame']==1116+f==data['grain']
        assert not data['persistent'] and not data['light_tree'] and data['oidn_gpu'] and data['device']=='GPU'
        assert data['denoiser']=='OPENIMAGEDENOISE' and data['samples']==32 and data['min_samples']==8 and abs(data['threshold']-.031)<1e-6
        assert data['camera']['shutter_frames']==.5 and data['camera']['shutter_position']=='CENTER'
        assert abs(data['seconds']-float(block.split(token)[1].split()[0]))<.00051
        flags={}
        rendering=block.split(token)[0]
        for k in ('Path tracing on:','Denoising on:','Type: OpenImageDenoise'):
            lines=[s.split('|')[-1].strip()for s in rendering.splitlines()if k in s]
            assert lines and (k.startswith('Type:')or all('Apple M5 Pro' in s and '(Metal)'in s for s in lines))
            flags[k]=lines[0]
        peak=max(int(s.replace(',',''))for s in re.findall(r'Peak: ([\d,]+)',rendering))
        shots.append(dict(group=group,f=f,sha256=sha(bitmap),metadata_sha=sha(metadata),G=f+1116,flags=flags,seconds=data['seconds'],
               peak_bytes=peak,settings=setup,source=str(root.relative_to(BASE)),log=str(log.relative_to(BASE)),block=n+1))
    assert len(shots)==len({(s['group'],s['f']) for s in shots})
    return shots

def proof():
    reviews=read(LOCAL/'review.json')
    still=reviews['stills'][-1]
    trial=reviews['previews'][-1]
    for review,folder in [(still,APPROVED),(trial,TRIAL)]:
        assert review['verdict']=='PASS' and review['cuts']==['PASS']*3 and review['take']==folder.name
        for key,path in [('capture',folder/'qa/capture.json'),('settings',folder/'settings.json'),('shared',folder/'shared.json'),
                         ('prior',PAST/'handoff.json'),('controls',CACHE/'survey01/controls.json')]:
            assert review[key+'_sha256']==sha(path),key
    assert sha(TRIAL/'qa/validation.json')==trial['validation_sha256']
    assert sha(TRIAL/read(TRIAL/'movie.json')['mp4'])==trial['mp4_sha256']
    assert sha(APPROVED/'qa/manifest.json')==still['manifest_sha256']
    cfg=read(APPROVED/'settings.json')
    assert cfg['resolution']==[1280,720] and cfg['fps']==30 and cfg['shutter']==.5 and cfg['center']=='CENTER'
    assert cfg['blender']=='5.3.1' and cfg['view']=='AgX' and cfg['pixel']==[1,1] and not cfg['preview']
    assert not cfg['persistent'] and cfg['oidn_gpu'] and not cfg['light_tree'] and cfg['device']=='GPU'
    for k,v in (cfg['scripts']|cfg['inputs']).items():assert sha(BASE/k)==v,k
    cap=read(APPROVED/'qa/capture.json')
    assert cap['log']==sha(APPROVED/'still03.log')
    old={r['f']:r for r in cap['records']if r['group']=='frames'}
    logs=process(APPROVED/'still03.log',APPROVED,['frames'])
    assert len(logs)==len(old)==91
    for item in logs:
        assert all(v==item[k]for k,v in old[item['f']].items())
    return [r for r in logs if r['f']>0]

def copy_once(p,q):
    if not q.exists():
        temp=q.with_suffix(q.suffix+'.incoming')
        shutil.copyfile(p,temp)
        assert sha(temp)==sha(p)
        temp.replace(q)
    assert sha(p)==sha(q)
def reuse():
    records=proof()
    directory=DEST/'frames'
    directory.mkdir(parents=True,exist_ok=True)
    copy_once(APPROVED/'settings.json',DEST/'settings.json')
    for r in records:
        for ext in ['png','json']:
            fname=f"{r['f']:04}.{ext}"
            copy_once(APPROVED/'frames'/fname,directory/fname)
    detail=dict(input=sha(APPROVED/'settings.json'),review_still=sha(APPROVED/'qa/manifest.json'),review_trial=sha(TRIAL/'qa/validation.json'),
        log=sha(APPROVED/'still03.log'),records=records)
    entry=DEST/'receipt.json'
    if entry.exists():assert read(entry)==detail
    else:dump(entry,detail)
    print('COPY',len(records),sum(r['seconds']for r in records),flush=True)

def snapshot(end):
    rows=[]
    for f in range(end+1):
        p=DEST/('frames' if f else 'zero')/f'{f:04}.png'
        data=p.with_suffix('.json')
        assert sha(p)==read(data)['sha256'] and read(data)['settings']==sha(DEST/'settings.json')
        rows.append(dict(f=f,image=sha(p),metadata=sha(data),time=p.stat().st_mtime_ns,meta_time=data.stat().st_mtime_ns))
    a=DEST/'resume.json'
    if end==31 and not a.exists():
        dump(a,dict(rows=rows,log_prefix=(DEST/'still03.log').stat().st_size,log_hash=sha(DEST/'still03.log')))
    prior=read(a)
    assert prior['rows']==rows[:32]
    with (DEST/'still03.log').open('rb')as f:
        assert hashlib.sha256(f.read(prior['log_prefix'])).hexdigest()==prior['log_hash']
    print('SAVED',end,'RETAINED',len(prior['rows']),flush=True)

if __name__=='__main__':
    if sys.argv[1]=='reuse':reuse()
    else:snapshot(int(sys.argv[1]))
