"""入口の別光路と同じ設定・同じ時刻の室内原画を照合し、静止の審査台帳を作成する。"""
from gallery04 import *
from stages04 import launch,writing
import shutil
def clone(source,dest):
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,dest)
    assert sha(source)==sha(dest),dest
def assemble(base,take):
    for folder in (base,take):(folder/'qa').mkdir(exist_ok=True)
    old=proof(base)
    baseline=read(base/'qa/capture.json')
    assert sha(base/'settings.json')==sha(take/'settings.json')
    meta=read(take/'entrance.json')
    for k,v in meta['code'].items():assert sha(BASE/k)==v
    assert meta['basis']==baseline['config'] and meta['end']==57
    job='fixed04'if (take/'registration.json').exists()else 'aperture04'
    if job=='fixed04':
        registration=read(take/'registration.json')
        for k,v in registration['code'].items():assert sha(BASE/k)==v
        assert registration['entrance']==sha(take/'entrance.json')
    keys={(line.split()[1],line.split()[2])for line in (take/(job+'.log')).read_text().splitlines()if line.startswith('SHOT ')}
    previous={}
    for key,r in baseline['files'].items():
        group=r['group']
        if (group,str(r['frame'])) in keys:continue
        if group=='frames':assert r['frame']>=57
        elif group in ('repeat','restart'):continue
        previous[key]=dict(r,source=base.name,source_log=baseline['log'])
    for k in ('bay.json','window.json','stage.json','launch_guard.json'):
        clone(base/k,take/k)
    for key in previous:
        clone(base/key,take/key)
        clone((base/key).with_suffix('.json'),(take/key).with_suffix('.json'))
    current=proof(take,job,previous)
    branch=read(take/'qa/entry_capture.json')
    delta={}
    for r in current:
        f=r['frame']
        if f>=57 and (base/'frames'/(name(f)+'.png')).exists():
            delta[f]=error(level(image(base,f)),level(image(take,f)))
    if job=='fixed04':
        for key in previous:
            row=read((take/key).with_suffix('.json'))
            if row['frame']<57:continue
            present=list(row['lights'])
            for domain in ('night','day'):
                order=registration[domain]
                assert [k for k in present if k in order]==[k for k in order if k in present]
    files={**previous,**{k:dict(r,source=take.name,source_log=branch['log'])for k,r in branch['files'].items()}}
    main=sorted((r for r in files.values()if r['group']=='frames'),key=lambda r:r['frame'])
    ns=[r['frame']for r in main]
    assert set(range(58))<=set(ns) and {r['frame']for r in old}<=set(ns)
    for f in ns:
        if f>=57:continue
        r=read(take/'frames'/(name(f)+'.json'))
        assert r['path']==('exterior'if f<=16 else 'split')
    assert len(set(ns))==len(ns)
    assert len(set(x['sha']for x in main))==len(ns)
    assert set(range(130,211))<={r['frame']for r in files.values()if r['group']=='hands'}
    assert all(r['samples']==32 for r in main)
    dump(take/'qa/capture.json',dict(files=files,main=len(main),main_seconds=sum(t['seconds']for t in main),
        origin=baseline['log'],origin_files=len(previous),origin_main=sum(t['group']=='frames'for t in previous.values()),
        total=len(files),log=branch['log'],config=branch['config'],entrance=sha(take/'entrance.json'),
        repeat_unaffected=delta,resume=sha(take/'qa/entry_capture.json')))
    print('MERGED',len(main),len(files),len(previous),delta)
    return main
