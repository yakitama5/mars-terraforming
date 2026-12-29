"""本番原画の引当、総描画時間と試写との時刻対応。"""
from native06 import *
import stream06,picture06,evaluated06
def native_audit(take):
    qa=take/'qa'
    sourcecheck=read(take/'approved.json')
    assert sha(STILL/'qa/capture.json')==sourcecheck['still01']['sha256']
    assert sha(STILL/'camera.json')==sha(take/'camera.json')
    cache=read(take/'reuse.json')
    prev=read(STILL/'qa/capture.json')
    fresh=capture(take,True)
    rows=fresh.copy()
    logs={l.name:sha(l)for l in take.glob('*.log')}
    for k,v in prev['logs'].items():
        key=os.path.relpath(STILL/k,take)
        assert sha(take/key)==v
        logs[key]=v
    for f,r in cache.items():
        assert sha(BASE/r['path'])==r['sha256']
        name=f'{int(f):04}.png'
        old=prev['frames']['main/'+name]
        local='frames/'+name
        assert local not in rows
        row=dict(old,group='frames',origin='main/'+name,original_group='main',log=os.path.relpath(STILL/old['log'],take))
        p=take/local
        assert row['sha256']==sha(p)and row['json']==sha(p.with_suffix('.json'))and row['npz']==sha(p.with_suffix('.npz'))
        assert row['source']==sha(take/'camera.json')and row['frame']==int(f)>0
        rows[local]=row
    assert len(cache)==187
    assert len([1 for k in fresh if k.startswith('frames/')])==174
    groups={}
    for name in sorted(set(r['group']for r in rows.values())):
        times=[r['seconds']for r in rows.values()if r['group']==name]
        groups[name]=dict(n=len(times),total=sum(times),mean=np.mean(times),median=np.median(times),max=max(times))
    seal(qa/'capture.json',dict(logs=logs,frames=rows,groups=groups,identity={'camera.json':sha(take/'camera.json')},
       cached=sha(take/'reuse.json'),approved=sha(take/'approved.json'),reference_only=['frames/0000.png']))
    costs={};plans=[]
    aux={d.name:read(d/'qa/capture.json')['frames'] for d in [ATM,HIGH]}
    for t in range(1,361):
        f=f'{t:04}.png'
        origin=STILL if str(t)in cache else take
        records=[(origin,'main'if origin==STILL else 'frames',rows['frames/'+f])]
        if t<=29:
            for d,g in [(ATM,'front'),(HIGH if 10<=t<=20 else ATM,'screen')]:
                records.append((d,g,aux[d.name][g+'/'+f]))
        plans.append(dict(frame=t,G=G0+t,seconds=sum(r['seconds']for _,_,r in records),passes=[]))
        for d,g,r in records:
            assert r['oidn']and all('Metal'in z and 'Apple M5 Pro'in z for z in r['gpu'].values())
            item=dict(path=version(d/g/f),seconds=r['seconds'],sha256=r['sha256'],block=r['block'],gpu=r['gpu'],json=r['json'],npz=r['npz'],
                log=version((take if d==STILL else d)/r['log']) if d!=STILL else version(STILL/'shoot06.log'),source=r['source'],samples=r['samples'])
            plans[-1]['passes'].append(item)
            costs.setdefault(d.name+'/'+g,[]).append(r['seconds'])
    def stats(a):return dict(n=len(a),sum=sum(a),mean=np.mean(a),median=np.median(a),maximum=max(a))
    result=dict(pieces={k:stats(v)for k,v in costs.items()},all=stats([r['seconds']for r in plans]),
       lunar=stats([r['passes'][0]['seconds']for r in plans]),details=plans)
    dump(qa/'cost.json',result)
    print('VERIFIED 418 passes',result['all'],flush=True)
    return rows
def preview(take):
    qa=take/'qa'
    old=read(PRE/'qa/decoded.json')
    records=[];entries=[]
    for t in range(1,361):
        a=read(take/f'frames/{t:04}.json');b=read(PRE/f'frames/{t:04}.json')
        assert a['G']==b['G']==G0+t and a['body']==b['body']and a['optics']['film']['clock']==b['optics']['film']['clock']
        err=camdiff(a['camera'],b['camera'])
        assert b['sha256']==sha(PRE/f'frames/{t:04}.png')and old[t-1]['png']==sha(PRE/f'decoded/{t-1:04}.png')
        def small(fn):return fn(take,t).resize((854,480),Image.Resampling.LANCZOS)
        left=picture06.decoded(PRE,t);right=small(picture06.decoded)
        records.append(dict(t=t,G=a['G'],projection=err,stage=True,decoded=pair(left,right),source=pair(picture06.frame(PRE,t),small(picture06.frame))))
        if t in [1,10,14,20,29,82,94,98,108,122,136,143,153,181,208,212,221,276,324,345,352,360]:
            entries.extend([(f't{t} preview',left),('master',right),('8x',diff(left,right,8))])
    pages(qa,'preview','同時刻の試写復号、本番復号縮小、8倍絶対差',entries,3,4,(532,299))
    dump(qa/'preview.json',records)
    print('VERIFIED trial',max(row['decoded']['luma']['mae']for row in records))
def select(take,variant):
    qa=take/'qa'
    folder=qa/'codec'
    source=read(folder/f'c{variant}.json')
    original=folder/f'c{variant}.mp4'
    command=source['command']
    crf=int(command[command.index('-crf')+1])
    name='scene06_720p30_'+take.name+'.mp4'
    file=take/name
    if not file.exists():shutil.copyfile(original,file)
    assert sha(file)==sha(original)==source['sha']
    dump(qa/'encode.json',dict(command=command,selected=variant,source=version(original),sha256=sha(original),
        ffmpeg=sha(Path(movie.FF)),script=sha(SRC6/'stock06.py')))
    samples=decode(file,take,(1280,720),360,take/'frames/%04d.png')
    assert all(a['rgb']==b['rgb_sha256']and a['md5']==b['md5']for a,b in zip(source['rows'],samples))
    report=dict(mp4=name,sha256=sha(file),size=[1280,720],fps=30,duration_s=12.,count=N,unique=len({x['md5']for x in samples}),
        color='bt709 matrix and primaries, iec61966-2-1 transfer, tv yuv420p',pts_contiguous=True,crf=crf,variant=variant,
        mean_mae=float(np.mean([r['mae']for r in samples])),seconds_per_frame=read(qa/'cost.json')['all']['mean'],
        end_sha256=sha(take/'frames/0360.png'),decode_sha256=sha(qa/'decoded.json'),capture_sha256=sha(qa/'capture.json'))
    seal(take/'movie.json',report)
def run(take,variant):
    stream06.capture=native_audit
    audit(take)
    if not (take/'movie.json').exists():select(take,variant)
    assert read(take/'movie.json')['variant']==variant
    encode(take);edge(take);charts(take);blend(take)
    picture06.REPEAT=[360,345,307,276,212,181,143,136,103,98,94,82,42,29,14,0]
    for fn in [picture06.grid,picture06.detail,picture06.controls,picture06.filmtrace,evaluated06.view,evaluated06.contact,preview]:fn(take)
if __name__=='__main__':run(HOME/sys.argv[1],int(sys.argv[2]))
