"""全画像ハッシュ、両GPU、色と時刻、再開・対照・実カメラ、後半のカット進行を束ねる。"""
from screen04 import *
import ast
def transition(take):
    qa=take/'qa'
    rows=[]
    metrics=[]
    lens=read(qa/'light.json')['rows']
    for f in range(1,END+1):
        r=read(take/f'frames/{f:04}.json')
        expected=[16<f<=633,16<f<=494,16<f<=510,16<f<=510]
        assert r['room']==expected and bool(r['sea'])==(f<294) and bool(r['channel'])==(f>=575),(f,r['room'])
        horizon=None
        if f>=620:
            horizon=r['channel']['horizon']
            assert horizon['columns']==33 and horizon['error_px']<.05
        if r['mesh_error_mm']:
            metrics.append([f,max(r['mesh_error_mm'].values())])
        if f>=450:
            t=T[f]['targets']
            rows.append(dict(f=f,G=f+1416,global_time=r['camera']['global_time_s'],room=r['room'],
                paper_tip=t.get('paper_tip'),paper_foot=t.get('paper_foot'),top=t.get('top'),foot=t.get('foot'),joint=t.get('joint'),
                scale=r['launch']['scale'],shells=r['launch']['meshes'],degrees=r['launch']['degrees'],channel=r['channel'],
                exposure=r['camera']['exposure_ev'],y=lens[f-1]['y'],quality=lens[f-1]['mae']))
    assert max(m[1]for m in metrics)<.001
    assert {r[0]for r in metrics}>=set(range(130,211))
    day=[r for r in rows if r['channel']]
    assert len({r['channel']['near_sha256']for r in day})==len(day)
    F=np.array([r['f']for r in rows])
    fine=lambda key:np.array([r[key]if r[key] is not None else [np.nan]*2 for r in rows])
    paper=norm(fine('paper_tip')-fine('paper_foot'))
    tip=norm(fine('top')-fine('foot'))
    initial={tag:float(norm(np.subtract(T[511]['targets'][tag],T[510]['targets']['paper_'+name])))for tag,name in [('top','tip'),('foot','foot')]}
    alignment={tag:float(norm(np.subtract(T[511]['targets'][tag],T[511]['targets']['paper_'+name])))for tag,name in [('top','tip'),('foot','foot')]}
    def field(k):return np.array([r[k]for r in rows])
    plot(qa/'countdown.png','紙から骨格、朝の光、拍と下段の組立　F630が5　投影長は720p換算',F,[
        ('px',dict(paper=paper,model=tip)),('px/f',dict(paper=np.gradient(paper),model=np.gradient(tip))),
        ('deg',dict(erection=field('degrees'))),('objects',dict(members=field('shells'))),
        ('scale',dict(ratio=field('scale'))),('EV',dict(camera=field('exposure'))),
        ('Y',dict(raw=field('y')[:,0],decoded=field('y')[:,1])),('MAE',dict(encoder=field('quality')))],
        [490,510,511,520,570,575,585,600,630,634,636])
    guard=read(STILL/'launch_guard.json')
    sections={r['frame']:{k:v['local'][0][3]for k,v in r['parts'].items()if k.startswith('Section')}for r in guard['rows']if r['frame']%1==0}
    # 非表示の下段シェルに残った初期値は画面上の速度に含めない。
    visible={r['frame']:{k:not v['hide_render']for k,v in r['parts'].items()if k.startswith('Section')}for r in guard['rows']if r['frame']%1==0}
    first={k:min(t for t in visible if t>=629 and visible[t][k])for k in sections[636]}
    delta={k:sections[636][k]-sections[first[k]][k]for k in first}
    assert first['Section 1 -1']==632 and first['Section 1 1']==629
    assert max(abs(v)for v in delta.values())>0
    summary=dict(geometry_checks=len(metrics),max_geometry_mm=max(metrics,key=lambda v:v[1]),mesh=metrics,
        initial=initial,alignment=alignment,scale_ratio=paper[60]/paper[40],peak_horizon=max((r['channel']['horizon']['error_px'],r['f'])for r in rows if r['f']>=620),
        prior_guard=sha(STILL/'launch_guard.json'),visible_delta_to_636_m=delta,visible_from_629=first,visibility=visible,sections_m=sections,
        beats=[570,600,630],count_five=630,guards_only_after=636,rows=rows)
    dump(qa/'phase.json',summary)
    print('PHASE',{k:v for k,v in summary.items()if k not in ('rows','mesh','sections_m','visibility')},flush=True)
