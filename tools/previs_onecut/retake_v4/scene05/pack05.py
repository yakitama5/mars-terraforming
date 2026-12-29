"""静止の証跡をログ、原画、動作、別角度、独立起動と原板の対照へ分けて保存。"""
from maps05 import *
import grain05,tempo05,rings05
from collections import Counter
ORDER=[0,16,45,84,123,143,144,147,148,235,261,263]
def parity(take,keys,group,qa):
    rows=[]
    for f in keys:
        a=read(take/f'frames/{f:04}.json')
        b=read(take/group/f'{f:04}.json')
        changed=[k for k in a if k not in ('group','seconds','sha256')and a[k]!=b[k]]
        assert not any(k in changed for k in ('camera','seed','animated','inputs','samples','source','registration','lights','film'))
        r=dict(f=f,order=group,same=a['sha256']==b['sha256'],state_diff=changed)
        if 'vfx'in changed:
            r.update(vfx_diff=[k for k in a['vfx'] if a['vfx'][k]!=b['vfx'][k]])
        rows.append(r)
    dump(qa/f'{group}_states.json',rows)
    return rows
def differences(take,qa):
    result={}
    for group,keys,title in [('previous',[0],'S4本番F636とS5の同一露光'),
        ('sun',[17,20,24,30,33,39,45],'主光路と旧設定　パージと補助光の立ち上げを含む'),
        ('repeat',ORDER,'独立再起動後に同じ順序で撮影'),('reverse',ORDER,'別起動から逆順に撮影'),
        ('masked',[261,262,263],'機体と射場を残した本線と非表示の対照'),('dry',[84,123],'散水と結露を除いた同時刻との対照'),
        ('no_sea',[93,123,203],'海面を除いた同時刻との対照'),('sparks',[263],'手前の火の粉　暗い世界とレンズゴーストなし')]:
        d=compare(take,keys,'frames',group,group,title)
        result[group]=dict(peak_mae=max(v['luma']['mae'] for v in d.values()),peak_tile=max(v['tile']['maximum']for v in d.values()))
        if group in ('repeat','reverse'):
            result[group]['parity']=parity(take,keys,group,qa)
    return result
def capture(folder):
    qa=folder/'qa'
    qa.mkdir(exist_ok=True)
    records=collect(folder)
    labels=Counter(r['group']for r in records.values())
    main=sorted((r for r in records.values()if r['group']=='frames'),key=lambda r:r['frame'])
    assert len({r['sha256']for r in main})==len(main)
    for r in main:
        f=r['frame']
        state=read(folder/f'frames/{f:04}.json')
        assert state['samples']==32 and state['size']==[1280,720] and state['seed']==0 and not state['animated']
        assert state['G']==2052+f and state['K']==636+f and state['n']==97+f
        assert state['mode']==('entry' if f<=16 else 'launch')
        assert state['camera']['global_time_s']==(2051+f)/30
        assert state['camera']['shutter_frames']==.5 and state['camera']['shutter_position']=='CENTER'
        if f>16:assert state['vfx']['day']['masked']==False
    if not main:
        for name,r in records.items():
            state=read((folder/name).with_suffix('.json'))
            assert state['metal'] and state['oidn'] and state['seed']==0 and state['view']=='AgX'
            assert state['fps']==30 and state['shutter']==.5 and state['position']=='CENTER'
            assert state['samples']==(16 if r['group'].startswith('survey')else 32)
            for p,v in state['sources'].items():assert sha(BASE/p)==v,p
            src=state['state'].get('inputs',state['state'].get('source'))
            for p,v in src.items():assert sha(BASE/p)==v,p
    summary=dict(labels=labels,main=len(main),total=len(records),seconds=sum(r['seconds']for r in records.values()),
          main_seconds=sum(r['seconds']for r in main),average=np.mean([r['seconds']for r in main])if main else None)
    dump(qa/'capture.json',dict(summary=summary,files=records,logs={p.name:sha(p)for p in folder.glob('*.log')},
        attachments={p.name:sha(p)for p in folder.glob('*.json')}))
    print('verified',summary,flush=True)
    return [r['frame']for r in main],summary
def measure(take,qa,tag,directory,source):
    skin=rings05.patch(directory,qa,tag,source)
    patchview(directory,qa,skin,tag)
    aperture=rings05.aperture(directory,qa,tag,source)
    ports=[p for r in aperture if 332<=r['n']<=338 for p in r['ports']]
    pairs=[p for r in aperture if 332<=r['n']<=338 for p in r['distances']]
    assert len(ports)==35 and len(pairs)==70
    return dict(skin=max(v['step']for v in skin),reference=next(v['step']for v in skin if v['x']==750),
      port_minima={k:min(p[k]for p in ports) for k in ('gap','valid','core','contrast','arc32','boundary_samples')},
      pair_minima={k:min(p[k]for p in pairs)for k in ('center_px','rim_px')})
