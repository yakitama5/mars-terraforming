"""天板上の部材を連結成分に分け、支持点と各部材間の実距離を測る。"""
import numpy as np

def components(p,t):
    q,x=np.unique(p,axis=0,return_inverse=True)
    x=x.reshape(-1)
    ids=np.arange(len(q))
    a,b=x[t.ravel()],x[np.roll(t,1,axis=1).ravel()]
    while True:
        old=ids.copy()
        np.minimum.at(ids,a,old[b])
        np.minimum.at(ids,b,old[a])
        ids=ids[ids]
        if (ids==old).all():break
    tag=ids[x]
    from collections import Counter
    return [(tag==k,tag[t[:,0]]==k)for k,_ in Counter(tag[t[:,0]]).most_common()]

if __name__=='__main__':
    from sections import ROOT
    import sys
    a=np.load(ROOT/sys.argv[1]/'layout.npz')
    for key in a.files:
        if key.endswith('_tri'):continue
        p,t=a[key],a[key+'_tri']
        parts=components(p,t)
        print(key,len(parts))
        for i,(v,f)in enumerate(parts[:15]):
            xyz=(p[v]-[0.,0.,.78])*1000
            print(i,f.sum(),xyz.min(0).round(2),xyz.max(0).round(2))