def finish(take):
    qa=take/'qa'
    capture=read(qa/'capture.json')
    m=read(take/'movie.json')
    movie_file=take/m['mp4']
    assert m['count']==m['unique']==636 and m['fps']==30 and m['duration_s']==21.2
    assert sha(movie_file)==m['sha256']==read(qa/'edge.json')['current']==read(qa/'timed.json')['sha']
    assert read(qa/'timed.json')['unique']==END
    assert sha(qa/'capture.json')==m['capture_sha256'] and sha(qa/'decoded.json')==m['decode_sha256']
    assert sha(qa/'entry_capture.json')==capture['ledger'] and sha(qa/'poses.json')==capture['poses']
    assert sha(qa/'edge.mp4')==read(qa/'edge.json')['sha256']
    assert sha(take/'fixed04.log')==capture['log']
    dec=read(qa/'decoded.json')
    light=read(qa/'light.json')['rows']
    all_sha={}
    for k,r in read(qa/'entry_capture.json')['files'].items():
        png=take/k
        meta=png.with_suffix('.json')
        assert sha(png)==r['sha'] and sha(meta)==r['metadata']
        all_sha[k]=r['sha']
        all_sha[str(meta.relative_to(take))]=r['metadata']
    for i,(a,d,b)in enumerate(zip(capture['records'],dec,light)):
        assert i+1==a['frame']==d['frame']==b['frame'] and i==d['decoded'] and d['time_s']==i/30
        assert b['decoded']==d['rgb_sha256'] and a['sha256']==b['original']
        k=f'decoded/{i:04}.png'
        img=Image.open(take/k).convert('RGB')
        assert hashlib.sha256(img.tobytes()).hexdigest()==b['decoded']
        all_sha[k]=sha(take/k)
    assert len(dec)==len(capture['records'])==len(light)==END and len(set(r['rgb_sha256']for r in dec))==END
    boards=read(qa/'boards.json')
    for name,a,b in [('all',1,636),('raw',1,636),('desk',87,235),('left',87,235),('right',87,235),('stroke',265,318),
                     ('nib',265,318),('leave',319,450),('rig',510,636),('horizon',620,636)]:
        assert set(range(a,b+1))<=set(boards[name]['frames'])
        if name not in ('all','raw'):assert boards[name]['groups']==['frames','decoded']
    for entry in boards.values():
        for p in entry['pages']:assert (qa/'sheets'/p).is_file()
    for name,entry in read(qa/'excerpts.json').items():assert sha(qa/(name+'.mp4'))==entry['sha256']
    dump(qa/'checksums.json',all_sha)
    sources=[LOCAL/p for p in ['project04.py','join04.py','screen04.py','boards04.py','verify_film04.py','preview01.sh']]
    sources+=[Path(module.__file__)for module in [movie,replay,preview_checks]]
    sources+=[LOCAL.parent/'scene02'/p for p in ['donor.py','lab.py','score.py','rushes.py','sheets.py','illumination.py']]
    for p in sources:
        if p.suffix=='.py':ast.parse(p.read_text())
        else:subprocess.run(['bash','-n',str(p)],check=True)
    base=read(take/'settings.json')
    dependencies={**base['scripts'],**base['inputs'],**read(take/'entrance.json')['code'],**read(take/'registration.json')['code']}
    for k,v in dependencies.items():assert sha(BASE/k)==v
    dependencies.update({str(p.relative_to(BASE)):sha(p)for p in sources})
    outputs={str(p.relative_to(take)):sha(p)for p in sorted(qa.rglob('*')) if p.is_file() and p.name!='validation.json'}
    for p in (movie_file,take/'movie.json',take/'settings.json',take/'fixed04.log',take/'registration.json',take/'entrance.json'):
        outputs[p.name]=sha(p)
    digest=dict(files=outputs,sources=dependencies,frames=END,mp4=m['sha256'],edge=sha(qa/'edge.mp4'),ledger=sha(qa/'checksums.json'),
        decoded=sha(qa/'decoded.json'),capture=sha(qa/'capture.json'),approved=sha(STILL/'qa/validation.json'),previous=sha(prior(take)/'movie.json'),
        ffmpeg=sha(Path(FF)),inputs=len(all_sha))
    dump(qa/'validation.json',digest)
    print('VERIFIED',sha(qa/'validation.json'),len(outputs),len(dependencies),len(all_sha),flush=True)
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    transition(take)
    finish(take)

