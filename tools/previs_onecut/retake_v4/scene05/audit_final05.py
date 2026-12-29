"""本番の撮影台帳を静止本線の実ログと当日の実ログから構成する。"""
from screen05 import *
from final05 import TAKE,PREVIEW
import projection05
def audit(take):
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    paths=read(take/'cache01.json')
    assert paths['preview']==read(SRC/'review.json')['previews'][-1] and paths['still']==sha(take/'approved.json')
    assert paths['code']==sha(SRC/'final05.py') and paths['post']==sha(SRC/'post05.py')
    for p,v in paths['preview']['evidence'].items():assert sha(HERE/p)==v,p
    sig=read(take/'approved.json')
    assert sig['approval']==read(SRC/'review.json')['stills'][-1]
    for k,v in sig['keys'].items():assert sha(BASE/v)==sig['approval'][k]
    cfg=read(take/'settings.json')
    assert cfg['resolution']==[1280,720]and not cfg['preview']and cfg['pixel'][0]==cfg['pixel'][1]
    for k in ['settings','approach','incoming','outgoing','registration','keys','track','shift','launch_order','entrance','entry_source','launch_source']:
        assert sha(take/f'{k}.json')==sha(STILL/f'{k}.json'),k
    for k,v in paths['logs'].items():assert sha(STILL/k)==v,k
    certified=json.loads(json.dumps(collect(STILL)))
    log=take/'final05.log'
    resume=[int(f)for f in re.findall('VERIFIED RESUME frames (\\d+)',log.read_text())]
    assert {0,1,16,17,18,235,259,263}<=set(resume)
    frames=collect(take,True)
    for key,record in paths['files'].items():
        if key in frames:continue
        assert record==certified[key] and record['group']=='frames'
        original=read((STILL/key).with_suffix('.json'))
        actual=(take/key).with_suffix('.json')
        row=read(actual)
        assert record['json']==row['original_json']==sha((STILL/key).with_suffix('.json'))
        assert record['sha256']==sha(take/key)==sha(STILL/key)
        assert all(row[k]==v for k,v in original.items())
        frames[key]=dict(record,cache=STILL.name,log='../still01/'+record['log'],original_json=record['json'],json=sha(actual))
    assert len(frames)==END+1+13
    assert set(frames)=={str(p.relative_to(take))for d in ('frames','restart')for p in (take/d).glob('*.png')}
    sequence=sorted((r for r in frames.values()if r['group']=='frames'),key=lambda r:r['frame'])
    assert len({r['sha256']for r in sequence})==len(sequence)==END+1
    assert [r['frame']for r in sequence]==list(range(END+1))
    poses=[];proof={};equivalence=[]
    lights=read(take/'launch_order.json')['lamps']
    day=read(STILL/'registration.json')['day']
    for key,record in frames.items():
        row=read((take/key).with_suffix('.json'))
        f=row['frame']
        assert row['size']==cfg['resolution'] and row['G']==G5+f and row['K']==636+f and row['n']==97+f
        assert row['camera']['global_frame']==row['G'] and row['exposure_clock']==row['camera']['global_time_s']
        assert row['seed']==0 and not row['animated'] and row['samples']==32 and row['adaptive'] and row['minimum']==8 and abs(row['threshold']-.031)<1e-6
        assert row['approved']==sha(take/'approved.json') and row['clamp']==[13.,6.]
        delta=check_camera(row['camera'],f)
        assert all(v==0 for v in delta.values()) and [k for k in row['lights']if k in day]==day
        if f>16:
            assert list(row['lights'])==[k for k in lights if k in row['lights']],f
            v=row['vfx']
            assert not v['day']['masked'] and v['film']['clock']==G5+f and v['front']['t']==f-263
            assert row['volume'][2]==88 and row['bounces']==[10,2,3]
            if f>=247:
                layers=read(LAB/f'survey_b/{f:04}.json')['state']
                for o in layers['components']:
                    if o['visible']:assert row['evaluated'][o['name']]==hashlib.sha256(np.array(o['matrix'],'f').tobytes()).hexdigest(),(f,o['name'])
        if row['group']=='frames':
            old=read(PREVIEW/f'frames/{f:04}.json')
            for k in ('seed','animated','volume','bounces','clamp','lights','layers','tree','n','G','K','assembly','sea','evaluated','exposure_clock'):
                assert row[k]==old[k],(f,k)
            for k in ('camera_world','lens_mm','focus_m','fstop','clip_m','exposure_ev','global_time_s'):assert row['camera'][k]==old['camera'][k],(f,k)
            if f>16:
                for k in old['vfx']:
                    if k not in ('film','flow'):assert row['vfx'][k]==old['vfx'][k],(f,k)
            poses.append(dict(frame=f,delta=delta,shared='cache'in record,camera=row['camera']))
            equivalence.append(dict(f=f,cache=record.get('cache'),preview=old['sha256'],hero=record['sha256'],exposure=old['exposure_clock']))
        else:
            orig=read(take/f'frames/{f:04}.json')
            diff=[k for k in row if row[k]!=orig[k] and k not in ('group','seconds','sha256')]
            assert not diff or diff==['vfx'],(f,diff)
            if diff:assert {k for k in orig['vfx']if row['vfx'][k]!=orig['vfx'][k]}=={'flow'}
            proof[f]=dict(before_update=diff,after_equal=orig['evaluated']==row['evaluated'],image=pair(image(take,f),image(take,f,'restart')),before=orig['sha256'],repeat=row['sha256'])
    assert set(proof)=={0,16,17,18,45,84,123,144,151,235,241,261,263}
    poses.sort(key=lambda r:r['frame'])
    dump(qa/'poses.json',dict(rows=poses,max_error={k:max(r['delta'][k]for r in poses)for k in poses[0]['delta']},matched=sum(r['shared']for r in poses)))
    dump(qa/'same_exposure.json',sorted(equivalence,key=lambda r:r['f']))
    dump(qa/'restarted.json',dict(skipped=resume,rerendered=proof))
    stats={}
    for k,rows in [('1-263',sequence[1:]),('cache',[r for r in sequence[1:]if 'cache'in r]),('new',[r for r in sequence[1:]if 'cache'not in r]),('restart',[r for r in frames.values() if r['group']=='restart'])]:
        x=np.array([r['seconds']for r in rows])
        stats[k]=dict(count=len(x),total=x.sum(),mean=x.mean(),median=np.median(x),maximum=x.max(),peak=rows[int(np.argmax(x))]['frame'],p95=np.percentile(x,95))
    dump(qa/'capture.json',dict(files=frames,records=sequence[1:],zero=sequence[0],stats=stats,log=sha(log),logs=paths['logs'],cache=sha(take/'cache01.json'),
               settings=sha(take/'settings.json'),source=sha(take/'approved.json'),cameras=sha(qa/'poses.json')))
    print('VERIFIED',len(frames),stats,flush=True)
if __name__=='__main__':
    projection05.log_path=lambda take:take/'final05.log'
    audit(TAKE)
    projection05.encode(TAKE)
