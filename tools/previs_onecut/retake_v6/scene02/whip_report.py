"""投射位置、手と柄の速度差、肘の接線、角速度を比較する。"""
import json,sys
from pathlib import Path
import numpy as np

out=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'/sys.argv[-1]
def read(name):return json.loads((out/(name+'.json')).read_text())
def columns(rows):
    return {k:np.array([r[k]for r in rows])for k in rows[0]}
before,after=map(columns,map(read,['before','after']))
t=after['frame']
assert np.array_equal(t,before['frame']) and np.all(np.diff(t)==1/64)
norm=lambda v:np.linalg.norm(v,axis=1)
def metrics(d):
    stats={}
    for k in ('shoulder','elbow','wrist','grip','relative','elbow_q','wrist_q','shaft'):
        x=d[k].copy() if k!='relative' else d['wrist']-d['grip']
        if x.shape[1]==4:
            for a,b in zip(x,x[1:]):
                if a@b<0:b*=-1
            # 相対回転 q1 q0⁻¹ を世界軸の角速度に変換。
            x/=np.linalg.norm(x,axis=1,keepdims=True)
            a,b=x[:-1],x[1:]
            axis=a[:,:1]*b[:,1:]-b[:,:1]*a[:,1:]+np.cross(a[:,1:],b[:,1:])
            magnitude=norm(axis)
            v=axis*(3840*np.arctan2(magnitude,(a*b).sum(axis=1))/np.maximum(magnitude,1e-20))[:,None]
        else:v=np.diff(x,axis=0)*1920
        delta=norm(np.diff(v,axis=0))
        peak=norm(v).argmax()
        stats[k]=dict(peak=norm(v)[peak],frame=t[peak+1],change_688=delta[191],change_688_125=delta[199],
                      max_change=delta.max(),at=t[delta.argmax()+1],velocity=v[179:226].tolist())
    return stats
summary=dict(before=metrics(before),after=metrics(after),first_velocity_end=687.8125)
for key in ('before','after'):
    # 隣接変位には曲率の影響が入る。左右3点ずつで境界上の接線も推定。
    rel=summary[key]['relative']
    v=np.asarray(rel['velocity'])
    for j,frame in ((12,'688'),(20,'688_125')):
        left=1.5*v[j]-.5*v[j-1]
        right=1.5*v[j+1]-.5*v[j+2]
        rel['tangent_'+frame]=dict(left=left.tolist(),right=right.tolist(),delta=float(np.linalg.norm(left-right)))
for k in ('head','chest','shoulder','head_q','chest_q','grip'):
    diff=norm(before[k]-after[k])
    summary[k+'_change']=float(diff.max() if k!='grip' else diff[192::8].max())
summary['flight_change_mm']=float(max(norm(before['grip']-after['grip'])[192:])*1000)
summary['release_change_mm']=float(norm(before['grip']-after['grip'])[192]*1000)
summary['hold_error_mm']=float(max(norm(after['wrist']-after['socket'])[96:193])*1000)
if (out/'separation.json').exists():
    mesh=read('separation')
    summary.update({k:sum(v[k]for v in mesh)for k in ('self_hits','head_hits')})
    seq=read('grip')
    summary['shaft_hits']=sum(r['hits'] for r in seq)
    summary['wrist_from_rest_deg']=max(r['wrist_from_rest_deg']for r in seq)
for key in ('before','after'):
    for name,metrics in summary[key].items():
        print(key,name,*(round(metrics[k],5)for k in ('peak','frame','change_688','change_688_125','max_change','at')))
print({k:v for k,v in summary.items()if k not in ('before','after')})
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
