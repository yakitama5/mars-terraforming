"""実時間復号、承認済み静止・旧版対照、露光内の投影移動、全枚サムネイル。"""
from replay import *
from illumination import masks
from score import track, launch, norm
import time


def timed(take):
    movie=read(take/'movie.json')
    qa=take/'qa'
    command=[*FFMPEG,'-readrate','1','-readrate_initial_burst','0','-i',take/movie['mp4'],
             '-fps_mode','passthrough','-f','framemd5','-']
    start=time.monotonic()
    playback=subprocess.run(command,capture_output=True,text=True,check=True)
    elapsed=time.monotonic()-start
    (qa/'timed.framemd5').write_text(playback.stdout)
    decode=lambda t:[r.split(',')for r in t.splitlines()if r and r[0]!='#']
    data=decode(playback.stdout)
    assert '#tb 0: 1/30' in playback.stdout
    assert data==decode((qa/'decode.framemd5').read_text()) and len(data)==END
    assert len(set(r[-1] for r in data))==END
    save(qa/'timed.json',dict(command=list(map(str,command)),seconds=elapsed,unique=len(data),sha=digest(take/movie['mp4'])))
    print('CLOCK',elapsed,flush=True)


def hardware(take):
    qa=take/'qa'
    rows=read(qa/'capture.json')['frames']
    meta=read(take/'settings.json')
    log=(take/'cycles.log').read_text()
    assert 'CHECKED False False GPU OPENIMAGEDENOISE True' in log
    blocks=log.split('BEGIN_FRAME ')[1:]
    assert len(blocks)==len(rows)==END
    summary=[]
    for i,(r,part) in enumerate(zip(rows,blocks),1):
        assert int(part.splitlines()[0])==i==r['frame']
        assert part.count('SHOT frames ')==1 and ('SHOT frames %d '%i) in part
        values={}
        for label in ['Path tracing on:','Denoising on:']:
            which=[s.split(label)[1].strip()for s in part.splitlines() if label in s]
            assert which and all('Apple M5 Pro' in s and '(Metal)' in s for s in which)
            values[label]=which[0]
        assert 'Type: OpenImageDenoise' in part
        samples=re.findall(r'Rendered (\d+) samples in [\d.]+ seconds\s*$',part,re.M)
        assert samples and int(samples[-1])<=meta['samples']
        seconds=float(re.findall(r'Total render time: ([\d.]+)',part)[-1])
        summary.append(dict(f=i,hardware=values,samples_last_report=int(samples[-1]),cycles=seconds,inclusive=r['seconds'],hash=r['sha256']))
    stats={}
    for a,b in [(1,756),(1,252),(253,504),(505,756),(535,590),(591,720),(721,756)]:
        array=np.array([r['inclusive']for r in summary[a-1:b]])
        stats[f'{a}-{b}']=dict(total=array.sum(),mean=array.mean(),median=np.median(array),p95=np.quantile(array,.95),maximum=array.max(),peak_f=a+int(array.argmax()))
    save(qa/'devices.json',dict(preflight=meta['checked_at_start'],stats=stats,frames=summary))
    print('DEVICE',stats['1-756'],flush=True)


