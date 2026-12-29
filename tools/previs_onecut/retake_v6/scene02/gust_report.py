"""I01j 露光時の投影幅、稈の傾斜、籾と芒の個別の遅れと分離。"""
from gust_model import *
from stem_report import rods,pairs,separate,digest,lengths,awns,crossed
import json

def metric(frames,positions):
    def get(t):return positions[np.where(frames==t)[0][0]]
    view=read(BASE/'oat12/frames/0451.json')['camera']
    m=np.asarray(view['camera_world'])
    def xy(p):
        q=(p-m[:3,3])@m[:3,:3]
        return [427,240]+q[:,:2]/-q[:,2:]*view['lens_mm']*854/36*np.array([1,-1])
    span=np.ptp(np.percentile(xy(get(451)[288:9255]),[.3,99.7],axis=0),axis=0)
    p=positions[(frames>=391)&(frames<=538),:288].reshape(-1,48,6,3).mean(2)
    tilt=np.degrees(np.arccos(unit(np.diff(p,axis=1))[:,:,2]))
    slopes=np.ptp(tilt,0)[[30,35,40,45]]
    start,end=[xy(get(t)[282:288]).mean(0)[0] for t in [395.5,419.5]]
    print('span',span,'slopes',slopes,'travel',start,end)
    def centers(f):return get(f)[K[:,18:27]].mean(1)*1000
    a=centers(536)
    b=get(536)[K[:,50:]].mean(1)*1000
    residual={}
    for t in range(538,546):
        c=centers(t)
        u,_,v=np.linalg.svd((a-a.mean(0)).T@(c-c.mean(0)))
        fit=lambda q:(q-a.mean(0))@u@v+c.mean(0)
        d=np.linalg.norm(fit(a)-c,axis=1)
        e=np.linalg.norm(fit(b)-get(t)[K[:,50:]].mean(1)*1000,axis=1)
        residual[str(t)]=[float(d.mean()),float(d.max()),float(e.max())]
        print(t,np.round(residual[str(t)],2))
    return dict(span=span.tolist(),slopes=slopes.tolist(),travel=[start,end],residual=residual)

def certify(frames,positions,wire):
    i,j=pairs()
    prev=None
    low=1.
    fails=[]
    for f,p,w in zip(frames,positions,wire):
        u,r=rods(p*1000,w*1000)
        if prev is not None:
            def bisect(l,rl,h,rh,x,y,depth):
                d,a,b=separate(l,rl,h,rh,x,y)
                sel=d<.06
                if depth==0 or not sel.any():return d,a,b
                mid=(l+h)*.5
                rad=(rl+rh)*.5
                left=bisect(l,rl,mid,rad,a[sel],b[sel],depth-1)
                right=bisect(mid,rad,h,rh,a[sel],b[sel],depth-1)
                return tuple(np.concatenate(seq)for seq in zip((d[~sel],a[~sel],b[~sel]),left,right))
            d,a,b=bisect(*prev,u,r,i,j,3)
            low=min(low,d.min())
            for n in np.where(d<=0.)[0]:fails.append((f,int(a[n]),int(b[n]),float(d[n])))
        prev=u,r
    print('fail',len(fails),'low',low,fails[:5])
    return dict(separation=low,tested=len(i),invalid=fails)

def design():
    d=np.load(OUT/'grains.npz')
    p=d['targets']+ROOT
    fr=np.r_[TARGET,395.5,419.5]
    idx=np.searchsorted(TARGET,fr[-2:])
    metric(fr,np.concatenate((p,.5*(p[idx]+p[idx-1]))))
    return certify(TARGET,p[:,:9255],p[:,9255:])


def evaluate():
    wind=np.load(OUT/'wind.npz')
    body=np.load(OUT/'actual.npz')
    times=np.r_[wind['frames'],body['frames']]
    p=np.concatenate([wind['positions'],body['positions']]).astype('d')
    links=np.concatenate([wind['links'],body['links']]).astype('d')
    info=metric(times,p)
    cert=certify(times,p,links)
    assert not cert['invalid']
    stats=dict(sha256=digest(OUT/'grains.npz'),plants=digest(OUT/'locations.json'),
               pairs=10731,wind_unresolved=len(cert['invalid']),unresolved=len(cert['invalid']),count=len(times))
    drift=np.ptp(np.array([lengths(q)for q in p]),axis=0)
    print('drift',drift.max())
    stats.update(twig_max_mm=float(drift.max()))
    rows=read(OUT/'measured.json')['rows']
    stats.update(onset_hits=next(r['onset_hits']for r in rows if r['frame']==538.625),
                 first=next(r['frame']for r in rows if r['onset_hits']),
                 grain_min_mm=min(r['ear_mm'][0]for r in rows),twig_min_mm=min(r['wire_ground_mm']for r in rows))
    fields=read(OUT/'foot.json')['rows']
    stats.update(early=sum(s['fallen']for r in fields if r['frame']<=541 for s in r['layers']),
                 outside=sum(s['outside']for r in fields for s in r['layers']),
                 down=sum(s['fallen']for s in fields[-1]['layers']))
    assert not stats['early'] and not stats['outside']
    assert min(stats['grain_min_mm'],stats['twig_min_mm'])>0
    assert all(not sum(r[k]for k in ['wire_hits','body_hits','grass_hits','hoof_hits'])for r in rows)
    assert not any(r['hits']for r in read(OUT/'neighbors.json'))
    stamps=[]
    for t in PICK:
        window=[]
        for v in np.arange(t-.25,t+.26,.125):
            i=np.where(times==v)[0][0]
            q=p[i]
            height=clearance(q[282:288].mean(0,keepdims=True))[0]*1000
            window.append(dict(frame=v,head_mm=height,awn_hits=awns(q),kernel_hits=crossed(q)))
        assert not sum(x['awn_hits']+x['kernel_hits']for x in window)
        stamps.append(window)
    print(stats)
    return dict(stats=stats,measurement=info,intervals=cert,exposures=stamps)

if __name__=='__main__':
    import sys
    if '--design' in sys.argv:design()
    else:
        value=evaluate()
        if '--verify' in sys.argv:assert value==read(OUT/'summary.json')
        else:(OUT/'summary.json').write_text(json.dumps(value,indent=1))
