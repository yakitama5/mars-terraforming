"""原画と全GOP復号から同じ面と5つの熱芯を調べ、強い変化は前後の画とともに保存する。"""
from edge05 import *
import ast,grain05,maps05,pack05,tempo05
def decoded(take,f):return image(take,f-1,'decoded')
def timeline(take):
    qa=take/'qa'
    rec=read(qa/'decoded.json')
    files=read(qa/'capture.json')['files']
    stats=[];previous=[];matches=[]
    stills=[];palette=[];probe=[]
    for f in range(1,END+1):
        A=image(take,f);B=decoded(take,f)
        a,b=y(A),y(B)
        record=read(take/f'frames/{f:04}.json')
        n=record['n']
        packet=files[f'frames/{f:04}.png']
        info=rec[f-1]
        assert abs(float(a.mean())-info['src_mean'])<1.e-6
        assert abs(float(b.mean())-info['mean'])<1.e-6
        def levels(rgb,Y):
            v=np.asarray(rgb)
            return dict(low=Y.min(),high=Y.max(),average=Y.mean(),white=int((v.min(axis=2)==255).sum()),
               bright=int((v.min(axis=2)>=250).sum()),black=int((v.max(axis=2)==0).sum()),p=np.percentile(Y,[1,10,50,90,99]).tolist())
        step=pair(A,B)
        row=dict(f=f,n=n,kind=info['kind'],key=info['key'],clock=record['G'],frame=levels(A,a),decoded=levels(B,b),
             residual=step,emitters=packet['lights'],sampling=packet['sampling'],glare=record['film']['glare'],
             sea=record['sea']['surface_sha256'],arm=record['assembly'],ev=record['camera']['exposure_ev'])
        if f>16:
            v=record['vfx']
            row.update(water=v['pressure'],flow=v['particles'],thrust=v['thrust'],altitude=v['height'],stage=v['day'],
              smoke=v['front'],film=v['film'],visible_difference=[k for k,h in v['flow'].items()if record['evaluated'].get(k)!=h])
        if previous:
            for k,Y,last in zip(('frame','decoded'),(a,b),previous[-1]):
                delta=Y-last
                row[k].update(change=np.abs(delta).mean(),signed=delta.mean(),p90=np.percentile(np.abs(delta),90))
        if len(previous)>1:
            for k,left,center,right in zip(('frame','decoded'),previous[-2],previous[-1],(a,b)):
                residual=center-.5*(right+left)
                # 画面を横切る機体と、一度に広い面を変える点滅を区別するため両方向で数える。
                stats[-1][k].update(pulse=residual.mean(),pulse_abs=np.abs(residual).mean(),
                      brighter=((center-left>8)&(center-right>8)).mean(),darker=((left-center>8)&(right-center>8)).mean())
        previous=(previous+[(a,b)])[-2:]
        if (STILL/f'frames/{f:04}.png').exists():
            ref=image(STILL,f)
            old=ref.resize(A.size,Image.Resampling.LANCZOS)
            matches.append(dict(f=f,sha=sha(STILL/f'frames/{f:04}.png'),source=pair(A,old),decode=pair(B,old)))
            if f in [1,16,17,24,47,54,68,84,90,103,114,123,134,143,144,147,151,153,163,183,193,203,213,223,228,233,235,238,241,244,248,250,257,260,261,262,263]:
                stills.extend([(f'Approved  F{f}',old),('Source',A),('Decode',B)])
            if len(stills)>=12:
                sheet(qa/f'match_{f:03}.png','同時刻　左は承認原画の縮小、中央が撮影、右がGOP復号',stills,3,(525,295))
                stills=[]
        palette.append((f'{f:03}   n{n}    {info["kind"]}',B))
        if len(palette)==20 or f==END:
            sheet(qa/f'full_{(f-1)//20+1:02}.png','表示順　GOP復号　局所fと旧nとフレーム種別',palette,4,(400,225))
            palette=[]
        stats.append(row)
    if stills:sheet(qa/'match_last.png','同時刻　承認原画、撮影、GOP復号',stills,3,(525,295))
    dump(qa/'display.json',stats);dump(qa/'approved_difference.json',matches)
    x=np.arange(1,END+1)
    def series(label,k):return np.array([s[label].get(k,0)for s in stats])
    marks=[16,24,45,54,84,114,134,144,151,203,235,241,247,260]
    pairwise=lambda k:{g:series(g,k)for g in ('frame','decoded')}
    plot(qa/'display.png','原画と全GOP復号　画面の輝度と前後1枚の変化　縦線は演技と照明の節目',x,[
        ('Y',pairwise('average')),('abs',pairwise('change')),('Y',pairwise('signed')),('pulse',pairwise('pulse')),
        ('area',dict(positive=series('decoded','brighter'),negative=series('decoded','darker'))),
        ('white',pairwise('bright')),('EV',dict(exposure=[r['ev']for r in stats])),
        ('MAE',dict(decode=[r['residual']['luma']['mae']for r in stats]))],marks)
    gop={k:dict(count=sum(r['kind']==k for r in rec),mae=np.mean([r['mae']for r in rec if r['kind']==k]),
              peak=max(r['mae']for r in rec if r['kind']==k))for k in sorted({r['kind']for r in rec})}
    keys=[r['frame']for r in rec if r['key']]
    assert keys[0]==1
    hot=sorted(set([stats[1+int(np.argmax(abs(series('decoded',name)[1:-1])))]['f']for name in ('pulse','pulse_abs','darker','brighter','change')]+
               [max(rec,key=lambda r:r['mae'])['frame'],*keys[1:]]))
    for f in hot:
        labels=[]
        for j in range(max(f-2,1),min(END,f+2)+1):
            labels.extend([(f'Source F{j}',image(take,j)),(f'Decoded F{j}   {rec[j-1]["kind"]}',decoded(take,j))])
        sheet(qa/f'peaks_{f}.png','画面変化・符号化誤差の極大とキーフレームの前後',labels,2,(580,326))
    summary=dict(keys=keys,gop=gop,watch=hot,actual_counts=len(rec),independent=len(matches),decoded_white=sum(r['decoded']['white']for r in stats),
        original_white=sum(r['frame']['white']for r in stats),original_flash=max(abs(series('frame','pulse'))),
        decoded_flash=max(abs(series('decoded','pulse'))),mean_still_mae=np.mean([m['source']['luma']['mae']for m in matches]),
        mean_still_decode=np.mean([m['decode']['luma']['mae']for m in matches]),
        max_still=max(matches,key=lambda m:m['source']['luma']['mae'])['f'],
        stale_before=[r['f']for r in stats if r.get('visible_difference')])
    dump(qa/'gop.json',summary)
    return summary

