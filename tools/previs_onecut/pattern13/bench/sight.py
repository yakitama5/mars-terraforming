"""両眼と炎を結ぶ屈折光線の検証。風防の反射は別途 rays.py で検証する。"""
import argparse
import json
import math
import re

import numpy as np
from proof import HOME,load,save,check
from review import spans

# 撮影コードは Blender 内で動くため、ここでは撮影票の実寸を読み込む。
DEFAULTS=dict(curve=.193,polished=.0392-.00083,edge=.00475+.00083*2.,ior=1.52)


def unit(v):
    return v/max(1.e-12,np.linalg.norm(v))


def bend(beam,n,eta):
    c=-beam@n
    discriminant=1.-eta*eta*(1.-c*c)
    if c<=0. or discriminant<=0.:
        return None
    return unit(beam*eta+n*(eta*c-math.sqrt(discriminant)))


def emerge(uv,pupil,radius,axis,index):
    """両面で屈折した光の射出点、方向と面上の半径。縁の判定は呼び出し側で行う。"""
    radius2=uv@uv
    if radius2>=radius**2:
        return None
    first=axis+np.array((uv[0],-math.sqrt(radius**2-radius2),uv[1]))
    through=bend(unit(first-pupil),unit(first-axis),1./index)
    if through is None:
        return None
    rel=first+axis
    q=rel@through
    det=q*q+radius*radius-rel@rel
    if det<=0.:
        return None
    step=math.sqrt(det)-q
    if step<=0.:
        return None
    second=first+through*step
    out=bend(through,-unit(second+axis),index)
    if out is None or out[1]<=0.:
        return None
    return second,out,max(math.sqrt(radius2),math.hypot(second[0],second[2]))


def link(lens,eye,light,params):
    rotation=lens[:3,:3]
    point=lens[:3,3]
    pupil=rotation.T@(eye-point)
    source=rotation.T@(light-point)
    if pupil[1]*source[1]>=0.:
        return None
    if pupil[1]>0.:
        pupil[1]*=-1.
        source[1]*=-1.
    radius=params['curve']
    limit=params['polished']
    index=params['ior']
    axis=np.array([0.,math.sqrt(radius**2-limit**2)-params['edge']*.5,0.])
    xz=np.array([0,2])
    guess=(pupil+(source-pupil)*(-pupil[1]/(source[1]-pupil[1])))[xz]
    if np.linalg.norm(guess)>.11:
        return None

    def cast(uv):
        data=emerge(uv,pupil,radius,axis,index)
        if data is None:
            return None
        second,out,margin=data
        length=(source[1]-second[1])/out[1]
        if length<=0.:
            return None
        miss=(second+out*length-source)[xz]
        return miss,margin

    def bound(uv):
        return uv*min(1.,limit/max(1.e-12,np.linalg.norm(uv)))

    best=None
    for start in (bound(guess),np.zeros(2),-.587*bound(guess)):
        a=start
        for _ in range(12):
            shot=cast(a)
            if not shot:
                break
            gap,d=shot
            score=float(np.linalg.norm(gap))
            if d<=limit and (best is None or score<best[0]):
                best=score,d
            if score<.00000042:
                break
            columns=[]
            for v in (np.array((.000003,0.)),np.array((0.,.000003))):
                probe=cast(a+v)
                if not probe:
                    break
                columns.append((probe[0]-gap)/.000003)
            if len(columns)<2:
                break
            j=np.column_stack(columns)
            if abs(np.linalg.det(j))<1.e-7:
                break
            direction=np.linalg.solve(j,gap)
            trial=bound(a-direction)
            if np.linalg.norm(a-trial)<.00000002:
                break
            a=trial
        if best is not None and best[0]<.00000042:
            break
    if best is None:
        return None
    return dict(miss_mm=round(best[0]*1000.,4),radius_mm=round(float(best[1])*1000.,3),
                point=best[0]<.00002,flame=best[0]<.006)


