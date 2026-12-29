"""シャッター内で追加光と透過率を同じ点像に積分する。"""
import cv2
import numpy as np


def rise(x):
    u=min(1.,max(0.,x))
    return u*u*(3.-2.*u)


def integrate(rays,a,z,depth_map):
    if a<=75:
        return
    h,w=z.shape
    rgba=rays[:,:,:4]
    if a<189:
        scale=rise(min((189.-a)/43.,(a-75.)/16.))
        rgba+=(cv2.GaussianBlur(rgba,(0,0),1.36*w/1280.)-rgba)*scale
    if a<=146:
        return
    # 1画素幅に満たない隙間にも、4本中の最遠と最近の両方を使う。
    far=np.minimum(depth_map.reshape(h,2,w,2).max(axis=(1,3)),350.)
    kernel=np.ones((7,7),'u1')
    near=cv2.erode(np.minimum(z,350.),kernel)
    span=cv2.dilate(far,kernel)-near
    coverage=np.clip((span/np.maximum(.1,near)-.008)*66.,0.,1.)
    weight=cv2.GaussianBlur(coverage,(5,5),.88)*rise((a-146.)/43.)
    # 合成時に噴流と蒸気の比率で補正するため、各々の寄与も同じ開口で測る。
    for field in (rgba,rays[:,:,6:8]):
        field+=(cv2.GaussianBlur(field,(0,0),1.36*w/1280.)-field)*weight[:,:,None]


def transmitted(base,trans,span,z,jets,a):
    base=np.maximum(0.,base)
    ambient=base*trans[:,:,None]
    if a<=146:
        return ambient
    # 原板に混じった背景の炎には背景側の透過率を適用する。
    # 前景の色は透過率が高い側の近傍から推定し、差分だけを減衰させる。
    kernel=np.ones((7,7),'u1')
    low=cv2.erode(trans,kernel)
    high=cv2.dilate(trans,kernel)
    edge=np.clip(span/np.maximum(.1,.05*z),0.,1.)*rise((a-146.)/43.)
    edge=cv2.GaussianBlur(cv2.dilate(edge,np.ones((3,3),'u1')),(5,5),.9)
    edge*=np.clip(cv2.dilate(jets,kernel)*8.,0.,1.)
    yy,xx=np.where((edge>0)&(high-low>.01))
    # 平坦な透過領域や蒸気のみの鉄骨には適用しない。
    face=np.where((trans>=high-.08)[:,:,None],base,1.)
    floor=cv2.erode(face,kernel)[yy,xx]
    delta=np.maximum(0.,base[yy,xx]-floor)
    ambient[yy,xx]-=delta*((trans[yy,xx]-low[yy,xx])*edge[yy,xx])[:,None]
    return ambient
