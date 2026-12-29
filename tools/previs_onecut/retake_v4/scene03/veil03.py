"""月の手前を横切る雲の透過を画面内の光線で測定。カメラと実VDBは確定した状態から読む。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from night03 import *

def measure(sc,folder):
    metal(sc)
    sky=Sky(sc)
    cameras=read(CACHE/'survey01/trace.json')['rows']
    raw=[]
    u,v=np.meshgrid(np.linspace(-.998,.998,54),np.linspace(-.998,.998,54))
    mask=u*u+v*v<=1
    x,y=u[mask],v[mask]
    for cam in cameras:
        f=cam['frame']
        if f%1 or f<45:continue
        a=np.array(cam['camera_world'])
        eye=a[:3,3]
        rays=np.asarray(center(f))-eye+radius(f)*(a[:3,0]*x[:,None]+a[:3,1]*y[:,None])
        rays/=np.linalg.norm(rays,axis=1,keepdims=True)
        layers=[]
        for (o,(_,cover,_,base,_)),spec in zip(sky.banks,BANKS):
            grid=cirrus_audit.density(str(sky.files[spec[0]]))
            p,q=drift(f,spec)
            matrix=np.eye(4)
            matrix[:3,:3]=np.asarray(q.to_matrix())@np.diag(spec[5:8])
            matrix[:3,3]=p
            tau=cirrus_audit.integrate(eye,rays,matrix,grid,base.default_value,spec[1])*spec[-1]/spec[6]
            layers.append(tau)
        t=np.exp(-sum(layers))
        i=t.argmin()
        raw.append(dict(frame=f,mean=float(t.mean()),minimum=float(t.min()),darkest=[float(x[i]),float(y[i])],
             centroid=[float(np.average(z,weights=1.-t))for z in (x,y)],layers=[float(tau.max())for tau in layers],
             coverage=float(np.mean(t<.89)),opaque=float(np.mean(t<.22)),height=[float(t[(y>=a)&(y<a+2/3)].mean())for a in (-1.,-1/3,1/3)]))
    save(folder/'veil.json',dict(rows=raw,unit='月半径。右・上を正。0.89未満の面積、0.22未満の面積、下中上の透過率'))
    print('VERIFIED cloud',len(raw),min(r['mean']for r in raw),min(r['minimum']for r in raw),max(r['opaque']for r in raw),flush=True)

if __name__=='__main__':measure(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
