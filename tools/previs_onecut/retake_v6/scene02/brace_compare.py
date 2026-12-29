"""比較用の集約値。brace_report で出した全時刻平均と離手時刻を分ける。"""
import sys,json
from pathlib import Path
import numpy as np
out=Path(sys.argv[-1])
def load(name):return json.loads((out/(name+'.json')).read_text())
def norm(v):return np.linalg.norm(v,axis=-1)
def compare(label):
    data=load(label)
    m=load(label+'_surface')
    t=np.array([r['frame']for r in data])
    pos={k:np.array([r[k]for r in data])for k in data[0]if k!='frame'}
    d=np.array([.165,.986,0.])
    d/=norm(d)
    pitch=np.array([0.,0.,1.])
    u=pos['R_Upperarm']-pos['R_Forearm']
    v=pos['R_Hand']-pos['R_Forearm']
    inner=np.degrees(np.arctan2(norm(np.cross(u,v)),(u*v).sum(1)))
    arm=[]
    for f in (687.,687.375,687.5,688.,688.5,689.):
        i=np.flatnonzero(t==f)[0]
        arm.append(dict(frame=f,inner=inner[i],lag_mm=float(-v[i]@d)*1000))
    active=(t[1:]>=684.375)&(t[1:]<=691.25)
    peaks={k:float((norm(np.diff(pos[k],axis=0))*30/np.diff(t))[active].max())for k in ('R_Calf','R_Foot','right','L_Hand','L_Forearm')}
    profile=[]
    for r in m:
        f=r['frame']
        if f%.5:continue
        i=np.flatnonzero(t==f)[0]
        hip=pos['L_Thigh'][i]
        shin=pos['L_Calf'][i]-pos['L_Foot'][i]
        center=np.asarray(r['center'])-pos['L_Foot'][i]
        leg=hip-pos['L_Foot'][i]
        profile.append(dict(frame=f,center_mm=[center@d*1000,center[2]*1000],hip_mm=[leg@d*1000,leg[2]*1000],
                            knee_mm=[shin@d*1000,shin[2]*1000],ground_mm=r['gap_mm']))
    samples=[(r['frame'],r['overlap'])for r in m if 'overlap'in r]
    cuts={}
    for f,r in samples:
        rays=r['rays']
        for (name,length,index),point in zip(rays['segments'],rays['rest_xyz']):
            cuts.setdefault(name,[]).append([f,length,*point])
    groups={}
    for name,rows in cuts.items():
        a=np.asarray(rows)
        groups[name]=dict(total=len(rows),length=a[:,1].sum(),min_z=a[:,4].min(),max_z=a[:,4].max(),
                          mean_z=a[:,4].mean(),median_z=np.median(a[:,4]),over_423=int(np.sum(a[:,4]>=423)))
    return dict(arm=arm,peak_mps=peaks,profile=profile,groups=groups,
                samples=len(samples),tested=sum(r['rays']['tested']for f,r in samples),
                exposed=sum(r['rays']['exposed_arm']for f,r in samples),
                coat=sum(r['rays']['coat']for f,r in samples),
                pairs=[dict(frame=f,names=r['exposed_names'],pairs=r['exposed_pairs'])for f,r in samples if r['exposed_pairs']])
(out/'comparison.json').write_text(json.dumps({k:compare(k) for k in ('before','after')},indent=2))
