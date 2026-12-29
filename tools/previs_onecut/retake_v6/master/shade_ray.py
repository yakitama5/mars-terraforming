"""球の真上の黒点を、画素から室内座標へ戻して実形状・法線・材料ごとに照合。"""
from timeline import *
from match import signed
import numpy as np

ROOM=OUT/'scene04'
BASELINE=ROOM/'night06/lamp/0120.png'
NATIVE=ROOM/'night07/lamp/0120.png'
FOCUS=(700,271)

def probe(which,view):
    geom=ROOM/which
    mesh=np.load(geom/'assembly.npz')
    p=mesh['0p'];tri=mesh['0t'];label=mesh['0m']
    origin=np.array(view['local'])
    aim=np.array(view['target'])
    def unit(x):
        return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)
    fw=unit(aim-origin)
    x=unit(np.cross(fw,[0.,0.,1.]))
    y=np.cross(x,fw)
    basis=np.array([x,-y,fw])
    c,s=np.cos(np.deg2rad(38)),np.sin(np.deg2rad(38))
    room=np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]])
    eye=(origin-[-.718,.62,1.057])@room*1000
    f=view['lens']*1280./36.
    pp=(p-eye)@room@basis.T
    uv=pp[:,:2]*f/pp[:,2:]+[640,360]
    projected=uv[tri]
    a=np.array(FOCUS)+.5
    inside=np.flatnonzero(((projected.min(1)<=a)&(projected.max(1)>=a)).all(1))
    planes=[]
    for k in inside:
        lam=np.linalg.solve(np.c_[projected[k],np.ones(3)].T,np.r_[a,1])
        if min(lam)<-.00001:continue
        planes.append((1./np.sum(lam/pp[tri[k],2]),int(k)))
    planes.sort()
    assert len(planes)>=2 and label[planes[0][1]]==2
    d=p[tri[:,1:]]-p[tri[:,:1]]
    cross=np.cross(d[:,0],d[:,1])
    n=unit(cross)
    areas=np.linalg.norm(cross,axis=1)*.5
    k=planes[0][1]
    group=np.flatnonzero(np.isin(tri,tri[k]).any(1))
    tilt=np.degrees(np.arccos(np.clip(n[group]@n[k],-1.,1.)))
    arm=uv[tri[group]]
    pic=np.full((280,350,3),[22,20,18],dtype='uint8')
    for idx,(poly,angle) in enumerate(zip(arm,tilt)):
        wire=[245,198,104] if angle<70. else [19,80,246]
        path=np.rint((poly-a)*15.+[175,140]).astype('i')
        if k==group[idx]:cv2.fillConvexPoly(pic,path,[87,62,40],cv2.LINE_AA)
        cv2.polylines(pic,[path],True,wire,2,cv2.LINE_AA)
    cv2.drawMarker(pic,(175,140),(212,221,248),cv2.MARKER_CROSS,10,1,cv2.LINE_AA)
    worst=int(group[np.argmax(tilt)])
    return dict(file=geom/'assembly.npz',sha=sha(geom/'assembly.npz'),polygons=len(tri),depths=planes,
         point=tri[k].tolist(),worst=worst,angle_deg=float(tilt.max()),affected_area_mm2=float(areas[worst]),
         milk_label=int(label[worst]),closure=read(geom/'lamp.json')['closure']),pic

def run(before,after):
    source=signed(BASELINE)
    pics=[];stats=[]
    out=ROOM/after/'surface_test'
    out.mkdir(exist_ok=True)
    for case,negative in [(before,BASELINE),(after,NATIVE)]:
        rec,chart=probe(case,source['macro'])
        if negative.exists():
            lens=signed(negative)['macro']
            assert lens==source['macro']
            image=get(negative)
            crop=image[256:284,683:718]
            light=image[:,:,::-1]@[.2126,.7152,.0722]
            rec.update(exposure=negative,checksum=sha(negative),patch=float(light[266:274,697:704].mean()),
              control=float(light[266:274,676:683].mean()),minimum=float(light[266:274,697:704].min()))
            chart=np.vstack([cv2.resize(crop,(350,280),interpolation=0),chart])
        print(case,rec['polygons'],rec['angle_deg'],rec['affected_area_mm2'],rec.get('patch'),rec.get('control'))
        pics.append(chart)
        stats.append(rec)
    assert stats[0]['angle_deg']>150 and stats[1]['angle_deg']<60
    dump(out/'shade.json',dict(probe=FOCUS,rows=stats))
    if pics[0].shape!=pics[1].shape:pics[0]=pics[0][-280:]
    assert cv2.imwrite(str(out/'shade.png'),np.hstack(pics))

if __name__=='__main__':run(*sys.argv[1:])
