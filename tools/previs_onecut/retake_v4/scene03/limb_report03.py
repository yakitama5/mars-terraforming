"""補助リグの数値と画面に入る期間の分離。実頂点の外れ値を残す。"""
from source03 import *
import sys
sys.path.insert(0,str(PRIOR))
from lab import plot
import numpy as np

contact=read(BANK/'contacts.json')['rows']
pads=read(BANK/'pads.json')
rows=pads['rows']
t=np.asarray([r['f']for r in rows])
base=np.asarray([[q['rebuilt']for q in r['limbs']]for r in rows])
feet=np.asarray([[q['min_height_m']for q in r['limbs']]for r in rows])
stances=np.asarray([[q['stance']for q in r['limbs']]for r in rows])
names=['LH','LF','RH','RF']
plot(BANK/'pads.png','実メッシュ足底と支持脚・毛の遅れ',t,[
 ('feet',{'support':stances.sum(axis=1)}),
 ('mm',{n:v*1000 for n,v in zip(names,feet.T)}),
 ('mm',{n:v*1000 for n,v in zip(names,(feet*stances).T)}),
 ('mm',{n:v*1000 for n,v in zip(names,((feet-base)*stances).T)}),
 ('key',{n:v for n,v in zip(['chest','pelvis','hair 1','hair 2','hair 3','hair 4'],np.asarray([q['hair']for q in rows]).T)})],[0,14,24,78,102])
def check(begin,end):
    active=[q for q in rows if begin<=q['f']<=end]
    measurements={}
    for i,name in enumerate(names):
        hit=[(q['f'],q['limbs'][i])for q in active if q['limbs'][i]['stance']]
        world=np.array([r['sole_xyz']for f,r in hit])
        drift=np.linalg.norm(np.diff(world,axis=0)[:,:2],axis=1)[np.diff([f for f,p in hit])<.5]
        measurements[name]=dict(max_joint_m=max(r['joint_delta_m']for f,r in hit),
            peak_gap=max((r['min_height_m'],f)for f,r in hit),min_gap=min((r['min_height_m'],f)for f,r in hit),
            max_drift_mm=float(drift.max()*1000))
    for i,n in enumerate('ABC'):
        crew={q['f']:q['crew'][i]for q in contact if begin<=q['f']<=end}
        measurements[n]=dict(min_ground=min((r['ground_m'],f)for f,r in crew.items()),
            integer_min_ground=min((r['ground_m'],f)for f,r in crew.items() if f%1==0))
        for span in (.5,1.,1.25):
            samples=[(np.linalg.norm(np.subtract(r['toe'][:2],crew[f-r['support']]['toe'][:2])),f)
                      for f,r in crew.items() if abs(r['support'])<=span and f-r['support'] in crew]
            measurements[n][str(span)]=dict(max=max(samples),p95=float(np.quantile([v for v,f in samples],.95)))
    return measurements
dump(BANK/'limb_report.json',dict(full=check(-16,121),visible=check(0,78),hair=pads['fur_span']))
