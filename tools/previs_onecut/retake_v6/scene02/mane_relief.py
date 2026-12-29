"""裾の折返し内側の接触を解く。元の面と似た向きを保ち、押し出す量を抑える。"""
import mane_probe as m
import numpy as np,json
m.load(0,655)
a,b=json.load(open(m.out/'cut02.json'))[0]['original'][0]
d=np.load(m.out/'cut02-655.npz')
idx=d['idx']
raw=m.xyz*1000
r=m.p.copy()
r[idx]=d['p']
origin=r[m.t[a,0]]
xyz=(r-origin)*1000
def until():
    affected=np.unique(m.t[[a,b]])
    near=np.where(np.linalg.norm(raw-raw[m.t[a,0]],axis=1)<8)[0]
    _,i,j=np.unique(raw[near],axis=0,return_index=True,return_inverse=True)
    inv=np.full(len(r),len(i))
    inv[near]=j.ravel()
    cells=np.flatnonzero(np.isin(m.t,near).any(1))
    cells=np.unique(np.r_[cells,a,b])
    T=m.t[cells]
    p=xyz[T]
    orth=lambda q: np.cross(q[...,1,:]-q[...,0,:],q[...,2,:]-q[...,0,:])
    unit=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-12)
    n=unit(orth((m.p[T]-origin)*1000))
    def obj(v):
        off=np.concatenate([v,np.zeros((len(v),1,3))],axis=1)
        P=p+off[:,inv[T]]
        N=unit(orth(P))
        ab=P[:,np.searchsorted(cells,a),0]-P[:,np.searchsorted(cells,b),0]
        dist=(ab*N[:,np.searchsorted(cells,b)]).sum(-1)
        dots=(N*n).sum(-1)
        return np.maximum(.12-dist,0.)**2+np.maximum(.43-dots,0.).__pow__(2).sum(1)+.0006*(v*v).sum((1,2))
    v=np.zeros((len(i),3));delta=np.eye(v.size).reshape(-1,*v.shape)*.00001
    for k in range(250):
        err=obj(v[None,:])[0]
        grad=((obj(v+delta)-err)/.00001).reshape(v.shape)
        for rate in [.15,.05,.015,.005,.001,.0001]:
            trial=v-rate*grad
            if obj(trial[None,:])[0]<err:
                v=trial;break
        else:break
    print(err,k)
    # F655 位置を原板オブジェクトへ近傍の写像で戻す。
    z=(raw[near]-raw[m.t[a,0]])
    map=np.linalg.lstsq(z,1000*(m.p[near]-m.p[m.t[a,0]]),rcond=None)[0]
    for row,col in zip(raw[near[i]],v@np.linalg.inv(map)):
        if np.linalg.norm(col)>.0005:print('   (',tuple(np.round(row.astype(float),4).tolist()),',',tuple(np.round(col,5).tolist()),'),')
until()