def silver(take,main):
    rows=[]
    survey={r['frame']:r for r in read(CACHE/'survey01/trace.json')['rows']}
    for f in range(58):
        r=read(take/'frames'/(name(f)+'.json'))
        pos=survey[f]['moon_px'][0]
        a=survey[f]['horizon_y']
        w=44
        left=int(round(pos-w/2))
        top=int(round(a+24))
        row=dict(frame=f,anchor=[left,top,w,100],stage=r['path'],weight=r.get('exterior_weight',1 if f<=16 else 0),
                 open=r.get('fully_open',1 if f<=16 else 0))
        for item in ('frames','bare','direct','dark','less_clamp','repeat','restart'):
            if not (take/item/(name(f)+'.png')).exists():continue
            rgb=level(image(take,f,item))
            y=rgb@np.array([.2126,.7152,.0722])
            band=y[top:top+100,left:left+w]
            c=y[515:615,616:660]
            row[item]=dict(mean=float(band.mean()),p95=float(np.percentile(band,95)),fixed_center=float(c.mean()),
                mean_frame=float(y.mean()),max=float(y.max()))
        rows.append(row)
    dump(take/'qa/reflection.json',rows)
    seq=np.arange(len(rows))
    v=lambda key,q='mean':np.array([r[key][q]if key in r else np.nan for r in rows])
    keys=[j for j,r in enumerate(rows)if 'bare'in r and 'direct'in r]
    plot(take/'qa/lunar_entry.png','月光帯の追跡　月軸から左右22px、水平線の下24〜124px・720p',seq,[
        ('0-255',dict(mean=v('frames'),p95=v('frames','p95'))),
        ('step',dict(delta=np.r_[0,np.diff(v('frames'))])),
        ('0-255',dict(frame=v('frames','mean_frame'))),
        ('factor',dict(exterior=np.array([r['weight']for r in rows]),weighted_open_area=np.array([r['open']*r['weight']for r in rows])))],[1,8,16,22,28,34,42,49,56])
    plot(take/'qa/paths.png','同時刻・同じ月光帯　外光のみ、室内灯込み、採用光路',seq[keys],[
        ('0-255',{k:v(k)[keys]for k in ('bare','direct','frames')}),
        ('0-255',{k:v(k,'p95')[keys]for k in ('bare','direct','frames')})],keys)
    pages(take,'ribbon','外光と室内灯の同時刻対照　海面の反射帯と窓台',keys,('bare','direct','frames'),cols=3,rows=3,size=(475,343),bounds=(399,300,870,640))
    entries=[]
    for f in keys:
        main0=level(image(take,f))
        direct=level(image(take,f,'direct'))
        entries.extend([('F'+str(f)+'    main',image(take,f)),('F'+str(f)+'    aperture effect x8',
            Image.fromarray(np.clip(abs(main0-direct)*8,0,255).astype('uint8')))])
    sheet(take/'qa/difference.png','線形合成による見え方の差　窓枠と手の境目',entries,2,(560,315))
    pages(take,'bay_full','窓台の初出と引き　採用入口の全時刻',list(range(58)),cols=3,rows=4,size=(490,276))
    print('SILVER',[(k,*(round(v(g)[k],2)for g in ['bare','direct','frames']))for k in keys],max(abs(np.diff(v('frames')))))
def validate(take):
    capture=read(take/'qa/capture.json')
    reports=read(take/'qa/light.json')
    data=read(HAND/'result.json')
    assert not data['faults']and data['times']==6401 and not any(data['inclusion'].values())
    assert not any(t['issues']for t in map(json.loads,(HAND/'complete.jsonl').open()))
    src=read(HAND/'complete_spec.json')
    assert src['mesh_source']==sha(HAND/'animated.blend') and src['core']==sha(HAND/'surfaces.dylib')
    assert src['script']==sha(LOCAL/'audit04.py')and data['source']==sha(HAND/'complete.jsonl')
    pose=read(HAND/'animated.json')
    for k,v in pose['files'].items():assert sha(BASE/k)==v
    for k,v in pose['inputs'].items():assert sha(HAND/k)==v
    for n in ('repeat','restart','reverse'):
        assert max(r['mae']for r in reports['controls'][n].values())<.12
    for n,r in capture['files'].items():
        assert sha(take/n)==r['sha']and sha((take/n).with_suffix('.json'))==r['metadata']
    sources=[p for p in LOCAL.iterdir()if p.suffix in ('.py','.cpp','.sh')]
    audit=[p for p in (take/'qa').iterdir()if p.name!='validation.json']
    audit.extend(p for root in (take,HAND,CACHE/'survey01')for p in root.iterdir()if p.is_file()and p.name!='archive04.log'and p.suffix in ('.json','.jsonl','.npz','.png','.log','.dylib'))
    digest=lambda paths:{str(p.relative_to(BASE)):sha(p)for p in sorted(paths)}
    dump(take/'qa/validation.json',dict(settings=sha(take/'settings.json'),entrance=sha(take/'entrance.json'),
        directed=sha(LOCAL/'design.md'),handoff=sha(PREVIOUS/'handoff.json'),results=digest(audit),
        sources=digest(sources),raw=sha(take/'qa/capture.json'),blender=src['mesh_source']))
    print('VERIFIED',len(audit),'evidence files',len(sources),'sources')
if __name__=='__main__':
    base,take=(CACHE/k for k in sys.argv[1:3])
    if (take/'registration.json').exists():
        diagnostic=CACHE/'still01b'
        if (diagnostic/'cold').is_dir():
            saved=assemble(base,diagnostic)
            compare(diagnostic,saved)
    main=assemble(base,take)
    compare(take,main)
    panels(take,main)
    silver(take,main)
    launch(take)
    writing(take)
    if (take/'registration.json').exists():
        import registry04
        registry04.inspect(take)
        captured=read(take/'qa/capture.json')
        assert max(v['mae']for v in captured['repeat_unaffected'].values())<.12
    validate(take)