def closeups(take):
    qa=take/'qa'
    for label,title,keys,box,cols,rows,size in [
      ('tree','照明切替と組立　実寸の朝へ',range(13,23),(.36,.055,.69,.963),5,2,(345,580)),
      ('latch','左右の半殻と下段の合流',range(21,50),(.351,.43,.67,.99),5,3,(345,339)),
      ('arm','最上腕の旋回',range(47,62),(.4,.06,.674,.542),5,3,(340,338)),
      ('fountain','散水開始から機材の間を通過',range(66,102),(0,.40,1,1),3,4,(540,183)),
      ('water','水の圧力と4点の支持',range(107,135),(0,.37,1,1),3,4,(565,201)),
      ('toes','炎と水越しの爪　離床の前後',range(141,163),(.11,.48,.89,.97),2,5,(810,287)),
      ('tilt','軸上の前進　支持具を抜ける速い振り上げ',range(199,235),(0,0,1,1),3,4,(565,318)),
      ('bell','真下から見るベルと噴流',range(232,245),(.24,.03,.76,.98),3,3,(523,538)),
      ('smoke','光を吸い込む渦と火の粉',range(242,264),(0,0,1,1),2,4,(800,450))]:
        group=[]
        for idx,f in enumerate(keys):
            im=decoded(take,f)
            bounds=np.rint(np.array(box)*[im.width,im.height,im.width,im.height]).astype(int)
            group.append((f'F{f}   G{f+G5}   n{97+f}',im.crop(tuple(bounds))))
            if len(group)==cols*rows or f==keys[-1]:
                sheet(qa/f'{label}_{idx//(cols*rows)+1:02}.png',title,group,cols,size)
                group=[]
def inputs(take):
    qa=take/'qa'
    sample=qa/'scale'
    (sample/'decoded').mkdir(exist_ok=True,parents=True)
    for f in [*range(142,150),*range(232,245)]:
        src=take/f'decoded/{f-1:04}.png'
        target=sample/f'decoded/{f:04}.png'
        if target.exists():assert sha(target)==sha(src)
        else:target.hardlink_to(src)
    results={}
    for key,directory in [('frames',take),('decoded',sample)]:
        results[key]=pack05.measure(take,qa,key,directory,STILL)
    dump(qa/'optics.json',results)
    return results
