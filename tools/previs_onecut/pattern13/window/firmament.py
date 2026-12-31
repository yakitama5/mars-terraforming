"""アーチを通して見える星空。海と同じ月面投影と星野を使う。"""
from math import sin
import numpy as np
from sea.sky import points,lunar_surface
from develop import pixels,mat,mix,blur,fade
from register import project


def frame(g,rgba,camera):
    h,w=rgba.shape[:2]
    x,y=pixels(w)
    exposed=camera["exposure"]
    rot=mat(exposed["matrix"])[:3,:3]
    mm=exposed["focal"]
    focal=1280.*mm/exposed["sensor"]
    moon=mat(camera["moon"])
    right=np.cross(moon,mat([0.,0.,1.]))
    right/=np.linalg.norm(right)
    top=np.cross(right,moon)
    basis=np.stack((right,moon,top),axis=0)@rot
    u,v=(x-640.)/focal,(360.-y)/focal
    inverse=1./np.sqrt(1.+u*u+v*v)
    xd,forward,zd=[(r[0]*u+r[1]*v-r[2])*inverse for r in basis]
    zenith=forward*moon[2]+zd*top[2]
    bg=mat([28.,15.,8.])+np.exp(-np.maximum(0.,zenith)*3.9)[...,None]*mat([43.,35.,26.])
    view=dict(view=dict(rotation=rot.tolist(),focal=focal,center=(.5,.5)))
    stars=points(view,w)
    bg+=(stars*fade(.01,.128,zenith)*1.78)[...,None]*mat([1.,.91,.87])
    radius=sin(.055)
    k=np.hypot(xd,zd)/radius+2.*(forward<0.)
    air=np.exp(-k*.424)+.57*np.exp(-np.square((k-1.02)/.51))
    bg+=air[...,None]*mat([59.,53.,46.])
    if k.min()<1.06:
        sample=project(lunar_surface(),(xd/radius,zd/radius),(61.5,5.75,63.75,.31875,.982))
        disk=np.clip(207.+.89*(sample.astype("f")-149.),147.,255.)-11.*k**6
        moonlight=disk[...,None]*mat([1.014,1.007,.982])
        bg=mix(bg,moonlight,fade(1.015,.986,k)[...,None])
    coc=mm*mm*w/(exposed["sensor"]*exposed["stop"]*max(50.,1000.*exposed["focus"]-mm))
    bg=blur(bg,min(10.,max(.71*w/1280.,coc*.221)))
    if 2226<=g<=2265:
        # 背景の実際の月を対物の奥の像と重ねない。入射瞳の範囲で露光を切り替える。
        u,v,d=camera['objective']
        r=abs(camera['objective_edge'][0][1]-v)
        rho=np.hypot(x-u,y-v)/max(1.,r)
        bg=mix(bg,mat([.0,.0,.0]),(fade(1.16,.89,rho)*fade(2247.,2258.,g))[...,None])
    return mix(bg,rgba[:,:,:3],rgba[:,:,3:]/255.)
