"""既存の骨と軸の世界位置から投擲の予備動作を検討する。最終検査は Blender による。"""
import json
import math
import numpy as np
from pathlib import Path
from types import SimpleNamespace

root=Path(__file__).resolve().parents[2]
data=json.loads((root/'assets/v4_retake_assets/scene02/final02/camera.json').read_text())['rows']
R,D,U=np.eye(3)
world=np.array([[.986,-.165,0],[.165,.986,0],[0,0,np.hypot(.986,.165)]])/np.hypot(.986,.165)


def curve(t,a,d):
    x=min(1.,max(0.,(t-a)/d))
    return x*x*x*(10+x*(6*x-15))


def unit(v):return v/np.linalg.norm(v)


def test(frame):
    t=frame['frame']
    pts=frame['B']['points']
    def local(k):return world@np.subtract(pts[k],pts['R_Upperarm'])
    e,w,p=[local(k) for k in ['R_Forearm','R_Hand','grip']]
    axis=unit(local('tip')-local('butt'))
    load=curve(t,565,21)*(1-curve(t,707,10.625))
    roll=math.radians(-41+3*math.sin((t-588)*.117)+6*curve(t,669,23))*load
    v=w-p
    d=v*math.cos(roll)+np.cross(axis,v)*math.sin(roll)+axis*(axis@v)*(1-math.cos(roll))
    carry=1-curve(t,672,25)
    p+=load*((-.088+.029*carry)*R+(.046+.168*carry-.065*curve(t,688,10)+.053*curve(t,702,9))*U+(.024+.036*carry)*D)
    prep=curve(t,670,8)*(1-curve(t,688,12))
    p+=prep*(.061*D-.027*U+.009*R)
    bend=curve(t,698,17)*(1-curve(t,718.0,2.))
    p+=bend*(.078*D+.038*U-.018*R)
    h=p+d
    l1,l2=np.linalg.norm(e),np.linalg.norm(w-e)
    n=unit(h)
    reach=np.linalg.norm(h)
    excess=max(0,reach-l1-l2+.006)
    h-=n*excess
    reach-=excess
    along=(l1*l1-l2*l2+reach*reach)/(2*reach)
    lead=curve(t,705,12)*(1-curve(t,718.7,1.3))
    pole=e*(1-lead)+(.104*R+.211*D+.167*U)*lead
    el=n*along+unit(pole-n*(pole@n))*math.sqrt(max(0.,l1*l1-along*along))
    return SimpleNamespace(t=t,el=el,h=h,p=p,lead=el[1]-h[1],adjust=excess,
              angle=math.degrees(math.acos(np.clip(unit(h-el)@unit(-d),-1,1))))


if __name__=='__main__':
    rows=[test(r) for r in data if 575<=r['frame']<=720]
    for r in rows:
        if r.t%1==0 and r.t>=699:
            print(r.t,*(np.round(q*1000).astype(int) for q in (r.el,r.h,r.p)),round(r.lead*1000),round(r.angle,1),round(r.adjust*1000,1))
    for key in ['adjust','angle']:
        print(key,max((getattr(r,key),r.t)for r in rows))
