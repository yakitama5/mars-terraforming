"""試聴AACの帯域、音量、位置、映像パケットを検査。"""
from studio import OUT,HERE,CACHE,STEPS,R,U,write,ff,cli
import json
import subprocess
import wave
import numpy as np


def probe(path,*args):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json',*args,path]))


def packets(path):
    return probe(path,'-select_streams','v:0','-show_packets','-show_data_hash','sha256',
                 '-show_entries','packet=pts,dts,duration,size,data_hash')['packets']


def db(x):
    return round(float(20*np.log10(max(x,1e-10))),3)


def levels(y):
    fft = np.fft.rfft(y,axis=0)
    power = np.mean(abs(fft)**2,axis=1)*2/len(y)**2
    freq = np.fft.rfftfreq(len(y),1/R)
    def band(lo,hi):
        return db(np.sqrt(power[(freq>=lo)&(freq<hi)].sum()))
    return dict(rms=db(np.sqrt(np.mean(y*y))),peak=db(abs(y).max()),
                dominant_hz=round(float(freq[power.argmax()]),2),
                sub_20_80=band(20,80),body_80_400=band(80,400),high_2000_16000=band(2000,16000))


def verify(s,src,dst,mix):
    n = s.n
    if src:
        a,b = packets(src), packets(dst)
        assert a==b and len(a)==n//U
        write(OUT/'video.json',dict(equal=True,frames=len(a),input_sha256=cli.digest(src),
                                    output_sha256=cli.digest(dst),packets=b))
    streams = probe(dst,'-show_streams')['streams']
    audio = next(t for t in streams if t['codec_type']=='audio')
    assert audio['codec_name']=='aac' and audio['sample_rate']=='48000' and audio['channels']==2
    assert audio['start_pts']==0 and audio['duration_ts']==n, audio
    x = np.frombuffer(ff('-i',dst,'-vn','-f','f32le','-'),'<f4').reshape(-1,2)
    assert n<=len(x)<n+1024 and np.isfinite(x).all()
    high = np.frombuffer(ff('-i',dst,'-vn','-af','aresample=192000:filter_size=64','-f','f32le','-'),'<f4')
    assert np.max(abs(high))<1
    print('4x peak',db(abs(high).max()))
    def window(g,d):
        return x[(g-1)*U:(g-1+d)*U]
    moon = s.starts[5]
    steps = []
    for f in STEPS:
        g = f+360
        y = window(g,4)
        steps.append(dict(F=f,G=g,peak_ms=round(int(np.argmax(abs(y)))//2/48,2),
                          before=levels(window(g-4,4)),after=levels(y)))
    fade = [dict(G=g,**levels(window(g,5))) for g in range(moon-50,moon+10,5)]
    launch = [dict(G=g,**levels(window(g,10))) for g in range(2077,moon-45,10)]
    points = sorted(set([c['frame'] for c in s.cues]+s.starts[:-1]+[p['G'] for p in fade]))
    lags = {}
    for g in points:
        a = (g-1)*U
        pcm = mix[a:a+10*U].mean(axis=1,dtype=np.float64)
        dec = x[a:a+10*U].mean(axis=1,dtype=np.float64)
        corr = np.correlate(dec,pcm[64:-64],mode='valid')
        energy = np.r_[0,np.cumsum(dec**2)]
        width = len(pcm)-128
        norm = np.sqrt(energy[width:]-energy[:-width])
        lags[g] = int(np.argmax(corr/norm))-64
    metrics = ff('-i',dst,'-vn','-af','ebur128=metadata=1,ametadata=mode=print:file=-','-f','null','-').decode()
    def metric(name):
        key = 'lavfi.r128.'+name+'='
        return [float(line[len(key):]) for line in metrics.splitlines() if line.startswith(key)]
    moment = metric('M')
    report = dict(sha256=cli.digest(dst),pcm_sha256=cli.digest(OUT/'master.wav'),
                  events=len(s.cues),samples=n,padding=len(x)-n,clipped=int((abs(x)>=1).sum()),
                  peak4_db=db(np.max(abs(high))),peak_db=db(abs(x).max()),peak_G=int(abs(x).argmax())//(2*U)+1,
                  lufs=metric('I')[-1],moment_lufs=max(moment),moment_end_G=(int(np.argmax(moment))+1)*3,
                  steps=steps,launch=launch,fade=fade,vacuum=levels(window(moon+5,80)),lags=lags,
                  chapter=[levels(window(g,d)) for g,d in zip(s.starts,s.lengths)])
    write(OUT/'audio.json',report)
    print('lag',set(lags.values()),'LUFS',report['lufs'])
    assert all(p['peak_ms']<1000/30 for p in steps)
    assert all(a['after']['rms']<b['after']['rms'] for a,b in zip(steps,steps[1:]))
    assert steps[-1]['after']['dominant_hz']<70
    assert fade[4]['high_2000_16000']-fade[0]['high_2000_16000'] < fade[4]['sub_20_80']-fade[0]['sub_20_80']
    assert max(abs(t) for t in lags.values())<=1


def ledger(s):
    origins = {}
    cues = ['# Dear Mars v6　音響キューと原音','',
            'G は通し、F は章内の1始まり。開始サンプルは (G−1)×1600。試聴版の時間は [イベント表](audio_cues_v6.json)、素材の加工条件は [キャッシュ台帳](../../assets/v6_retake_assets/sound/sfx_cache/sfx_manifest.json) を参照。','',
            '| G | 根拠 | 効果 | 秒 | 原音 |','|---:|---|---|---:|---|']
    for c in s.cues:
        row = s.rows[c['cue_id']]
        src = row['source_cues'][0]
        root = s.rows[src]
        assert root['provider']=='freesound' and cli.cc0(row['license']) and cli.cc0(root['license'])
        assert row['edit']['source_sha']==root['sha256'] and row['source_url']==root['source_url']
        origins.setdefault(src,dict(count=0,metadata=root['public_metadata'],license=root['license'],sha256=root['sha256']))
        origins[src]['count'] += 1
        cues.append(f"| {c['frame']} | {c['basis']} | {c['label']} | {c['duration_sec']:.3f} | [{src}](#src-{src}) |")
    cues.extend(['','## Freesound 原音','','v5で確認したCC0高音質プレビュー。使用した録音のみ記載。','',
                 '| ID | 件数 | 録音 | 投稿者 | 利用条件 |','|---|---:|---|---|---|'])
    for src,item in sorted(origins.items()):
        info = item['metadata']
        cues.append(f"""| <a id="src-{src}"></a>{src} | {item['count']} | [{info['title']}]({info['url']}) | {info['author']} | [CC0 1.0]({item['license']}) |""")
    for row in s.rows.values():
        with wave.open(str(cli.wav_path(CACHE,row)),'rb') as w:
            assert w.getparams()[:3]==(2,2,R) and w.getnframes()==round(row['duration_sec']*R)
    write(OUT/'rights.json',origins)
    (HERE/'cues.md').write_text('\n'.join(cues)+'\n')
