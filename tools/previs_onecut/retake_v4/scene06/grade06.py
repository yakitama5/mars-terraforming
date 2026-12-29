"""煙と月面の原板から生の合成を再構成。画面上の差は同一設定で再撮影して確認する。"""
from proof06 import *
from gate06 import beam
from gallery04 import BG,FONT,JP,WHITE
def hp(x):
    a=y(x)
    return a[1:-1,1:-1]-.25*(a[:-2,1:-1]+a[2:,1:-1]+a[1:-1,:-2]+a[1:-1,2:])
def pages(qa,name,title,entries,ncol=3,nrow=4,sz=(435,245)):
    n=ncol*nrow
    for j in range(0,len(entries),n):sheet(qa/f'{name}_{1+j//n:02}.png',title,entries[j:j+n],ncol,sz)
def diff(a,b,k=8):
    return Image.fromarray(np.clip(np.abs(np.asarray(a,float)-np.asarray(b,float))*k,0,255).astype('uint8'))
def comparison(folder,group,qa,control,roi=None,boost=8):
    frames=sorted(int(p.stem)for p in (folder/control).glob('*.png'))
    if not frames:return {}
    records={};entries=[]
    for t in frames:
        a=image(folder,t,group);b=image(folder,t,control)
        if callable(roi):rect=roi(t)
        else:rect=roi
        if rect:
            a=a.crop(rect);b=b.crop(rect)
        m=pair(a,b)
        measures=dict(**m,hp=[ranges(hp(q))for q in [a,b]],pixels_changed=int((np.array(a)!=np.array(b)).any(2).sum()))
        entries.extend([(f't{t}  {group}',a),(control,b),(f"{boost}x   Y MAE {m['luma']['mae']:.5f}",diff(a,b,boost))])
        records[t]=measures
    pages(qa,control,'同時刻の原画と対照　'+control+'　右列は絶対差',entries,3,4,(496,297))
    dump(qa/(control+'.json'),records)
    return records
def evaluate(folder,atm,group='main'):
    qa=folder/'qa';qa.mkdir(exist_ok=True)
    integrated=qa/'linear'
    integrated.mkdir(exist_ok=True)
    report=[];tiles=[];pairs=[]
    white=read(atm/'qa/capture.json')
    high=read(beam(atm,14,False)/'qa/capture.json')
    for t in range(30):
        meta=read(folder/group/f'{t:04}.json')
        path=folder/group/f'{t:04}.npz'
        assert sha(path)==meta['linear']['npz']
        with np.load(path)as p:
            L=p['F'][:,:,:3];clean=p['combined'][:,:,:3]
        front,T,light,ids=source(atm,t)
        assert meta['optics']['identity']==ids
        tpath=beam(atm,t,False)/f'screen/{t:04}.npz'
        with np.load(tpath)as d:
            measured=d['T']
            error=d['F'][:,:,:3]-(measured+d['front'])
        with np.load(atm/f'front/{t:04}.npz')as d:F=d['F'][:,:,:3]
        with np.load(atm/f'screen/{t:04}.npz')as d:base=d['T']
        nominal=read(tpath.with_suffix('.json'))
        assert nominal['samples']==ids['samples']
        n=read(atm/f'front/{t:04}.json')
        assert n['sha256']==white['frames'][f'front/{t:04}.png']['sha256']
        verified=high if 10<=t<=20 else white
        assert nominal['sha256']==verified['frames'][f'screen/{t:04}.png']['sha256']
        depth=n['state']['front']['actual_depth']
        bound=np.exp(-2.04*depth*(1-np.array([.095,.073,.067])))
        result=F+T*(L*GAIN)
        estimate=(front+light)+T*(clean*GAIN)
        before=(front+light)+measured*(clean*GAIN)
        cube=integrated/f'{t:04}.npz'
        np.savez(cube,T=T,linear=result,display_input=estimate)
        with np.load(cube)as d:
            assert np.array_equal(d['linear'],result) and np.array_equal(d['display_input'],estimate)
        if t==29:
            assert (T==1.).all()and(not F.any())and(not light.any())and np.array_equal(estimate,clean*GAIN)
        info=dict(frame=t,G=G0+t,n=360+t,origin=ids,moon=meta['linear']['npz'],raw=sha(cube),screen=nominal['sha256'],
            screen_error=dist(error),measured=ranges(measured),gamma=ids['gamma'],slab=bound.tolist(),
            peak_delta=ranges(T-measured),excess=float(np.max(measured-1.,initial=0.)),ULP=float(np.max(measured-1.,initial=0.)/np.spacing(np.float32(1.))),
            raw_over=int((measured>1).sum()),over=int((T>1).sum()),measured_overlap=int((measured>bound).sum()),actual_overlap=int((T>bound).sum()),
            beyond=int((T>bound*1.00001+1.e-8).sum()),T=ranges(T),F=ranges(F),L=ranges(L),contribution=ranges(T*L*GAIN),estimate=dist(estimate-before),
            raw_vs_denoised=dist(result-(estimate-light)),hp=[ranges(hp(a))for a in (base,measured,T)],added=dist(T-base),
            borders=[ranges(v)for v in (T[:10],T[-10:],T[:,:10],T[:,-10:])],glow=ranges(T[290:590,70:340]),natural=pair(image(folder,t,group),image(folder,t-1,group))if t else None)
        if t==0:
            with np.load(LAST5.parent/'layer01/qa/primary_beer/0263.npz')as old:
                info['previous']=dict(T=dist(measured-old['T']),F=dist(F-old['F']),L=dist((L*GAIN)-old['L']),contribution=dist(T*(L*GAIN-old['L'])))
            picture=image(folder,0,group)
            info['match']={k:pair(picture,image(LAST5,263,k))for k in ['frames','clamp/isolated']}
            info['match']['front']=pair(picture,image(atm,0,'front'))
        assert not info['over']and not info['beyond'] and info['screen_error']['maximum']<.0001
        report.append(info)
        tiles.extend([(f't{t}  F + lens',image(atm,t,'front')),(f"T  {T.mean():.6f}   {ids['samples']} spp",intensity(T)),('F + T*L',image(folder,t,group))])
        if 9<=t<=21:pairs.extend([(f't{t}  control',intensity(base)),('measured',intensity(measured)),('12x abs',intensity(abs(measured-base),12))])
    pages(qa,'front','前景単独・解析透過・合成後の原画　同時刻の0は検査専用',tiles)
    pages(qa,'spp','標本の切替前後　透過の実測　時間補間なし',pairs)
    dump(qa/'transmission.json',report)
    x=list(range(30))
    plot(qa/'mixture.png','光群の透過値　10〜20の標本数を上げた区間と両端の照合',x,[
       ('T',{k:[r['T'][k]for r in report]for k in ('min','mean','max')}),
       ('HF RMS',{k:[r['hp'][j]['sigma']for r in report]for j,k in enumerate(('before','measured','lower'))}),
       ('float ulp',dict(over=[r['ULP']for r in report])),
       ('linear x1e6',dict(effect=[1.e6*r['estimate']['maximum']for r in report],group=[1.e6*r['screen_error']['maximum']for r in report])),
       ('film',dict(sigma=[film(i,128,72)[1]['sigma']for i in x]))],[0,9,10,20,21,29])
    print('VERIFIED atmosphere max ULP',max(r['ULP']for r in report),'effect',max(r['estimate']['maximum']for r in report),'pair',report[0]['match']['frames']['luma'])
