"""再利用前の旧軌道への復帰と姿勢・速度を比較する。"""
import sys,json,numpy as np
from pathlib import Path
p=Path(sys.argv[-1])
def read(name):return json.loads((p/(name+'.json')).read_text())
def norm(v):return np.linalg.norm(v,axis=-1)
a,b=read('old_join'),read('new_join')
t=np.array([r['frame']for r in a])
def take(rows,k):
    return np.asarray([list(r[k].values())for r in rows])
x,y=take(a,'bones'),take(b,'bones')
u,v=take(a,'rotations'),take(b,'rotations')
t0=t>=705
elbow=list(a[0]['bones']).index('R_Forearm')
def vector(P):return P[:,elbow]
idx=np.where(t==705)[0][0]
record=dict(count=int(t0.sum()),bones=len(a[0]['bones']),max_delta_mm=norm(y[t0]-x[t0]).max()*1000,
            max_quaternion_component=abs(u[t0]-v[t0]).max(),
            velocity_change_mps=norm(np.diff(y[t0]-x[t0],axis=0)).max()*480,
            elbow_mm=1000*norm(vector(y)[idx+16]-vector(y)[idx]),elbow=[])
for f in [704.,704.5,704.9375,705.,705.0625,705.5,705.75,706.,706.25,706.5,707.]:
    i=np.where(t==f)[0][0]
    record['elbow'].append(dict(frame=f,world_m=list(vector(y)[i]),difference_mm=1000*norm(vector(y)[i]-vector(x)[i]),
                               speed_mps=norm(np.gradient(vector(y),axis=0)[i])*480,old_mps=norm(np.gradient(vector(x),axis=0)[i])*480))
if (p/'after_surface.json').exists():
    s=[v for v in read('after_surface')if 'overlap'in v]
    record['mesh']=[dict(frame=v['frame'],head=v['overlap']['head_arm'],arm=v['overlap']['exposed_names'])for v in s]
if (p/'release.json').exists():
    g=read('release')
    record['release_hits']=sum(v['hits']for v in g)
    record['release_samples']=len(g)
print(record['max_delta_mm'],record['velocity_change_mps'],record['elbow_mm'])
(p/'join.json').write_text(json.dumps(record,indent=2))
