"""配布ファイルを復号し、時刻と固有性、旧版との差、粒子、全境界30コマを照合。"""
import time
import numpy as np
from encoder import *
from panels import curves,fit,grid

EXTRACT=range(1,7)


def blocks(movie,fmt,w,h,n):
    size=w*h*3//(2 if fmt=='yuv420p' else 1)
    cmd=[*VIDEO,'-i',movie,'-map','0:v:0','-fps_mode','passthrough','-pix_fmt',fmt,'-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        try:
            for k in range(n):
                data=proc.stdout.read(size)
                assert len(data)==size,(movie,k,len(data),size)
                yield data
            assert not proc.stdout.read(1)
            assert proc.wait()==0
        finally:
            if proc.poll() is None:proc.kill()


def boundary(folder,number,slab,w,h,expected):
    root=folder/f'{number}{number+1}'
    root.mkdir(parents=True,exist_ok=True)
    path=root/'boundary.mp4'
    assert len(slab)==len(expected)==30
    sar=Fraction(16*h,9*w)
    cmd=[*VIDEO,'-y','-f','rawvideo','-pixel_format','yuv420p','-video_size',f'{w}x{h}','-framerate','30',
         '-i','-','-an','-vf',f'setsar={sar.numerator}/{sar.denominator}:max=10000,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709',*FLAGS,
         '-c:v','libx264','-preset','medium','-crf','0','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    subprocess.run(cmd,input=b''.join(slab),check=True)
    p=probe(path,'-show_streams','-show_frames','-show_entries','frame=pts')
    stream,=p['streams']
    assert len(p['frames'])==30 and stream['duration_ts']*Fraction(stream['time_base'])==1
    assert COLOR.items()<=stream.items() and stream['sample_aspect_ratio']==f'{sar.numerator}:{sar.denominator}'
    for j,(row,buf) in enumerate(zip(expected,blocks(path,'yuv420p',w,h,30),strict=True)):
        assert row['yuv_sha256']==digest(buf)
        assert p['frames'][j]['pts']*Fraction(stream['time_base'])==Fraction(j,30)
    info=dict(start=expected[0]['G'],end=expected[-1]['G'],length=len(slab),command=cmd,sha256=sha(path),
              yuv=[r['yuv_sha256']for r in expected])
    save(root/'excerpt.json',info)
    return info


def yuv(folder,movie,rows,w,h):
    first={b-15:s for s,b in enumerate(OFFSETS[1:-1],1)}
    active=None
    report={}
    for r,data in zip(rows,blocks(movie,'yuv420p',w,h,len(rows)),strict=True):
        r['yuv_sha256']=digest(data)
        if r.get('copied'):assert r['yuv_sha256']==reference()[int(r['old_G'])-1]['yuv_sha256']
        if r['k']in first:
            assert active is None
            active=[]
            start=r['k']
        if active is not None:
            active.append(data)
            if len(active)==30:
                report[first[start]]=boundary(folder,first[start],active,w,h,rows[start:start+30])
                active=None
    assert active is None and len(report)==6 and len({r['yuv_sha256']for r in rows})==len(rows)
    print('復号 YUV と可逆抜粋',len(rows),len(report),flush=True)
    return report


def y(a):
    return film.luminance(a.astype('f'))


def average_abs(a,b):
    return float(cv2.norm(a,b,cv2.NORM_L1)/a.size)


def grain(r,src,display):
    t=film.clock(r['scene'],r['frame'])
    if r['emulsion']<.19:return None
    start=picture(BASE/r['input'])
    if start.shape[0]!=src.shape[0]:start=reduce_preview(start)
    base=y(film.develop(start,t,noisy=False))
    # 被写体・原板に既に含まれる粒を引いた差。平均を引いてから相関を取る。
    mask=(base>55)&(base<195)&(abs(cv2.Laplacian(film.blur(base,1.3),-1))<.8)
    if mask.sum()<1200:return None
    ref=(src-base)[mask]
    obs=(display-base)[mask]
    ref-=ref.mean()
    obs-=obs.mean()
    return dict(n=len(ref),sd=float(ref.std()),retention=float(np.mean(ref*obs)/np.mean(ref*ref)),
                residual=float(np.std(ref-obs)))


def brightness(row,p):
    low=cv2.resize(p,(320,180),interpolation=cv2.INTER_AREA)
    smooth=film.blur(low,1.)
    return float(np.mean(smooth)),float(cv2.Laplacian(smooth,-1).std()),low


def rgb(folder,movie,rows,w,h):
    dest=folder/'decoded'
    dest.mkdir(exist_ok=True)
    last=prior=prev_low=None
    for r,data in zip(rows,blocks(movie,'rgb24',w,h,len(rows)),strict=True):
        raw=np.frombuffer(data,dtype='uint8').reshape(h,w,3)
        bgr=cv2.cvtColor(raw,cv2.COLOR_RGB2BGR)
        r['rgb_sha256']=digest(data)
        if r.get('copied'):assert r['rgb_sha256']==reference()[int(r['old_G'])-1]['rgb_sha256']
        g=r['G']
        path=folder/f'plates/{g:04}.png'
        src=picture(path)
        assert src.shape==bgr.shape and sha(path)==r['source']
        a,b=y(src),y(bgr)
        info=grain(r,a,b)
        if info:r['grain']=info
        mean,edges,low=brightness(r,b)
        delta=float(np.abs(b-a).mean())
        r.update(mae=delta,max_error=float(np.abs(b-a).max()),mean=mean,src_mean=float(a.mean()),edges=edges,
                 src_delta=average_abs(a,prior) if prior is not None else None,
                 delta=average_abs(b,last) if last is not None else None)
        if prev_low is not None:
            # 局所の画像速度。視差と被写体を含み、実カメラのC1の検査とは別。
            flow=cv2.calcOpticalFlowFarneback(prev_low.astype('uint8'),low.astype('uint8'),None,.5,4,17,3,5,1.15,0)
            speed=cv2.magnitude(flow[:,:,0],flow[:,:,1])*(w/320)
            r['optical_px']=np.percentile(speed,[50,90,99]).tolist()
            r['signed']=np.median(flow.reshape(-1,2),axis=0).astype(float).tolist()
        png(dest/f'{g:04}.png',bgr)
        prior,last,prev_low=a,b,low
        if g in OFFSETS or g%400==0:print('復号 RGB',g,flush=True)
    assert len({r['rgb_sha256']for r in rows})==len(rows)
    assert all(r['delta']>0 for r in rows[1:])
    save(folder/'frames.json',rows)


def metrics(folder,rows,proxy):
    summary={}
    stats=lambda vals:dict(count=len(vals),mean=float(np.mean(vals)),p05=float(np.percentile(vals,5)),
                         p95=float(np.percentile(vals,95)),min=float(np.min(vals)),max=float(np.max(vals)))
    for s in range(1,8):
        scene=[r for r in rows if r['scene']==s]
        add=[r for r in scene if not r.get('copied') and not r['shoot'] and not r['emulsion']]
        data=dict(n=len(scene),encoded_error=stats([r['mae']for r in scene]),
             delta=stats([r['delta']for r in scene if r['delta']is not None]),
             copied=sum(bool(r.get('copied'))for r in scene),retaken=sum(r['shoot']for r in scene))
        if not proxy and add:
            data['reencoded_error']=stats([r['mae']for r in add])
            data['prior_error']=stats([reference()[int(r['old_G'])-1]['mae']for r in add])
        gr=[r['grain']['retention'] for r in scene if 'grain'in r and r['emulsion']>.6]
        if gr:data['grain']=stats(gr)
        summary[s]=data
        peak=[(r['G'],round(r['delta'],4))for r in sorted(scene,key=lambda r:r['delta']or 0.,reverse=True)[:7]]
        data['strong_changes']=peak
        print(s,data['n'],round(data['encoded_error']['mean'],3),data.get('grain',{}).get('mean'),flush=True)
    save(folder/'quality.json',summary)
    return summary


def timed(path,n):
    cmd=[*VIDEO,'-readrate','1','-readrate_initial_burst','0','-i',str(path),'-map','0:v:0',
         '-map','0:a?','-fps_mode:v','passthrough','-progress','pipe:1','-f','null','-']
    start=time.monotonic()
    progress=output(cmd).decode()
    elapsed=time.monotonic()-start
    counts=[int(v)for v in re.findall(r'^frame= *(\d+)',progress,re.M)]
    assert counts[-1]==n and progress.strip().endswith('progress=end') and abs(elapsed-n/30)<2
    assert all(int(v)==0 for v in re.findall(r'(?:drop|dup)_frames=(\d+)',progress))
    return dict(sha256=sha(path),frames=counts[-1],command=cmd,seconds=elapsed,progress=progress)


def main(stage,index,mode='decode'):
    refs=before(stage)
    assert stage in ('B','C')
    folder=book(stage,index)
    info=read(folder/'stream.json')
    movie=folder/info['movie']
    assert sha(movie)==info['sha256'] and refs==info['approvals']
    rows=read(folder/'encoded.json')
    assert len(rows)==sum(LENGTHS)
    if mode=='timed':
        result=timed(movie,len(rows))
        save(folder/'realtime.json',result)
        print('実時間',result['frames'],result['seconds'])
        return
    assert mode=='decode'
    proxy=stage=='B'
    w,h=(854,480) if proxy else (1280,720)
    extracts=yuv(folder,movie,rows,w,h)
    rgb(folder,movie,rows,w,h)
    result=metrics(folder,rows,proxy)
    save(folder/'readout.json',dict(frames=sha(folder/'frames.json'),movie=sha(movie),quality=result,
         excerpts=extracts,script=sha(Path(__file__)),source=sha(folder/'stream.json')))


if __name__=='__main__':
    main(*sys.argv[1:])
