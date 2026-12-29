"""同一の三角面と、それにつながる面を原板の頂点座標で対応させる。"""
import json,sys
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
g=np.load(out/'distal.npz')
b=np.load(base/'pinch05/distal.npz')
p=g['rest'];x,y,z=p.T
idx=np.lexsort(b['rest'].T)[np.argsort(np.lexsort(p.T))]
assert np.array_equal(p,b['rest'][idx])
def sorted_faces(f):
    s=np.sort(f,1)
    return s[np.lexsort(s.T)]
f=g['faces']
assert np.array_equal(sorted_faces(idx[f]),sorted_faces(b['faces']))
assert np.array_equal(g['frames'],b['frames'])
q=g['positions'].astype(float);old=b['positions'][:,idx].astype(float)
n=g['nail']
def norms(a):
    return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
def angles(n,pairs):
    unit=n/np.linalg.norm(n,axis=1)[:,None]
    return np.rad2deg(np.arccos(np.clip((unit[pairs[:,0]]*unit[pairs[:,1]]).sum(1),-1,1)))
report={}
for name,center in zip(['little','ring','middle','index'],[-46,-17,17,48]):
    plate=(n>.14)&(abs(x-center)<10)&(z<1)
    pos=p[plate].mean(0)
    dist=np.linalg.norm(p-pos,axis=1)
    # 射影上で母指と重なる面を除き、補正領域から一周外まで検査する。
    v=(dist<26)&(abs(x-center)<15)&(z<4)
    affected=(dist<24)&(abs(x-center)<15)&(y>(15 if center==48 else 12))&(z<(0 if center==48 else 4))
    group=f[v[f].all(1)]
    edges=np.sort(np.vstack([group[:,[0,1]],group[:,[0,2]],group[:,[1,2]]]),1)
    sort=np.lexsort(edges.T)
    both=np.where((edges[sort][1:]==edges[sort][:-1]).all(1))[0]
    pairs=sort[both[:,None]+[0,1]]%len(group)
    pairs=pairs[affected[group[pairs]].any((1,2))]
    rec={}
    for w,a in [('before',old),('after',q)]:
        peak=[]
        for points in a:
            angle=angles(norms(points[group]),pairs)
            peak.append([angle.max(),np.percentile(angle,99)])
        rec[w]=np.max(peak,0).tolist()
    report[name]=rec
    print(name,rec)
for threshold in (.5,.6,.65):
    main=(x>32)&(z<0)&(n>threshold)
    region=f[main[f].all(1)]
    rec={'vertices':int(main.sum()),'faces':len(region)}
    for w,a in [('before',old),('after',q)]:
        area=[.5*np.linalg.norm(norms(points[region]),axis=1).sum()for points in a]
        rec[w]=[float(min(area)),float(max(area))]
    report['index_'+str(threshold)]=rec
    print(threshold,rec)
(out/'compare.json').write_text(json.dumps(report,indent=2))
