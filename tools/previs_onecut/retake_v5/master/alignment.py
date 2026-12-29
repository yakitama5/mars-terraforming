"""配置の整数サンプルと、非圧縮マスターから最終 AAC までの時間ずれを別々に確認する。"""
from waveform import *
sys.path.insert(0,str(BASE.parents[1]/'.agents/skills/sfx-pipeline/scripts'))
import sfx_cli


def match(signal,decoded,start,stop,span=UNIT*2):
    """両チャンネルの積和を時間領域で正規化。正値はAACが基準より遅い。"""
    source=np.asarray(signal[start:stop],dtype=np.float64)
    a,b=start-span,stop+span
    window=np.pad(decoded[max(0,a):min(len(decoded),b)],((max(0,-a),max(0,b-len(decoded))),(0,0)))
    window=np.asarray(window,dtype=np.float64)
    n=len(source)
    assert source.shape==(n,2) and window.shape==(n+span*2,2)
    total=float(np.sum(source*source))
    if total<2*n*1.e-12:
        return dict(quiet=True,first=start,last=stop-1)
    size=1<<(n+len(window)-1).bit_length()
    a=np.fft.rfft(source[::-1],size,axis=0)
    b=np.fft.rfft(window,size,axis=0)
    product=np.fft.irfft((a*b).sum(1),size)[n-1:len(window)]
    squares=np.r_[0.,np.cumsum((window*window).sum(1))]
    den=np.sqrt(total*np.maximum(0.,squares[n:]-squares[:-n]))
    similarity=product/np.maximum(den,1.e-20)
    best=int(np.argmax(similarity))
    return dict(quiet=False,first=start,last=stop-1,lag=best-span,center=float(similarity[span]),
                peak=float(similarity[best]),at_frame_shift=[float(similarity[span+d])for d in [-UNIT,UNIT]])


def placements(cues,manifest):
    rows=[]
    assert cues['fps']==FPS and sfx_cli.RATE==RATE
    for i,cue in enumerate(cues['cues'],1):
        key=cue['cue_id']
        entry=manifest[key]
        spec=sfx_cli.filters(cue,FPS,entry).split(',')
        expected=(cue['frame']-1)*UNIT
        assert spec[-1]==f'adelay={expected}S:all=1',(key,spec[-1])
        row=dict(cue=i,key=key,G=cue['frame'],sample=expected,delay=spec[-1])
        rows.append(row)
    return rows


def verify(index):
    before('D')
    folder=book('D',index)
    reference=folder/'studio/master.wav'
    meter=read(folder/'sound/meter.json')
    assert meter['sha256']==sha(SOUND) and meter['cues']==sha(CUETABLE)
    stream=probe(reference,'-show_streams')['streams'][0]
    assert stream['codec_name'].startswith('pcm_') and stream['sample_rate']=='48000'and stream['channels']==2
    source=output([*VIDEO,'-i',reference,'-map','0:a:0','-f','f32le','-'])
    pcm=np.frombuffer(source,dtype='<f4').reshape(-1,2)
    assert len(pcm)==N and np.isfinite(pcm).all()
    audio=capture()[:N]
    place=placements(read(CUETABLE),read(MANIFEST))
    offsets=sorted(set([*range(1,len(pcm)//UNIT+1,FPS),*[x['G']for x in place],*[x+1 for x in OFFSETS[1:-1]]]))
    points=[]
    for g in offsets:
        frame=(g-1)*UNIT
        hit=match(pcm,audio,max(0,frame-3*UNIT),min(N,frame+9*UNIT))
        points.append(dict(G=g,**hit))
    audible=[r for r in points if not r['quiet']]
    summary=dict(checks=len(points),measured=len(audible),max_abs_lag_samples=max(abs(r['lag'])for r in audible),
                 min_correlation=min(r['center']for r in audible),
                 min_advantage_vs_adjacent=min(r['center']-max(r['at_frame_shift'])for r in audible))
    notes=dict(wav=sha(reference),mp4=sha(SOUND),samples=N,algorithm=sha(Path(__file__)),
        cli=sha(sfx_cli.__file__),overlaps='比較は各キュー前後の全レイヤーの和。個々の立ち上がりは素材と切り出し記録で別途確認。')
    save(folder/'sound/alignment.json',dict(**notes,**summary,placements=place,sections=points))
    print('AAC 時間軸',summary)
    assert summary['max_abs_lag_samples']<UNIT and summary['min_advantage_vs_adjacent']>0


if __name__=='__main__':verify(sys.argv[1])
