"""海の同じ物質点を時刻から直接解く。波長ごとに深海分散、圧縮、崩れた後の白泡を計算する。"""
import numpy as np
from math import pi,cos,sin,sqrt

GRAVITY=9.80665
SEED=64073


def seconds(n):
    return 1.+(n-220)/30.


def smooth(v):
    t=np.clip(v,0.,1.)
    return t*t*(3.-2.*t)


def spectrum():
    rng=np.random.default_rng(SEED)
    for scale,count,amplitude,direction,spread in [
        (31.,6,.77,-.33,.35),(15.8,6,.27,.33,.39),(7.4,7,.097,-.65,.55),
        (3.1,7,.049,.73,.53),(1.65,7,.021,.46,.92)]:
        for j in range(count):
            freq=(j+rng.uniform(.15,.84))/count
            length=scale*2**(freq-.5)
            k=2.*pi/length
            amp=amplitude*rng.uniform(.76,1.12)/sqrt(count)*(length/scale)**.44
            az=direction+spread*rng.normal()
            yield (k,sqrt(GRAVITY*k),amp,sin(az),-cos(az),rng.uniform(0.,pi*2))


class Ocean:
    def __init__(self,nx=535,ny=525):
        self.size=(ny,nx)
        # 投影したときの標本間隔を保つ遠近格子。原点は設計室の窓の下。
        y=np.geomspace(10.,4800.,ny,dtype='f')[:,None]
        x=np.linspace(-1.,1.,nx,dtype='f')[None,:]*(.66*y+35.)
        self.x,self.y=np.broadcast_arrays(x,y)
        self.rest=np.stack((self.x,self.y,np.zeros_like(self.x)),axis=-1)
        spacing=np.maximum(np.gradient(y[:,0])[:,None],2.*(.66*y+35.)/(nx-1))
        self.components=[]
        for k,w,amp,a,b,phase in spectrum():
            r=int(np.count_nonzero(spacing[:,0]<2*pi/(k*2.7)))
            if not r:
                continue
            lod=1.-smooth((spacing[:r]*k/(2*pi)-.133)/.237)
            theta=k*(x[:r]*a+y[:r]*b)+phase
            self.components.append((k,w,amp*lod,a,b,np.cos(theta),np.sin(theta)))

    def solve(self,t):
        p=self.rest.copy()
        v=np.zeros_like(p)
        xx,yy,xy,wake=[np.zeros(self.size,dtype='f') for _ in range(4)]
        for k,w,amp,a,b,c,s in self.components:
            n=len(c)
            c0,s0=cos(w*t),sin(w*t)
            h=(c*c0+s*s0)*amp
            sway=(s*c0-c*s0)*amp
            q=.86 if k<.38 else .65
            for i,dir_ in enumerate((a,b)):
                p[:n,:,i]-=q*dir_*sway
                v[:n,:,i]+=w*q*dir_*h
            p[:n,:,2]+=h
            v[:n,:,2]+=w*sway
            contraction=h*(q*k)
            xx[:n]+=contraction*(a*a)
            xy[:n]+=contraction*(a*b)
            yy[:n]+=contraction*(b*b)
            # 圧縮の後にも残る泡。線形波の圧縮を過去へ指数積分した解析値。
            age=w*.52
            wake[:n]+=(h-age*sway)*(q*k/(1.+age*age))
        jac=(1.-xx)*(1.-yy)-xy*xy
        crush=.5*(xx+yy+np.sqrt((xx-yy)**2+4*xy*xy))
        foam=smooth((np.maximum(crush,.84*wake)+.075*p[:,:,2]-.206)/.194)
        foam+=.48*smooth((wake-.145)/.18)*(1.-foam)
        return p,v,foam,jac

    def profile(self,t):
        p,v,foam,jac=self.solve(t)
        nx=self.size[1]
        q=(self.x>-.42*self.y)&(self.x<.42*self.y)&(self.y>=44)&(self.y<130)
        z=p[:,:,2][q]
        normal=np.cross(np.diff(p,axis=1)[:-1],np.diff(p,axis=0)[:,:-1])
        nz=normal[:,:,2]
        angle=np.arctan2(np.linalg.norm(normal[:,:,:2],axis=2),nz)
        return dict(time_s=t,height_m=np.quantile(z,[0.,.01,.99,1.]).tolist(),
                    significant_height_m=float(z.std()*4),peak_slope_deg=float(np.degrees(angle.max())),
                    foam=float((foam[q]>.20).mean()),min_jacobian=float(jac.min()),
                    inverted=int(np.count_nonzero(nz<=0)),velocity_m_s=float(np.linalg.norm(v[q],axis=-1).max()),
                    sample_m=p[np.where(self.y[:,0]>55)[0][0],nx//2].tolist())
