"""排気溝の縁で飛ぶ熱い微粒と逆光下で光る飛沫。時刻だけから同じ軌道を復元する。"""
from functools import lru_cache
import numpy as np
import cv2
from plume27.spark_psf import scatter as splat
from ignition26.countdown import IGNITION, LAUNCH, SHIFT, thrust
from ascent import height, smooth

def easing(x):
    q=np.clip(x,0.,1.)
    return q*q*(3.-2.*q)

@lru_cache(maxsize=1)
def particles():
    rng=np.random.default_rng(19690716)
    n=37375
    t=rng.uniform(.043,7.98,n)
    ring=rng.random(n)
    angle=rng.uniform(0.,np.pi*2,n)
    radial=(ring>.732)*rng.uniform(-1.97,-.14,n)+rng.normal(5.74,.641,n)
    origin=np.stack((radial*np.cos(angle),radial*np.sin(angle),rng.uniform(.026,.394,n)),axis=1)
    direction=angle+rng.normal(0.,.45,n)
    lateral=rng.uniform(3.7,27.,n)
    vertical=rng.uniform(3.,18.,n)*np.where(ring>.71,1.34,.89)
    velo=np.stack((lateral*np.cos(direction),lateral*np.sin(direction),vertical),axis=1)
    tau=rng.uniform(1.48,4.07,(n,1))
    life=rng.uniform(.086,.418,n)*np.where(ring>.91,1.43,1.)
    size=rng.random(n)**3.18
    heat=.49*rng.random(n)+.51*size
    color=np.stack((1.+.7*heat,.24+.69*heat,.027+.424*heat),axis=1)
    radiant=(1.34+25.7*size)*rng.uniform(.15,1.32,n)
    from plume27.cinders import bursts
    series=t,life,origin,velo,tau,color,radiant,size
    return tuple(np.concatenate((v,u))for v,u in zip(series,bursts()))

def trails(a,depth,camera,travel,n):
    h,w=depth.shape
    zero=dict(count=0,candidates=0,emax=0.,flux=0.,optical_length=0.)
    lift=height(a+SHIFT)
    age=(a-IGNITION)/30.
    active=(.219*smooth(age,.01,.28)+.781*thrust(a))*(1.-smooth(lift,1.6,22.6))
    if active<.0001:return None,zero
    t,life,origin,velo,tau,color,energy,size=particles()
    # 1/60秒をn分割した一区間の半幅。
    dt=1./(120.*n)
    idx=(age>t-dt)&(age<t+life+dt)
    if not idx.any():return None,zero
    time=(age-t[idx])
    d=tau[idx]
    g=np.array([0.,0.,-9.81])
    def location(u,lens):
        # 速度に比例する抵抗、重力。
        v_inf=g/d
        p=origin[idx]+(velo[idx]-v_inf)*(-np.expm1(-d*u)/d)+u*v_inf
        target=(p-lens[:3]) @ lens[3:12].reshape(3,3).T
        pixel=target[:,:2]*lens[None,12:14]/np.maximum(target[:,2:3],.01)+lens[None,14:16]-.5
        return pixel,target[:,2],p[:,2]
    u=np.maximum(time-dt,0.)
    v=np.minimum(time+dt,life[idx])
    opened,closed=travel if travel is not None else (camera,camera)
    l,sz,lh=location(u[:,None],opened)
    r,ez,rh=location(v[:,None],closed)
    if n>1:
        # 区間途中に生まれる／消える粒は、粒子だけでなく視点の移動も打ち切る。
        start=(u-time+dt)/(2.*dt)
        end=(time+dt-v)/(2.*dt)
        for frac,lens,age_at,pixel,z in ((start,closed,u,l,sz),(end,opened,v,r,ez)):
            partial=frac>1.e-9
            if partial.any():
                other,far,_=location(age_at[:,None],lens)
                pixel[partial]+=frac[partial,None]*(other[partial]-pixel[partial])
                z[partial]+=frac[partial]*(far[partial]-z[partial])
    cover=(np.minimum(l,r)<(w+4,h+4)).all(axis=1)&(np.maximum(l,r)>-4).all(axis=1)
    good=cover&(np.minimum(sz,ez)>.143)&(np.maximum(lh,rh)>.018)
    phase=np.clip(time/life[idx],0,1)
    distance=.5*(sz+ez)
    weight=(1.-easing((phase-.05)/.95))*np.minimum(1.,(v-u)/(2.*dt))*easing(time/.019)
    weight*=np.clip(19.6/np.maximum(distance,.35),.03,1.73)**2
    strength=active*weight*energy[idx]*(w/1280)**2
    # 消えかけの橙と、飛び出す最初の白い点。
    spectrum=color[idx]*(1.-phase[:,None]*np.array([.097,.681,.793]))
    strength*=.79+.21*np.sin(phase*8.25+size[idx]*13.84)
    width=np.clip(.475+.244*size[idx]+.18*(17./np.maximum(distance,7.5)-.62),.46,1.15)
    paths=np.column_stack((l,r,sz,ez,spectrum*strength[:,None],width))[good]
    if not len(paths):return None,zero
    return paths,dict(count=len(paths),candidates=int(idx.sum()),
                      optical_length=float(n*np.median(np.linalg.norm(paths[:,:2]-paths[:,2:4],axis=1))))


class SparkExposure:
    """体積の各露光と同じ時刻に遮蔽を積算する。過去の深度・蒸気画像は保持しない。"""
    def __init__(self):
        self.light=None
        self.details=None

    def add(self,a,depth,camera,fog,travel,n,index):
        paths,stats=trails(a,depth,camera,travel,n)
        if index==n//2:self.details=stats
        if paths is None:return
        # 火花のある領域と最大の錯乱円だけを展開する。
        h,w=depth.shape
        xy=paths[:,:4].reshape(-1,2)
        x,y=np.maximum(0,np.floor(xy.min(axis=0)).astype(int)-5)
        u,v=np.minimum([w,h],np.ceil(xy.max(axis=0)).astype(int)+6)
        paths[:,:4]-=[x,y,x,y]
        region=np.s_[y:v,x:u]
        if self.light is None:self.light=np.zeros((h,w,3),'f')
        sample=splat(depth[region],paths,source_visibility=n>1)
        sample*=1.-.947*np.clip(fog[region],0.,1.)[:,:,None]
        self.light[region]+=sample/n

    def finish(self):
        img=self.light
        if img is None:return None,self.details
        img=img+.205*cv2.GaussianBlur(img,(0,0),2.71)
        assert img.min()>=0. and np.isfinite(img).all()
        return img,dict(self.details,emax=float(img.max()),flux=float(img.sum()))


def arclight(a,depth,camera,atmosphere,travel=None):
    if isinstance(travel,SparkExposure):return travel.finish()
    exposure=SparkExposure()
    exposure.add(a,depth,camera,atmosphere[:,:,7],travel,1,0)
    return exposure.finish()
