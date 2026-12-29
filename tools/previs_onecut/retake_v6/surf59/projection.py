"""旧・新時計の実カメラで7番水柱、飛沫の面積を比較。"""
import sys,json
from pathlib import Path
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from surf59 import jet
from waterline49.geometry import setup,triangles,flecks,filter26
from depth26 import solids
solids.OUT=jet.OUT
sheet=setup()[0].sheet
new_frames=(255,265,295,309)
old_frames=(136,145,156,161,165,184,189,195,199,207,258,286,295,365)


def project(f,new,d):
    name='launch26WA' if new else 'masterV6_01'
    rec=json.loads((jet.OUT.parent/f'scene05/{name}/frames/{f:04}.json').read_text())
    c=rec['camera']
    m=np.linalg.solve(c['camera_world'],rec['vfx']['placement_check']['origin'])
    scale=1280*c['lens_mm']/c['sensor_mm']
    def view(points):
        a=points@m[:3,:3].T+m[:3,3]
        return a[...,:2]*scale/(-a[...,2,None])*[1.,-1.]+[640.,360.],-a[...,2]
    M=m[:3].copy()
    M[1:]*=-1
    def draw(tri):
        n=3
        film=np.full((720*n,1280*n),np.inf,'f')
        tri=np.ascontiguousarray(tri,dtype='f')
        assert solids._native()(film,1280*n,720*n,tri,len(tri),M,scale*n,scale*n,640*n,360*n,.001)==0
        return np.isfinite(film)
    p=sheet.mesh(f+97.)
    if new:p,_=filter26.trim(f,p,p)
    q,_=jet.trim(p,p)
    assert np.array_equal(p.reshape(10,32,53,7,3)[7,:,:2],q.reshape(10,32,53,7,3)[7,:,:2])
    faces=sheet.faces.reshape(10,32,52,7,4)[7]
    full=draw(p[triangles(faces.reshape(-1,4))])
    after=draw(q[triangles(faces[:,:jet.CUT].reshape(-1,4))])
    xyz,_,ids=flecks(d['p'],d['v'],d['r'],d['ratio'])
    spray=draw(xyz[ids])
    after|=spray
    uv,z=view(d['p'])
    active=(d['r']>0)&(z>0)&(uv[:,0]>=0)&(uv[:,0]<1280)&(uv[:,1]>=0)&(uv[:,1]<720)
    widths=2*scale*d['r'][active]/z[active]
    report=dict(old=float(full.sum()/9),revised=float(after.sum()/9),count=int(active.sum()),
                widths=np.percentile(widths,[50,95]).tolist() if len(widths) else [])
    def angle(pts):
        a=view(pts.reshape(10,32,53,7,3)[7])[0]
        center=a.mean(axis=2)
        live=np.linalg.norm(a-center[:,:,None,:],axis=3).max(axis=2)>=.5
        dif=np.diff(center,axis=1)
        theta=np.arctan2(dif[:,:,1],dif[:,:,0])
        bend=np.degrees(np.arccos(np.cos(np.diff(theta,axis=1))))
        return float(np.max(bend[live[:,:-2]&live[:,1:-1]&live[:,2:]],initial=0))
    report['bends']=[angle(x) for x in (p,q)]
    def crop(x):
        img=cv2.resize(x.astype('u1')*255,(1280,720),interpolation=cv2.INTER_AREA)
        y,x=np.where(img)
        if len(x)==0:return img[:250,:480]
        return img[y0:y0+250,x0:x0+480]
    y,x=np.where(full|after)
    x0=int(np.clip(x.min(initial=3840)//3-12,0,800))
    y0=int(np.clip(y.min(initial=2160)//3-24,0,470))
    line=np.hstack((crop(full),crop(after)))
    cv2.putText(line,f'{name} F{f}',(4,20),cv2.FONT_HERSHEY_SIMPLEX,.5,220,1,cv2.LINE_AA)
    return report,line


if __name__=='__main__':
    rows={}
    for new,frames in [(False,old_frames),(True,new_frames)]:
        images=[]
        for f in frames:
            d,_=jet.sample(f)
            report,line=project(f,new,d)
            rows[f'{new}-{f}']=report
            print(f,round(report['old']),round(report['revised']),round(report['revised']/max(1,report['old']),2),np.round(report['widths'],2),np.round(report['bends'],1),flush=True)
            if new or f in (136,156,184,195,199):images.append(line)
        cv2.imwrite(str(jet.OUT/('new.png' if new else 'old.png')),np.vstack(images))
    (jet.OUT/'projection.json').write_text(json.dumps(rows,indent=1))
