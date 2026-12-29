"""各キューを個別に復元して立ち上がり、切り口、原典、最終ミックスへの寄与を確認。"""
from urllib.parse import urlparse
from alignment import *
from room import recordings,TITLES


def sources(info):
    checked={}
    for k,m in info.items():
        assert m['cue_id']==k and not sfx_cli.problem(MANIFEST.parent,m)
        path=sfx_cli.wav_path(MANIFEST.parent,m)
        stream,=probe(path,'-show_streams')['streams']
        n=Fraction(stream['time_base'])*stream['duration_ts']*RATE
        assert n.denominator==1 and n>0 and stream['channels']==2 and stream['sample_rate']==str(RATE)
        assert stream['codec_name'].startswith('pcm_') and abs(n/RATE-m['duration_sec'])<.001
        roots=recordings(k,info)
        assert roots
        cc0=sfx_cli.cc0(m.get('license'))
        if not m.get('source_cues') and m['provider']=='freesound':
            assert cc0 and m['commercial_ok'] and not m['commercial_review_required']
            meta=m['public_metadata']
            assert meta['url']==m['source_url'] and meta['license_url']==m['license']
            url=urlparse(meta['url'])
            assert url.hostname=='freesound.org' and url.path==f"/people/{meta['author']}/sounds/{meta['sound_id']}/"
            preview=urlparse(meta['preview_url'])
            assert preview.hostname=='cdn.freesound.org'
            assert re.fullmatch(fr"/previews/\d+/{meta['sound_id']}_\d+-hq\.mp3",preview.path)
        checked[k]=dict(samples=int(n),roots=roots,sha256=m['sha256'],cc0=cc0,provider=m['provider'])
    return checked


def layer(cue,m):
    """sfx-pipelineの指定を1音ずつ再生。無音の先頭だけ別の計算で足す。"""
    args=['-stream_loop','-1']if cue.get('loop')else []
    source=sfx_cli.wav_path(MANIFEST.parent,m)
    chain,delay=sfx_cli.filters(cue,FPS,m).rsplit(',',1)
    start=UNIT*(cue['frame']-1)
    assert delay==f'adelay={start}S:all=1' and 'start_sec'not in cue
    cmd=[*VIDEO,*args,'-i',str(source),'-vn','-af','aformat=sample_fmts=fltp,'+chain,
         '-ar',str(RATE),'-ac','2','-f','f32le','-']
    data=output(cmd)
    pcm=np.frombuffer(data,dtype='<f4').reshape(-1,2)[:N-start]
    assert len(pcm)>0 and np.isfinite(pcm).all()
    return start,pcm,chain


def mass(pcm):
    """5ms窓のレベルと前後端。フェードを含み、開始コマを動かすためには使わない。"""
    stride=RATE//200
    edge=len(pcm)
    padded=np.pad(pcm,((0,(-edge)%stride),(0,0)))
    energy=rms(padded.reshape(-1,stride,2),axis=(1,2))
    strongest=float(energy.max())
    assert strongest>0.
    onset=int(np.flatnonzero(energy>=strongest*10**(-30/20))[0])
    peak_bin=int(energy.argmax())
    return dict(peak_db=float(db(abs(pcm).max())),rms_db=float(db(rms(pcm))),
           first_sample=float(abs(pcm[0]).max()),last_sample=float(abs(pcm[-1]).max()),
           rise_ms=5*onset,loudest_ms=5*peak_bin,window_peak_db=float(db(strongest)))


def compare_signals(mixed,pcm):
    m=np.asarray(mixed,dtype='d')
    ref=np.asarray(pcm,dtype='d')
    assert m.shape==ref.shape and m.shape[1]==2
    power=np.sum(m*m)
    assert power>0
    gain=np.sum(m*ref)/power
    residual=ref-m*gain
    peak=float(abs(residual).max())
    return dict(gain=float(gain),residual_peak=peak,residual_rms=float(rms(residual)),
                residual_dbfs=float(db(rms(residual))),summed_peak_db=float(db(abs(m).max())))


