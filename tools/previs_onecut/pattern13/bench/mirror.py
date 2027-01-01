"""凸面に映る小さな炎の幾何学的な位置と、撮影した暖色の光点を照合。"""
import argparse
import json
import re

import cv2 as cv
import numpy as np

from proof import HOME, check, inspect, save
from review import spans
from sight import unit


def specular(card,width):
    """球面上で光源と撮影機へ向かう二本の光線の二等分線が法線と重なる点。"""
    exposure=card['exposure']
    camera=np.array(exposure['matrix'])
    optic=np.array(card['lens'])
    basis=optic[:3,:3]
    pupil=basis.T@(camera[:3,3]-optic[:3,3])
    light=basis.T@(np.array(card['source'])-optic[:3,3])
    surface=card['surface']
    r=surface['curve']
    limit=surface['polished']
    centre=np.array([0.,np.sqrt(r*r-limit*limit)-.5*surface['edge'],0.])

    def fit(uv):
        x,z=uv
        normal=np.array([x,-np.sqrt(max(0.,r*r-x*x-z*z)),z])/r
        point=centre+normal*r
        a=unit(light-point)
        b=unit(pupil-point)
        rays=unit(a+b)
        return r*(normal-rays),point,min(a@normal,b@normal)

    uv=np.zeros(2)
    for _ in range(12):
        residual,point,cosine=fit(uv)
        if np.linalg.norm(residual)<1.e-10:
            break
        gradient=np.column_stack([(fit(uv+v)[0]-residual)/1.e-6 for v in np.eye(2)*1.e-6])
        step,_,rank,_=np.linalg.lstsq(gradient,residual,rcond=None)
        if rank<2:
            return None
        uv-=step
        if np.linalg.norm(uv)>=r:
            return None
    residual,point,cosine=fit(uv)
    radius=float(np.linalg.norm(uv))
    if cosine<=0. or radius>limit or np.linalg.norm(residual)>1.e-8:
        return None
    offset=(basis@point+optic[:3,3]-camera[:3,3])@camera[:3,:3]
    if offset[2]>=0.:
        return None
    scale=width*exposure['focal']/exposure['sensor']/-offset[2]
    check(exposure['shift']==[0.,0.],"シフトレンズ撮影は対象外")
    xy=offset[:2]*np.array([1.,-1.])*scale+width*np.array([.5,.28125])
    return xy,radius


def sample(folder,g):
    image,record=inspect(folder,g)
    h,w=image.shape[:2]
    card=record['camera']
    ray=specular(card,w)
    out=dict(heat=card['glare'])
    if ray is None:
        return out
    xy,radius=ray
    out.update(px=np.round(xy,3).tolist(),r_mm=round(1.e3*radius,4))
    u,v=np.rint(xy).astype(int)
    if not (0<=u<w and 0<=v<h):
        return out
    # 640幅なら前後4画素を調べる。鏡面像は明るい芯を持たない場合もある。
    span=max(2,round(.007*w))
    left,top=max(0,u-span),max(0,v-span)
    b,green,red=cv.split(image[top:v+span+1,left:u+span+1].astype(float))
    flags=(red>158)&(green>91)&(red>b+37)&(red>green*1.061)
    y,x=np.where(flags)
    out['bright']=len(x)
    if len(x):
        weights=(red+green-2*b)*np.maximum(green-45.,0.)
        spot=np.average(np.column_stack([x+left+.5,y+top+.5]),axis=0,weights=weights[flags])
        out.update(measured=np.round(spot,3).tolist(),delta=round(float(np.linalg.norm(spot-xy)),3))
    return out


def report(folder):
    ids=(int(p.stem) for p in sorted((folder/'camera').glob('[0-9][0-9][0-9][0-9].json')))
    rows={g:sample(folder,g) for g in ids if 1777<=g<=1866}
    check(bool(rows),'検品区間の撮影票が必要')
    hits=[g for g,d in rows.items() if d.get('bright',0)>=3]
    errors=[rows[g]['delta'] for g in hits if 1797<=g<=1854]
    return dict(g=spans(rows),rays=spans(g for g,d in rows.items() if 'px' in d),
                visible=spans(hits),errors1797_1854=None if not errors else
                np.round(np.percentile(errors,[0,50,90,100]),3).tolist(),rows=rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('take',nargs='+')
    for name in cli.parse_args().take:
        check(bool(re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]*',name)),'テイク名')
        folder=HOME/name
        data=report(folder)
        save(folder/'mirror.json',data)
        print(name,json.dumps({k:v for k,v in data.items() if k!='rows'}))
