"""I01i Blender 実リグを包むカプセルと各区間の共通分離平面。単位mm。"""
from stem_model import *
from grain_report import crossed,digest
import json

def rods(p,links):
    groups=[p[:288].reshape(48,6,3),p[288:].reshape(49,183,3)[:,:18].reshape(49,3,6,3),
            links.reshape(147,5,5,3),p[K[:,:45]].reshape(147,5,9,3),p[K[:,45:]].reshape(147,2,5,3)]
    edges=[]
    radius=[]
    for index,g in enumerate(groups):
        mean=g.mean(-2)
        if index==0:
            edges.append(np.stack([mean[:-1],mean[1:]],axis=1))
            r=np.linalg.norm(g-mean[:,None],axis=-1).max(-1)
            radius.append(np.maximum(r[1:],r[:-1]))
        else:
            a,b=mean[:,0],mean[:,-1]
            d=unit(b-a)
            q=g-a[:,None,None]
            sep=q-np.clip(dot(q,d[:,None,None]),0,np.linalg.norm(b-a,axis=1)[:,None,None])[...,None]*d[:,None,None]
            edges.append(np.stack([a,b],1))
            radius.append(np.linalg.norm(sep,axis=-1).max((1,2)))
    return np.concatenate(edges),np.concatenate(radius)

