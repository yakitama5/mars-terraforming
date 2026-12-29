"""採用ファイルの技術記録。映像は各パケットと時刻を照合、AACは復号して測定。"""
from studio import *
from collections import Counter

def probe(path,*args):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json',*args,path]))

def packets(path):
    return probe(path,'-select_streams','v:0','-show_packets','-show_data_hash','sha256',
                 '-show_entries','packet=pts,dts,duration,size,data_hash')['packets']

def db(x):return round(float(20*np.log10(max(x,1e-10))),4)

def audit():
    a,b=packets(SRC),packets(DST)
    assert a==b and len(a)==len(rows)
    write(D/'video.json',dict(frames=len(b),equal=True,algorithm='SHA256',packets=b,
        input_sha256=cli.digest(SRC),output_sha256=cli.digest(DST)))
    meta=probe(DST,'-show_streams','-show_format')
    write(D/'container.json',meta)
    v,s=meta['streams']
    assert s['codec_name']=='aac' and s['sample_rate']=='48000' and s['channels']==2
    assert s['duration_ts']==N and v['duration_ts']==len(rows)*512 and v['time_base']=='1/15360'
    assert int(v['start_pts'])==int(s['start_pts'])==0
    x=np.frombuffer(ff('-i',DST,'-vn','-f','f32le','-'),'<f4').reshape(-1,2)
    assert N<=len(x)<N+1024 and np.isfinite(x).all()
    high=np.frombuffer(ff('-i',DST,'-vn','-af','aresample=192000:filter_size=64','-f','f32le','-'),'<f4')
    assert np.max(abs(high))<1
    rms=lambda y:db(np.sqrt(np.mean(y*y)))
    def window(at,d):
        return x[(at-1)*U:(at-1+d)*U]
    boundaries=[]
    for scene in range(2,8):
        f=g(scene,1)
        boundaries.append(dict(G=f,step=float(abs(np.diff(x[(f-1)*U-1:(f-1)*U+1],axis=0)).max()),
             before_db=rms(window(f-FPS,FPS)),after_db=rms(window(f,FPS))))
    cw=load(CFG)['cues']
    def signal(at):
        audio=window(at,3).mean(axis=1)
        spectral=abs(np.fft.rfft(audio*np.hanning(len(audio))))
        return dict(G=at,hz=int(np.argmax(spectral)*10),db=rms(audio))
    summary=dict(samples=N,decoded_padding=len(x)-N,pcm_sha256=cli.digest(D/'master.wav'),
        cues_sha256=cli.digest(CFG),events=len(cw),peak_db=db(np.max(abs(x))),peak4_db=db(np.max(abs(high))),
        clipped=int((abs(x)>=1).sum()),boundaries=boundaries,pre_cut_db=rms(window(A['cutoff']-30,30)),
        vacuum_db=rms(window(A['cutoff']+5,80)),beeps=[signal(f)for f in A['countdown']+[A['radio']]],
        chapter_rms=[rms(window(ff[0],len(ff))) for ff in g.frames.values()])
    # D02。FFmpeg ebur128のMは後方400ms、100msごとの末尾の通し番号を記録。
    levels=ff('-i',DST,'-vn','-af','ebur128=metadata=1,ametadata=mode=print:file=-','-f','null','-').decode()
    def metric(name):
        key='lavfi.r128.'+name+'='
        return [float(line[len(key):]) for line in levels.splitlines() if line.startswith(key)]
    moment=metric('M')
    amps=x[:N].reshape(-1,U,2)
    rms_db=10*np.log10(np.maximum((amps**2).mean((1,2)),1e-15))
    idx=int(np.argmax(moment))
    peaks=dict(amplitude_G=1+int(np.argmax(abs(amps)))//(2*U),
               rms_G=1+int(rms_db.argmax()),rms_db=float(rms_db.max()),
               moment_end_G=(idx+1)*FPS//10,moment_lufs=moment[idx],
               integrated_lufs=metric('I')[-1])
    ratios={}
    freq=np.fft.rfftfreq(U,1/R)
    for at in range(A['under'],A['chase']):
        power=np.sum(abs(np.fft.rfft(window(at,1)*np.hanning(U)[:,None],axis=0))**2,axis=1)
        ratios[str(at)]=float(power[abs(freq-2790)<1].sum()/power[freq>=480].sum())
    summary.update(peaks=peaks,whistle_2790_fraction=ratios)
    write(D/'levels.json',dict(moment_lufs=moment,frame_rms_db=rms_db.tolist()))
    assert all(A['smoke']<=v<A['cutoff'] for k,v in peaks.items() if k.endswith('_G')),peaks
    write(D/'audio.json',summary)
    print(peaks,summary['peak4_db'],summary['peak_db'],summary['pre_cut_db'],summary['vacuum_db'],ratios['931'])
    result=json.loads(subprocess.check_output([sys.executable,'-B',cli.__file__,'audit','--cache-dir',CACHE]))
    assert not result
    write(D/'audit.json',result)
    licenses={}
    for name,item in m.items():
        with wave.open(str(cli.wav_path(CACHE,item)),'rb') as w:
            assert w.getparams()[:3]==(2,2,R) and w.getnframes()/R==item['duration_sec']
        assert cli.cc0(item['license']) and not cli.problem(CACHE,item)
        parent=item.get('source_cues',[name])[0]
        root=m[parent]
        assert root['provider']=='freesound' and item['source_url']==root['source_url']
        if 'edit' in item:assert item['edit']['source_sha']==root['sha256']
        licenses[name]=dict(origin=parent,meta=root['public_metadata'],sha256=item['sha256'],license=item['license'])
    write(D/'rights.json',licenses)
    evidence=[]
    md=['# Dear Mars v5　効果音の配置と原音','',
        'Gは通し、Fは章内の1始まり。各開始サンプルは (G−1)×1600。持続時間、フェード、定位は音響演出。加工方法は [台帳](sfx_cache/sfx_manifest.json) の edit と trim_samples に記録。','',
        '|番号|G|音|秒|加工音 → 原音|時刻根拠|','|---:|---:|---|---:|---|---|']
    used=Counter()
    for i,c in enumerate(cw,1):
        k=c['cue_id']
        row=m[k]
        src=row['source_cues'][0]
        used[src]+=1
        offset=(c['frame']-1)*U
        chain=cli.filters(c,FPS,row)
        assert chain.endswith(f'adelay={offset}S:all=1')
        assert offset+round(c['duration_sec']*R)<=N
        evidence.append(dict(index=i,event=c,source=src,edit=row['edit'],trim_samples=row['trim_samples'],
                             filter=chain,start_sample=offset))
        md.append(f"|{i}|{c['frame']}|{c['label']}|{c['duration_sec']:.3f}|`{k}` → [{src}](#src-{src})|{c['basis']}|")
    md+=['','## 原音','', '使用回数0は調達済みの比較候補。全てFreesoundの高音質プレビューから取得。','',
        '|素材|回数|作品|投稿者|ライセンス|','|---|---:|---|---|---|']
    for src,root in m.items():
        if root['provider']!='freesound':continue
        info=root['public_metadata']
        md.append(f"""|<a id="src-{src}"></a>{src}|{used[src]}|[{info['title']}]({info['url']})|{info['author']}|[CC0 1.0]({root['license']})|""")
    (HERE/'cues.md').write_text('\n'.join(md)+'\n')
    write(D/'placements.json',evidence)
    print(len(m),len(used),len(set(c['cue_id']for c in cw)),len(cw))
if __name__=='__main__':
    import sys
    audit()
