"""カメラの移動と雲の奥行きを分離。5層の密度と銀縁を同じ座標に再投影する。"""
import ctypes
from timeline import *
import numpy as np
import time
from functools import lru_cache
from numpy.ctypeslib import ndpointer

GRID=OUT/'atmosphere'
DATA=read(GRID/'layers.json')
NAMES=('anvil','horsetail','swell')
REVISION='_cb'
BANKS=[(0,1200.,1.39,.185),(1,2100.,3.06,3.22),(2,3400.,4.86,1.55),
       (0,1800.,2.36,.77),(1,2450.,2.58,2.15)]

@lru_cache(None)
def grid(j,alter=False):
    file=GRID/(NAMES[j]+(REVISION if alter else '')+'.npy')
    if alter:
        receipt=read(file.with_suffix('.json'))
        assert sha(file)==receipt['new']and sha(HERE/'detach.py')==receipt['source']
    else:assert sha(file)==DATA[NAMES[j]]['volume']
    source=np.load(file,mmap_mode='r')
    assert source.shape==(96,1024,76,2)and source.flags.c_contiguous
    return source

@lru_cache(None)
def tracer():
    lib=ctypes.CDLL(str(GRID/'clouds.dylib'))
    march=lib.integrate
    field=ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
    march.argtypes=[ctypes.c_int,ctypes.c_int,field,field,field]
    march.restype=None
    return march


def integrate(s,f,w=640,h=360,extra=False):
    assert s==3 or s==4
    source=prior()[OLD[s-1]+f-1]
    meta=read((BASE/source['input']).with_suffix('.json'))
    sky=meta['sky']
    cam=meta['camera']
    transform=np.array(cam['camera_world'])
    focal=w*cam['lens_mm']/cam['sensor_mm']
    eye=transform[:3,3]
    # 画像の左上セル中心と、次の二方向の差分。レイの方向はカメラ座標の -Z。
    rays=transform[:3,:3]@np.array([[(.5-w*.5)/focal,1/focal,0],[(h*.5-.5)/focal,0,-1/focal],[-1,0,0]])
    layers=[]
    for matrix,(ind,depth,sy,power)in zip(sky['matrices'],BANKS,strict=True):
        inv=np.linalg.inv(matrix)
        origin=inv[:3,:3]@eye+inv[:3,3]
        directions=inv[:3,:3]@rays
        ray=np.r_[origin,directions.T.ravel(),-17.+depth*.003,1./(.044*depth),power/sy,
                  rays.T.ravel(),eye[2]].astype('f')
        layer=np.zeros((h,w,4),'f')
        tracer()(w,h,grid(ind),ray,layer)
        layers.append(layer)
        if extra and len(layers) in (2,3):
            layer2=np.zeros_like(layer)
            tracer()(w,h,grid(ind,True),ray,layer2)
            if len(layers)==2:alternate=[layer2]
            else:alternate.append(layer2)
    if extra:
        y,x=np.ogrid[:h,:w]
        q=(x.astype('f')+.5-w*.5)/focal
        p=(h*.5-y.astype('f')-.5)/focal
        slope=(transform[2,0]*q+transform[2,1]*p-transform[2,2])/np.sqrt(1.+p*p+q*q)
        return layers,alternate,slope.astype('f')
    return layers


def inspect(s,f):
    started=time.monotonic()
    layers=integrate(s,f)
    print('TIME',time.monotonic()-started)
    cap=[]
    for i,img in enumerate(layers):
        tau,silver,x,z=cv2.split(img)
        flat=np.clip((1.-np.exp(-tau))*1.35,0.,1.)
        cap.append(cv2.cvtColor((flat*255).astype('uint8'),cv2.COLOR_GRAY2BGR))
        yy,xx=np.where(tau>.05)
        if len(xx)>0:print(i,[int(j)for j in (xx.min()*2,xx.max()*2,yy.min()*2,yy.max()*2)],
                           np.round([tau.max(),silver.max(),tau[292,318],x[97,212],x[196,252]],3))
    cap.insert(0,cv2.resize(cv2.imread(str(plate(s,f))),(640,360)))
    cv2.imwrite(str(GRID/f'layers_{s}_{f}.jpg'),cv2.resize(cv2.vconcat([cv2.hconcat(cap[j:j+2])for j in (0,2,4)]),(900,759)))
    return layers

if __name__=='__main__':
    for f in sys.argv[1:]:inspect(*map(int,f.split('/')))
