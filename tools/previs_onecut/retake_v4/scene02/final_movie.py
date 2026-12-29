"""Scene 2 本番だけに存在する2種類の撮影ログを区別し、共通エンコーダへ渡す。"""
from replay import *
import movie
import cache_guard


def verified_log(log,group):
    # 各ファイルの番号をそのまま記録する。キャッシュ行を再描画の実績に数えない。
    marks={}
    shots={}
    active=None
    for num,line in enumerate(log.read_text().splitlines(),1):
        if line.startswith('BEGIN_FRAME '):
            assert active is None
            active=int(line.split()[1])
            marks={}
        if active is None:continue
        for label,tag in [('Path tracing on:','path'),('Denoising on:','denoise')]:
            if label in line:
                assert '(Metal)' in line and 'Apple M5 Pro' in line
                marks[tag]=num
        if 'Type: OpenImageDenoise' in line:marks['oidn']=num
        m=re.search(r'Rendered (\d+) samples in [\d.]+ seconds\s*$',line)
        if m:marks['samples']=int(m[1])
        m=re.search(r'Total render time: ([\d.]+)',line)
        if m:marks['cycles_s']=float(m[1])
        if line.startswith('SHOT '):
            kind,n=line.split()[1:3]
            assert kind==group and int(n)==active and active not in shots
            assert all(k in marks for k in ('path','denoise','oidn','samples','cycles_s'))
            assert 1<=marks['samples']<=32
            shots[active]=dict(**marks,log_line=num)
            active=None
    assert active is None and shots
    return shots


def audit(folder,count):
    assert folder==OUT/'final01' and count==END
    cache_guard.check(folder.name)
    cache=read(folder/'cache.json')
    settings=read(folder/'settings.json')
    for script,h in settings['scripts'].items():assert digest(HOME/script)==h,script
    assert digest(folder/'cache.json')==settings['guard']
    approved=OUT/cache['approved']
    for k,v in read(approved/'settings.json').items():
        if k!='scripts':assert settings[k]==v
    settings_hash=digest(folder/'settings.json')
    assert digest(folder/'camera.json')==settings['camera_reference_sha256']==digest(approved/'camera.json')
    assert settings['source']==digest(MOTION/'stage.blend')
    assert settings['samples']==32 and settings['min_samples']==8 and settings['threshold']==.031
    assert settings['checked_at_start']==dict(light_tree=False,persistent=False,gpu='GPU',oidn_gpu=True,active=True)
    cycle_file=folder/'cycles.log'
    cycles=cycle_file.read_text()
    assert cycles.count('CHECKED False False GPU OPENIMAGEDENOISE True')>=1
    logs={d.name:dict(file=str((d/'cycles.log').relative_to(HOME)),sha=digest(d/'cycles.log'),
              lines=verified_log(d/'cycles.log','frames' if d==folder else 'keys')) for d in (approved,folder,folder/'spot')}
    originals=logs[approved.name]['lines']
    fresh=logs[folder.name]['lines']
    assert set(logs['spot']['lines'])==set(cache_guard.SPOTS)
    frames=[]
    for f in range(1,END+1):
        p=folder/f'frames/{f:04}.png'
        item=read(p.with_suffix('.json'))
        assert item['settings_hash']==settings_hash and item['frame']==f and item['sha256']==digest(p)
        with Image.open(p) as raw:assert raw.size==(1280,720) and raw.mode=='RGB'
        assert item['motion_blur'] and item['oidn_gpu'] and not item['persistent'] and not item['light_tree']
        assert item['samples']==32 and item['min_samples']==8 and item['threshold']==float(np.float32(.031))
        kind=item['origin']
        if kind==approved.name:
            assert f not in fresh and f in originals and f'CACHE frames {f} ' in cycles
            before=read(approved/f'keys/{f:04}.json')
            for k,x in before.items():assert item[k]==x,(f,k)
            assert item['original_log_line']==originals[f]['log_line']
        else:
            assert kind==folder.name and f in fresh and item['seconds']==item['task_seconds']
        shot=logs[kind]['lines'][f]
        item.update(log_line=shot['log_line'],log_source=logs[kind]['file'],gpu=shot,metadata_sha256=digest(p.with_suffix('.json')))
        frames.append(item)
    assert len({r['sha256']for r in frames})==len(list((folder/'frames').glob('*.png')))==END
    assert len(fresh)==sum(r['origin']==folder.name for r in frames)
    serial=[int(x)for x in re.findall(r'^(?:SHOT|CACHE) frames (\d+)',cycles,re.M)]
    assert serial==list(range(1,END+1))
    qa=folder/'qa'
    save(qa/'capture.json',dict(settings=settings_hash,log=digest(cycle_file),camera=digest(folder/'camera.json'),frame_count=count,
            area_count=0,frames=frames,logs={k:dict(file=v['file'],sha=v['sha'])for k,v in logs.items()}))
    def timing(rows):
        if not rows:return None
        t=np.asarray([r['seconds']for r in rows])
        return dict(count=len(rows),sum=t.sum(),mean=t.mean(),p50=np.median(t),p95=np.quantile(t,.95),
               maximum=t.max(),peak=rows[t.argmax()]['frame'])
    times={k:timing([r for r in frames if r['origin']==k])for k in [folder.name,approved.name]}
    times.update(spot=timing(cache['repeat_log']['frames']),all=timing(frames),
               task_s=sum(x['task_seconds']for x in frames),reuse_check_s=sum(x['task_seconds']for x in frames if x['origin']==approved.name))
    save(qa/'devices.json',dict(logs=logs,times=times,restarts=re.findall(r'^RESUMED (\d+)',cycles,re.M)))
    print('RENDER COST',times,flush=True)
    return settings,frames


if __name__=='__main__':
    t=OUT/'final01'
    # 共通の動画処理で入力の照合だけを二つの原ログに対応させる。このプロセス内に限定。
    original=movie.audit
    try:
        movie.audit=audit
        movie.encode(t,END)
    finally:movie.audit=original
