"""採用光路ごとに実ログの行と計測値を突き合わせ、通しGに集約。"""
from collections import defaultdict
from functools import cache
from math import fsum, isfinite
from assemble import A, FINAL, ROOT, COUNTS, read, save, sha, trial, png, take

@cache
def logshots(path):
    hits = defaultdict(list)
    marks = [[],[],[]]
    for line_no,line in enumerate(path.read_text().splitlines(),1):
        for j,token in enumerate(('Path tracing on:', 'Denoising on:', 'Type: OpenImageDenoise')):
            if token in line:
                if j!=2:
                    assert 'Apple M5 Pro' in line and '(Metal)' in line, (path,line)
                marks[j].append(line_no)
        if line.startswith('SHOT '):
            _,group,index,*rest = line.split()
            hits[group,index].append(dict(line=line_no,gpu=marks,reported=rest[0] if rest else None))
            marks = [[],[],[]]
    return hits


def trace(path,group,frame,seconds):
    key = group,str(frame)
    shots = logshots(path)[key]
    if seconds is not None:
        shots = [x for x in shots if abs(float(x['reported'])-seconds)<.00501]
    assert len(shots)==1, (path,key,seconds,shots)
    shot, = shots
    assert len(set(map(len,shot['gpu'])))==1 and shot['gpu'][0], (path,key,shot)
    return dict(path=str(path.relative_to(A)),group=group,**shot)


def check_camera(cam):
    assert cam['view_transform']=='AgX' and cam['fps']==30
    assert cam['shutter_position']=='CENTER' and cam['shutter_frames']==.5


def validate_input(i,d,approval):
    p = d/('manifest.json' if i==1 else 'qa/validation.json')
    assert sha(p)==approval['manifest_sha256' if i==1 else 'validation_sha256']
    v = read(p)
    records = {}
    for key in ('files','hashes','source','sources','evidence'):
        if key not in v:
            continue
        base = ROOT
        if key=='files' and i in (1,4,5):
            base = d
        if key=='sources' and i==1:
            base = d/'code'
        for k,h in v[key].items():
            assert isinstance(h,str) and len(h)==64, (i,key,k)
            copy = d/'sources'/k
            file = copy if copy.is_file() and sha(copy)==h else base/k
            assert sha(file)==h,(file,h)
            records[str(file.relative_to(ROOT))] = h
    return dict(manifest=sha(p),checked=records)


def origins(i,d,c):
    s = d.parent
    logs = {}
    if i==1:
        logs[d/'cycles.log']=c['log']
    if i==2:
        logs.update({ROOT/x['file']:x['sha'] for x in c['logs'].values()})
    if i==3:
        logs[d/'still03.log']=c['log']
        logs[s/'still01d/still03.log']=c['still_log']
    if i==4:
        logs[d/'fixed04.log']=c['log']
        logs[s/'still01c/fixed04.log']=read(d/'reuse.json')['source_log']
    if i==5:
        logs[d/'final05.log']=c['log']
        logs.update({s/'still01'/k:h for k,h in c['logs'].items()})
    if i>=6:
        layers = [d,s/'atmosphere01',s/'beam128'] if i==6 else [d]
        for root in layers:
            data = read(root/'qa/capture.json')
            for name,h in data['logs'].items():
                logs[(root/name).resolve()] = h
            for name,h in data.get('identity',{}).items():
                assert sha(root/name)==h
                config = read(root/name)
                assert config['oidn_gpu'] and config['blender']=='5.3.1' and config['view']=='AgX'
    for path,h in logs.items():
        assert sha(path)==h,path
    return logs