def eye_field(lens,camera,pupil,params):
    """研磨面に光線を等間隔に通し、瞳を通る撮影機に正対した平面に落とす。"""
    c=np.asarray(camera)
    base=lens[:3,3]
    rotation=lens[:3,:3].copy()
    if (c[:3,3]-base)@rotation[:,1]>0.:
        rotation[:,1]*=-1.
    origin=rotation.T@(c[:3,3]-base)
    target=rotation.T@(pupil-base)
    if origin[1]>=0. or target[1]<=0.:
        return None
    screen=rotation.T@c[:3,:3]
    limit=params['polished']
    radius=params['curve']
    axis=np.array([0.,math.sqrt(radius**2-limit**2)-params['edge']*.5,0.])
    # 中心と半径の94%までの格子点。両面を通れない標本は補間しない。
    hits=[]
    for u in range(-6,7):
        for v in range(-6,7):
            if u*u+v*v>36:
                continue
            uv=np.array([u,v])*(.94*limit/6.)
            data=emerge(uv,origin,radius,axis,params['ior'])
            if not data or data[2]>limit:
                continue
            at,beam,_=data
            angle=beam@screen[:,2]
            if abs(angle)<1.e-8:
                continue
            span=(target-at)@screen[:,2]/angle
            if span<=0.:
                continue
            q=(at+beam*span-target)@screen
            hits.append(q[:2]*1000.)
    if not hits:
        return None
    points=np.array(hits)
    return dict(count=len(hits),offset_mm=points.mean(0).round(3).tolist(),
                size_mm=np.ptp(points,axis=0).round(3).tolist())


def camera_to_eye(lens,camera,pupil,params):
    """撮影機から左眼の目印と周囲4 mmへ。指の遮蔽や瞼の状態とは分けて記録する。"""
    c=np.asarray(camera)
    center=np.asarray(pupil)
    eye=c[:3,3]
    def solve(p):
        result=link(lens,eye,p,params)
        return result['radius_mm'] if result and result['point'] else None
    around=[]
    for k in range(8):
        t=k*math.tau/8
        offset=c[:3,0]*math.cos(t)+c[:3,1]*math.sin(t)
        around.append(solve(center+.004*offset))
    return dict(centre_radius_mm=solve(center),field=eye_field(lens,camera,center,params),
                ring_hits=sum(v is not None for v in around))


def examine(source):
    rows={}
    for g,d in source.items():
        if not 1770<=g<=1871:
            continue
        frame={}
        for side in ('R','L'):
            ray=link(np.asarray(d['lens']),np.asarray(d['pupils'][side]),np.asarray(d['source']),
                     d.get('surface',DEFAULTS))
            frame[side]=dict(ray=ray,open=d['blink'][side]<.61)
        if d.get('camera_matrix') is not None:
            frame['photography']=camera_to_eye(np.asarray(d['lens']),d['camera_matrix'],d['pupils']['L'],
                                                d.get('surface',DEFAULTS))
        rows[g]=frame
    out=dict(count=len(rows),tested=spans(rows))
    for subject in ('R','L','RL'):
        tests={}
        for target in ('point','flame'):
            valid=[g for g,d in rows.items() if all((d[s]['ray'] or {}).get(target,False) for s in subject)]
            exposed=[g for g in valid if all(rows[g][s]['open'] for s in subject)]
            tests[target]=dict(hits=spans(valid),open=spans(exposed),count=len(exposed))
        out[subject]=tests
    reach={g:d['photography'] for g,d in rows.items() if 'photography' in d}
    if reach:
        valid=[g for g,a in reach.items() if a['centre_radius_mm'] is not None]
        out['camera_to_left']=dict(centre=spans(valid),centre_open=spans([g for g in valid if rows[g]['L']['open']]),
                                   ring=spans([g for g in valid if reach[g]['ring_hits']==8]))
    out['rows']=rows
    return out


def read(folder):
    if (folder/'contacts.json').exists():
        return {int(g):d for g,d in load(folder/'contacts.json')['rows'].items()}
    source={}
    for p in sorted((folder/'camera').glob('[0-9][0-9][0-9][0-9].json')):
        g=int(p.stem)
        if 1770<=g<=1871:
            c=load(p)['camera']
            face=c['performer']
            pupils={k:face['points']['eye.'+k] for k in 'RL'}
            source[g]=dict(lens=c['lens'],camera_matrix=c['exposure']['matrix'],
                           source=c.get('source',[-.24,-.07,1.10916]),
                           surface=c.get('surface',DEFAULTS),pupils=pupils,blink=face['blink'])
    return source


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('takes',nargs='+')
    args=cli.parse_args()
    for name in args.takes:
        check(bool(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',name)),'テイク名')
        folder=HOME/name
        report=examine(read(folder))
        save(folder/'sight.json',report)
        print(name,json.dumps({k:v for k,v in report.items() if k!='rows'}))