def measure_loudness():
    # ffmpeg の EBU R128 メーター。納品動画と同一のAACを読み、音量調整は行わない。
    cmd=[FF,'-nostdin','-hide_banner','-xerror','-nostats','-i',str(SOUND),'-map','0:a:0',
         '-vn','-af','ebur128=peak=true:framelog=verbose','-f','null','-']
    log=subprocess.run(cmd,check=True,stderr=subprocess.PIPE,text=True).stderr.split('Summary:')[-1]
    def value(key):return float(re.search(key+r':\s+(-?[\d.]+)\s',log)[1])
    return dict(integrated_lufs=value('I'),range_lu=value('LRA'),true_peak_dbtp=value('Peak'),
                command=cmd,summary=log.strip())


def timelines(out,measurements,codes):
    """効果音が重なるところを、1キュー1行の時刻表と本編の復号像で追う。"""
    wd=book('C',pass_record('C').stem[1:])
    images=read(wd/'frames.json')
    levels=read(out/'per_frame.json')
    anchors=contact_times()
    catalog={}
    for s,(start,end)in enumerate(zip(OFFSETS,OFFSETS[1:]),1):
        div=[start,end]
        if s==2:
            splits=[grass.STRIKE,grass.output(grass.TPS),grass.output(grass.DRAW),grass.output(grass.SWING)]
            div=[start,*[global_frame(2,f)-1 for f in splits],end]
        for part,(a,b)in enumerate(zip(div,div[1:]),1):
            chunk=[m for m in measurements if m['start']<b*UNIT and m['start']+m['length']>a*UNIT]
            left=556
            width=1296
            step=37
            top=421
            right=left+width
            page=Image.new('RGB',(right+34,top+step*len(chunk)+74),BG)
            draw=ImageDraw.Draw(page)
            label=lambda x,y,txt,sz=19,c=WHITE,anc='lm':draw.text((x,y),txt,font=font(sz),fill=c,anchor=anc)
            label(34,43,f'{s:02}    {TITLES[s-1]}',29)
            label(34,90,f'G{a+1:04} – {b:04}     {timecode(a+1)}  →  {timecode(b)}',22,ACCENT)
            label(34,133,'映像と効果音の位置',21)
            label(34,171,'表の dBFS は各音を単独再生した最大値。',17,GREY)
            label(34,200,'前の区間から続く音は行頭に矢印。',17,GREY)
            label(34,257,'AAC 復号後の音量   dBFS',21)
            label(34,296,'ピーク',18,ACCENT)
            label(148,296,'実効値',18,COLORS[1])
            tick=lambda k:left+round((k-a)*width/(b-a))
            for j in range(9):
                f=a+1+int((j+.5)*(b-a)/9)
                img=picture(wd/f'decoded/{f:04}.png')
                assert digest(img[:,:,::-1].tobytes())==images[f-1]['rgb_sha256']
                tile=cv2.cvtColor(fit(img,144),cv2.COLOR_BGR2RGB)
                page.paste(Image.fromarray(tile),(left+144*j,30))
                label(left+144*j+72,132,f'G{f}',16,GREY,'mm')
            scale=lambda k:171-max(-96.,min(0.,k))*1.625
            for v in range(-96,1,24):
                y=scale(v)
                draw.line((left,y,right,y),fill='#273447')
                label(left-12,y,str(v),15,GREY,'rm')
            for name,colour in [('peak',ACCENT),('rms',COLORS[1])]:
                values=[(tick(k+.5),scale(levels[name][k]))for k in range(a,b)]
                draw.line(values,fill=colour,width=2,joint='curve')
            for col,name in [(32,'No.'),(112,'G'),(198,'音の役割')]:label(col,383,name,17,GREY)
            label(left-42,383,'dBFS',16,GREY,'rm')
            for j,m in enumerate(chunk):
                if j%2==0:draw.rectangle((20,top+j*step-3,right,top+(j+1)*step-4),fill='#141f2b')
            for g in np.linspace(a,b-1,9).round().astype(int):
                x=tick(g)
                draw.line((x,top-13,x,top+step*len(chunk)),fill='#2e3b4b')
                label(x,383,str(g+1),16,GREY,'mm')
            for j,m in enumerate(chunk):
                row=top+j*step+step//2-3
                cue=codes[m['n']-1]
                colour=ACCENT if m['G']in anchors.values() else COLORS[1]
                label(32,row,('→'if m['start']<a*UNIT else '')+f"{m['n']:02}",16,colour)
                label(112,row,str(m['G']),17)
                desc=cue['label']
                size=next(z for z in range(18,9,-1)if draw.textlength(desc,font=font(z))<=258)
                label(198,row,desc,size)
                label(left-42,row,f"{m['peak_db']:.1f}",16,GREY,'rm')
                x=max(left,tick(m['start']/UNIT))
                z=min(right,tick((m['start']+m['length'])/UNIT))
                draw.line((x,row,max(x+1,z),row),fill=colour,width=7)
                if m['start']>=a*UNIT:draw.line((x,row-10,x,row+10),fill=WHITE,width=2)
            label(34,page.height-38,'横軸は通し番号。棒は音を置いた区間。橙は前脚の衝撃・投擲・立体化・旗の接地・通信の各開始点。',17,GREY)
            dest=out/f'timeline/{s:02}-{part}.png'
            dest.parent.mkdir(parents=True,exist_ok=True)
            page.save(dest,compress_level=4)
            catalog[dest.name]=dict(start=a+1,end=b,rows=[r['n']for r in chunk],sha256=sha(dest))
    assert {i for sheet in catalog.values()for i in sheet['rows']}==set(range(1,len(codes)+1))
    return catalog


