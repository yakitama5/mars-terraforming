"""固定の面集合で交差した場所を比較する。"""
import json,sys
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
inputs=[base/'crook01',base/'crook05',out]
def read(folder):
    meta=np.load(folder/'mesh.npz')
    p=meta['rest']*1000
    skin=meta['skin']
    q={r['frame']:r for r in json.loads((folder/'series.json').read_text())}
    data={}
    for t,r in q.items():
        if r['total']==0:
            data[t]=[]
            continue
        v=np.asarray(r['pairs'])
        center=p[v].mean(1)
        x,y,z=center.T
        kind=np.full(len(x),'inner',dtype='<U12')
        kind[(x< -45)&(z<685)]='lower'
        kind[(x< -45)&(z>=685)]='upper'
        kind[x>40]='front'
        kind[(skin[v]>.9).all(1)]='skin'
        data[t]=[(a,t,*b)for a,b in zip(kind,center)]
    return data
old={**read(inputs[0]),**read(inputs[1])}
new=read(out)
agg=[]
for lo,hi in [(624,655),(655.5,684.5),(685,690.99),(691,700.99),(701,705.25),(705.5,725)]:
    frames=[f for f in new if f in old and lo<=f<=hi]
    if not frames:continue
    print(lo,len(frames),end=' ')
    line=dict(start=lo,end=hi,frames=len(frames))
    for tag in ['skin','lower','upper','front','inner','total']:
        a,b=[sum(r[0]==tag or tag=='total' for f in frames for r in sample[f]) for sample in [old,new]]
        line[tag]=[a,b]
        print(tag,a,b,end='  ')
    print()
    agg.append(line)
(out/'difference.json').write_text(json.dumps(agg,indent=2))
for tag in ['lower','upper','inner']:
    q=np.array([r[2:]for data in new.values() for r in data if r[0]==tag])
    if len(q):
        pos,n=np.unique(np.round(q/6).astype(int)*6,axis=0,return_counts=True)
        print(tag,np.c_[pos,n][n.argsort()[::-1][:8]].tolist())
