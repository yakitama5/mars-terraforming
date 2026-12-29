"""立体の風下側を除き、水平に並ぶ雲の間に高低差を作る。既存VDBと同じ空間、同じ風速。"""
from pathlib import Path
import json
import sys
import hashlib
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'v3'))
from weather_grid import Turbulence,ease
grid=root/'assets/v6_retake_assets/atmosphere'
meta=json.loads((grid/'layers.json').read_text())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def body(ind,x,y,z,base):
    noise=Turbulence(7810+ind*15)
    a=noise(x*.036-7.,y*.04,z*.059)
    b=noise(.085*x,.098*y+12.,.148*z)
    c=noise(.224*x+.28*b,.22*y,.28*z-.22*a)
    d=noise(.426*x,.48*y,.537*z)
    X=x+10.5*a+3.8*b+2.01*c
    Y=y+4.*b
    Z=z-2.7*b-3.8*a-.67*c
    at=np.zeros_like(base)-2.
    if ind==1:
        loose=ease((x-130.)/46.)*(1.-ease((x-236.)/122.))
        # 一塊は高く積み上げ、風下は小さくほぐす。奥の巻雲を完全には遮らない。
        Z=z-1.87*b-2.4*a-.69*c
        # 投影時には高さが横の約2.2倍になる。風上に低い塊を残して尾を吹き流す。
        groups=[(133,6,-5,55,21,9),(171,-1,-1,52,19,9),(184,-10,6,28,15,7),
                (210,4,4,30,15,6),(229,6,-3,28,15,7),(243,8,-5,39,15,4),
                (256,9,-8,39,14,4),(285,-5,-7,21,8,3)]
        strength=.068
    else:
        loose=ease((x+470.)/86.)*(1.-ease((x-418.)/48.))
        # 原画で水平に連なっていた層は奥の薄雲と近い濃雲に分け、海面側に空を抜く。
        groups=[(-382,-14,-6,83,14,7),(-341,7,-13,54,12,12),(-274,11,-17,41,9,7),
                (-217,-12,-22,32,12,3.5),(-129,1,4,47,19,9),(-103,11,12,36,15,12),
                (-63,14,12,40,11,9),(-28,9,17,17,9,3),(122,-9,9,47,12,14),
                (221,7,-12,52,16,6),(274,2,-10,28,13,9),(353,3,-14,66,19,10)]
        strength=.061
    for cx,cy,cz,w,h,j in groups:
        if x.min()-25>cx+1.6*w or x.max()+25<cx-1.6*w:continue
        at=np.maximum(at,1.-((X-cx)/w)**2-((Y-cy)/h)**2-((Z-cz)/j)**2)
    den=np.maximum(0.,at+.26*b+.38*c+.17*d)**1.56
    den*=ease((37.-abs(y))/9.)*ease((47.-abs(z))/12.)
    changing=strength*den
    return (base+(changing-base)*loose).astype('f')


def emit(index):
    name=('anvil','horsetail','swell')[index]
    file=grid/(name+'.npy')
    old=np.load(file,mmap_mode='r')
    data=old.copy()
    for i in range(0,1024,32):
        z,x,y=np.ogrid[-48:48,i-512:i-512+32,-38:38]
        sub=old[:,i:i+32,:,0]
        d=body(index,x.astype('f'),y.astype('f'),z.astype('f'),sub)
        top=d[::-1,:,:].cumsum(axis=0)[::-1,:,:]
        far=d[:,:,::-1].cumsum(axis=2)[:,:,::-1]
        camera=d.cumsum(axis=2)
        v=d*(.034+1.86*np.exp(-5.1*top-2.1*far)+.62*np.exp(-4.85*far-3.7*top)
             +.235*np.exp(-1.6*top-2.3*camera))
        data[:,i:i+32,:,0]=d
        data[:,i:i+32,:,1]=v
    out=grid/(name+'_cb.npy')
    np.save(out,data)
    info=dict(old=digest(file),new=digest(out),source=digest(Path(__file__)),maximum=float(data.max()))
    assert meta[name]['volume']==info['old']
    assert data.min()>-1e-7 and np.isfinite(data).all()
    out.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n')
    print('VERIFIED',name,info,flush=True)

if __name__=='__main__':
    for i in (1,2):emit(i)
