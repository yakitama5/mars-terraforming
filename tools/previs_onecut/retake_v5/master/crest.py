"""股下の高音と噴流の最大音量を、提出した最初のAACと再調整後のAACで比較する。"""
from waveform import *


def momentary(movie):
    # 出力PTSは各100msブロックの先頭。Mはその末尾までの400msを評価している。
    analysis='ebur128=metadata=1,ametadata=mode=print:key=lavfi.r128.M:file=-'
    log=output([*VIDEO,'-i',movie,'-map','0:a','-vn','-af',analysis,'-f','null','-']).decode()
    values={}
    for n,pts,val in re.findall(r'frame:(\d+)\s+pts:(\d+).*\nlavfi.r128.M=([-\d.]+)',log):
        assert int(n)*4800==int(pts)
        last=(int(n)+1)*3
        if 12<=last<=sum(LENGTHS):
            values[last]=float(val)
    assert list(values)==list(range(12,sum(LENGTHS)+1,3))
    return values


def relative_energy(y):
    assert y.shape==(UNIT,2)
    fft=np.fft.rfft(y*np.hanning(UNIT)[:,None],axis=0)
    energy=np.square(abs(fft)).sum(axis=1)
    hz=np.fft.rfftfreq(UNIT,1/RATE)
    high=energy[hz>=480].sum()
    assert high>0
    band=energy[(hz>=2700)&(hz<=2880)].sum()
    return 100*float(band/high)


def crest(values,lo,hi):
    g=max((f for f in values if lo<=f<=hi),key=values.get)
    return dict(G=g,level=values[g])


def measures(movie,anchors):
    x=np.frombuffer(output([*VIDEO,'-i',movie,'-map','0:a','-vn','-f','f32le','-']),dtype='<f4').reshape(-1,2)
    assert len(x)==N
    amp,peak,_=points(x)
    g0,g1=anchors['under'],anchors['chase']
    air={g:relative_energy(interior(x,g,g)) for g in range(g0,g1+1)}
    meters={'dbfs':dict(enumerate(peak.astype(float).tolist(),1)),
            'rms':dict(enumerate(amp.astype(float).tolist(),1)), 'lufs':momentary(movie)}
    zones={'whole':(1,sum(LENGTHS)),'prior':(anchors['ignition'],anchors['smoke']-1),
           'engulfed':(anchors['smoke'],anchors['cutoff']-1)}
    highest={s:{k:crest(series,lo,hi) for k,series in meters.items()} for s,(lo,hi) in zones.items()}
    levels={k:{f:v for f,v in vals.items() if anchors['ignition']<=f<anchors['cutoff']}
            for k,vals in meters.items()}
    return dict(sha256=sha(movie),maxima=highest,window=levels,wind=air,focus=crest(air,929,933))


def plot(dest,prior,now,anchors):
    def both(series):
        return {label:list(series(data).values()) for label,data in [('初回',prior),('再調整',now)]}
    curves(dest/'wind.png','前脚の通過    高い笛のような音',list(now['wind']),
           [('高域に占める割合  %',both(lambda d:d['wind']))],
           [anchors['under'],920,926,929,931,933,936,940,946,952,anchors['chase']],
           '通しG1コマごとにハン窓を適用。両チャンネルの480Hz以上の電力のうち、2,700〜2,880Hzに含まれる割合。')
    times=list(now['window']['dbfs'])
    def combine(metric):
        return both(lambda d:d['window'][metric])
    line=combine('lufs')
    for name,data in line.items():
        line[name]=np.interp(times,list(now['window']['lufs']),data)
    curves(dest/'dynamics.png','点火から煙幕    音の頂点',times,
           [('瞬間ラウドネス  LUFS',line),('ピーク  dBFS',combine('dbfs')),('実効値  dBFS',combine('rms'))],
           [anchors['ignition'],anchors['liftoff'],2100,2115,2130,2145,2160,anchors['smoke'],2184,2196],
           '通しG。2,172から煙幕。瞬間ラウドネスは400ms窓の最終コマに対応し100msごとの実測点を結ぶ。下2段は1コマごとの復号値。')


def revisions(first,wd):
    from plates import intervals
    old,new=[read(path/'input/audio_cues_v5.json')['cues'] for path in (first,wd)]
    edits=[]
    for i,(a,b) in enumerate(zip(old,new,strict=True),1):
        assert (a['frame'],a['label'])==(b['frame'],b['label'])
        if a!=b:
            changes={k:[a.get(k),b.get(k)]for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)}
            edits.append(dict(number=i,G=b['frame'],name=b['label'],fields=changes))
    previous,current=[np.frombuffer(output([*VIDEO,'-i',d/'studio/master.wav','-f','f32le','-']),
                         dtype='<f4').reshape(sum(LENGTHS),UNIT,2) for d in (first,wd)]
    changed=np.any(previous!=current,axis=(1,2))
    return dict(cues=edits,pcm=intervals((np.flatnonzero(changed)+1).tolist()),
                identical_pcm_frames=int((~changed).sum()))


def compare(index):
    before('D')
    wd=book('D',index)
    first=book('D','01')
    anchors=read(first/'studio/anchors.json')
    prior=measures(first/SOUND.name,anchors)
    assert prior['sha256']==read(first/'masters.json')['sfx']['sha256']
    print('初回',prior['maxima'],prior['focus'],flush=True)
    if index=='01':return
    assert not (wd/'submission.json').exists()
    dest=wd/'sound'
    current=read(wd/'studio/anchors.json')
    for key in ('under','chase','ignition','liftoff','smoke','cutoff'):
        assert anchors[key]==current[key],key
    test=measures(wd/SOUND.name,current)
    assert test['sha256']==read(wd/'masters.json')['sfx']['sha256']
    print('再調整',test['maxima'],test['focus'],flush=True)
    plot(dest,prior,test,current)
    save(dest/'crest.json',dict(original=prior,revised=test,changes=revisions(first,wd),code=sha(Path(__file__))))
    assert test['focus']['level']<prior['focus']['level']
    for meter in ('dbfs','lufs'):
        best=test['maxima']['whole'][meter]['G']
        assert current['smoke']<=best<current['cutoff']


if __name__=='__main__':compare(sys.argv[1])
