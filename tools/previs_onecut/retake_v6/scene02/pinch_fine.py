"""F688の左右で接触した同じ頂点を追う。面の重心移動と表皮の動きを混同しない。"""
import json,sys
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
data=json.loads((out/'release.json').read_text())[1:]
ts=np.array([r['frame']for r in data])
assert np.all(np.diff(ts)==1/256.)
summary=dict(count=len(data),self_hits=sum(r['self_hits']for r in data),
             shaft_hits=sum(r['shaft_hits']for r in data),
             nearest_mm=min(r['min_gap_mm']for r in data if r['min_gap_mm'] is not None))
for k in ('index','thumb','palm'):
    f=next(r['frame'] for r in data if r[k+'_area']==0)
    summary[k]=dict(release=f,returns=sum(r['frame']>f and r[k+'_area']>0 for r in data))
for k in ('index_pad','thumb_pad','index','thumb','wrist'):
    pts=np.array([r['tips'][k]['point_mm']for r in data])
    j=int(np.where(ts==688)[0][0])
    vel=np.diff(pts,axis=0)*7.68
    jumps=np.linalg.norm(np.diff(vel,axis=0),axis=1)
    tangent=np.linalg.norm(np.diff(pts,4,axis=0),axis=1)*3.84
    summary[k+'_track']=dict(max_jump=float(jumps.max()),at_peak=float(ts[jumps.argmax()+1]),
             jump_688=float(jumps[j-1]),tangent_688=float(tangent[j-2]),
             points_mm={str(t):p.tolist()for t,p in zip(ts,pts) if t*32%1==0})
    if k.endswith('_pad'):
        summary[k+'_track']['gap_mm']={str(r['frame']):r['fixed_gap_mm'][k] for r in data if r['frame']*32%1==0}
(out/'tracking.json').write_text(json.dumps(summary,indent=2))
print({k:v for k,v in summary.items() if not k.endswith('_track')})
for k,v in summary.items():
    if k.endswith('_track'):
        print(k,*[round(v[c],5) for c in ['max_jump','at_peak','jump_688','tangent_688']])
