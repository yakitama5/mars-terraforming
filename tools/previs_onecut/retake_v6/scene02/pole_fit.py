"""槍の軌道を先に決め、同じ手首に届く肘の軌道を走査する。"""
import numpy as np
import sys
from board import DEST,read
sys.path.insert(0,str(DEST.parents[2]/'retake_v5/scene02'))
from timing import source
data=read(DEST/'wrist01/basis.json')
rows=read(DEST/'wrist01/stroke.json')
R,D,U=np.eye(3)
basis=np.array([data['R'],data['D'],U])
n=np.array([r['t']for r in rows])
t=np.array([source(f)for f in n])[:,None]
def smooth(t,start,width):
    u=np.clip((t-start)/width,0,1)
    return u**3*(10+u*(-15+6*u))
sh,e,h,p=[np.array([r[k]for r in rows])@basis.T for k in ('sh','e','h','p')]
def norm(x):return np.linalg.norm(x,axis=1,keepdims=True)
def dots(x,y):return (x*y).sum(1,keepdims=True)
k=np.flatnonzero(n==688)[0]
a,b=norm(e-sh),norm(h-e)
axis=(h-sh)/norm(h-sh)
d=norm(h-sh)
length=(a*a-b*b+d*d)/(2*d)
mid=sh+axis*length
radius=np.sqrt(np.maximum(a*a-length*length,0))
def evaluate(start,width,high,forward,last,display=False):
    lead=smooth(t,start,width)+.09*smooth(t,710,7)*(1-smooth(t,start,width))
    pole=(.258-.13*lead)*R+(-.18+forward*lead)*D+(.102+high*lead)*U
    pole+=(e[k]-sh[k]-pole)*smooth(t,last,720-last)
    line=pole-axis*dots(axis,pole)
    elbow=mid+radius*line/norm(line)
    vel=norm(np.gradient(elbow,axis=0)*240).ravel()
    diff=(elbow[:,1]-h[:,1])*1000
    if display:
        for j in range(k-48,k+1,4):print(n[j],round(vel[j],2),np.round((elbow[j]-sh[j])*1000),round(diff[j]))
    part=vel[k-35:k-1]
    peak=part.max()
    when=n[k-35+part.argmax()]
    slope=np.diff(part)
    penalty=abs(peak-9.5)+abs(when-686.25)*22+np.maximum(0,abs(slope)-.45).sum()+np.maximum(0,-slope[:18]).sum()*2+abs(diff[k-32]-151)*.038+abs(diff[k-14]-208)*.012+max(0,.145-(elbow[k-10]-sh[k-10])[2])*40
    return round(float(penalty),3)
if __name__=='__main__':
    poses=[(a,b,c,d,f)for a in [715.25,715.5,715.75,716,716.25,716.5,716.75,717,717.25]for b in [1.25,1.5,1.75,2,2.25,2.5,3] for c in [.01,.09,.14,.2] for d in [.25,.31,.4,.48]for f in [717.25,718,718.5,719]]
    ranking=sorted((evaluate(*v),v) for v in poses)
    print(ranking[:3])
    evaluate(*ranking[0][1],True)
