"""新旧の手首の軌道で接触領域と再近接を比較する。"""
from pathlib import Path
import json,sys
import numpy as np
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
def rows(d):
    return {r['frame']:r for r in json.loads((d/'release.json').read_text())[1:]}
old=rows(base/'pinch08')
now=rows(out)
def oppose(r):
    a,b=[np.array(r[k+'_center'][1:])for k in ('index','thumb')]
    return float(np.rad2deg(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1.,1.))))
rec={}
for key in ('index','thumb'):
    release=next(t for t,r in now.items()if not r[key+'_area'])
    held=[t for t in now if t<=688]
    max_area_change=max(abs(now[t][key+'_area']-old[t][key+'_area'])for t in held)
    max_center_change=max(float(np.linalg.norm(np.subtract(now[t][key+'_center'],old[t][key+'_center'])))for t in held)
    rec[key]=dict(release=release,max_area_change_mm2=max_area_change,max_center_change_mm=max_center_change,
            returns=[t for t in now if t>release and now[t][key+'_area']>0],
            area_at_throw=now[688][key+'_area'])
rec['opposition_at_throw']=oppose(now[688])
rec['opposition_min']=min(oppose(now[t]) for t in held)
rec['self_hits']=sum(r['self_hits']for r in now.values())
rec['shaft_hits']=sum(r['shaft_hits']for r in now.values())
rec['count']=len(now)
rec['start']=min(now)
rec['end']=max(now)
(out/'exit.json').write_text(json.dumps(rec,indent=2))
print(rec)
