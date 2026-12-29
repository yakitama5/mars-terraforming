"""接合後に再測定した検査点から接地・飛行・支持中の浮きと滑りを集計。"""
from source03 import *
import sys
sys.path.insert(0,str(PRIOR))
from lab import plot
import numpy as np

def balance():
    rows=read(BANK/'contacts.json')['rows']
    # 高密度の槍検査では毛束を取り除いている。実際の毛・足底は同じ時刻の原板から独立再評価。
    skin=read(BANK/'pads.json')
    pads={q['f']:q for q in skin['rows']}
    sampled=[r for r in rows if r['f']in pads]
    for r in sampled:
        q=pads[r['f']]
        r['fur']=q['hair']
        for a,b in zip(r['legs'],q['limbs']):
            a.update(height_m=b['min_height_m'],sole_center=b['sole_xyz'])
    t=np.asarray([r['f']for r in rows])
    values=lambda k:np.asarray([r[k]for r in rows])
    panel=lambda k:{n:a for n,a in zip('xyz',values(k).T)}
    crew=lambda k:np.asarray([[q[k]for q in r['crew']]for r in rows])
    elephant=lambda k:np.asarray([[q[k]for q in r['legs']]for r in rows])
    names='ABC'
    stance=elephant('support')
    gaps=elephant('height_m')
    full=np.isin(t,list(pads))
    gaps[~full]=np.stack([np.interp(t[~full],t[full],v[full]) for v in gaps.T],axis=1)
    fur=values('fur')
    fur[~full]=np.stack([np.interp(t[~full],t[full],v[full])for v in fur.T],axis=1)
    skin=values('body_to_axis_m')
    distance=values('feet_to_axis_m')
    report=dict(count=len(rows),hits=crew('intersections').sum(axis=0).tolist(),
                impact=read(BANK/'impact_scan.json')['ground_f'],buried_max_m=float(values('embedded_m').max()),
                shaft_gap_min_m=float(values('shaft_min_m').min()),max_depth_m=float(-values('clearance_m').min()),
                elephant_skin_min_m=float(skin.min()),feet_to_axis_min_m=distance.min(axis=0).tolist(),
                support_min=int(stance.sum(axis=1).min()),sole_min_mm=float(gaps.min()*1000),
                stance_max_mm=float(gaps[stance&full[:,None]].max()*1000),actors={},fur_range=np.ptp(fur,axis=0).tolist())
    for i,n in enumerate(names):
        age=crew('support')[:,i]
        plant=np.abs(age)<=1.25
        foot=crew('toe')[:,i]
        at=t-age
        mask=np.interp(at,t,np.arange(len(t))).round().astype(int)
        d=np.linalg.norm(foot[:,:2]-foot[mask,:2],axis=1)
        valid=plant&(at>=t[0])&(at<=t[-1])
        low=crew('ground_m')[:,i]
        report['actors'][n]=dict(no_staff=bool(not crew('held')[:,i].any()),
            locked_drift_mm=max(r['crew'][i]['locked_shift_mm']for r in rows) if i!=1 else None,
            wrist_max_mm=max(max(r['crew'][i]['wrist_mm'].values())for r in rows),
            slip_max_mm=float(d[valid].max()*1000),sole_min_mm=float(low.min()*1000),stance_max_mm=float(low[valid].max()*1000))
    dump(BANK/'summary.json',report)
    print(report)
    plot(BANK/'load.png','延長した足場　支持と歩幅・着地・毛の遅れ',t,[
        ('feet',{'support':stance.sum(axis=1)}),
        ('mm',{n:p*1000 for n,p in zip(('LH','LF','RH','RF'),gaps.T)}),
        ('mm',{n:p*1000 for n,p in zip('ABC',crew('ground_m').T)}),
        ('m',{'body':skin,'feet':distance.min(axis=1)}),
        ('key',{n:p for n,p in zip(('chest','pelvis','hair 1','hair 2','hair 3','hair 4'),fur.T)})],[0,2.865591,14,24,78,102])
    q=(t>=0)&(t<=16)
    plot(BANK/'impact.png','刺し口と石突き　動く支点と減衰振動',t[q],[
        ('m',{'tip':values('clearance_m')[q],'shaft':values('shaft_min_m')[q],'buried':values('embedded_m')[q]}),
        ('m',{n:v[q]-v[q][0]for n,v in panel('tip').items()}),
        ('m',{n:v[q]-v[q][0]for n,v in panel('butt').items()}),
        ('unit',{n:v[q]for n,v in panel('axis').items()})],[2.75,2.865591,3.25,5,10,15])
if __name__=='__main__':balance()
