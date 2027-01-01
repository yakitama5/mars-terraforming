"""船首の水膜の上へ千切れる泡。細かすぎて主撮影で潰れる粒の散乱だけを別積分。"""
from functools import cache
import math

import cv2 as cv
import numpy as np

from clock9 import check, smooth
from sea import shortwave
import tide


def wave(x,y,t):
    # Blender の swell.modes と同じ深水波。水膜の根元と同じ短波も含める。
    factors=(.905,1.116,1.176,1.262,1.327,1.414)
    long=sum(a*scale*np.sin(k*x+h*y+w*t+p)
             for (k,h,w,a,p),scale in zip(tide.modes(),factors))
    return long+shortwave.level(x,y,t)


@cache
def shower():
    rng=np.random.default_rng(470011)
    groups=374
    count=168
    def field(a,b,sigma):
        return np.repeat(rng.uniform(a,b,groups),count)+rng.normal(0.,sigma,groups*count)
    launch=field(-2.67,.931,.032)
    x=field(7.71,10.928,.205)
    y=tide.half_beam(x)+np.clip(field(.478,1.263,.192),.323,1.487)
    surface=wave(x,y,launch)
    # 同じ波の立ち上がりと高さから上向きの飛沫の量・勢いを求める。
    impact=np.clip(.226+.68*surface+.242*(surface-wave(x,y,launch-.16))/.16,.121,1.)
    z=surface+.457+.243*impact
    vz=np.clip(field(1.93,5.51,.836)*(.704+.64*impact),1.08,6.79)
    vx=-np.clip(field(1.53,4.08,.317),1.32,4.81)
    vy=np.clip(field(1.38,5.07,.681),.96,5.112)
    # 飛行中に曲がる舷側の陰へ戻らない。外板の拡がりで押し出される。
    for dt in np.arange(.02,1.41,.02):
        vy=np.maximum(vy,(tide.half_beam(x+vx*dt)+.269-y)/dt)
    speed=np.minimum(1.,5.73/np.hypot(vx,vy))
    origin=np.stack((x,y,z),axis=1)
    velocity=np.stack((speed*vx,speed*vy,vz),axis=1)
    # 微小な水滴を散乱断面積が等しい塊に束ねる。
    area=(.009+.0355*rng.random(len(x))**2)**2*impact**1.583
    return launch,origin,velocity,area


def spray(t):
    emitted,origin,velocity,area=shower()
    span=t-emitted
    active=(span>0.)&(span<2.*velocity[:,2]/9.81)
    age=span[active]
    speed=velocity[active]
    drops=origin[active]+speed*age[:,None]
    drops[:,2]-=4.905*age**2
    alpha=np.minimum(1.,np.sin(math.pi*age*4.905/speed[:,2])*3.72)
    height=drops[:,2]-wave(drops[:,0],drops[:,1],t)
    strength=alpha*np.clip((height-.24)*3.4,0.,1.)
    return drops,area[active]*strength


# 水面付近の (9, 3.69, 1.32) m を通る視線。撮影票の投影を中央差分した速度。
# 単独のコマを再現像する時も、他の原画と撮影票は不要。
TRAVEL=np.array([
    (-5.62,-1.48),(-4.28,-1.),(-3.32,-.71),(-2.41,-.28),(-1.77,.57),
    (-2.37,1.61),(-4.23,2.46),(-6.14,2.56),(-4.99,2.75),(-5.38,3.19),
    (-9.61,2.86),(-13.27,1.03),(-15.85,.53),(-18.82,1.06),(-23.83,2.74),
    (-33.98,7.24),(-46.95,15.56),(-69.45,31.58),(-120.2,67.76)])


def stroke(g):
    return np.array([np.interp(g,1335+4*np.arange(len(row)),row) for row in TRAVEL.T])


def plate(g,info,width):
    t=tide.time(g-1290)
    check(abs(info['ship_x']-tide.SPEED*t)<.0001,"船上の時計")
    view=info['view']
    rotation=np.array(view['rotation']).reshape(3,3)
    frame=np.zeros((width*9//16,width),'f')
    h,w=frame.shape
    scale=width/1280.
    movement=stroke(g)*scale*info['shutter']
    n=min(21,max(3,math.ceil(np.linalg.norm(movement))))
    for k in (np.arange(n)+.5)/n-.5:
        drops,area=spray(t+k*info['shutter']/30.)
        a,b,c=((drops-np.array(view['eye']))@rotation).T
        f=view['focal']*scale/-c
        x,y=view['center']
        u,v=x*w+f*a-.5,y*h-f*b-.5
        u+=k*movement[0]
        v+=k*movement[1]
        ix,iy=np.floor(u).astype(int),np.floor(v).astype(int)
        dx,dy=u-ix,v-iy
        valid=(c<0.)&(ix>=0)&(iy>=0)&(ix+1<w)&(iy+1<h)
        for i,j,weight in [(0,0,(1.-dx)*(1.-dy)),(0,1,dx*(1.-dy)),
                           (1,0,dy*(1.-dx)),(1,1,dy*dx)]:
            np.add.at(frame,(iy[valid]+i,ix[valid]+j),(weight*f*f*area)[valid])
    # 視野に手前の帆が残る間はその奥の泡を隠す。
    density=3./n*smooth(1334.,1340.,g)*smooth(1409.,1398.,g)
    fine=cv.GaussianBlur(frame,(0,0),.701*scale)
    mist=cv.GaussianBlur(frame,(0,0),2.05*scale)
    return 1.-np.exp(-density*(.197*fine+.086*mist))


def scatter(g,info,image):
    tint=np.array([222.,211.,196.],'f')
    glow=plate(g,info,image.shape[1])
    return image+np.maximum(.0,tint-image)*glow[...,None]
