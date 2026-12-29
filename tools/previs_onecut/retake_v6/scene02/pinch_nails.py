"""評価後の爪甲と、末節の面のつながりを同一三角形で比較する。"""
import json,sys
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
g=np.load(out/'distal.npz')
p=g['rest']
x,y,z=p.T
n=g['nail']
f=g['faces']
frames=g['frames']
poses=g['positions'].astype(float)
def normals(q):
    return np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
def lengths(q):
    return np.linalg.norm(q-np.roll(q,1,axis=1),axis=2)
def adjacent(f):
    edges=np.sort(np.vstack([f[:,[0,1]],f[:,[0,2]],f[:,[1,2]]]),1)
    sort=np.lexsort(edges.T)
    both=np.where((edges[sort][1:]==edges[sort][:-1]).all(1))[0]
    return sort[both[:,None]+[0,1]]%len(f)
def angles(nn,pairs):
    unit=nn/np.linalg.norm(nn,axis=1)[:,None]
    return np.rad2deg(np.arccos(np.clip((unit[pairs[:,0]]*unit[pairs[:,1]]).sum(1),-1,1)))
result={}
for name,center in zip(['little','ring','middle','index','thumb'],[-46,-17,17,48,60]):
    digit=(abs(x-center)<12)&((z<1)if center<60 else(z>3))
    main=(n>(.5 if center==-46 else .6))&digit
    if name=='index':main=(n>.6)&(x>32)&(z<0)
    vicinity=(np.linalg.norm(p-p[main].mean(0),axis=1)<20)&(abs(x-center)<15)&((z<4)if center<60 else(z>3))
    group=f[vicinity[f].all(1)]
    pairs=adjacent(group)
    inner=main[group].all(1)
    if name=='index':assert main.sum()==135 and inner.sum()==231
    if "--location" in sys.argv:
        print(name,p[group[pairs[np.argmax(angles(normals(poses[-1][group]),pairs))]]].mean((0,1)).round(2))
    central=group[inner]
    reference=lengths(p[central])
    loose=lengths(p[group])
    a=p[main]-p[main].mean(0)
    records=[]
    for t,q in zip(frames,poses):
        ns=normals(q[group])
        area=.5*np.linalg.norm(ns[inner],axis=1).sum()
        theta=angles(ns,pairs)
        edges=lengths(q[central])/reference
        centroid=q[main].mean(0)
        b=q[main]-centroid
        left,s,right=np.linalg.svd(a.T@b)
        r=left@right
        assert np.linalg.det(r)>.9999
        fit=np.linalg.norm(a@r-b,axis=1)
        edge=lengths(q[group])/loose
        records.append(dict(frame=float(t),area=float(area),error_mm=float(fit.max()),
            strain=float(abs(edges-1).max()),max_fold=float(theta.max()),p99_fold=float(np.percentile(theta,99)),
            edge_span=[float(edge.min()),float(edge.max())],center=centroid.tolist(),
            rotation=float(np.rad2deg(np.arccos(np.clip((r.trace()-1)/2,-1,1))))))
    result[name]=dict(vertices=int(main.sum()),faces=len(central),shell=len(group),values=records)
    print(name,main.sum(),len(central),'area',np.round([min(v['area'] for v in records),max(v['area']for v in records)],4),
        'F687.125/688',[round(v['area'],4)for v in records if v['frame'] in (687.125,688)],
        'peak',np.round([max(v[k] for v in records)for k in ['strain','error_mm','max_fold','p99_fold']],5))
(out/'nails.json').write_text(json.dumps(result,ensure_ascii=False))