def field(take):
    qa=take/'qa'
    w,h=read(take/'settings.json')['resolution']
    func=next(n for n in ast.parse((SRC/'smoke05.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='grain')
    def curve(t,start,length):
        u=min(max((t-start)/length,0.),1.)
        return u**3*(10-15*u+6*u*u)
    scope=dict(np=np,math=math,G5=G5,curve=curve)
    exec(compile(ast.Module(body=[func],type_ignores=[]),'smoke05.py','exec'),scope)
    x,z=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    falloff=1-.032*(z*z+.78*x*x)**2
    if (take/'window.json').exists():
        from window_report05 import examine
        def grain_mask(f):
            full=scope['grain'](G5+f,w,h)[0]
            rgba=np.ones((h,w,4),'f')
            rgba[:,:,:3]=full[:,:,None]
            return full-falloff,hashlib.sha256(rgba.tobytes()).hexdigest()
        examine(take,grain_mask)
    prev=None
    rows=[]
    for f in range(END+1):
        state=read(take/f'frames/{f:04}.json')
        grain,params=scope['grain'](G5+f,w,h)
        rgba=np.ones((h,w,4),'f')
        rgba[:,:,:3]=grain[:,:,None]
        fingerprint=hashlib.sha256(rgba.tobytes()).hexdigest()
        assert fingerprint==state['film']['grain'],f
        if f<240:continue
        noise=np.flipud(grain-falloff)
        item=dict(f=f,n=f+97,params=params,hash=fingerprint,frequency=grain05.summary(noise,prev))
        prev=noise
        for tag,frame in [('decoded',decoded(take,f)),('source',image(take,f))]:
            y0=y(frame)
            low=.25*sum(np.roll(y0,i,axis=j)for i in (-1,1)for j in (0,1))
            high=y0-low
            roi=(np.abs(high)<6)&(low>35)&(low<227)
            roi[:3]=roi[-3:]=False;roi[:,:3]=roi[:,-3:]=False
            value=high[roi].astype(float)
            z0=noise[roi]
            slope=(value*z0).mean()/np.mean(z0*z0)
            item[tag]=dict(pixels=len(z0),gain=slope,component=slope*z0.std(),
                    correlation=np.corrcoef(z0,value)[0,1],sigma=value.std())
        rows.append(item)
    dump(qa/'film.json',rows)
    plot(qa/'film.png','同一Gの粒子場と表示画面の相関　下段は画素の高域と粒子の回帰成分',np.array([r['f']for r in rows]),[
        ('sigma',dict(field=[r['params']['sigma']for r in rows])),
        ('fraction',dict(high=[r['frequency']['fraction_hi']for r in rows],low=[r['frequency']['fraction_lo']for r in rows])),
        ('corr',dict(time=[r['frequency']['temporal']or 0 for r in rows])),
        ('corr',{k:[r[k]['correlation']for r in rows]for k in ['source','decoded']}),
        ('Y',{k:[r[k]['component']for r in rows]for k in ['source','decoded']})],[243,247,260,263])
    return rows
def reports(take):
    qa=take/'qa'
    summary=timeline(take)
    closeups(take)
    maps05.hardware(STILL,qa)
    tempo05.beats(take,STILL,qa)
    optics=inputs(take)
    grain=field(take)
    reference=read(take/'approved.json')
    board=dict(count=END,version=take.name,gop=summary,optics=optics,first=grain[0],last=grain[-1],approved=sha(take/'approved.json'),
         restart=sha(qa/'restarted.json'),manifest=sha(STILL/'qa/manifest.json'),extraction=sha(qa/'decoded.json'),
         mp4=read(take/'movie.json'),edge=sha(qa/'boundary.mp4'),stage=sha(take/'keys.json'),visibility=sha(STILL/'post_visibility.json'))
    board.update(upper_skin_below_4=all(r['skin']<4 for r in optics.values()),window=(take/'window.json').exists())
    dump(qa/'results.json',board)
    sources={str(p.relative_to(BASE)):sha(p)for p in [*SRC.glob('*.py'),*SRC.glob('preview*.sh'),*[(SRC.parent/name)for name in ('movie.py','camera_c1.py','camera_trace.py')]]}
    outputs={str(p.relative_to(take)):sha(p)for p in sorted(take.rglob('*'))if p.is_file() and p.name not in ('validation.json','pack.txt')}
    dump(qa/'validation.json',dict(inputs=reference['keys'],sources=sources,files=outputs))
    print('RESULTS',summary,optics,flush=True)
if __name__=='__main__':reports(HERE/sys.argv[1])