def differences(take):
    qa=take/'qa'
    approved=OUT/read(take/'settings.json')['approved_take']
    reference={r['frame']:r for r in read(approved/'qa/capture.json')['frames']if r['group']=='keys'}
    assert len(reference)==188
    old={}
    results=[]
    regions={}
    for f,r in sorted(reference.items()):
        path=approved/f'keys/{f:04}.png'
        assert digest(path)==r['sha256']
        approved_image=image(approved/'keys',f)
        raw=captured(take,f,False)
        dec=captured(take,f)
        Y0,Y1,Y2=[luma(a) for a in (approved_image.resize(raw.size,Image.Resampling.LANCZOS),raw,dec)]
        e=abs(Y1-Y0)
        item=dict(f=f,static_sha=r['sha256'],y=[float(x.mean())for x in (Y0,Y1,Y2)],raw_mae=float(e.mean()),
                  p95=float(np.quantile(e,.95)),decoded_mae=float(abs(Y2-Y0).mean()),delta_avg=float((Y1-Y0).mean()))
        if f in (341,554,694,720):
            maps=masks(f).copy()
            if f==554:
                yy,xx=np.mgrid[:720,:1280]
                maps['center']=(yy>=160)&(yy<560)&(xx>=350)&(xx<930)
            regions[f]={}
            for key,im in [('approved',approved_image),('source',raw),('decoded',dec)]:
                full=luma(im.resize((1280,720),Image.Resampling.LANCZOS))
                def values(a):
                    return dict(mean=float(a.mean()),std=float(a.std()),min=float(a.min()),p5=float(np.quantile(a,.05)),
                                below8=float((a<8).mean()),below16=float((a<16).mean()))
                regions[f][key]={tag:values(full[m]) for tag,m in maps.items()}
        results.append(item)
    for start,end in [(211,220),(246,260),(337,354)]:
        for f in range(start,end+1):
            a=image(OLD,f)
            raw=captured(take,f,False)
            dec=captured(take,f)
            z,x,y=[luma(im.resize(raw.size,Image.Resampling.LANCZOS))for im in (a,raw,dec)]
            old[f]=dict(v3_sha=digest(OLD/f'{f:04}.png'),y=float(x.mean()),mae=float(abs(x-z).mean()),
                 bottom47=float(abs(x-z)[-47:].mean()),decoded_mae=float(abs(y-z).mean()))
        for f0 in range(start,end+1,6):
            data=[]
            for f in range(f0,min(end+1,f0+6)):
                data.extend([(f'v3   F{f}',image(OLD,f)),(f'PNG   F{f}',captured(take,f,False)),
                             (f'decoded   F{f}',captured(take,f))])
            montage(qa/f'horizon_{f0}.png','山の初出と草原への降下 ／ v3の原画・試写原画・復号後。',data,464,261,3)
    save(qa/'image_review.json',dict(stills=results,patches=regions,old=old,
          units='輝度0〜255。静止06とv3は854×480に縮小。マスク別のみ試写を1280×720へ拡大。'))
    print('REFERENCE',len(results),'worst',max(results,key=lambda x:x['raw_mae']),'F347',old[347],flush=True)


def shadow(take):
    folder=take.parent/read(take/'settings.json')['approved_take']/'keys'
    rows=[]
    boards=[]
    for f in range(549,565):
        raw=captured(take,f,False)
        dec=captured(take,f)
        ref=image(folder,f).resize(raw.size,Image.Resampling.LANCZOS)
        item=dict(f=f)
        for kind,src in [('static',ref),('source',raw),('decoded',dec)]:
            crop=src.crop((233,107,620,374))
            y=luma(crop)
            item[kind]=dict(mean=float(y.mean()),sigma=float(y.std()),black_pct=float((y<1).mean()*100),
                  under8_pct=float((y<8).mean()*100),p5=float(np.quantile(y,.05)),p95=float(np.quantile(y,.95)))
            if kind=='source':source=y
            if kind=='decoded':item['decode_error']=float(np.abs(y-source).mean())
            boards.append((f"F{f}  {kind}  Y {y.mean():.2f}",crop))
        rows.append(item)
        if len(boards)==12:
            montage(take/'qa'/f'dark_{f-3}.png','腹毛の中央暗部 ／ 左から静止06の縮小・試写原画・試写復号。明るさ補正なし。',boards,580,400,3)
            boards=[]
    save(take/'qa/dark.json',dict(crop_xyxy_exclusive=[233,107,620,374],rows=rows))