def measure(i,approved):
    d = take(i)
    c = read(d/'qa/capture.json')
    logs = origins(i,d,c)
    settings = d/('settings.json' if i<=5 else 'camera.json' if i==6 else 'source.json')
    cfg = read(settings)
    assert cfg['blender']=='5.3.1'
    if i<=5:
        assert cfg.get('position',cfg.get('center'))=='CENTER' and cfg['shutter']==.5
        assert cfg.get('color',cfg.get('view'))=='AgX' and cfg['fps']==30
        assert cfg.get('denoiser',cfg.get('denoise'))=='OPENIMAGEDENOISE'
    if i==4:
        reuse = read(d/'reuse.json')['files']
    if i==6:
        assert sha(d/'qa/cost.json')==approved['cost_sha256']
        costs = read(d/'qa/cost.json')['details']
    entries = c.get('records',c.get('frames'))
    if isinstance(entries,dict):
        entries = entries.values()
    index = {r.get('frame',r.get('f')):r for r in entries if r.get('group','frames')=='frames'}
    frames = []
    for f in range(1,COUNTS[i-1]+1):
        x = index[f]
        p = png(i,f)
        metadata = p.with_suffix('.json')
        m = read(metadata)
        assert m['seconds']==x['seconds'] and x['sha256']==m['sha256']
        if i>=2:
            check_camera(m['after']['camera'] if i==7 else m['camera'])
        else:
            assert m['motion_blur']
        group = 'frames'
        if i==1:
            log = d/'cycles.log'
        if i==2:
            log = ROOT/x['log_source']
            if 'still06' in log.parts:
                group = 'keys'
        if i==3:
            log = ROOT/x['log']
        if i==4:
            log = (d.parent/'still01c' if f'frames/{f:04}.png'in reuse else d)/'fixed04.log'
        if i>=5:
            log = (d/x['log']).resolve()
            if i>=6:
                group = x.get('source_group',x.get('original_group','frames'))
        if i==6:
            paths = costs[f-1]['passes']
            assert paths[0]['sha256']==m['sha256']
        else:
            paths = [dict(log=str(log),path=p.name,seconds=x['seconds'],sha256=m['sha256'])]
        steps = []
        for j,part in enumerate(paths):
            path = ROOT/part['log']
            assert path in logs,path
            sec = part['seconds']
            assert sec>0 and isfinite(sec)
            if i==6:
                source = ROOT/part['path']
                group = source.parent.name
                assert sha(source)==part['sha256'] and sha(source.with_suffix('.json'))==part['json']
                state = read(source.with_suffix('.json'))
                assert state['seconds']==sec
                if j:
                    check_camera(state['state']['camera'])
            shot = trace(path,group,f,sec)
            if i==1 and 'area' in m:
                assert sha(p.with_suffix('.exr'))==m['area']['sha256']
                shot['area'] = trace(path,'area',f'{f:04}.exr',None)
            lights = len(shot['gpu'][0])+len(shot.get('area',{}).get('gpu',[[]])[0])
            if i==4:
                assert lights==x['layers']
            if i==7:
                assert lights==len(x['sent'])
            steps.append(dict(**shot,seconds=sec,cached=path.parent!=d,sha256=part['sha256'],lights=lights))
        frames.append(dict(G=sum(COUNTS[:i-1])+f,F=f,metadata=sha(metadata),steps=steps,
                           seconds=fsum(z['seconds'] for z in steps)))
    gross = fsum(r['seconds']for r in frames)
    assert abs(gross/len(frames)-read(d/'movie.json')['seconds_per_frame'])<1e-10
    stats = {}
    for label,cached in [('cached',True),('new',False)]:
        group = [z for row in frames for z in row['steps'] if z['cached']==cached]
        stats[label] = dict(timed_shots=len(group),paths=sum(z['lights'] for z in group),seconds=fsum(z['seconds']for z in group),
                            frames=sum(row['steps'][0]['cached']==cached for row in frames))
    assert stats['cached']['paths']+stats['new']['paths']==(466,756,300,735,263,418,606)[i-1]
    print(i,gross,stats,flush=True)
    return dict(scene=i,frame_count=len(frames),total=gross,mean=gross/len(frames),**stats,
                logs={str(k.relative_to(A)):v for k,v in logs.items()},settings=sha(settings),frames=frames)


def main(out):
    approvals = read(out/'approvals.json')
    scenes = [measure(i,x['record']) for i,x in enumerate(approvals,1)]
    for s in scenes:
        i=s['scene']
        proof = validate_input(i,take(i),approvals[i-1]['record'])
        print('validation',i,len(proof['checked']),flush=True)
        save(out/f'inputs{i}.json',proof)
    total = fsum(s['total']for s in scenes)
    save(out/'cost.json',dict(total=total,mean=total/3235,scenes=scenes,master=sha(FINAL)))


if __name__=='__main__':
    main(trial())
