"""カメラの実キー、草の評価頂点、主役の茎の根、SEとの一致を検査する。"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

BASE=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'


def read(p):return json.loads(p.read_text())


def run(name):
    here=BASE/name
    qa=here/'qa'
    qa.mkdir(exist_ok=True)
    shots=read(here/'steps.json')
    contact=read(here/'foot.json')
    ticket=read(here/'changes.json')
    rows=read(here/'trajectory.json')['rows']
    index={s['frame']:s for s in rows}
    start,end=shots['fixed_range']
    keys=[r for r in rows if start<=r['frame']<=end]
    assert len({tuple((*r['position'][:2],*r['quaternion'],r['lens'])) for r in keys})==1
    assert [r['frame'] for r in contact['rows'] if r['frame']<=541 and (
        any(l['fallen'] for l in r['layers']) or any(n['pressure'] for n in r['nodes']))]==[]
    sole=contact['sole']
    margin=min(np.linalg.norm(np.subtract(o['root'][:2],sole['center'][:2]))-sole['radius'] for o in ticket['oats'])
    assert margin>0
    hits=shots['frames']
    assert np.all(np.diff(np.diff(hits))<0) and np.all(np.diff(shots['amplitude_mm'])>0)
    base=index[391]['position'][2]
    mm=[]
    for f in hits if end>=545 else hits[:-1]:
        samples=[index[f+t/8] for t in range(121) if f+t/8<=end]
        delta=1000*(np.array([r['position'][2] for r in samples])-base)
        assert abs(delta[0])<.002
        if f!=541:assert abs(delta[-1])<.04
        gain=854/36*index[f]['lens']/index[f]['focus']/1000
        mm.append(dict(start=f,peak_f=f+float(np.argmax(abs(delta)))/8,
                       max_mm=max(abs(delta)),max_projected_px=gain*max(abs(delta))))
    assert np.all(np.diff([r['max_mm'] for r in mm])>0)
    wind=read(here/'wind.json')
    x=np.array([r['frame'] for r in keys])
    dz=1000*(np.array([r['position'][2] for r in keys])-base)
    motion=Image.new('RGB',(1650,434),'#111923')
    g=ImageDraw.Draw(motion)
    def label(p,s):g.text(p,s,font=ImageFont.load_default(size=18),fill='#e1e8ef')
    label((38,20),'Scene 2    /    F391 - 545    /    camera Z (mm)    /    240 Hz')
    label((38,52),'XY, rotation & focal length locked    /    final shock F541')
    xp=64+10*(x-391)
    for y in [-12,-9,-6,-3,0,3,6]:
        g.line((64,190-y*14,1610,190-y*14),fill='#405063')
        label((24,180-y*14),str(y))
    for item in mm:
        px=64+10*(item['start']-391)
        g.line((px,94,px,380),fill='#8b6736')
        label((px-7,390),f"F{item['start']}")
    g.line(list(zip(xp,190-dz*14)),fill='#f9d280',width=3)
    motion.save(qa/'vertical.png')
    summary=dict(shots=shots,measured=mm,additional_oats=len(ticket['oats']),outside_sole_min_mm=1000*margin,
              pressure_before_strike=0,ground_gap_mm=sole['gap_mm'],wind_samples=len(wind['samples']),
              bend_degrees=max(q['tilt'] for q in wind['samples']),terminal_delta=read(here/'trajectory.json')['terminal']['delta'])
    if (here/'survey.json').exists():
        survey=read(here/'survey.json')
        if 'near_m' in survey:
            summary['nearest_vertex']=min(survey['near_m'],key=lambda r:r[1])
            summary['visible_body_first']=next((r for r in survey['enter'] if r[1]),None)
            summary['interval']=[survey['enter'][0][0],survey['enter'][-1][0]]
            summary['screen_samples']=len(survey['enter'])
    if all((here/f'frames/{n:04}.png').exists() for n in range(522,546)):
        means=[[n,float(np.asarray(Image.open(here/f'frames/{n:04}.png')).mean())] for n in range(522,546)]
        summary['rgb_means']=means
        assert min(m for _,m in means)>12
    print(summary)
    (qa/'ground.json').write_text(json.dumps(summary,indent=2))


if __name__=='__main__':run(sys.argv[1])