def pairs():
    i,j=np.triu_indices(537,1)
    # 稈の隣接節、稈と直結する枝の根元、枝とその小枝、小枝と籾、籾と芒の接続のみ除く。
    join=((j<47)&(i+1==j))|((i>=35)&(i<47)&(47<=j)&(j<96)&(BRANCH[np.clip(j-47,0,48)]>=DIST[np.clip(i-35,0,11)]-4)&(BRANCH[np.clip(j-47,0,48)]<=DIST[np.clip(i-34,0,12)]+4))
    join|=(47<=i)&(i<96)&((j-96)//3==i-47)
    join|=(i>=96)&(j-i==147)
    return i[~join],j[~join]

def separate(p,r,q,s,i,j):
    # 区間両端で同じ法線によって全頂点を分離できれば、頂点間の線形補間も分離。
    low=np.minimum(p.min(1)-r[:,None],q.min(1)-s[:,None])
    high=np.maximum(p.max(1)+r[:,None],q.max(1)+s[:,None])
    use=np.ones(len(i),bool)
    for k in (2,1,0):
        use&=(low[i,k]<high[j,k]+1)&(low[j,k]<high[i,k]+1)
    i,j=i[use],j[use]
    mid=(p+q)*.5
    a,b=mid[i,0],mid[i,1]
    c,d=mid[j,0],mid[j,1]
    u,v,w=b-a,d-c,a-c
    x,y,z=dot(u,u),dot(u,v),dot(v,v)
    e,f=dot(u,w),dot(v,w)
    best=np.full(len(i),-np.inf)
    for m in [np.clip((f*y-e*z)/np.maximum(1.e-12,x*z-y*y),0,1),np.zeros(len(i)),np.ones(len(i))]:
        n=np.clip((m*y+f)/z,0,1)
        m=np.clip((n*y-e)/x,0,1)
        n=np.clip((m*y+f)/z,0,1)
        normal=unit(w+m[:,None]*u-n[:,None]*v)
        def gap(pts,radii):
            return dot(pts[i],normal[:,None]).min(1)-dot(pts[j],normal[:,None]).max(1)-radii[i]-radii[j]
        best=np.maximum(best,np.minimum(gap(p,r),gap(q,s)))
    return best,i,j

def check():
    data=np.load(OUT/'actual.npz')
    poses=data['positions'].astype('d')*1000
    wire=data['links'].astype('d')*1000
    i,j=pairs()
    previous=None
    lengths=[]
    gaps={}
    bad=0
    for f,p,w in zip(data['frames'],poses,wire):
        u,r=rods(p,w)
        if previous is None:previous=u,r
        d,a,b=separate(*previous,u,r,i,j)
        lengths.append(np.linalg.norm(u[:,1]-u[:,0],axis=1))
        groups=np.searchsorted([47,96,243,390],np.arange(537),side='right')
        for idx in np.unique(5*groups[a]+groups[b]):
            mask=(5*groups[a]+groups[b])==idx
            k=str(idx//5)+'-'+str(idx%5)
            gaps[k]=min(gaps.get(k,1.),float(d[mask].min()))
        if d.min()<=0.:
            bad+=int((d<=0).sum())
            h=d.argmin()
            print('invalid',f,d[h],a[h],b[h])
        previous=u,r
    lengths=np.asarray(lengths)
    diff=np.ptp(lengths,axis=0)
    print('gaps',gaps,'bad',bad,'pairs',len(i))
    print('lengths',[(k,float(diff[s:e].max()))for k,s,e in zip(['core','branch','twig','grain','awn'],[0,47,96,243,390],[47,96,243,390,537])])
    return dict(clearance_mm=gaps,interval_failures=bad,tested=len(i),rod_drift_mm=diff.tolist())




def awns(p):
    hull=p[K[:,:45]]
    tails=p[K[:,45:]]
    t0,t1=tails[:,:5],tails[:,5:]
    use=np.all((tails.max(1)[:,None]>=hull.min(1))&(tails.min(1)[:,None]<=hull.max(1)),2)
    np.fill_diagonal(use,False)
    i,j=np.where(use)
    f=np.load(EARTH/'stem.npz')['faces']-IDX[0]
    f=f[(f.min(1)>=0)&(f.max(1)<45)]
    x,y,z=hull[j][:,f].transpose(2,0,1,3)[:,:,:,None]
    e,g=y-x,z-x
    d=(t1[i]-t0[i])[:,None]
    r=t0[i,None]-x
    a,b=np.cross(d,g),np.cross(r,e)
    det=dot(e,a)
    keep=np.abs(det)>1.e-15
    inv=1/np.where(keep,det,1)
    u,v,t=dot(r,a)*inv,dot(d,b)*inv,dot(g,b)*inv
    return int((keep&(u>1e-5)&(v>1e-5)&(u+v<1-1e-5)&(t>1e-5)&(t<1-1e-5)).any((1,2)).sum())

def lengths(p):
    stem=p[288:].reshape(49,183,3)[:,:18].reshape(49,3,6,3).mean(2)
    a=stem[:,0:1]+(stem[:,1:2]-stem[:,0:1])*ANCHOR[None,:,None]/.68
    a[:,2]=stem[:,1]*.47+stem[:,2]*.53
    return np.linalg.norm(a.reshape(-1,3)-p[K[:,:9]].mean(1),axis=-1)*1000


def breeze(data):
    # 節35から先は全粒・支持枝とも節に従う並進のみ。風2係数の四隅を評価。
    initial=data['initial'].copy()
    weight=(data['xyz'][:216,2]/(.62*SCALE[2]))**2
    i,j=pairs()
    cases=[]
    for x,y in [(1,1),(-1,1),(-1,-1),(1,-1)]:
        motion=np.array([x*.027,y*.016,0.])*SCALE
        p=initial.copy()
        p[:210]+=weight[:210,None]*motion
        p[210:]+=weight[210:216].mean()*motion
        cases.append(rods(p[:9255]*1000,p[9255:]*1000))
    # 横風の平行移動は接合部に共通。
    # 稈下部は揺れても節間のz座標順が変わらない。
    v,r=cases[0]
    lo=v[:,:,2].min(1)-r
    hi=v[:,:,2].max(1)+r
    rooted=i<34
    assert (lo[j[rooted]]>hi[i[rooted]]).all()
    bad=0
    for h,k in cases:
        d,_,_=separate(h,k,h,k,i[~rooted],j[~rooted])
        bad+=int((d<=0).sum())
    return bad


def run():
    cert=check()
    assert not cert['interval_failures']
    pre=read(OUT/'measured.json')
    data=np.load(OUT/'grains.npz')
    evaluated=np.load(OUT/'actual.npz')
    old=np.load(BASE/'branch05/actual.npz')
    new=evaluated['positions'].astype('d')
    shape=np.array([lengths(p) for p in new])
    assert np.ptp(shape,0).max()<.02
    stats0=dict(max_twig_drift_mm=float(np.ptp(shape,0).max()),source=digest(OUT/'locations.json'))
    before={t:p.astype('d')for t,p in zip(old['frames'],old['positions'])}
    weather=breeze(data)
    assert not any(r['hits']for r in read(OUT/'neighbors.json'))
    assert pre['setup']['grains']['cache']==digest(OUT/'grains.npz')
    rows=pre['rows']

    assert weather==0

    poses=dict(zip(evaluated['frames'],new))
    fixed=read(BASE/'oat10/frames/0543.json')['camera']
    m=np.asarray(fixed['camera_world'])
    motion=[]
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
        if 538<=f<=545 and not f%1:
            extra=dict(before=crossed(before[f]),after=crossed(p),awn_before=awns(before[f]),awn_after=awns(p),
                       twig_before=lengths(before[f])[[110,142]].tolist(),twig_after=lengths(p)[[110,142]].tolist())
            assert not extra['after']and not extra['awn_after']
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
    stats=dict(sha256=pre['setup']['grains']['cache'],pairs=147*146//2,wind_unresolved=weather,count=len(motion),
        unresolved=sum(len(r['invalid'])for r in rows),early=early,outside=outside,
        onset_hits=next(r['onset_hits']for r in rows if r['frame']==538.625),peak=peak,
        width_mm=[func(r['diameter_mm']for r in later)for func in (min,max)],
        grain_min_mm=min(r['gap_mm'] for r in motion),twig_min_mm=min(r['wire_ground_mm']for r in rows))
    stats.update(stats0)
    stats.update(contact=next(r['frame']for r in rows if r['onset_hits']),early_pct=0,fallen=sum(layer['fallen']for layer in foot[-1]['layers']))
    print(stats)
    result=dict(stats=stats,rows=motion,certificate=cert)
    if '--verify' in __import__('sys').argv:
        assert read(OUT/'summary.json')==result
    else:
        (OUT/'summary.json').write_text(json.dumps(result,indent=1))


if __name__=='__main__':run()
