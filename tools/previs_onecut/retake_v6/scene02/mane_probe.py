import numpy as np
from pathlib import Path
out=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/mane01'
def load(i,f):
    global p,q,xyz,t,M
    z=np.load(out/f'{i}-{f}.npz')
    p,q,xyz,t,M=[z[k] for k in ('p','q','xyz','t','M')]
def ray(x0,y0,x1,y1,s=2):
    keep=(q[:,0]>x0-6)&(q[:,0]<x1+6)&(q[:,1]>y0-6)&(q[:,1]<y1+6)
    tri=t[keep[t].any(1)]
    a,b,c=q[tri].transpose(1,0,2)
    u=b-a;v=c-a
    det=u[:,0]*v[:,1]-v[:,0]*u[:,1]
    for y in range(y0,y1,s):
        row=[]
        m=np.where((q[tri,1].min(1)<=y)&(q[tri,1].max(1)>=y)&(abs(det)>1e-10))[0]
        for x in range(x0,x1,s):
            dx=x-a[m,0];dy=y-a[m,1]
            h=(dx*v[m,1]-dy*v[m,0])/det[m]; k=(u[m,0]*dy-u[m,1]*dx)/det[m]
            ids=np.where((h>=0)&(k>=0)&(h+k<=1))[0]
            if len(ids):
                d=a[m,2]+h*u[m,2]+k*v[m,2]
                j=ids[d[ids].argmin()]
                zz=np.array([1-h[j]-k[j],h[j],k[j]])@xyz[tri[m[j]]]
                row.append((x,y,*np.rint(zz*1000).astype(int),round(d[j]*1000)))
        yield row
def cut(axis,value):
    keep=xyz[:,axis]*1000>=value
    tt=t[keep[t].any(1)&~keep[t].all(1)]
    a,b=tt.ravel(),np.roll(tt,-1,axis=1).ravel()
    mask=keep[a]&~keep[b]
    u,v=xyz[a[mask]]*1000,xyz[b[mask]]*1000
    return u+(v-u)*((value-u[:,axis])/(v-u)[:,axis])[:,None]

def layers(x,z):
    rr=xyz*1000
    ts=t[((abs(rr[:,0]-x)<20)&(abs(rr[:,2]-z)<20)&(rr[:,1]<-85)&(rr[:,1]>-170))[t].any(1)]
    a,b,c=rr[ts].transpose(1,0,2)
    u=b-a;v=c-a
    det=u[:,0]*v[:,2]-v[:,0]*u[:,2]
    dx=x-a[:,0];dz=z-a[:,2]
    h=(dx*v[:,2]-dz*v[:,0])/np.where(abs(det)>1e-8,det,np.nan)
    k=(u[:,0]*dz-u[:,2]*dx)/np.where(abs(det)>1e-8,det,np.nan)
    ids=np.where((h>=0)&(k>=0)&(h+k<=1))[0]
    return sorted([(a[j,1]+u[j,1]*h[j]+v[j,1]*k[j],np.sign(det[j]),ts[j],np.array([1-h[j]-k[j],h[j],k[j]])) for j in ids],key=lambda a:a[0])
