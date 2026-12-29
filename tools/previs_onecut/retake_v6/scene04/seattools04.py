"""机上群の体積重心・下端支持多角形・重心余裕を検査。単位はmm。"""
import numpy as np,json
from itertools import combinations
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'

def mass(p,t):
    if np.ptp(p[:,2])<.01:return p.mean(0),0.
    c=p.mean(0)
    a,b,d=(p[t]-c).transpose(1,0,2)
    v=np.einsum('ij,ij->i',np.cross(a,b),d)/6
    center=c+np.average((a+b+d)/4,axis=0,weights=v)
    return center,v.sum()

def hull(points):
    ps=sorted(set(map(tuple,points)))
    def half(points):
        out=[]
        for p in points:
            while len(out)>=2:
                a,b=out[-2:]
                if (b[0]-a[0])*(p[1]-a[1])>(b[1]-a[1])*(p[0]-a[0]):break
                out.pop()
            out.append(p)
        return out
    return np.array(half(ps)[:-1]+half(reversed(ps))[:-1] if len(ps)>1 else ps)

def support(p,c,tolerance):
    low=p[p[:,2]<p[:,2].min()+tolerance]
    a=hull(low[:,:2])
    if len(a)<3:return dict(points=a.tolist(),margin=-999.)
    b=np.roll(a,-1,0)-a
    z=(c[:2]-a)
    face=(b[:,0]*z[:,1]-b[:,1]*z[:,0])/np.linalg.norm(b,axis=1)
    return dict(points=a.tolist(),margin=float(face.min()))

def review(p,t):
    c,v=mass(p,t)
    tests={str(tol):support(p,c,tol) for tol in (.01,.1,.5,1.)}
    return dict(centroid=c.tolist(),volume_mm3=float(v),low=float(p[:,2].min()),tests=tests)

def measure(filename):
    a=np.load(filename)
    for k in a.files:
        if k.endswith('_tri'):continue
        p=(a[k].astype(float)-[0.,0.,.78])*1000
        r=review(p,a[k+'_tri'])
        print(k,np.round(r['centroid'],2),np.round([v['margin'] for v in r['tests'].values()],3))
if __name__=='__main__':measure(ROOT/'walnut06/layout.npz')

def plane(p,c):
    # 下側凸包のうち重心から下ろした垂線を含む三角形を、支持関数で順に追加。
    ids=set()
    for u in np.linspace(0.,2*np.pi,9)[:-1]:
        ids.add(int(np.argmin(p[:,2]-.24*(np.cos(u)*p[:,0]+np.sin(u)*p[:,1]))))
    xy=c[:2]
    a=np.column_stack((p[:,:2],np.ones(len(p))))
    for _ in range(32):
        combos=np.array(list(combinations(sorted(ids),3)))
        q=a[combos]
        valid=np.abs(np.linalg.det(q))>1.e-7
        q=q[valid]
        support=combos[valid]
        weights=np.array([*xy,1.])@np.linalg.inv(q)
        ok=weights.min(1)>=-1.e-8
        if not ok.any():raise ValueError('support')
        rank=np.sum(weights*p[support,2],1)
        best=np.argmin(np.where(ok,rank,1.e9))
        fit=np.linalg.solve(q[best],p[support[best],2])
        gap=p[:,2]-a@fit
        i=int(gap.argmin())
        if gap[i]<-1.e-7:
            ids.add(i)
            continue
        direction=fit[:2]
        foot=c[:2]+direction*(c[2]-np.dot(np.r_[c[:2],1.],fit))/(1.+direction@direction)
        if np.linalg.norm(foot-xy)<1.e-6:return fit
        xy=foot
    return fit

def seat(shot,folder,collect):
    from mathutils import Vector,Quaternion
    from basis04 import dump
    names=dict(dividers='WS_Tripo_DraftingCompass',square='WS_Tripo_SetSquares',
               lamp='WS_Bankers_Lamp',books='WS_Desk_Books')
    result={}
    source=collect()
    for key,(xyz,t,_) in source.items():
        p=(xyz-[0.,0.,.78])*1000.
        row=result[key]=dict(before=review(p,t))
        if key not in names:continue
        c=mass(p,t)[0]
        fit=plane(p,c)
        obj=shot.sc.objects[names[key]]
        angle=float(np.arctan(np.linalg.norm(fit[:2])))
        q=Quaternion(Vector((-fit[1],fit[0],0.)).normalized(),angle)
        row.update(plane=fit.tolist(),angle_deg=float(np.rad2deg(angle)))
        # 底面の中心を固定して水平化し、新しい下端高さで接地。
        old=obj.matrix_basis.copy()
        obj.rotation_mode='QUATERNION'
        obj.rotation_quaternion=q@old.to_quaternion()
        obj.location=old.translation
        obj.scale=old.to_scale()
    for key,(xyz,t,_) in collect().items():
        if key in names:shot.sc.objects[names[key]].location.z+=.78-float(xyz[:,2].min())
    for key,(xyz,t,_) in collect().items():
        info=review((xyz-[0.,0.,.78])*1000.,t)
        result[key]['after']=info
        print('VERIFIED grounded',key,info['low'],info['tests']['0.01']['margin'],flush=True)
    dump(folder/'support.json',result)
