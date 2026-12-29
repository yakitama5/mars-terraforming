from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prior07 import *
from approach07 import *
def extremes(t,v):
    return [float(v.min()),float(t[v.argmin()]),float(v.max()),float(t[v.argmax()])]
def inspect(t,p,q,head,gold):
    def report(k):
        n=30*8/k
        d=p[k:]-p[:-k]
        speed=np.linalg.norm(d,axis=1)*n/S
        u=d/np.linalg.norm(d,axis=1)[:,None]
        turn=np.degrees(np.arccos(np.clip((u[k:]*u[:-k]).sum(1),-1,1)))*8/k
        def omega(q):return np.degrees(4*np.arcsin(np.linalg.norm(q[k:]-q[:-k],axis=1)/2))*n
        return dict(speed=extremes(t[k:],speed),displacement=extremes(t[k:],np.linalg.norm(d,axis=1)),turn=extremes(t[k:],turn),
           pan=extremes(t[k:],omega(q)),head=extremes(t[k:],omega(head)))
    return {i:report(i)for i in [1,4,8]}
def continuous(a):
    a=np.array(a,float)
    return a*np.r_[1.,np.cumprod(np.sign((a[1:]*a[:-1]).sum(1)))][:,None]
def run(folder):
    lunar.metal(bpy.context.scene)
    h=read(PRIOR/'handoff.json');path=Passage(h)
    ts=np.arange(128,4497)/8
    p,q,l,focus,stop,ev=zip(*(path.camera(f)for f in ts))
    heads=[path.head(40+f)for f in ts]
    gold=np.array([a+b@GOLD for a,b in heads])
    p=np.array(p,dtype=float)
    r=inspect(ts,p,continuous(q),continuous([b for a,b in heads]),gold)
    print('VERIFIED speeds',r,flush=True)
    shifts=[standing(t)[-1]for t in ts if t<=116]
    d=np.linalg.norm(p/S-gold,axis=1)
    eye=np.array([projection(M.LocRotScale(V(x)/S,v,None),V(z),y)for x,v,y,z in zip(p,q,l,gold)])
    report=dict(camera=r,pin=PIN[:],shift=np.max(np.abs(shifts),axis=0).tolist(),framing=extremes(ts,d),
        front=list(zip(ts[::8],d[::8],eye[::8].tolist(),np.array(focus)[::8]/S)),entry=path.join.y.tolist(),derivative=path.join.v.tolist(),
        timing=extremes(ts,np.gradient([clock(t)[1]for t in ts])*8))
    dump(folder/'layout.json',report)
    print('STEP kinetics',report['framing'],report['shift'],report['timing'],flush=True)
    print('STEP derivative',path.join.v[0],flush=True)
if __name__=='__main__':run(start()[0])

