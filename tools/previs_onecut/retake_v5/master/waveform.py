"""試写する AAC 自体の音量、左右、帯域、境界とイベントの位置を検査。"""
from panels import *
from readout import *
import wave

RATE=48000
UNIT=RATE//FPS
TICKS=np.array(OFFSETS)
N=UNIT*sum(LENGTHS)
CUETABLE=SRC/'audio/audio_cues_v5.json'
MANIFEST=SRC/'audio/sfx_cache/sfx_manifest.json'


def db(value):
    return 20*np.log10(np.maximum(1.e-7,value))


def rms(pcm,axis=None):
    return np.sqrt(np.mean(np.square(pcm),axis=axis))


def capture(oversample=1):
    cmd=[*VIDEO,'-i',str(SOUND),'-map','0:a:0','-vn','-af',f'aresample={RATE*oversample}:filter_size=64',
         '-ar',str(RATE*oversample),'-ac','2','-f','f32le','-']
    raw=output(cmd)
    pcm=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    assert N*oversample<=len(pcm)<(N+1024)*oversample and np.isfinite(pcm).all()
    return pcm


def interior(pcm,a,b):
    assert 1<=a<=b<=sum(LENGTHS)
    return pcm[UNIT*(a-1):UNIT*b]


def points(pcm):
    frame=pcm.reshape(-1,UNIT,2)
    peak=np.max(abs(frame),axis=(1,2))
    channels=db(rms(frame,axis=1))
    amp=db(rms(frame,axis=(1,2)))
    return amp,db(peak),channels


