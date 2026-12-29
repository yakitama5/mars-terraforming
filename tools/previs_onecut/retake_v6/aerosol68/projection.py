"""4番の水柱と分裂後の粒を投影。旧・新カメラの設備より前の画素を測る。"""
from survey import (sheet,filter26,triangles,flecks,solids,capture,scan,OUT,
                    old,new,json,np)
from aerosol68 import jet
import cv2

def project(f,revised,d):
    m,scale,depth=capture(f,revised)
    M=m[:3].copy()
    M[1:]*=-1
    def draw(tri):
        n=2
        film=np.full((720*n,1280*n),np.inf,'f')
        tri=np.ascontiguousarray(tri,dtype='f')
        assert solids._native()(film,1280*n,720*n,tri,len(tri),M,scale*n,scale*n,640*n,360*n,.001)==0
        return film<np.repeat(np.repeat(depth,n,axis=0),n,axis=1)
    p=sheet.mesh(f+97.)
    if revised:p,_=filter26.trim(f,p,p)
    q,_=jet.trim(p,p)
    assert np.array_equal(p.reshape(10,32,53,7,3)[:,:,:2],q.reshape(10,32,53,7,3)[:,:,:2])
    assert np.array_equal(p.reshape(10,32,53,7,3)[6:8],q.reshape(10,32,53,7,3)[6:8])
    faces=sheet.faces.reshape(10,32,52,7,4)[4]
    full=draw(p[triangles(faces.reshape(-1,4))])
    after=draw(q[triangles(faces[:,:jet.CUT].reshape(-1,4))])
    xyz,_,ids=flecks(*(d[k][d['port']==4] for k in ('p','v','r','ratio')))
    after|=draw(xyz[ids])
    y,x=np.where(full|after)
    x0=int(np.clip(x.min(initial=2560)//2-8,0,960))
    y0=int(np.clip(y.min(initial=1440)//2-9,0,400))
    def crop(x):
        return cv2.resize(x.astype('u1')*255,(1280,720),interpolation=cv2.INTER_AREA)[y0:y0+320,x0:x0+320]
    line=np.hstack((crop(full),crop(after)))
    cv2.putText(line,f'F{f}',(5,18),cv2.FONT_HERSHEY_SIMPLEX,.55,220,1,cv2.LINE_AA)
    return (float(full.sum()/4),float(after.sum()/4)),line


if __name__=='__main__':
    result={}
    for revised,frames in [(False,sorted(set(old)|set(range(184,208)))),(True,new)]:
        imgs=[]
        for f in frames:
            d,key=jet.sample(f)
            area,line=project(f,revised,d)
            before=scan(f,revised)
            after=scan(f,revised,jet)
            result[f'{int(revised)}-{f}']=dict(before=before,after=after,area=area)
            print(revised,f,list(map(int,area)),round(area[1]/max(1,area[0]),2),[i[1] for i in after],flush=True)
            if f in ((255,265,295,309) if revised else (156,184,189,195)):
                imgs.append(line)
        cv2.imwrite(str(OUT/('new.png' if revised else 'old.png')),np.vstack(imgs))
    (OUT/'projection.json').write_text(json.dumps(result))