def verify_layers(index):
    before('D')
    folder=book('D',index)
    dest=folder/'sound'
    waves=read(dest/'meter.json')
    metadata=read(MANIFEST)
    detected=sources(metadata)
    data=read(CUETABLE)
    codes=data['cues']
    raw=folder/'studio/master.wav'
    assert waves['cues']==sha(CUETABLE) and waves['sha256']==sha(SOUND)
    cli=[sys.executable,'-B',sfx_cli.__file__,'audit','--cache-dir',str(MANIFEST.parent)]
    result=json.loads(output(cli))
    save(dest/'audit.json',result)
    verified=[]
    summed=np.zeros((N,2),np.float64)
    used=set()
    for idx,(cue,mark) in enumerate(zip(codes,waves['placements'],strict=True),1):
        name=cue['cue_id']
        used.update(detected[name]['roots'])
        start,pcm,filtering=layer(cue,metadata[name])
        assert mark['first']==start and mark['id']==name and abs(mark['length']-len(pcm))<=1
        summed[start:start+len(pcm)]+=pcm
        verified.append(dict(n=idx,key=name,G=cue['frame'],start=start,length=len(pcm),
                   filter=filtering,origins=detected[name]['roots'],**mass(pcm)))
    pcm=np.frombuffer(output([*VIDEO,'-i',str(raw),'-map','0:a:0','-f','f32le','-']),dtype='<f4').reshape(-1,2)
    match=compare_signals(summed,pcm)
    loud=measure_loudness()
    assert loud['true_peak_dbtp']<0
    sheets=timelines(dest,verified,codes)
    save(dest/'stems.json',dict(version=sha(Path(__file__)),cues=sha(CUETABLE),manifest=sha(MANIFEST),
        ffmpeg=sha(FF),cli=sha(sfx_cli.__file__),audit=cli,issues=result,files=detected,used=sorted(used),
        measurements=verified,pcm=sha(raw),movie=sha(SOUND),sum_check=match,ebu=loud,timelines=sheets))
    print('音素材',len(detected),'使用原音',len(used),'個別検査',len(verified),'監査',len(result),flush=True)
    print('全音再構成',match,'LUFS',loud['integrated_lufs'],'LRA',loud['range_lu'],'dBTP',loud['true_peak_dbtp'])


if __name__=='__main__':verify_layers(sys.argv[1])
