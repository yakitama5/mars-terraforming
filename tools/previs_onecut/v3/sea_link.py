"""同じ海の最後の原画と次の原画を別プロセスで解き直して照合。"""
import hashlib
import json
import numpy as np
from swell import seconds,spectrum
from pathlib import Path


def summary(water,sky,n):
    reference=water.handoff(n)
    reference['spectrum']=list(spectrum())
    reference['spectrum_units']='波数/m、角周波数/s、振幅m、進行方向x・y、初期位相rad'
    reference['ior']=1.333
    reference['absorption_m_inv']=[.29*(1.-x) for x in (.13,.68,.88)]
    for row,frame in zip(reference['profile'],[n-1,n,n+1],strict=True):
        p,v,foam,jac=water.wave.solve(seconds(frame))
        row.update(frame=frame,grid_sha256={key:hashlib.sha256(a.tobytes()).hexdigest()
            for key,a in zip(('position','velocity','foam','jacobian'),(p,v,foam,jac))})
        j,i=len(p)//3,p.shape[1]//2
        points=[]
        for dx in (-189,-87,0,87,189):
            s=i+dx
            d=np.cross(p[j,s+1]-p[j,s-1],p[j+1,s]-p[j-1,s])
            points.append(dict(position=p[j,s].tolist(),velocity=v[j,s].tolist(),
                          normal=(d/np.linalg.norm(d)).tolist(),foam=float(foam[j,s])))
        row['probes']=points
    return dict(sea=reference,sky=sky.state(n),sky_next=sky.state(n+1))


def verify(water,sky,state,frame,folder):
    reference=summary(water,sky,frame)
    errors=[]
    for key in ('sea','sky','sky_next'):
        if json.loads(json.dumps(reference[key]))!=state[key]:
            errors.append(key)
    result=dict(verdict='FAIL' if errors else 'PASS',errors=errors,**reference)
    (folder/'water_entry.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    if errors:
        raise ValueError(('波・月または雲の時刻が一致しない',errors))
    return result
