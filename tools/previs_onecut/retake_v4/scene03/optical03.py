"""月が露光中に通過した領域、雲の透過、映像・原画の外縁差を区別する。"""
from screen03 import *
import math

def evidence(take):
    cal=take.with_name(take.name+'_tests')
    cfg=approve(cal)
    assert read(take/'settings.json')==cfg
    files=[]
    seen=set()
    path=cal/'calibration03.log'
    for part in path.read_text().split('BEGIN_FRAME ')[1:]:
        name,n=part.splitlines()[0].split()
        f=int(n)
        token=f'SHOT {name} {n} '
        if token not in part:continue
        assert (name,f) not in seen
        seen.add((name,f))
        section=part.split(token)[0]
        p=cal/name/f'{f:04}.png'
        record=p.with_suffix('.json')
        r=read(record)
        assert r['calibration']==sha(LOCAL/'calibration03.py') and sha(p)==r['sha256']
        assert r['settings']==sha(cal/'settings.json')
        assert r['oidn_gpu'] and not r['persistent'] and not r['light_tree']
        assert abs(float(part.split(token)[1].split()[0])-r['seconds'])<.00051
        trace=[]
        for label in ('Path tracing on:','Denoising on:'):
            l=next(s for s in section.splitlines()if label in s)
            assert 'Apple M5 Pro' in l and '(Metal)' in l
            trace.append(l.split('|')[-1].strip())
        assert 'Type: OpenImageDenoise' in section
        files.append(dict(variant=name,f=f,sha=sha(p),seconds=r['seconds'],samples=r['samples'],metadata=sha(record),gpu=trace,oidn=True))
    assert len(files)==26 and len(list(cal.glob('*/*.png')))==26
    cases=[]
    for name,f in seen:
        if name in ('ground','no_ground','no_sea'):
            a=luma(image(cal,f,name))
            b=luma(image(take,f,'frames'))
            d=abs(a-b)
            cases.append(dict(group=name,f=f,mae=float(d.mean()),peak=float(d.max()),bottom_pixels=int((d[-24:]>5).sum())))
    dump(take/'qa/control.json',dict(files=files,log=sha(path),base=sha(cal/'settings.json'),switch=sorted(cases,key=lambda r:r['f'])))
    print('CONTROLS',cases,flush=True)

def geometry(take,f,a,b,coord,moon,full):
    matrix=np.array(T[f]['camera_world'])
    p=(moon-matrix[:3,3])@matrix[:3,:3]
    d=np.linalg.norm(p)
    lens=T[f]['lens_mm']*1280./36
    origin=np.array([640,360])+p[:2]*np.array([1,-1])*(-lens/p[2])
    x=coord[0]-origin[0]
    y=coord[1]-origin[1]
    norm=np.hypot(x,y)
    axis=p/d
    m=(axis[0]*x-axis[1]*y)/np.maximum(norm,1e-9)
    k=1.-(full/d)**2
    z=-lens/axis[2]
    A=k-m*m
    B=(k-1)*z*m
    C=(k-1)*z*z
    rr=(-B+np.sqrt(B*B-A*C))/A
    return norm-rr,origin,rr,np.floor((np.arctan2(y,x)+math.pi)*6/math.pi).astype(int)%12

