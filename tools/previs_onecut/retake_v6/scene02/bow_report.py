"""I01k。I01jと同じ露光・分離の全項目を再検査し、両カメラと曲率の変化を記録する。"""
from gust_report import metric,certify,digest,lengths,awns,crossed,PICK,read
from bow_curve import *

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
               patch=digest(OUT/'patch.json'),pairs=10731,wind_unresolved=len(cert['invalid']),unresolved=len(cert['invalid']),count=len(times))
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
    assert stats['first']==read(SOURCE/'summary.json')['stats']['first']
    assert stats['down']==1856
    assert not stats['early'] and not stats['outside']
    assert min(stats['grain_min_mm'],stats['twig_min_mm'])>0
    assert all(not sum(r[k]for k in ['wire_hits','body_hits','grass_hits','hoof_hits'])for r in rows)
    neighbors=read(OUT/'neighbors.json')
    assert sorted(v['frame'] for v in neighbors)==list(times)
    assert not any(r['hits']for r in neighbors)
    stages=p[times>=542.75]
    floor=min(float(clearance(x[72:288]).min()*1000)for x in stages)
    stats['stem_min_mm']=floor
    assert floor>0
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
    return dict(curvature=compare(times,p),stats=stats,measurement=info,intervals=cert,exposures=stamps)

if __name__=='__main__':
    import sys
    value=evaluate()
    if '--verify' in sys.argv:assert value==read(OUT/'summary.json')
    else:(OUT/'summary.json').write_text(json.dumps(value,indent=1))
