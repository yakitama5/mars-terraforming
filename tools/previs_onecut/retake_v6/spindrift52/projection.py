"""全露光の飛行・面積を検査し、問題域の八面体を実寸投影する。"""
import sys,json
from pathlib import Path
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from spindrift52 import jet
from torrent39.projection import camera
from waterline49.geometry import flecks
from depth26.solids import _native


def project(f, new, data, crop=False):
    m,scale=camera(f,new)
    active=(data['r']>0)&data['hit']
    p,v,r,q=(data[k][active] for k in ('p','v','r','ratio'))
    xyz,_,faces=flecks(p,v,r,q)
    def view(points):
        a=points@m[:3,:3].T+m[:3,3]
        return a[:,:2]*scale/(-a[:,2,None])*[1.,-1.]+[640.,360.],-a[:,2]
    uv,z=view(p)
    valid=(z>0)&(uv[:,0]>=0)&(uv[:,0]<1280)&(uv[:,1]>=0)&(uv[:,1]<720)
    widths=2*r[valid]*scale/z[valid]
    all_d=2*r[z>0]*scale/z[z>0]
    if not len(widths):return dict(count=0),None
    out=dict(all_median=float(np.median(all_d)),all_p95=float(np.percentile(all_d,95)),count=len(widths),median=float(np.median(widths)),p95=float(np.percentile(widths,95)))
    polys=view(xyz)[0].reshape(-1,6,2)[valid].astype('f')
    # 八面体の凸包で短径だけでなく姿勢・伸長も評価する。
    img=None
    area=0.
    for poly in polys:
        hull=cv2.convexHull(poly)
        area+=cv2.contourArea(hull)
    out['sum_px2']=area
    if crop:
        n=4
        view_matrix=m[:3].copy()
        view_matrix[1:]*=-1.
        film=np.full((720*n,1280*n),np.inf,'f')
        tri=np.ascontiguousarray(xyz[faces],dtype='f')
        assert _native()(film,1280*n,720*n,tri,len(tri),view_matrix,scale*n,scale*n,640*n,360*n,.001)==0
        out['union_px2']=float(np.isfinite(film).sum()/n**2)
        img=cv2.resize(np.isfinite(film).astype('u1')*255,(1280,720),interpolation=cv2.INTER_AREA)[535:695,590:1150]
    return out,img


def verify():
    frames={}
    checked=0
    cosine=1.
    gap=100.
    rows=[]
    ids,rank,*_=jet.fragments()
    for f in range(jet.START+1,jet.END):
        d,key=jet.sample(f)
        orig,_=jet.parent.sample(f)
        incoming=~orig['hit']
        assert np.array_equal(orig['r'][incoming],d['r'][rank==0][incoming])
        active=d['r']>0
        if not active.any():continue
        v=d['v'][active]
        a,b=[jet.drops(f+dt)['p'][active] for dt in (-.25,.25)]
        dp=(b-a)*60.
        cos=(dp*v).sum(1)/np.linalg.norm(dp,axis=1)/np.linalg.norm(v,axis=1)
        cosine=min(cosine,float(cos.min()))
        gap=min(gap,float((d['p'][active,2]-abs(v[:,2])/120.-(d['r']*d['ratio'])[active]).min()))
        checked+=len(dp)
        hit=active&d['hit']
        dt=d['age'][hit]-d['time'][hit]
        speed=d['rebound'][hit]
        assert np.all(dt>.25/30)
        assert np.max(abs(d['v'][hit]-speed*np.exp(-1.92*dt[:,None])
            +np.outer(-np.expm1(-1.92*dt)/1.92,[0.,0.,9.81])),initial=0)<1e-9
        row=frames[f]=dict(count=len(dp))
        if f>=195:
            for k,items in [('old',orig),('new',d)]:
                row['revised_'+k]=project(f,True,items)[0]
        if 184<=f<=207 or f in (136,163,258,286,365):
            imgs=[]
            for k,items in [('old',orig),('new',d)]:
                row[k],img=project(f,False,items,True)
                imgs.append(img)
            if f in (184,195,207):
                line=np.hstack(imgs)
                cv2.putText(line,f'F{f}',(4,23),cv2.FONT_HERSHEY_SIMPLEX,.6,255,1,cv2.LINE_AA)
                rows.append(line)
    summary=dict(count=checked,cos_min=cosine,min_floor_gap_m=gap)
    print(summary)
    assert checked==json.loads((jet.OUT/'result.json').read_text())['audited']
    assert gap>.002 and cosine>.999
    cv2.imwrite(str(jet.OUT/'projection.png'),np.vstack(rows))
    (jet.OUT/'projection.json').write_text(json.dumps(dict(summary=summary,frames=frames),indent=1))
    for f in [184,195,207,295]:print(f,frames[f])


if __name__=='__main__':verify()
