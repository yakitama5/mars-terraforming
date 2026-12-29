"""旧形状と現在の全籾を同じ三角形で比較し、投影・交差・接地を記録する。"""
import hashlib,json
from grain_clear import *


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def crossed(points):
    # 独立審査と同じ中央断面9辺×別小穂72三角形。全体の分離証明には用いない。
    m=points[K[:,:45]]
    center=m[:,18:27].mean(1)
    keep=(I//3!=J//3)&(np.linalg.norm(center[I]-center[J],axis=1)<.017)
    i,j=I[keep],J[keep]
    faces=np.load(EARTH/'stem.npz')['faces']-IDX[0]
    faces=faces[(faces.min(1)>=0)&(faces.max(1)<45)]
    assert len(faces)==72
    def hits(a,b):
        ring=m[a,18:27]
        d=(np.roll(ring,-1,axis=1)-ring)[:,:,None]
        x,y,z=m[b][:,faces].transpose(2,0,1,3)[:,:,None]
        v=y-x
        w=z-x
        offset=ring[:,:,None]-x
        p=np.cross(d,w)
        q=np.cross(offset,v)
        dot=lambda u,k:np.sum(u*k,-1)
        det=dot(v,p)
        good=abs(det)>1.e-15
        inv=1./np.where(good,det,1.)
        u=dot(offset,p)*inv
        v=dot(d,q)*inv
        t=dot(w,q)*inv
        return (good&(u>1e-5)&(v>1e-5)&(u+v<1-1e-5)&(t>1e-5)&(t<1-1e-5)).any((1,2))
    return int((hits(i,j)|hits(j,i)).sum())


def run():
    pre=read(OUT/'measured.json')
    data=np.load(OUT/'grains.npz')
    evaluated=np.load(OUT/'actual.npz')
    assert pre['setup']['grains']['cache']==digest(OUT/'grains.npz')
    rows=pre['rows']
    weather=wind_box(data['initial'],data['xyz'])
    assert weather==0
    raw={t:p for t,p in zip(data['frames'],data['raw'])}
    poses={t:p for t,p in zip(evaluated['frames'],evaluated['positions'])}
    fixed=read(BASE/'oat10/frames/0543.json')['camera']
    m=np.asarray(fixed['camera_world'])
    motion=[]
    prev=None
    for row in rows:
        f=row['frame']
        p=poses[f]
        q=(p[282:288].mean(0)-m[:3,3])@m[:3,:3]
        tip=[427,240]+q[:2]/-q[2]*fixed['lens_mm']*854/36*np.array([1,-1])
        d=p[K[:,18:27]].mean(1)
        span=np.linalg.norm(d[143]-d[145])*1000
        assert not row['invalid'] and not sum(row[k]for k in ('wire_hits','body_hits','grass_hits','hoof_hits'))
        assert row['wire_ground_mm']>0 and min(row['ear_mm'])>0
        extra={}
        if 542<=f<=545 and not f%1:
            extra=dict(before=crossed(raw[f]),after=crossed(p))
            print(f,extra,round(span,2),np.round(tip,2))
        motion.append(dict(frame=f,tip_px=tip.tolist(),gap_mm=row['ear_mm'][0],w47_2_to_48_1_mm=float(span),
                           diameter_mm=row['section_mm'],axis_mm=row['tip_mm'],contacts=row['contact_count'],**extra))
    foot=read(OUT/'foot.json')['rows']
    early=sum(layer['fallen']for f in foot if f['frame']<=541 for layer in f['layers'])
    outside=sum(layer['outside']for f in foot for layer in f['layers'])
    assert not early and not outside
    later=[m for m in motion if m['frame']>=543]
    peak=max(later,key=lambda m:m['axis_mm'])
    assert abs(peak['frame']-544)<.25
    stats=dict(sha256=pre['setup']['grains']['cache'],pairs=len(I),wind_unresolved=weather,count=len(motion),
        unresolved=sum(len(r['invalid'])for r in rows),early=early,outside=outside,
        onset_hits=next(r['onset_hits']for r in rows if r['frame']==538.625),peak=peak,
        width_mm=[func(r['diameter_mm']for r in later)for func in (min,max)],
        grain_min_mm=min(r['gap_mm'] for r in motion),twig_min_mm=min(r['wire_ground_mm']for r in rows))
    print(stats)
    (OUT/'summary.json').write_text(json.dumps(dict(stats=stats,rows=motion),indent=1))


if __name__=='__main__':run()