def shifted(take,lab):
    launch=read(take/'frames/0263.json')
    origin=read(lab/'primary_b/0263.json')['state']
    assert origin['G']==launch['G']==2315 and origin['n']==launch['n']==360
    for k,v in origin['film'].items():assert v==launch['vfx']['film'][k],(k,v,launch['vfx']['film'][k])
    for k in ('camera_world','focus_m','projection','lens_mm','fstop','exposure_ev','clip_m','global_time_s'):
        assert origin['camera'][k]==launch['camera'][k]
    main=launch['vfx']['front']
    smoke=origin['front']
    assert main==smoke,[(k,v,smoke.get(k))for k,v in main.items() if v!=smoke.get(k)]
    a=image(take,263);b=image(take,263,'masked');c=image(lab,263,'primary_b')
    sheet(lab/'qa/restore.png','同時刻・別起動　左が本線、中が射場非表示、右は煙の固定標本・直接光の上限制限なし',
          [('f263',a),('f263 masked',b),('t0 fixed 32',c)],3,(620,349))
    record=dict(front=smoke,clock=origin['G'],camera=origin['camera'],film=origin['film'],main_vs_shift=pair(a,c),masked_vs_shift=pair(b,c))
    dump(lab/'qa/restore.json',record)
    return record
def run():
    take=HERE/'still01'
    lab=HERE/'layer01'
    qa=take/'qa'
    frames,source=capture(take)
    _,layers=capture(lab)
    walk(take,qa,frames)
    macro(take,qa)
    hardware(take,qa)
    rows=light(take,qa,frames)
    tempo05.beats(take,take,qa)
    diagnostics=differences(take,qa)
    state=read(take/'post_visibility.json')
    assert sha(SRC/'post05.py')==state['proof']
    for timeline in state['orders'].values():
        for sample in timeline:
            assert not sample['changed_on_second_set'] and all(sample.get('transfer',{}).values())
    for group,order in [('frames','main'),('repeat','jump'),('reverse','backward')]:
        for f in [261,263]:
            row=next(t for t in state['orders'][order]if t['f']==f)
            stamp=read(take/group/f'{f:04}.json')['vfx']['flow']
            assert stamp==row['pre']
            assert row['evaluated']==next(t for t in state['orders']['main']if t['f']==f)['evaluated']
    fields=grain05.clocks(qa)
    grain05.probe(take,take,qa)
    hashes={r['n']:r['field']for r in fields}
    x,y0=np.ogrid[-1:1:720j,-1:1:1280j]
    bare=np.ones((720,1280,4),'f')
    bare[:,:,:3]=(1-.032*(y0*y0+.78*x*x)**2)[:,:,None]
    signature=hashlib.sha256(bare.tobytes()).hexdigest()
    for f in frames:
        if f+97 in hashes:assert read(take/f'frames/{f:04}.json')['vfx']['film']['hash']==hashes[f+97],f
    for path in (take/'clean').glob('*.json'):
        assert read(path)['vfx']['film']['hash']==signature
    codec={}
    for f in range(232,245):
        out,data=grain05.codec(image(take,f),qa/'codec',f'{f:04}.png')
        codec[f]=data
    dump(qa/'ports_codec.json',codec)
    optics={tag:measure(take,qa,tag,directory,take) for tag,directory in [('frames',take),('codec',qa)]}
    transfer=shifted(take,lab)
    summary=dict(source=source,layers=layers,diagnostics=diagnostics,optics=optics,
                 codec=sha(Path(grain05.FFMPEG[0])),inputs=sha(HERE/'input.json'),prior=sha(LAST/'handoff.json'),new=sha(take/'outgoing.json'),
                 motion=sha(M/'qa/motion.json'),film=fields[22],transfer=transfer['main_vs_shift'],
                 linear=[sha(lab/f'qa/{k}.json')for k in ('primary','survey','flux','integral')],ground=sha(lab/'lunar.json'))
    dump(qa/'results.json',summary)
    frozen=[*SRC.glob('*.py'),SRC/'scene05.sh',M/'meter05.log',*M.glob('*.json'),*M.glob('*.npz'),*M.glob('qa/*.*'),
        *take.glob('*.npz'),*take.glob('gauges/*.npy'),HERE/'input.json',Path(grain05.FFMPEG[0])]
    frozen=[p for p in frozen if p.is_relative_to(BASE)]
    dump(qa/'references.json',{str(p.relative_to(BASE)):sha(p)for p in frozen})
    for folder in (lab,take):
        items=[p for p in (folder/'qa').rglob('*') if p.is_file()and p.name!='manifest.json']
        dump(folder/'qa/manifest.json',{str(p.relative_to(folder)):sha(p)for p in sorted(items)})
    print('optics',optics,flush=True)
if __name__=='__main__':run()

