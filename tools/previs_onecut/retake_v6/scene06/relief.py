"""軸から外に押された砂。種別ごとに、締まった踏み溝、縁の塊、崩れた二つの土手を作る。"""
import numpy as np
from ground import field,smooth,rows,feet,rad


def collapse(a,h,tone,delta):
    # 細砂の微細法線と別に、斜光を遮る底の幅を決める。崩れていない溝と崩れた溝を分ける。
    for step,(cx,cy,angle)in enumerate([(.355,.077,-1.64),(.747,-.16,-1.755),(1.182,-.085,-1.64)]):
        ix=rows(a,cx-.259,cx+.259)
        iy=rows(a,cy-.158,cy+.158)
        x,y=a[None,ix]-cx,a[iy,None]-cy
        u=x*np.cos(angle)+y*np.sin(angle)
        v=y*np.cos(angle)-x*np.sin(angle)
        seed=174+step*3
        wear=field(seed,x,y,.017)+.34*field(seed+1,x,y,.005)
        signed=((abs(u)/(.074+.006*np.tanh(22*v)))**3.1+(abs(v)/.153)**3.1)**(1/3.1)
        rim=signed+.044*wear+.011*field(seed+2,x,y,.0026)
        ribs=np.cos((v+.003*wear+.043*abs(u))*271.)
        groove=smooth((ribs+.32)/.485)*(1-smooth((rim-.834)/.089))
        brace=smooth((.6-rim)/.2)
        held=np.clip(.64+.21*np.cos(v*132.)+.23*wear+.26*brace,.24,1.)
        h[iy,ix]-=groove*held*(.00483+.00058*wear)
        tone[iy,ix]-=groove*held*.104
    for cx,cy,yaw in feet.values():
        ix=rows(a,cx-.285,cx+.285)
        iy=rows(a,cy-.285,cy+.285)
        x,y=a[None,ix]-cx,a[iy,None]-cy
        theta=rad(yaw+90)
        u,v=x*np.cos(theta)+y*np.sin(theta),x*np.sin(theta)-y*np.cos(theta)
        rim=((u/.090)**6+(v/.186)**6)**(1/6)
        rough=field(10342,x,y,.008)
        slides=field(10344,x,y,.034)
        bank=np.exp(-((rim-1.16+.057*rough)/.114)**2)*smooth((rim-1.035)/.086)
        bank*=np.clip(.55+.44*slides+.29*rough,.01,1.15)
        bank*=smooth((np.hypot(x+cx,y+cy)-.172)/.057)
        h[iy,ix]+=.0108*bank
        tone[iy,ix]-=.085*bank
    core=rows(a,-.076,.076)
    x,y=a[None,core],a[core,None]
    r=np.hypot(x,y)
    drift=field(4116,x,y,.0069)
    grit=field(4117,x,y,.00283)
    clumps=field(4124,x,y,.0142)
    p=x+.00256*drift+.00134*grit
    q=y+.00303*clumps+.00154*drift
    # 土手は竿より左に見える接地半径35〜48mmへ。表は長く流れ、裏は影を作る短い斜面。
    long=p+.27*q
    edge=q-.34*p
    left=np.exp(-((long+.044)**2/.022**2+(edge+.007)**2/.017**2))
    ridge=np.exp(-((p+.022)**2/.013**2+(q-.005)**2/.027**2))
    right=np.exp(-((p-.028)**2/.015**2+(q+.021)**2/.019**2))
    comb=(.87+.18*drift+.068*grit)
    fan=comb*(.0237*left+.0073*ridge+.0122*right)
    response=.49*delta+fan*smooth((r-.011)/.011)*(1.-smooth((r-.061)/.012))
    response*=1.-smooth((r-.064)/.011)
    element=a[core]
    volume=1e6*np.trapezoid(np.trapezoid(response,x=element,axis=-1),x=element)
    i,j=np.unravel_index(np.argmax(response),response.shape)
    assert 40<volume<94 and element[j]<-.018
    print('VERIFIED banks cc',float(volume),'apex',float(element[j]),float(element[i]),float(response[i,j]),flush=True)
    return response.astype('f')


def lobes(base):
    rng=np.random.default_rng(210719691)
    packs=[]
    for n,loc,spread in [(160,(.008,-.053),(.096,.084)),(121,(.30,.087),(.115,.043)),
                          (94,(-.036,-.018),(.019,.014))]:
        c=rng.normal(loc,spread,size=(n,2))
        s=rng.uniform(.0016,.0067,n)
        count=rng.integers(16,82,n)
        r=np.repeat(s,count)
        dots=np.repeat(c,count,axis=0)+r[:,None]*rng.normal(size=(len(r),2))
        ok=np.linalg.norm(dots,axis=1)>.008
        for cx,cy,yaw in feet.values():ok&=np.linalg.norm(dots-[cx,cy],axis=1)>.205
        b=dots[ok]
        radius=.000146+.000573*rng.random(len(b))**2.27
        packs.append(np.column_stack((b,radius)).astype('f'))
    return np.vstack([base,*packs])