def spectrum(pcm,frequency=48_000):
    bins=4096
    win=np.hanning(bins).astype(np.float32)
    whole=np.pad(pcm,((bins//2-UNIT//2,)*2,(0,0)))
    bands=np.fft.rfftfreq(bins,1/frequency)
    # 両チャンネルの電力を合算する。逆相のステレオ成分を消さない。
    result=[]
    for start in range(0,len(pcm),UNIT*120):
        segment=whole[start:start+UNIT*120+bins-UNIT]
        frame=np.lib.stride_tricks.sliding_window_view(segment,bins,axis=0)[::UNIT]
        power=np.abs(np.fft.rfft(frame*win,axis=-1))**2
        result.append(power.mean(1)/(win**2).sum()/bins*2)
    energy=np.vstack(result)
    assert len(energy)==sum(LENGTHS)
    def bandpower(low,high):
        return db(np.sqrt(energy[:,(bands>=low)&(bands<high)].sum(axis=1)))
    return bandpower(24,140),bandpower(140,1400),bandpower(1400,14000)


def inspect_region(pcm):
    magnitude=abs(pcm)
    slope=np.abs(np.diff(pcm,axis=0))
    h=int(np.argmax(slope.max(1)))+1
    return dict(db_peak=float(db(magnitude.max())),db_rms=float(db(rms(pcm))),
        max_step=float(slope.max()),max_step_sample=h,
        same_samples=int(np.all(slope==0,axis=1).sum()),
        clipped=int((magnitude>=1).sum()),channels_db=db(rms(pcm,axis=0)).tolist())


def write_clip(path,p):
    with wave.open(str(path),'wb')as out:
        out.setparams((2,2,RATE,0,'NONE','not compressed'))
        out.writeframes(np.rint(p*32767).clip(-32768,32767).astype('<i2').tobytes())


def contact_times():
    rows=read(MASTER/'frames.json')
    body=VAULT/'scene06'/f'native{S6}'
    contact=read(body/'contact.json')
    pole=round(contact['first_contact'])
    assert pole==contact['first_frame']
    actual=BASE/rows[global_frame(6,pole)-1]['capture']
    assert contact==read(actual.parents[1]/'contact.json')
    movement=VAULT/'scene06'/f'biomechanics{S6}'/'data.json'
    seat=[r for r in read(movement) if r.get('seat')]
    peak=max(r['seat']['pressure_mm']for r in seat)
    finger=min(r['t']for r in seat if r['seat']['pressure_mm']==peak)
    assert Path(rows[global_frame(6,round(finger))-1]['capture']).parents[1].name==body.name
    fore=read(VAULT/'scene02'/FULL2/'foot.json')['sole']
    assert fore['frame']==grass.STRIKE
    return dict(impact=global_frame(6,pole),radio=global_frame(6,round(finger)),
       strike=global_frame(2,int(fore['frame'])),release=global_frame(2,grass.output(grass.RELEASE)),
       wire=global_frame(4,plan.WIRE))


def audit(index):
    approval=before('D')
    path=book('D',index)
    directory=path/'sound'
    directory.mkdir(exist_ok=True,parents=True)
    cue=read(CUETABLE)
    assert cue['fps']==30 and cue['cues']
    assert (CUETABLE.parent/cue['video_path']).resolve()==SILENT
    assert (CUETABLE.parent/cue['output_path']).resolve()==SOUND
    manifest=read(MANIFEST)
    marks=[]
    for i,r in enumerate(cue['cues'],1):
        g=r.get('frame')
        assert isinstance(g,int) and 1<=g<=sum(LENGTHS) and 'start_sec'not in r
        s=int(np.searchsorted(TICKS,g))
        assert global_frame(s,g-OFFSETS[s-1])==g
        m=manifest[r['cue_id']]
        duration=r.get('duration_sec',m['duration_sec'])
        if not r.get('loop'):duration=min(duration,m['duration_sec'])
        first=(g-1)*UNIT
        count=min(N-first,round(duration*RATE))
        assert count>0
        marks.append(dict(i=i,G=g,frame=g-OFFSETS[s-1],scene=s,first=first,end=first+count,
               length=count,id=r['cue_id'],label=r.get('label')or r.get('name')or r['cue_id']))
    assert {r['scene']for r in marks}==set(range(1,8))
    audio=capture()
    padding=len(audio)-N
    pcm=audio[:N]
    oversampled=capture(4)
    high=float(np.abs(oversampled).max())
    peak_db=float(db(high))
    del oversampled
    assert high<1.
    measured=inspect_region(pcm)
    assert measured['clipped']==0
    amp,peak,channels=points(pcm)
    lo,mid,hi=spectrum(pcm)
    t=np.arange(1,len(amp)+1)
    assert len(t)==sum(LENGTHS)
    event_frames=sorted(set(r['G'] for r in marks))
    timepoints=contact_times()
    timing={key:[r for r in marks if r['G']==g] for key,g in timepoints.items()}
    views=[('all','全7章',1,len(t)),('launch','発射から減衰まで',OFFSETS[4]-50,OFFSETS[5]+65),
           ('landing','無響の月面',OFFSETS[5]-5,OFFSETS[6]+25)]
    for name,label,a,b in views:
        sl=slice(a-1,b)
        markers=list(TICKS[1:-1]+1)if name=='all'else [a,b]
        for k in event_frames:
            if name!='all'and a<k<b and min(abs(k-z)for z in markers)>(b-a)/22:markers.append(k)
        curves(directory/f'{name}.png',f'効果音版   {label}   AAC 復号信号',t[sl],
            [('音量  dBFS',{'ピーク':peak[sl],'実効値':amp[sl]}),
             ('帯域別の実効値  dBFS',{'24〜140 Hz':lo[sl],'140〜1400 Hz':mid[sl],'1.4〜14 kHz':hi[sl]}),
             ('ステレオ  dBFS',{'左':channels[sl,0],'右':channels[sl,1]})],sorted(markers),
            '横軸は通し番号 G。音量は1コマごとに1600サンプル、帯域は中央時刻を中心とした4096点のハン窓。')
    edges=[]
    for j,e in enumerate(OFFSETS[1:-1],1):
        pos=e*UNIT
        local=pcm[pos-RATE:pos+RATE]
        steps=np.abs(np.diff(local,axis=0)).max(1)
        transition=float(np.max(abs(pcm[pos]-pcm[pos-1])))
        edges.append(dict(seam=f'{j}{j+1}',G=e+1,sample=pos,
            jump=transition,pct=float((steps<=transition).mean()),max_2sec=float(steps.max()),
            before=inspect_region(pcm[pos-UNIT:pos]),after=inspect_region(pcm[pos:pos+UNIT])))
        excerpt=pcm[pos-2*RATE:pos+2*RATE]
        write_clip(directory/f'{j}{j+1}.wav',excerpt)
    windows={'pre_cut':(OFFSETS[5]-29,OFFSETS[5]),
             'vacuum':(OFFSETS[5]+5,OFFSETS[5]+85),'foot':(timepoints['strike'],timepoints['strike']+8),
             'pole':(timepoints['impact'],timepoints['impact']+10),'radio':(timepoints['radio'],timepoints['radio']+10)}
    regions={}
    for name,(a,b) in windows.items():
        region=interior(pcm,a,b)
        regions[name]=dict(first=a,last=b,**inspect_region(region),
            bands=[float(db(rms(10**(q[a-1:b]/20))))for q in [lo,mid,hi]])
    contrast=regions['pre_cut']['db_rms']-regions['vacuum']['db_rms']
    summary=dict(sha256=sha(SOUND),script=sha(Path(__file__)),gates=approval,cues=sha(CUETABLE),
         sample_rate=RATE,samples=N,padding=padding,decoded=measured,oversampled_db_4x=peak_db,seams=edges,
         windows=regions,contrast_db=contrast,coincidences=timing,placements=marks,clock=OFFSETS,
         chapters=[inspect_region(interior(pcm,a+1,b))for a,b in zip(OFFSETS,OFFSETS[1:])])
    save(directory/'meter.json',summary)
    save(directory/'per_frame.json',dict(g=t.tolist(),rms=amp.tolist(),peak=peak.tolist(),
         bands=[a.tolist()for a in [lo,mid,hi]],stereo=channels.tolist()))
    print('出力計測',len(marks),padding,round(peak_db,2),round(contrast,2))
    return summary


if __name__=='__main__':audit(*sys.argv[1:])
