"""準備前に全露光の始端・中央・終端で氷片の飛行と包絡を照合する。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
from timeline import *
from brine import Ice
import numpy as np

def audit():
    ice=Ice()
    first=1000
    last=-1
    n=peak=0
    diff=0.
    envelopes=((16,42,6.54),(13,16,7.4),(10,13,9.01),(3.89,10,9.58),(0,3.89,7.62))
    near=np.full(len(envelopes),100.)
    for k in range(4*350,4*617):
        f=k*.25
        p,v,r,t=ice.flight(f)
        live=r[:,0]>0
        if not live.any():continue
        first=min(first,f)
        last=max(last,f)
        peak=max(peak,int(live.sum()))
        check=live&(t[:,0]>.001)&(t[:,0]<ice.life[:,0]-.001)
        dis=ice.flight(f+.003)[0]-ice.flight(f-.003)[0]
        if check.any():diff=max(diff,float(abs(dis[check]/.0002-v[check]).max()))
        dz=p[:,2]-ascent.height(f)
        dist=np.linalg.norm(p[:,:2],axis=1)-1.15*r[:,0]
        for i,(lo,hi,radius) in enumerate(envelopes):
            ids=live&(dz>=lo)&(dz<=hi)
            if ids.any():near[i]=min(near[i],min(dist[ids])-radius)
        n+=int(live.sum())
    print(first,last,n,peak,near,diff)
    assert diff<1e-5 and near.min()>0 and first>345 and last<617
    dump(OUT/'ignition26/frost.json',dict(program=sha(Path(__file__).with_name('brine.py')),
        start=first,last=last,peak=peak,samples=n,envelopes=envelopes,lower_bound=near.tolist(),
        finite_differences_m_s=diff))

if __name__=='__main__':audit()
