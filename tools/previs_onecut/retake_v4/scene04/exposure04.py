"""実ハンドルを独立再補間し、露光中の針状の山に相当する投影差を記録。"""
from basis04 import *
import sys
sys.path[:0]=[str(LOCAL.parent/"scene02"),str(LOCAL.parent)]
from subframe import rotation
from patch_curve import evaluate,camera_c1,norm
from lab import plot
import numpy as np

def check(folder,r,label,terminal):
    t=r['frame']+np.arange(-2048,2049)/8192
    def state(source):
        values={}
        rates={}
        for key,entry in r[source]['channels'].items():
            values[key],rates[key],duration=evaluate(entry['keys'],t)
            assert min(duration+[1.])>0
        collect=lambda data,k,n:np.stack([data[f'{k}[{i}]']for i in range(n)],axis=1)
        q=collect(values,'rotation_quaternion',4)
        dq=collect(rates,'rotation_quaternion',4)
        return collect(values,'location',3),collect(rates,'location',3),rotation(q),np.array([camera_c1.world_spin(p,v)for p,v in zip(q,dq)]),values['lens[0]']
    original=state('pre')
    actual=state('post')
    def project(rec,p):
        x,v,R,w,f=rec
        q=np.einsum('nki,nk->ni',R,p-x)
        return q[:,:2]*f[:,None]/-q[:,2:]*(1280/36)
    points=[]
    p=np.asarray(terminal['position_m'])
    basis=np.asarray(terminal['camera_world'])[:3,:3]
    lens=terminal['lens_mm']
    depths=[.6,1.5,12,1200]if label=="entry"else [.75,1.,1.5,20]
    for d in depths:
        for a in (-18,18):
            for b in (-10.125,10.125):
                points.append(p+d*basis@np.array([a/lens,b/lens,-1]))
    delta=np.max([norm(project(actual,v)-project(original,v))for v in points],axis=0)
    speed=norm(actual[1])
    spin=norm(actual[3])
    acceleration=norm(np.gradient(actual[1],t/30,axis=0))
    alpha=norm(np.gradient(actual[3],t/30,axis=0))
    dt=t-r["frame"]
    plot(folder/(label+'_exposure.png'),'実ハンドルと補正前の差　画面四隅、奥行'+str(depths)+'m',dt,[
        ('m/s',{'speed':speed}),('m/s2',{'acc':acceleration}),('rad/s',{'spin':spin}),('rad/s2',{'alpha':alpha}),
        ('px',{'peak corner shift':delta})],[dt[2048]+k for k in (-.125,0,.125)])
    report=dict(count=len(t),peak_px=float(delta.max()),peak_m_s2=float(acceleration.max()),
        peak_rad_s2=float(alpha.max()),min_m_s=float(speed.min()),min_rad_s=float(spin.min()),
        over_100_m_s2_s=float(np.count_nonzero(acceleration>100)/8192/30),handle=r['sha256'])
    dump(folder/(label+'_exposure.json'),report)
    print(label,report)
    assert report['peak_px']<.08
if __name__=='__main__':
    target=CACHE/'survey01'
    old=read(PREVIOUS/'qa/handles.json')
    new=read(target/'controls.json')
    assert old['post']['rates']==new['entry']['rates']
    check(target,old,'entry',read(PREVIOUS/'handoff.json')['terminal'])
    check(target,new,'exit',new['terminal'])
