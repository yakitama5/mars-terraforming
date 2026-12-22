"""月に重なる三次元の雲だけを視線に沿って積分し、遮光の偏りを数値化。"""
from functools import lru_cache
import numpy as np
import openvdb


@lru_cache(maxsize=3)
def density(path):
    grid=openvdb.read(path,'density')
    v=np.zeros((1024,76,96),dtype='f')
    grid.copyToArray(v,ijk=(-512,-38,-48))
    return v


def integrate(eye,ray,matrix,field,base,depth):
    # 雲の局所Yが奥行き。各セル中央で視線のX,Zを測り、隣接4点から密度を得る。
    inv=np.linalg.inv(matrix)
    r=ray@inv[:3,:3].T
    origin=eye@inv[:3,:3].T+inv[:3,3]
    tau=np.zeros(len(ray))
    if np.min(r[:,1])<=0.:
        raise ValueError('雲の基底が月と逆向き')
    for j in range(field.shape[1]):
        t=(j-38-origin[1])/r[:,1]
        x=origin[0]+r[:,0]*t+512.
        z=origin[2]+r[:,2]*t+48.
        mask=(t>0.)&(x>=0.)&(z>=0.)&(z<95.)&(x<1023.)
        if not np.any(mask):
            continue
        a=x[mask].astype(int)
        b=z[mask].astype(int)
        u=x[mask]-a
        v=z[mask]-b
        lo=(1.-u)*field[a,j,b]+u*field[a+1,j,b]
        hi=(1.-u)*field[a,j,b+1]+u*field[a+1,j,b+1]
        altitude=eye[2]+ray[mask,2]*t[mask]
        q=np.clip((altitude-base)/(.044*depth),0.,1.)
        tau[mask]+=((1.-v)*lo+v*hi)*q**3*(10.-15.*q+6.*q*q)
    return tau/r[:,1]


def measure(cam,sky,settings):
    eye=np.array(cam.matrix_world.translation)
    forward=np.array(sky.orb.matrix_world.translation)-eye
    right=np.array(cam.matrix_world.to_3x3().col[0])
    up=np.array(cam.matrix_world.to_3x3().col[1])
    u,v=np.meshgrid(np.linspace(-.998,.998,54),np.linspace(-.998,.998,54))
    disk=u*u+v*v<=1
    rays=forward+sky.orb.scale.x*(right*u[disk,None]+up*v[disk,None])
    rays/=np.linalg.norm(rays,axis=1,keepdims=True)
    bounds=[]
    for (o,(_,cover,_,base,_)),row in zip(sky.banks,settings,strict=True):
        data=density(str(sky.files[row[0]]))
        length=integrate(eye,rays,np.array(o.matrix_world),data,base.default_value,row[1])
        bounds.append(length*row[-1]*cover.default_value/o.scale.y)
    total=sum(bounds)
    trans=np.exp(-total)
    return dict(rays=len(trans),average=float(trans.mean()),
                by_height=[float(trans[(v[disk]>=a)&(v[disk]<a+2/3)].mean()) for a in (-1.,-1/3,1/3)],
                coverage=float(np.mean(trans<.89)),opaque=float(np.mean(trans<.22)),
                layers=[float(np.max(col)) for col in bounds],
                percentiles=np.quantile(trans,[.01,.1,.5,.9,.99]).tolist())
