"""部位別に同じコマ幅の二階中心差分で比較する。"""
from pathlib import Path
import sys,json
import numpy as np
p=Path(sys.argv[-1])
def read(path):
    rows=json.loads((path/'after.json').read_text())
    rows=[v for v in rows if 685.<=v['frame']<=691.]
    t=np.asarray([r['frame']for r in rows])
    assert len(t)==385 and (np.diff(t)==1./64).all()
    series={k:np.asarray([r[k]for r in rows])for k in ('R_Upperarm','R_Forearm','R_Hand','grip')}
    series['relative']=series['R_Hand']-series['grip']
    values={}
    for name,points in series.items():
        window=[]
        for n in (1,2,4,8,16,32,64):
            dt=n/1920.
            a=(points[:-2*n]-2*points[n:-n]+points[2*n:])/dt**2
            v=np.linalg.norm(a,axis=1)
            dates=t[n:-n]
            i=int(np.argmax(v))
            window.append(dict(step_frames=n/64,span_ms=dt*2000,peak=v[i],peak_frame=dates[i],
                               at_release=v[dates==688].item(),rms=float(np.sqrt(np.mean(v**2)))))
        values[name]=window
    return values
result={f:read(p.parent/f)for f in ('brace10',p.name)}
(p/'windows.json').write_text(json.dumps(result,indent=2))
for n in result[p.name]:
    print(n)
    for b,a in zip(*[q[n]for q in result.values()]):
        print(b['step_frames'],*(round(s,2)for s in (b['peak'],a['peak'],a['peak_frame'],b['at_release'],a['at_release'])))
