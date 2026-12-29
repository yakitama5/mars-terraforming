"""独立審査の再現。着地探索と異なる既存プレーヤーで粒の支持点を全飛翔区間で検査。"""
import sys
import numpy as np
from deposit import choose,eject06,read,sha,dump

def check(version,steps=128):
    choose(version)
    g=eject06.Ground()
    c=eject06.Cloud(g)
    rows=[]
    evidence=read(eject06.DST/'evidence.json')
    assert evidence['paths']==sha(eject06.DST/'paths.npz')
    assert evidence['ground']==sha(eject06.DIR/'floor.npz')
    for p,v,b,dt in ((c.p,c.v,c.born,c.first),(c.q,c.rebound,c.born+30*c.first,c.second)):
        active=dt>0
        count=int(active.sum())
        lo=np.full(len(b),np.inf)
        for j in range(1,steps):
            gap=g.clearance(p,v,b,dt*(j/steps),c.edge)
            np.minimum(lo,gap*1000,out=lo)
        ids=np.flatnonzero(active&(lo<-.00001))
        if len(rows):
            suspect=np.union1d(ids,np.array([143199,128496]))
            t=np.arange(1,1024)[None,:]/1024.
            k=np.repeat(suspect,t.size)
            d=g.clearance(p[k],v[k],b[k],(dt[suspect,None]*t).ravel(),c.edge[k])*1000
            lo[suspect]=np.minimum(lo[suspect],d.reshape(-1,t.size).min(axis=1))
            ids=np.flatnonzero(active&(lo<-.00001))
        r=dict(active=count,minimum_mm=float(np.min(lo[active])),failed=len(ids),particles=ids.tolist())
        if len(rows):r.update(details={str(i):float(lo[i])for i in [143199,128496]})
        rows.append(r)
        print('CHECK',version,count,len(ids),r['minimum_mm'],flush=True)
    events=[]
    for i,f in [(143199,160.33255748),(128496,116.14265749)]:
        state,_,shown=c.state(f)
        gap=state[i,2]-c.edge[i]-g.height(*state[i:i+1,:2].T,f)[0]
        events.append(dict(id=i,F=f,end=float(c.stop[i]),clearance_mm=float(1000*gap)))
    return dict(version=version,terrain=evidence['ground'],paths=evidence['paths'],samples=steps-1,segments=rows,at_time=events)

if __name__=='__main__':
    index=int(sys.argv[1])
    prior=check(5,32)
    after=check(index)
    dump(eject06.DST/'clearance.json',dict(before=prior,after=after,code=sha(eject06.Path(__file__))))
    assert prior['segments'][1]['failed']==50
    assert not any(r['failed'] for r in after['segments'])
    assert all(r['clearance_mm']>-.00001 for r in after['at_time'])
