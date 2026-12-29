"""根から節へ順に屈曲を分配した、長さを保つ茎。穂首は曲げが進むまで起きたまま。"""
import numpy as np
import math

SCALE=np.array([1.55,1.55,1.11])
LIMIT=90.
LEVELS=[0.,.095,.235,.365,.452,1.]
POSES=np.array([
    [0,0,0,0,0,0],
    [20,38,29,19,8,5],
    [40,62,51,26,16,9],
    [60,78,62,37,26,16],
    [75,84,83,68,52,29],
    [90,89,91,87,86,92]],float)


def profile(value):
    return np.array([np.interp(value,POSES[:,0],angles) for angles in POSES.T[1:]])


def bent(p,azimuth,angles):
    a=math.radians(azimuth)
    d=np.array([-math.sin(a),-math.cos(a)])
    q=p.copy()
    z=p[:,2]
    s=p[:,:2]@d
    # 各節の軸位置に対する半径を分離し、節の長さと籾の厚みを保持。
    for lo,hi,deg in zip(LEVELS,LEVELS[1:],angles):
        t=math.radians(deg)
        sin,dm=math.sin(t),math.cos(t)-1.
        h=np.minimum(z,hi) if lo==0 else np.clip(z-lo,0.,hi-lo)
        radial=(s*np.where(((z>=lo)|(lo==0))&(z<hi),1.,0.)+np.where(z>=hi,-.03*hi,0.)-np.where(z>=lo,-.03*lo,0.))
        q[:,:2]+=(sin*h+dm*radial)[:,None]*d
        q[:,2]+=dm*h-sin*radial
    return q


def delta(points,azimuth,amount):
    return bent(points,azimuth,profile(amount))-points