def actors(take,poses):
    qa=take/'qa'
    rows=read(qa/'actors.json')['rows']
    height=read(take/'settings.json')['size'][1]
    t=np.array([r['frame']for r in rows])
    assert list(t)==list(range(560,757))
    stats={}
    panels=[]
    for name in 'ABC':
        series=[r[name]for r in rows]
        column=lambda k:np.asarray([r[k] for r in series])
        age=column('target_age_f')
        hits=abs(age)<=1.
        floor=column('sole_clearance_m')*1000
        approx=column('target_gap_deg')
        path=column('toe')[:,:2]
        slip=[]
        for hit in np.unique(column('support_f')[hits]):
            sh=path[(column('support_f')==hit)&hits]
            slip.append([float(hit),float(norm(sh[None]-sh[:,None]).max()*1000)])
        stats[name]=dict(frame_error_m=float(column('head_reference_gap_m').max()),min_clearance_mm=floor.min(),
            support_range_mm=[floor[hits].min(),floor[hits].max()],percentiles_deg=np.percentile(approx,[0,50,95,100]).tolist(),
            peak_target=int(t[approx.argmax()]),slip_mm=slip)
        panels.append((name+' yaw',dict(front=column('yaw_deg'),prey=column('target_yaw_deg'),pitch=column('pitch_deg'),angle=approx)))
        panels.append((name+' foot mm',dict(sole=floor,goal=hits*2.5)))
        panels.append((name+' screen px',{k:[poses[f][name]['px'][k][1]*height/720 for f in t]for k in ('Head','Pelvis','L_Foot','R_Foot')}))
    plot(qa/'actors.png','頭部の向きとマンモスの方向、足場、画面上の高さ ／ 頭部は顔の近似。足場は1f刻み。',t,panels,[574,590,620,660,694,707.5,718.5,720,723,741,756])
    save(qa/'actors_summary.json',stats)
    for n,ids in enumerate([range(574,598,2),range(598,658,5),range(658,718,5),range(718,754,3)]):
        for kind in ('head','feet'):
            items=[]
            for f in ids:
                im=captured(take,f)
                scale=np.array(im.size)/[1280,720]
                for name in 'ABC':
                    points=poses[f][name]['px']
                    if kind=='head':
                        center=np.array(points['Head'][:2])*scale-[0,8]
                    else:center=(np.array(points['L_Foot'][:2])+points['R_Foot'][:2])*.5*scale
                    in_view=0<=center[0]<im.width and 0<=center[1]<im.height and points['Head'][2]>0
                    item=cut(im,center,176,86) if in_view else Image.new('RGB',(176,86),INK)
                    items.append((f"F{f}   {name}"+('' if in_view else '    OUT'),item))
            montage(qa/f'{kind}_{n}.png','走者の頭・前方への向き ／ OUTは基準点が画面外'if kind=='head'else'両足の中点と接地 ／ OUTは中点が画面外',items,352,172,3)
    print('ACTORS',[(k,v['support_range_mm'],v['percentiles_deg'])for k,v in stats.items()],flush=True)


def line_contrast(im,left,right):
    # 推定中心線の左右の外部帯と中央の差。背景の輪郭を含み、柄の完全な可視率ではない。
    y=luma(im)
    v=np.subtract(right,left)
    u=np.array([-v[1],v[0]])/norm(v)
    line=left+v*np.linspace(.12,.82,80)[:,None]
    points=line[None]+np.arange(-6,7)[:,None,None]*u
    x,r=np.rint(points-.5).astype(int).transpose(2,0,1)
    good=((x>=0)&(x<im.width)&(r>=0)&(r<im.height)).all(axis=0)
    assert good.any()
    data=y[r[:,good],x[:,good]]
    surrounds=np.mean(np.vstack((data[:3],data[-3:])),axis=0)
    contrast=np.abs(data[5:8]-surrounds).max(axis=0)
    return dict(retained=int(good.sum()),median=float(np.median(contrast)),q25=float(np.quantile(contrast,.25)),
                below5=float((contrast<5).mean()))


