"""気流をカメラの視線上に再投影し、指摘された右下の凝結する水分を深さごとに集計する。"""
from pathlib import Path
import json,openvdb,sys,numpy as np
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'assets/v6_retake_assets/scene05'
read=lambda p:json.loads(p.read_text())
def probe(source,frame):
    p=OUT/source
    theta=np.deg2rad(153.)
    a,b=np.cos(theta),np.sin(theta)
    rot=np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])
    origin=read(p/'qa/rail.json')['pad_origin']
    info=read(p/f'frames/{frame:04}.json')
    cam=info['camera']
    V=np.array(cam['camera_world'])
    eye=(V[:3,3]-origin)@rot.T
    lens=854.*cam['lens_mm']/cam['sensor_mm']
    x,y=np.mgrid[554:854:6,286:376:6]
    ray=np.stack([(x.ravel()-427.)/lens,(240.-y.ravel())/lens,-np.ones(x.size)],axis=1)
    ray=ray@V[:3,:3].T@rot.T
    d=np.arange(1.,100.,.14)
    points=eye+ray[:,None,:]*d[None,:,None]
    indices=np.rint((points-[0,-5,12])/.224+[160,108,72]).astype('i')
    test=np.all((indices>=0)&(indices<[320,216,144]),axis=2)
    idx=tuple(indices[test].T)
    shapes=(320,216,144)
    def field(tag):
        g=openvdb.read(str(OUT/f'trench/trace{frame+86:04}.vdb'),tag)
        buf=np.zeros(shapes+((3,)if tag=='velocity'else ()),dtype=np.float32)
        g.copyToArray(buf,ijk=(-160,-108,-72))
        return buf[idx]
    mass=field('density');mist=field('mist');vel=field('velocity')
    rho=np.zeros(test.shape)
    rho[test]=mass
    track=rho.sum(1)*.14
    window=points[test];w=mass.astype('d')
    out=dict(frame=frame,eye=eye.tolist(),coverage=float((track>.02).mean()),column=np.percentile(track,[5,25,50,75,95]).tolist(),
        wet_fraction=float(mist.sum()/mass.sum()),depth=[])
    print(frame,np.round(eye,2),round(out['coverage'],3),np.round(out['column'],2),round(out['wet_fraction'],2))
    for lo,hi in zip([0,15,25,35,45],[15,25,35,45,100]):
        dep=np.broadcast_to(d,test.shape)[test]
        weight=w*((dep>=lo)&(dep<hi))
        if weight.sum()<.01:continue
        center=np.average(window,0,weight).tolist()
        flow=np.average(vel,0,weight).tolist()
        portion=float(weight.sum()/w.sum())
        out['depth'].append(dict(z=[lo,hi],fraction=portion,center=center,velocity=flow))
        print(lo,round(portion,2),np.round(center,1),np.round(flow,1))
    return out
if __name__=='__main__':
    p=OUT/sys.argv[1]
    (p/'qa/depth.json').write_text(json.dumps([probe(p.name,f)for f in (478,505)],indent=2))
