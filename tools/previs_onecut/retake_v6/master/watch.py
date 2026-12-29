"""配布ストリームの全復号、粒・細部の残り、停止・飛びの候補と境界の可逆抜粋。"""
from encode import *
from collections import deque
from functools import partial
import time
import re
import math

sys.path.append(str(BASE/'retake_v5/master'))
import panels

def digest(data):
    return hashlib.sha256(data).hexdigest()


def frames(movie,w,h,n,fmt='yuv420p'):
    size=w*h*(3 if fmt=='bgr24' else 3)//(1 if fmt=='bgr24' else 2)
    vf=['-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc']if fmt=='bgr24' else []
    cmd=[*VIDEO,'-i',str(movie),'-map','0:v:0',*vf,'-fps_mode','passthrough','-pix_fmt',fmt,'-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        try:
            for k in range(n):
                data=p.stdout.read(size)
                assert len(data)==size,(k,len(data),size)
                yield data
            assert not p.stdout.read(1)
            assert p.wait()==0
        finally:
            if p.poll() is None:p.kill()


def lossless(path,group,rows,w,h):
    path.parent.mkdir(exist_ok=True,parents=True)
    sar=Fraction(h*16,w*9)
    n=len(group)
    cmd=[*VIDEO,'-y','-f','rawvideo','-pixel_format','yuv420p','-video_size',f'{w}x{h}',
         '-framerate','30','-i','-','-an','-vf',f'setsar=ratio={sar.numerator}/{sar.denominator}:max=10000,'
         'setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709',
         *FLAGS,'-c:v','libx264','-preset','fast','-crf','0','-pix_fmt','yuv420p',
         '-movflags','+faststart',*TIMESCALE,str(path)]
    subprocess.run(cmd,input=b''.join(group),check=True)
    stream,=probe(path,'-show_streams')['streams']
    assert stream['duration_ts']==512*n and stream['time_base']=='1/15360'
    assert COLOR.items()<=stream.items()and stream['sample_aspect_ratio']==f'{sar.numerator}:{sar.denominator}'
    subset=[digest(b)for b in frames(path,w,h,n)]
    assert subset==[r['yuv']for r in rows]
    info=dict(start=rows[0]['G'],end=rows[-1]['G'],sha=sha(path),hashes=subset,file=path)
    dump(path.with_suffix('.json'),info)
    return info


def yuv(root,movie,rows,w,h):
    cuts={b+15:i+1 for i,b in enumerate(HEAD[1:-1])}
    clip=deque(maxlen=30)
    extracts={}
    last=None
    for r,buf in zip(rows,frames(movie,w,h,len(rows)),strict=True):
        clip.append(buf)
        y=np.frombuffer(buf,dtype='uint8',count=w*h).reshape(h,w)
        r['yuv']=digest(buf)
        r['luma']=digest(y)
        r['steps']=int(cv2.countNonZero(cv2.absdiff(y,last)))if last is not None else 0
        last=y
        g=r['G']
        if g in cuts:
            b=cuts[g]
            out=root/f'splices/{b}{b+1}/boundary.mp4'
            extracts[str(b)]=lossless(out,list(clip),rows[g-30:g],w,h)
    assert len({r['yuv']for r in rows})==len(rows)
    assert len({r['luma']for r in rows})==len(rows)
    assert len(extracts)==6
    return extracts


def optical(prev,current):
    # 測れる角がない黒場や濃い煙では、推量した速度を入れない。
    pts=cv2.goodFeaturesToTrack(prev,180,.006,5,blockSize=5)
    if pts is None:return dict(n=0)
    cfg=dict(winSize=(17,17),maxLevel=3,criteria=(3,15,.015))
    nxt,good,err=cv2.calcOpticalFlowPyrLK(prev,current,pts,None,**cfg)
    back,ok,err2=cv2.calcOpticalFlowPyrLK(current,prev,nxt,None,**cfg)
    take=(np.linalg.norm(pts-back,axis=2)<.59)&(good==1)&(ok==1)&(err<21)&(err2<21)
    take&=(nxt[:,:,0]>0)&(nxt[:,:,0]<319)&(nxt[:,:,1]>0)&(nxt[:,:,1]<179)
    n=int(take.sum())
    if n<6:return dict(n=n)
    flow=nxt[take]-pts[take]
    lengths=np.linalg.norm(flow,axis=1)
    return dict(n=n,dx=float(np.median(flow[:,0])),dy=float(np.median(flow[:,1])),
                length=np.percentile(lengths,[25,50,90,99]).tolist())


def energy(a):
    return cv2.norm(a,cv2.NORM_L2)**2/a.size


def rgb(root,movie,rows,w,h):
    out=root/'decoded'
    out.mkdir(exist_ok=True)
    previous=prev=None
    actual=set()
    page=[]
    section=[]
    for r,b in zip(rows,frames(movie,w,h,len(rows),'bgr24'),strict=True):
        g,s,f=[r[k]for k in ['G','scene','frame']]
        ref=root/f'plates/{g:04}.png'
        assert r['source']==sha(ref)
        picture=panels.picture(ref)
        a=np.frombuffer(b,dtype=np.uint8).reshape(h,w,3)
        r['rgb']=digest(b)
        assert r['rgb']not in actual
        actual.add(r['rgb'])
        # OpenCVの既定のBT.601による輝度差と区別し、BT.709で表示輝度を求める。
        grey=lambda img:cv2.transform(img,np.array([[.0722,.7152,.2126]],'f'))
        y,yo=grey(a),grey(picture)
        delta=cv2.absdiff(y,yo)
        high=lambda t:cv2.subtract(t,cv2.GaussianBlur(t,(5,5),1.01),dtype=cv2.CV_32F)
        residual,base=high(y),high(yo)
        den=energy(base)
        retention=float(cv2.mean(cv2.multiply(residual,base))[0]/den) if den>.003 else None
        err=energy(delta)
        miniature=cv2.resize(y,(320,180),interpolation=cv2.INTER_AREA)
        coarse=cv2.GaussianBlur(miniature,(5,5),.84)
        hist=cv2.calcHist([y],[0],None,[256],[0,256]).ravel()
        r.update(y_mean=float(cv2.mean(y)[0]),tonal=np.searchsorted(np.cumsum(hist),
                 (w*h)*np.array([.001,.01,.1,.5,.9,.99,.999])).tolist(),
                 white=int(hist[254:].sum()),black=int(hist[:2].sum()),max_error=int(delta.max()),
                 mae=cv2.mean(delta)[0],psnr=10*math.log10(255.**2/max(1.e-12,err)),micro=math.sqrt(den),
                 detail_retention=retention)
        if previous is not None:
            d=cv2.absdiff(y,previous)
            small=cv2.absdiff(coarse,prev)
            r.update(mafd=float(cv2.mean(d)[0]),coarse=float(cv2.mean(small)[0]),
                     changed=float(cv2.countNonZero(small)/small.size),flow=optical(prev,coarse))
            assert r['mafd']>0
        previous,prev=y,coarse
        if (g-1)%15==0 or f in (1,AFTER[s-1]):
            section.append((f'G{g}　F{f}　{(g-1)/30:.2f} s',panels.fit(a,360)))
        if f==AFTER[s-1]:
            for j in range(0,len(section),20):
                panels.grid(root/f'wall/scene{s}_{j//20+1}.png',f'{s:02}　章内の流れと露出',section[j:j+20],4,360,
                            '配布映像の復号　／　0.5秒間隔と章の始端・終端')
            section=[]
        if any(k-15<g<=k+15 for k in HEAD[1:-1]):
            page.append((f'G{g}　S{s} / F{f}',panels.fit(a,302)))
            if len(page)==30:
                panels.grid(root/f'splices/{s-1}{s}/frames.png',f'{s-1:02}　→　{s:02}',page,5,302,
                       '全30コマ　／　上3段が手前の章、下3段が続く章。表示時刻順')
                page=[]
        if g%240==0:print('DECODED',g,round(r['psnr'],1),flush=True)
        # 後の等倍・部分確認用。PNG同士の無劣化比較を可能にする。
        panels.png(out/f'{g:04}.png',a)
    assert len(actual)==len(rows)and not section and not page


def diagnostics(root,rows):
    report=[]
    metrics=('steps','mafd','coarse','psnr','mae','micro','detail_retention','y_mean','white','black')
    for g in HEAD[1:-1]:
        lo=g-15
        segment=rows[lo:g+15]
        cols={k:np.array([r[k]for r in segment])for k in ('G','y_mean','mafd','coarse','steps')}
        hit=rows[g]
        level=cols['coarse']
        b=(np.median(level[9:15])+np.median(level[16:22]))*.5
        ratio=float(hit['coarse']/max(.001,b))
        tag=f"{hit['scene']-1}{hit['scene']}"
        panels.curves(root/'splices'/tag/'metrics.png',f'境界 {tag[0]} → {tag[1]} の前後各15コマ',cols['G'],
          [('平均の明るさ',{'BT.709':cols['y_mean']}),('前の画像との差',{'原寸':cols['mafd'],'320×180で平滑化':cols['coarse']}),
           ('変化した輝度画素数',{'Y面':cols['steps']})],markers=(g,g+1),
           note='Gは全編のコマ番号。画像差は各画素の絶対値の平均。停止は画像・カメラ・実時間の三つで調べる。')
        report.append(dict(first=hit['G'],tag=tag,ratio=ratio,min_steps=int(cols['steps'].min()),
                      min_mafd=float(cols['mafd'].min()),coarse=level.tolist(),
                      speed=[r['flow']for r in segment]))
    overview={}
    for m in metrics:
        pairs=[(r[m],r['G'])for r in rows[1:]if r.get(m)is not None]
        vals=[v for v,_ in pairs]
        overview[m]=dict(low=min(pairs),percentiles=np.percentile(vals,[1,5,50,95,99]).tolist(),high=max(pairs))
    # 無音の静止演出と、粒子・ノイズで隠れた速度の谷を区別するため、人手で見る候補を抽出する。
    alerts=[]
    for g in range(5,len(rows)-4):
        window=rows[g-5:g+4]
        measure=[r.get('coarse',0)for r in window]
        shoulder=min(np.median(measure[:4]),np.median(measure[5:]))
        if shoulder>.023 and measure[4]<.20*shoulder:alerts.append(dict(G=g,event='low',ratio=measure[4]/shoulder))
        peak=max(np.median(measure[:4]),np.median(measure[5:]))
        if measure[4]>max(1.35,peak*3.5):alerts.append(dict(G=g,event='jump',ratio=measure[4]/max(.001,peak)))
        if 1<=g-1<len(rows)-1 and rows[g-1]['psnr']<30:alerts.append(dict(G=g,event='PSNR',db=rows[g-1]['psnr']))
    for r in alerts:
        k=r['G']
        pairs=[(f'G{i}',panels.picture(root/f'decoded/{i:04}.png'))for i in range(k-3,k+4)]
        panels.grid(root/f'alerts/{k:04}.png',f"要照合　G{k}　{r['event']}",pairs,4,395)
    return dict(details=overview,alerts=alerts,boundaries=report)


def timed(path,n):
    cmd=[*VIDEO,'-readrate','1','-readrate_initial_burst','0','-i',str(path),'-map','0:v:0',
         '-map','0:a?','-fps_mode:v','passthrough','-progress','pipe:1','-f','null','-']
    begin=time.monotonic()
    raw=subprocess.check_output(cmd,text=True)
    dt=time.monotonic()-begin
    counts=[int(v)for v in re.findall(r'^frame= *(\d+)',raw,re.M)]
    skipped=[int(v)for v in re.findall(r'(?:drop|dup)_frames=(\d+)',raw)]
    assert counts[-1]==n and raw.strip().endswith('progress=end') and abs(dt-n/30)<2.
    assert skipped and not any(skipped)
    return dict(sha256=sha(path),frames=n,command=cmd,seconds=dt,drop_dup=sum(skipped),progress=raw)


def main(stage,index,mode='decode'):
    assert stage in ('B','C')
    root=book(stage,index)
    info=read(root/'encoded.json')
    movie=BASE/info['file']
    assert sha(movie)==info['sha256']and sha(root/'print.json')==info['print']
    assert approvals(stage)==read(root/'print.json')['approvals']
    if mode=='timed':
        dump(root/'realtime.json',timed(movie,N))
        print('TIMED',stage,read(root/'realtime.json')['seconds'])
        return
    assert mode=='decode'
    rows=read(root/'order.json')
    assert [r['G']for r in rows]==list(range(1,N+1))
    w,h=(854,480)if stage=='B'else(1280,720)
    cv2.setNumThreads(2)
    excerpts=yuv(root,movie,rows,w,h)
    rgb(root,movie,rows,w,h)
    results=diagnostics(root,rows)
    dump(root/'frames.json',rows)
    dump(root/'readout.json',dict(sha=sha(movie),report=sha(root/'frames.json'),source=sha(Path(__file__)),
          unique=len(set(r['yuv']for r in rows)),excerpts=excerpts,**results))
    print('DECODE',stage,results['details']['psnr'],len(results['alerts']),flush=True)

if __name__=='__main__':main(*sys.argv[1:])