def flight(take,poses):
    qa=take/'qa'
    report=[]
    for f in range(705,757):
        rows=[poses[f+x]['B']['px']for x in (-.25,0,.25)]
        im=captured(take,f)
        ref=captured(take,f,False)
        k=np.array(im.size)/[1280,720]
        point=lambda row,key:np.array(row[key][:2])*k
        a,b=point(rows[1],'butt'),point(rows[1],'tip')
        travel={n:float(norm(point(rows[0],n)-point(rows[-1],n))) for n in ('R_Hand','butt','grip','tip')}
        report.append(dict(f=f,blur_px=travel,span=float(norm(b-a)),
             raw=line_contrast(ref,a,b),decoded=line_contrast(im,a,b)))
    save(qa/'shaft.json',dict(units='854×480。中央露光の両端を結ぶ移動距離。柄に沿う点の周辺輝度差には背景を含む。',samples=report))
    plot(qa/'shaft.png','中央露光中の投影移動と、柄付近の0〜255の局所輝度差。背景の影響を含む。',[r['f']for r in report],[
        ('travel px',{k:[r['blur_px'][k] for r in report] for k in ('R_Hand','butt','grip','tip')}),
        ('length px',dict(span=[r['span']for r in report])),
        ('contrast',{k:[r[k]['median']for r in report]for k in ('raw','decoded')}),
        ('low %',{k:[100*r[k]['below5']for r in report]for k in ('raw','decoded')})],[707.5,718.5,720,722,732,738.375,741.125,744.5,756])
    for start in range(705,757,8):
        for tag in ['hand','shaft']:
            if tag=='hand' and start>735:continue
            items=[]
            for f in range(start,min(start+8,757)):
                px=poses[f]['B']['px']
                target=px['R_Hand'][:2] if tag=='hand' else np.mean([px[n][:2]for n in ['tip','butt']],axis=0)
                sub=cut(captured(take,f),k*target,232 if tag=='hand'else 438,136)
                items.append((f'F{f}  {tag}  2x',sub))
            montage(qa/f'follow_{tag}_{start}.png','離手と飛翔の連続復号画 ／ 露光の補間なし',items,items[0][1].width*2,272,2)
    print('CAST',report[15],min(report[27:],key=lambda r:r['decoded']['median']),flush=True)


def overview(take):
    qa=take/'qa'
    folder=qa/'all'
    folder.mkdir(exist_ok=True)
    sample=read(qa/'light_decoded_1_756.json')
    source=read(qa/'light_source_1_756.json')
    rows=sample['samples']
    for start in range(1,757,48):
        items=[(f"F{f}   {rows[f-1]['mean']:.1f}",captured(take,f))for f in range(start,min(757,start+48))]
        montage(folder/f'decoded_{start:03}.png','全枚復号 ／ F番号と平均輝度。左から右へ読み、次の段へ。',items,208,117,8)
    transitions=set(sample['stats']['cull'])|{250,306,354,551,620,665,723}
    # カリングの有無と無関係な明滅候補も左右1枚ずつ並べる。
    peaks=set()
    for table in [sample,source]:
        for key in ('whole','same_direction','tile','abs_mean','step','bright_fraction','dark_fraction'):
            peaks.update(f for f,value in table['stats'][key][:4])
    peaks.update([214,249,341,347,421,541,554,590,694,718,720,722,732])
    checks=sorted(peaks|transitions)
    for i in range(0,len(checks),6):
        data=[]
        for t in checks[i:i+6]:
            for f in (max(t-1,1),t,min(t+1,756)):
                s=rows[f-1]
                desc=f"F{f}  Y {s['mean']:.1f}  {s['count']}  grass {sum(s['layers'])}"
                data.append((desc,captured(take,f)))
        montage(qa/f'pulse_{i//6+1:02}.png','中央が明滅の候補・表示切替・重点時刻 ／ 輝度、対象数、草株の頂点数。',data,432,243,3)
    save(qa/'triggers.json',dict(peaks=sorted(peaks),changes=sorted(transitions),sheets=checks))
    print('QA SHEETS',len(checks),flush=True)


def main(take):
    qa=take/'qa'
    poses=read(take/'camera.json')['rows']
    save(qa/'motion_eval.json',dict(rail=track(take,poses),cast=launch(take,poses),reference=digest(take/'camera.json')))
    by_frame={r['frame']:r for r in poses}
    hardware(take)
    shadow(take)
    actors(take,by_frame)
    flight(take,by_frame)
    differences(take)
    overview(take)
    timed(take)


if __name__=='__main__':main(OUT/sys.argv[1])
