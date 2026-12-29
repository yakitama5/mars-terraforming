"""試写段階の審査メモ。各灯の実抽選数と投影面の不連続、実測の半殻と水・支持の時計を重ねる。"""
from edge05 import *
from window05 import FIRST

def summary(take):
    d=take/'qa'
    records=read(d/'display.json')
    packets=read(d/'capture.json')
    timeline=read(d/'decoded.json')
    assert len(records)==len(timeline)==END
    rows=[];changes=[]
    for r in records:
        f=r['f']
        raw=read(take/f'frames/{f:04}.json')
        v=raw.get('vfx',{})
        p=packets['files'][f'frames/{f:04}.png']
        if f==1 or p['lights']!=records[f-2]['emitters']:changes.append(f)
        assert sha(take/f'frames/{f:04}.png')==p['sha256']
        assert sha(take/f'decoded/{f-1:04}.png')==timeline[f-1]['png']
        rows.append(dict(f=f,shot_ms=p['seconds']*1000,cap=raw['samples'],sent=int(p['lights'][0]),reg=raw['registration'],
                skin=raw['camera']['fstop'],z=raw['camera']['position_m'][2],power={k:t['power']for k,t in raw['lights'].items()},
                optical_glow=r['glare'],Y=r['frame']['average'],decoded=r['decoded']['average'],flash=r['decoded'].get('pulse',0.),
                thrust=v.get('thrust',0.),water=v.get('pressure',0.),steam=v.get('quench',{}).get('gain',0.),
                backlight=v.get('front',{}).get('fire',0.),sun=v.get('day',{}).get('sun',1.),time_s=raw['exposure_clock'],
                field=raw['film']['grain'],waves=raw['sea']['seconds'],untouched=raw['mode']=='entry' or not v['day']['masked']))
    assert all(r['untouched']for r in rows)
    assert max(abs(np.diff([x['waves']for x in rows])-1/30))<1e-10
    dump(d/'emission.json',dict(changes=changes,rows=rows))
    vals=lambda k:[x[k]for x in rows]
    plot(d/'emission.png','試写の全263枚　実際の灯数、質感、効果、全画面の輝度　縦線はGPUへ送られた灯数の変化',np.arange(1,END+1),[
       ('lamps',dict(sent=vals('sent'))),('samples',dict(cap=vals('cap'))),
       ('gas',dict(water=vals('water'),steam=vals('steam'))),('light',dict(thrust=vals('thrust'),sun=vals('sun'),back=vals('backlight'))),
       ('glow',dict(value=vals('optical_glow'))),('Y',dict(source=vals('Y'),decoded=vals('decoded'))),
       ('pulse Y',dict(center_minus_neighbours=vals('flash'))),('seconds',dict(render=np.array(vals('shot_ms'))/1000))],changes)
    groups=[];xs=np.arange(142,150)
    for project in [FIRST,take]:
        if project==FIRST and take==FIRST:continue
        for label in ['frames','decoded']:
            original=read(project/f'qa/skin_{label}.json')
            for x in original:
                groups.append(dict(take=project.name,group=label,x=x['x'],Y=[m['luminance']for m in x['frames']],peak=x['step']))
    if groups:
        panels=[]
        for x in (683,709,730,750,775,805,836):
            panels.append((f'Y {x}',{r['take'][-2:]+' '+r['group']:r['Y']for r in groups if r['x']==x}))
        plot(d/'skin.png','点火前後の実外板　横軸f、縦線は判定区間F142〜147と点火F144',xs,panels,[142,144,147])
        dump(d/'skin_comparison.json',groups)
    return changes
if __name__=='__main__':
    take=HERE/sys.argv[1]
    print(summary(take))
    qa=take/'qa'
    validation=read(qa/'validation.json')
    assert all(sha(take/p)==v for p,v in validation['files'].items())
    files=[p for p in qa.glob('*.*')if p.name in ('emission.json','emission.png','skin.png','skin_comparison.json','validation.json')]
    dump(qa/'supplement.json',dict(script=sha(Path(__file__)),files={p.name:sha(p)for p in files}))

