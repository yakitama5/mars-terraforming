"""帆で隠れる前の雲を、甲板側でも同じ5層から積分する。"""
from functools import cache
from math import sin
import sys

import cv2 as cv
import numpy as np

from clock9 import HERE, check
from develop import blur, mat

# 複数の現像スレッドで雲を動かす前に、旧撮影器の読み込みを一度に済ませる。
def camera_archive():
    paths=sys.path[:]
    try:
        sys.path.insert(0,str(HERE.parent/'retake_v6/moon24d'))
        import anchor
        return anchor
    finally:
        sys.path[:]=paths


anchor=camera_archive()


@cache
def coast():
    # 旧G1213とG1359の風と雲の向き。カメラを寄せ直す間も水平移流が続く。
    first=anchor.data(3,129)['sky']
    last=anchor.data(3,275)['sky']
    front,back=(np.array(info['matrices']) for info in (first,last))
    check(np.allclose(front[:,:3,:3],back[:,:3,:3]),'旧撮影の雲の向き')
    drift=(back[:,:3,3]-front[:,:3,3])/146.
    eye=anchor.source(3,275)[0][:3,3].copy()
    center=np.array(last['center'])-eye
    center/=np.linalg.norm(center)
    side=np.cross(center,[.0,.0,1.])
    side/=np.linalg.norm(side)
    elevation=np.cross(side,center)
    # 月の角半径に合わせて雲との間隔も引き継ぐ。
    focal,_,_,_,r,_=anchor.camera(275)[1:]
    return eye,np.stack([side,center,elevation]),r/focal,back,drift


def volumes(g,ray,axis,up,w,radius):
    h=w*9//16
    eye,world,power,banks,velocity=coast()
    local=np.stack([[1.,.0,.0],axis,up])
    origin=eye+(ray[0]-mat([-14.112,-48.981,3.176]))@local.T@world
    magnify=power/sin(radius)
    rays=(ray[1:]@local.T@np.diag((magnify,1.,magnify))@world).T
    altitude=rays[2,0]+np.arange(h,dtype='f')[:,None]*rays[2,2]+np.arange(w,dtype='f')*rays[2,1]
    f=g+22.-1084.
    tau=np.zeros((h,w),'f')
    light=tau.copy()
    profile=(.22,.29,.167,.217,.263)
    weather=anchor.clouds
    for j,(a,(index,depth,sy,strength)) in enumerate(zip(banks,weather.BANKS,strict=True)):
        inverse=np.linalg.inv(a[:3,:3])
        # 第二層の細い筋は左の大きい雲と同じ側に残す。月との間に紺の空を通す。
        offset=depth*power*(2.68*world[0]-.315*world[2]) if j==1 else .0
        place=inverse@(origin-a[:3,3]-velocity[j]*(f-275.)+offset)
        direction=inverse@rays
        spec=np.r_[place,direction.T.ravel(),-17.+depth*.003,1./(.044*depth),strength/sy,
                   rays.T.ravel(),origin[2]].astype('f')
        layer=np.zeros((h,w,4),'f')
        weather.tracer()(w,h,weather.grid(index,j in (1,2)),spec,layer)
        light+=np.exp(-tau)*layer[:,:,1]*profile[j]
        tau+=layer[:,:,0]
    values=np.stack([1.-np.exp(-tau),light,altitude],axis=-1)
    return mat(values)


def scatter(g,eye,axis,up,width,project,radius):
    w=max(160,16*round(width/32))
    sight=project(eye,w)[0]
    maps=volumes(g,sight,axis,up,w,radius)
    cover,light,alt=cv.split(cv.resize(maps,(width,width*9//16),interpolation=cv.INTER_CUBIC))
    base=mat([.0,.021,.048,.076,.104,.131,.158,.185,.212,.238,.31])
    tones=anchor.LIGHT[np.array([[28,60,87],[22,52,77],[12,38,61],[9,35,56],[8,31,52],[6,27,46],
          [3,22,41],[2,19,37],[1,17,34],[1,16,33],[0,15,30]])[:,::-1]]
    back=np.stack([np.interp(alt,base,t)for t in tones.T],axis=2).astype('f')
    cover=np.clip(blur(cover,1.08*width/1280.),.0,1.)
    light=blur(light,.81*width/1280.)
    light+=.36*(light-blur(light,3.56*width/1280.))
    # 薄い筋雲での発光は光路の長さに応じて落とす。
    emission=np.maximum(.0,light)*(.141+.859*np.minimum(1.,cover*2.047))+.007*cover
    scene=back*(1.-cover*.86)[...,None]+emission[...,None]*mat([1.156,.836,.647])
    return anchor.encode(scene).astype('f'),cover
