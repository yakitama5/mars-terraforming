"""前腕軸に直交する断面の偏心を補正。掌と肘の位置、骨長、回転は変えない。"""
import numpy as np


def center(p,w,e):
    v=e-w
    v=v/np.linalg.norm(v)
    l=np.cross([0.,1.,0.],v)
    l/=np.linalg.norm(l)
    h=np.cross(v,l)
    local=p-w
    a,b,t=local@l,local@h,local@v
    def step(x):
        u=np.clip(x,0,1)
        return u*u*(3-2*u)
    # 甲の先と手首との間で移動を分散し、前腕の筋腹へ向け元の断面へ戻す。
    amount=step((p[:,2]-26)/22)*step((82-np.hypot(a,b))/13)*step((t+88)/98)*step((98-t)/78)
    return p+amount[:,None]*(-26*l-8*h+.075*((a-20)[:,None]*l+(b-5)[:,None]*h))
