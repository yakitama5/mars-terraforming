"""谷だけの湿った上昇流とちぎれた雲。奥行きのある密度と斜め後方からの光を焼く。"""
import numpy as np
from pathlib import Path
import cv2
from functools import lru_cache
import hashlib

ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/moon24d'
PATH=ROOT/'valley.npy'


def noise(seed,scale):
    rng=np.random.default_rng(seed)
    sx,sy,sz=scale
    a=rng.uniform(-1,1,(sz,sy,sx)).astype('f')
    b=np.stack([cv2.resize(v,(448,76),interpolation=cv2.INTER_CUBIC).T for v in a])
    return cv2.resize(b.reshape(sz,-1),(448*76,96),interpolation=cv2.INTER_CUBIC).reshape(96,448,76)


def build():
    z,x,y=np.ogrid[-48:48,-64:384,-38:38]
    a=noise(433,(19,5,9))
    b=noise(145,(36,9,19))
    c=noise(658,(91,25,32))
    d=noise(396,(171,39,58))
    X=x.astype('f')+8.*a+3.*b
    Z=z.astype('f')-3.*b-1.8*a-.72*c
    Y=y.astype('f')+3.1*a+2.*b
    # なだらかな雲底から立つ高い房と、奥で風にちぎれた小さな塊。
    groups=[(-22,6,3,62,20,12),(36,4,6,40,14,13),(69,-5,11,31,18,15),
            (96,-10,3,43,16,11),(126,2,-2,42,21,10),(165,8,-6,38,14,6),
            (197,-9,-6,36,12,4),(239,-12,-9,49,16,5),(234,10,3,21,9,6),
            (266,-6,-4,32,16,8),(283,9,0,29,15,11),(300,2,-5,33,9,6),
            (324,9,-4,14,9,4),(206,4,1,14,6,6),(249,7,6,23,10,7),(255,4,9,18,9,5)]
    base=np.zeros_like(a)-1.5
    for u,v,w,rx,ry,rz in groups:
        sl=slice(max(0,u+64-2*rx),u+64+2*rx)
        base[:,sl]=np.maximum(base[:,sl],1.-((X[:,sl]-u)/rx)**2-((Y[:,sl]-v)/ry)**2-((Z[:,sl]-w)/rz)**2)
    rho=.078*np.maximum(0.,base+.26*b+.26*c+.13*d)**1.45
    side=rho[:,::-1].cumsum(1)[:,::-1]
    sun=rho[::-1].cumsum(0)[::-1]
    far=rho[:,:,::-1].cumsum(2)[:,:,::-1]
    shade=rho.cumsum(2)
    light=rho*(.034+2.10*np.exp(-5.2*sun-1.38*far)+.73*np.exp(-3.8*far-2.2*sun)
               +.34*np.exp(-1.3*sun-2.5*shade-.15*side))
    data=np.zeros((96,1024,76,2),'f')
    data[:,448:896]=np.stack((rho,light),axis=-1)
    np.save(PATH,data)
    print(hashlib.sha256(PATH.read_bytes()).hexdigest(),data.max())


@lru_cache(None)
def grid():
    return np.load(PATH,mmap_mode='r')


if __name__=='__main__':
    cv2.setNumThreads(1)
    build()
