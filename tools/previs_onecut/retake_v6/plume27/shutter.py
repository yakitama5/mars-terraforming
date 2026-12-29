"""高速旋回中の噴流は、露光の時刻ごとに視点、遮蔽、噴流と煙の位置を求める。"""
from copy import deepcopy
from functools import lru_cache
import numpy as np
from plume27 import volume
from plume27.ember import SparkExposure
from plume27.shutter_pose import interpolate
from ignition26 import countdown as clock
from timeline import OUT,read
import ascent

BASE=OUT/'scene05/masterV6_01'

@lru_cache(128)
def measured(frame):
    return read(BASE/f'frames/{int(frame):04}.json')['camera']

def exposure(row,a):
    # 最初の旋回中だけを対象に、撮影時の光学系を1/4コマの内側で評価する。
    n=clock.camera(a)
    k=int(np.floor(n+.5))
    records=[measured(f) for f in range(k-1,k+2)]
    poses=np.array([r['camera_world']for r in records])
    focal=np.array([[r['projection'][0][0],r['projection'][1][1]]for r in records])
    current=np.array(row['camera']['camera_world'])
    target=np.diag(np.array(row['camera']['projection'])[:2,:2])
    def build(offset):
        t=clock.camera(a+offset)
        if abs(t-k)>.5:
            m=int(np.floor(t+.5))
            q=[measured(f)for f in range(m-1,m+2)]
            x=np.array([b['camera_world']for b in q])
            z=np.array([[b['projection'][0][0],b['projection'][1][1]]for b in q])
            return interpolate(x,z,t-m)
        return interpolate(poses,focal,t-k)
    hold,f=build(0.)
    delta=np.linalg.inv(hold)@current
    gain=target/f
    # 一致している実露光の中心を基準にし、速度と曲率を測定値から引き継ぐ。
    if abs(n-k)<1.e-6:assert np.max(abs(delta-np.eye(4)))<.00019,(a,n)
    def sample(offset):
        p,d=build(offset)
        record=dict(row,camera=deepcopy(row['camera']),exposure_offset=offset)
        m=p@delta
        cam=record['camera']
        cam['camera_world']=m.tolist()
        cam['position_m']=list(m[:3,3])
        cam['projection'][0][0],cam['projection'][1][1]=d*gain
        # 支持腕と機体もカメラのサブフレームへ。旧記録の絶対座標の丸め差は保存する。
        physical=row['frame']+offset
        motion=ascent.state(physical)
        delta_height=motion[0]-row['sim'][0]
        if abs(delta_height)>1.e-12:
            vfx=record['vfx']=dict(row['vfx'])
            placement=vfx['placement_check']=deepcopy(row['vfx']['placement_check'])
            placement['vehicle'][2][3]+=delta_height
            record['sim']=list(motion)
        return record
    return sample

def count(a):
    if a<=75 or a>=513:return 1
    return 3 if a<83 or a>=133 else 7 if a<91 or a>=129 else 11

def shoot(row,w,h,a,more,threads=4):
    n=count(a)
    if n==1:
        v,c,z=volume.shade(row,w,h,a,more,threads=threads)
        return (v,c,z),None,n
    assert 75<a<513
    sample=exposure(row,a)
    cameras=tuple(volume.coordinates(sample(t),w,h)for t in np.linspace(-.25,.25,n+1))
    sparks=SparkExposure()
    total=np.zeros((h,w,8),np.float32)
    for j in range(n):
        t=.5*((j+.5)/n-.5)
        plate=dict(row,exposure_offset=0.) if j==n//2 else sample(t)
        v,c,z=volume.shade(plate,w,h,a+t,more,threads=threads)
        sparks.add(a+t,z,c,v[:,:,7],cameras[j:j+2],n,j)
        if j==n//2:center,depth=c,z
        # 蒸気を通る後半は実測原板の露光が主となるので境界で二重の積分をなくす。
        blend=1.-ascent.smooth(a,478.,513.)
        total+=v*(blend/n+(1.-blend if j==n//2 else 0.))
    return (total,center,depth),sparks,n
