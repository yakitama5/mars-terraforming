"""肩から手首へ向けた座標系で、肘の回転と伸展を一度ずつ解く。"""
import math
import numpy as np


def unit(v):return v/np.linalg.norm(v)


def into_space(w):
    z=unit(w)
    x=unit(np.cross([1,0,0],z))
    y=unit(np.cross(z,x))
    return np.stack((x,y,z))


def twist(e,w):
    x,y,z=into_space(w)@e
    return np.degrees(np.arctan2(y,-x))


def trace(e,w):
    return np.degrees(np.arccos(np.clip(-unit(e)@unit(w-e),-1,1)))


def inspect():
    from board import DEST,read
    for r in read(DEST/'cast02/grip.json'):
        f=r['frame']
        if f<687:continue
        e,w=np.array([r[k]for k in ('elbow_local','hand_local')])
        print('%7.3f'%f,*np.round([trace(e,w),twist(e,w),np.linalg.norm(w)*1000,math.degrees(math.asin(unit(w)[0])),math.degrees(math.atan2(w[1],w[2]))],2))


def interpolate(t,anchors):
    i=min(len(anchors)-2,max(0,sum(a[0]<=t for a in anchors)-1))
    x0,y0,m0=anchors[i]
    x1,y1,m1=anchors[i+1]
    dt=x1-x0
    q=np.clip((t-x0)/dt,0.,1.)
    return y0+(y1-y0)*q*q*(3-2*q)+q*(1-q)*dt*(m0*(1-q)-q*m1)


def solution(t,e,w):
    if t<=687.19 or t>=690.75:return e,w
    l1,l2=np.linalg.norm(e),np.linalg.norm(w-e)
    v=t-688
    a0,b0=trace(e,w),twist(e,w)
    def gate(x):
        u=np.clip(x,0.,1.)
        return u*u*u*(10+u*(6*u-15))
    out=1.-gate((v-2.)/.75)
    b=interpolate(v,[(-.8,31.5,6.),(-.45,38,24.),(0,48,18.),(.7,65,31.),(1.55,92,11.),(2.,96,5.),(2.75,97,-2)])
    twist_angle=b0+(b-b0)*gate((v+.81)/.4)*out
    if v>0:
        pitch=math.degrees(math.atan2(w[1],w[2]))
        yaw=math.degrees(math.asin(unit(w)[0]))
        a=interpolate(v,[(0,123.41,133.),(.125,137.5,82.),(.4,150.5,23.),(1.08,158.,0.),(1.65,155.,-12.),(2.75,128.39,-31.)])
        p=interpolate(v,[(0,13.23,57.),(.125,19.71,47.),(.75,48.,45.),(1.5,76.,23.),(2.,84.,10.),(2.75,91.44,10.)])
        y=interpolate(v,[(0,22.96,-12.),(.125,21.61,-9.),(.75,16.6,-8.),(1.5,12.2,-5.),(1.92,10.26,0.),(2.43,11.21,1.),(2.75,11.24,-2.)])
        angle=math.radians(a0+(a-a0)*out)
        p=math.radians(pitch+(p-pitch)*out)
        y=math.radians(yaw+(y-yaw)*out)
        radius=math.sqrt(l1*l1+l2*l2-2*l1*l2*math.cos(angle))
        w=radius*np.array([math.sin(y),math.cos(y)*math.sin(p),math.cos(y)*math.cos(p)])
    m=into_space(w)
    r=np.linalg.norm(w)
    along=(l1*l1-l2*l2+r*r)/(2*r)
    theta=math.radians(twist_angle)
    gap=math.sqrt(max(0,l1*l1-along*along))
    return m.T@np.array([-gap*math.cos(theta),gap*math.sin(theta),along]),w


def check():
    from board import DEST,read
    for r in read(DEST/'cast02/grip.json'):
        f=r['frame']
        if f<687:continue
        e,w=np.array([r[k]for k in ('elbow_local','hand_local')])
        a,b=solution(f,e,w)
        print('%7.3f'%f,*np.round([trace(a,b),twist(a,b),*(a*1000),*(b*1000),np.linalg.norm(b-w)*1000],1))


if __name__=='__main__':check()
