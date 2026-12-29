"""固定乱数の散水設備から周期ごとの放出条件を復元する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import deluge_bake as sim
from scud import pulse,pattern,ballistic
import numpy as np
from ascent import height
OUT=sim.ROOT/'steel01'
w,b=sim.rig()
p=w.port[:,:3]+.072*w.noise
rows=[]
def append(stage,born,origin,velocity,size,period,port,start=None):
    keep=(size>0)&(born<=527)
    if stage>=2:keep&=(born+30*b.period>253)&(born<479)
    elif stage==0:keep&=(born>66)&(born<461)
    else:keep&=(born>73)&(born<468)
    ids=np.flatnonzero(keep)
    if not len(ids):return
    qty=np.broadcast_to(period,born.shape)
    start=born if start is None else start
    x=np.column_stack([ids,born[ids],np.full(len(ids),stage),start[ids],qty[ids],
                       origin[ids],velocity[ids],size[ids],np.broadcast_to(port,born.shape)[ids]])
    rows.append(x)
outlets=sim.spray.OUTLETS
port=np.linalg.norm(w.port[:,None,:3]-outlets[None,:,:3],axis=2).argmin(1)
for k in range(1,30):
    born=(k-w.epoch)*w.period*30.-97
    h=born+97.
    pressure=sim.drizzle.pressure(h)
    v=w.port[:,3:]*(1.+.134*np.sin(.45*h[:,None]))+w.noise*(1.179+.486*pulse((h-241.)/18.)[:,None])
    v[:,2]*=.4+.6*pressure
    append(0,born,p,v,w.size*pressure*sim.spray.value_noise((h-163.)/11.),w.period,port)
    x,v,phase,r=w.scatter
    born=(k-phase)*30.-97.
    v0,_=pattern(x,v*(.84+.36*pulse((born-144.)/18.)[:,None]),np.zeros(len(x)),born)
    append(1,born,x,v0,r*sim.drizzle.pressure(born+90),1.,-1)
    born=(k-b.epoch)*b.period*30.
    z=np.zeros(len(born))
    v0,_=pattern(b.p,b.v,z,born)
    v0,spread=ballistic(b,z,born,v0)
    append(2,born,b.p,v0,b.radius*b.landed*spread,b.period,-1)
    append(3,born,b.source,b.surge,b.radius*b.landed,b.bounds,b.port,born-b.bounds*30.)
a=np.vstack(rows)
print('EMITTED',np.unique(a[:,2],return_counts=True))
np.save(OUT/'tracks.npy',a)
np.save(OUT/'ports.npy',outlets)
np.save(OUT/'height.npy',np.array([height(f/8.) for f in range(600*8)],'f'))