def filmcheck(folder,qa,group):
    sections=[]
    for t in range(-22,424):
        a,r=film(t,1280,720)
        plain,_=film(t,1280,720,'ordinary')
        if t>=420 or t<=-20:assert np.array_equal(a,plain)
        sections.append(dict(t=t,**r,diff=ranges(a-plain)))
    x=[r['t']for r in sections]
    dump(qa/'film_clock.json',sections)
    plot(qa/'film.png','G=2315+t　記録調の立上がり、連続する粒状性、通常処理への復帰',x,[
          ('weight',dict(extra=[r['mix']for r in sections])),
          ('sigma',dict(strength=[r['sigma']for r in sections],actual=[r['std']for r in sections])),
          ('corr',{k:[r[k]for r in sections]for k in ('coefficient','horizontal','vertical')}),
          ('delta std',dict(normal=[r['diff']['sigma']for r in sections]))],[-20,0,16,324,360,420])
    rows={}
    entries=[]
    for t in sorted(int(p.stem)for p in (folder/'ordinary').glob('*.png')):
        if t<=29:rect=(810,277,1210,507)
        elif t<113:rect=(228,380,628,610)
        elif t<168:rect=(488,467,888,697)
        else:rect=(440,71,840,301)
        names=('bare','ordinary',group)
        images=[image(folder,t,g).crop(rect)for g in names]
        rows[t]=dict(roi=rect,delta={k:pair(images[-1],images[i])for i,k in enumerate(names[:2])},highpass={k:ranges(hp(images[i]))for i,k in enumerate(names)})
        entries.extend([(f't{t}  '+k,im)for k,im in zip(names,images)]+[('32x vs standard',diff(images[1],images[2],32))])
    pages(qa,'film_density','追加粒子の出入り　粒子なし・通常・本線・通常との差',entries,4,4,(400,230))
    dump(qa/'film_region.json',rows)
if __name__=='__main__':
    take=HOME/sys.argv[1]
    evaluate(take,HOME/'atmosphere01')
    filmcheck(take,take/'qa','main')