def analyze(take):
    qa=take/'qa'
    cal=take.with_name(take.name+'_tests')
    w,h=read(take/'settings.json')['resolution']
    clouds={r['frame']:np.array(r['moon'])for r in read(BANK/'clouds.json')['rows']}
    transmission={r['frame']:r for r in read(BANK/'veil.json')['rows']}
    results=[]
    images=[]
    for f in range(55,N+1):
        sample=read(take/f'frames/{f:04}.json')
        radius=sample['sky']['radius']
        dx,dy=w/1280,h/720
        center=np.array(T[f]['moon_px'])
        box=T[f]['diameter_px']*.591+56.
        x0,y0=np.maximum(np.floor((center-box)*[dx,dy]).astype(int),0)
        x1,y1=np.minimum(np.ceil((center+box)*[dx,dy]).astype(int),[w,h])
        x=(np.arange(x0,x1)+.5)[None,:]/dx
        y=(np.arange(y0,y1)+.5)[:,None]/dy
        current,origin,r,sector=geometry(take,f,dx,dy,(x,y),clouds[f],radius)
        assert np.linalg.norm(center-origin)<.1
        swept=current
        for q in (-.25,-.125,.125,.25):
            p=clouds[f]+abs(q)*(clouds[f+np.sign(q)]-clouds[f])
            swept=np.minimum(swept,geometry(take,f+q,dx,dy,(x,y),p,radius)[0])
        base=image(take,f,'frames')
        decoded=image(take,f,'decoded')
        rectangle=tuple(map(int,(x0,y0,x1,y1)))
        def extract(im):return luma(im.crop(rectangle))
        a,b=extract(base),extract(decoded)
        m=current<-3.
        core=current<-r*.22
        def sample_luma(data):
            return dict(quantiles=np.quantile(data[m],[.01,.1,.5,.9,.99]).tolist(),dark=float((data[core]<35).mean()),
                   upper=float((data[m]>245).mean()),spread=float(data[m].std()))
        payload=dict(f=f,width=float(np.ptp(tangent(sample)[0])),
            cloud_t=transmission[f]['mean'],minimum=transmission[f]['minimum'],center=origin.tolist(),
            raw=sample_luma(a),decoded=sample_luma(b),sweep=float((current-swept).max()),groups=[])
        if f in (65,85,98,124,156,300):
            no_cloud=image(cal,f,'clear_moon')
            no_moon=image(cal,f,'clear_sky')
            clean=extract(no_cloud)
            reference=extract(no_moon)
            for lo,hi in ((2,5),(8,13),(19,26),(34,46)):
                region=(swept>=lo)&(swept<hi)
                sectors=[]
                for k in range(12):
                    mark=region&(sector==k)
                    fixed=(current>=lo)&(current<hi)&(sector==k)
                    if not mark.any() or not fixed.any():continue
                    sectors.append(dict(id=k,src=float(np.median(a[mark])),film=float(np.median(b[mark])),
                        clear=float(np.median(clean[mark]-reference[mark])),central=float(np.median(clean[fixed]-reference[fixed])),
                        shift=float(np.median(b[mark]-a[mark])),clip=float((b[mark]>225).mean())))
                payload['groups'].append(dict(band=[lo,hi],directions=sectors))
            items=[]
            s=round(610*dy)
            for label,im in [('source',base),('decoded',decoded),('clear moon',no_cloud),('clear sky',no_moon)]:
                items.append((f'{label}   F{f}',crop(im,origin*[dx,dy],s,s)))
            tile(qa/f'rim_{f:03}.png','同一投影の月　原画・復号・雲なし・両方なし　実画素',items,2,s,s)
        if f in (124,156,196,240,300):
            no_orb=image(cal,f,'no_orb')
            size=np.rint([590*dx,460*dy]).astype(int)
            pos=origin*[dx,dy]
            images.extend([(f'F{f}   {label}',crop(im,pos,*size))for label,im in [('source',base),('decoded',decoded),('no moon',no_orb)]])
        results.append(payload)
    tile(qa/'cloud_comparison.png','月を隠した同じ雲と実画　かすめる位置を時間順に照合',images,3,470,366)
    z=np.array([r['f']for r in results])
    val=lambda k:np.array([r[k]for r in results])
    panels=[('px',{'width':val('width')}),('px/s',{'pull':np.gradient(val('width'))*30}),
            ('Y',{'film':[r['decoded']['quantiles'][2]for r in results],'source':[r['raw']['quantiles'][2]for r in results]}),
            ('fraction',{'mean T':val('cloud_t'),'minimum T':val('minimum')}),
            ('Y',{'film contrast':[r['decoded']['spread']for r in results],'source':[r['raw']['spread']for r in results]})]
    plot(qa/'limb.png','月　水平径、寄りと引きの速度、輝度、雲5層の透過率と月面の標準偏差',z,panels,[98,119,124,162,196,240,285])
    controls=[s for r in results for g in r['groups']for s in g['directions']]
    peak=int(z[val('width').argmax()])
    guard=z[val('width')>=val('width').max()*.99]
    summary=dict(width_peak=peak,within1=guard.tolist(),max_outer_clear=max(abs(s['clear'])for s in controls),
          max_center_only=max(abs(s['central'])for s in controls),median_decode_bias=float(np.median([s['shift']for s in controls])),
          max_decode_gain=max(s['shift']for s in controls),max_outer_pixel_rate=max(s['clip']for s in controls),
          max_black=max(r['decoded']['dark']for r in results),max_clip=max(r['decoded']['upper']for r in results),
          minimum_mean_T=min(val('cloud_t')), min_T=min(val('minimum')),max_change_T=float(np.abs(np.diff(val('cloud_t'))).max()))
    dump(qa/'limb.json',dict(summary=summary,rows=results))
    print('LIMB',summary,flush=True)
    assert summary['max_outer_clear']<=2. and peak==124 and len(guard)<=6
    assert np.all(np.diff(val('width')[z>=124])<0.)

if __name__=='__main__':
    path=CACHE/sys.argv[1]
    evidence(path)
    analyze(path)
