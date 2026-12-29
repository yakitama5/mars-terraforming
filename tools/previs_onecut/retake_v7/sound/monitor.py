"""試写用の発話・発射・月面キュー、帯域、標本単位の検査を同じ復号から作る。"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mix import decode, db, rms, cli, write, WORK, CACHE, TAKE
from clock7 import BASE, OLD, OUT, RATE, EVENTS, N, CALLS, WORDS, sample

R = RATE


def read(file):
    return json.loads(file.read_text())


def rights(placed):
    sources = Counter(i['source'] for i in placed)
    catalogue = read(OLD/'rescore/rights.json')
    lines = ['Dear Mars　OP V7　音の出典', '',
             '管制音声　Google AI Studio / Gemini 3.8 Flash TTS / Charon',
             '2026-12-29に収録。6語を編集し無線の帯域・雑音・スケルチを追加。',
             '効果音　既存のCC0原音から再編集。楽曲の追加なし。','']
    report = {}
    for key,n in sorted(sources.items()):
        info = catalogue[key]
        m = info['metadata']
        assert 'zero' in m['license_url'].lower()
        lines.append(f"{m['title']}　{m['author']}　使用{n}件")
        lines.extend([m['url'],m['license_url'],''])
        report[key] = dict(info,count=n)
    write(WORK/'rights.json',report)
    (WORK/'credits.txt').write_text('\n'.join(lines))
    return len(sources)


def spectrogram(y):
    # 20 ms の窓、2 ms のステップ。表示用だけを対数周波数へ写す。
    n = 960
    a = np.lib.stride_tricks.sliding_window_view(np.pad(y,n//2),n)[::96]
    freq = np.fft.rfftfreq(2048,1/R)
    p = np.abs(np.fft.rfft(a*np.hanning(n),2048))**2
    power = p.sum(0)
    ratio = power[(freq>=300.)&(freq<=3000.)].sum()/power.sum()
    axis = np.geomspace(7200.,90.,170)
    grid = np.clip((10.*np.log10(np.maximum(1.e-16,p[:,np.rint(axis*2048/R).astype(int)].T/p.max()))+59.)/57.,0.,1.)
    scale = np.array([[12,20,30],[18,44,65],[30,108,133],[92,177,177],[219,226,193],[254,191,117]])
    rgb = np.stack([np.interp(grid,np.linspace(0.,1.,len(scale)),c) for c in scale.T],axis=2)
    return Image.fromarray(rgb.astype('u1')),float(ratio)


def loudness(src):
    run = subprocess.run(['ffmpeg','-v','info','-nostdin','-threads','2','-i',str(src),'-map','0:a:0',
                          '-af','ebur128=peak=true','-f','null','-'],capture_output=True,check=True)
    summary = run.stderr.decode().split('Summary:')[-1]
    result = {key:float(re.search(r'\b'+tag+r':\s*([-.\d]+)',summary)[1])
              for key,tag in [('integrated_lufs','I'),('range_lu','LRA'),('truepeak_dbtp','Peak')]}
    assert result['truepeak_dbtp']<=-1.0
    return result


def chart(mix,voice,lines,report,dst):
    sheet = Image.new('RGB',(1600,948),'#0b1019')
    draw = ImageDraw.Draw(sheet)
    fonts = Path('/System/Library/Fonts')
    mono = fonts/'Menlo.ttc'
    sans = next(fonts.glob('*角*シック W5.ttc'),None) or next(fonts.glob('* W5.ttc'))
    def text(x,y,msg,color='#d8e0e3',size=18,fixed=False,anchor='lm'):
        draw.text((x,y),msg,font=ImageFont.truetype(str(mono if fixed else sans),size),
                  fill=color,anchor=anchor)
    def line(x1,y1,x2,y2,c='#314052',w=1):
        draw.line((x1,y1,x2,y2),fill=c,width=w)
    left,right=115,1540
    span=right-left
    gold,blue,off,muted='#ffbb75','#80d6de','#edf1f3','#98b0be'
    def axis(a,b):
        return lambda sec:round(left+span*(sec-a)/(b-a))
    def wave(x,y,height,data,color,power=.72):
        marks=np.rint(np.linspace(0,len(data),span+1)).astype(int)
        high=np.maximum.reduceat(data,marks[:-1])
        low=np.minimum.reduceat(data,marks[:-1])
        def shape(s):
            return np.sign(s)*np.abs(s)**power*height*.5
        line(left,y,right,y)
        for i,(top,bottom) in enumerate(zip(shape(high),shape(low))):
            if top-bottom>.28:
                line(i+x,y-top,i+x,y-bottom,color)
    text(54,42,'DEAR MARS    /    V7      •      AUDIO',blue,17,True)
    text(54,95,'発射管制と月面への音の切り替わり',off,31)
    text(right,48,'48 kHz  /  30 fps  /  stereo',muted,18,True,'rm')
    text(right,92,f"{report['integrated_lufs']:.1f} LUFS    {report['truepeak_dbtp']:.1f} dBTP    AAC lag {max(report['aac_offsets'])} samples",off,20,True,'rm')
    line(54,136,right,136)
    x=axis(64.75,69.1)
    head,tail=round(64.75*R),round(69.1*R)
    text(55,266,'声',muted,18)
    wave(left,265,130,voice[head:tail],gold)
    text(54,365,'合成',muted,18)
    wave(left,365,106,mix[head:tail].mean(1),blue)
    ab,ratio=spectrogram(voice[head:tail])
    sheet.paste(ab.resize((span,170),Image.Resampling.LANCZOS),(left,438))
    for hz,label in [(3000,'3 kHz'),(300,'300 Hz')]:
        y=round(438+170*np.log(7200/hz)/np.log(80))
        text(99,y,label,muted,15,True,'rm')
        for a in range(left,right,9):
            line(a,y,a+3,y,'#899ba1')
    for item in lines:
        t=item['start_sample']/R
        cx=x(t)
        line(cx,201,cx,422,'#826449')
        text(cx,174,item['word'].upper(),gold,21,True)
        text(cx,630,f'{t:.3f}',off,17,True)
        v=x(item['accent']/R)
        line(v,203,v,215,off,2)
    fire=x(EVENTS['ignition']/30-1/30)
    line(fire,204,fire,607,gold,2)
    text(fire+10,198,'68.400 s',off,16,True)
    line(54,665,right,665)
    text(54,704,'合成音の推移',off,21)
    text(right,705,f'発話の300〜3000 Hz内のエネルギー比　{ratio*100:.1f}%　　白い目盛は主な母音の開始',muted,18,False,'rm')
    x=axis(64.,80.5)
    wave(left,819,119,mix[64*R:round(80.5*R)].mean(1),blue,.50)
    for key,label in [('five','管制'),('ignition','点火'),('full','推力確立'),('release','離床'),('moon','月面'),('planting','旗の接地')]:
        g=EVENTS[key]
        t=(g-1)/30
        cx=x(t)
        line(cx,765,cx,872,gold)
        text(cx,750,label,gold,18,False,'mm')
        text(cx,897,f'{t:.3f} s',off,17,True,'mm')
    sheet.save(dst)
    return ratio


def audit(src):
    ref = decode(WORK/'master.wav')
    snd = decode(src)
    assert snd.shape==ref.shape==(sample(N+1),2)
    assert np.all(np.isfinite(snd)) and not (abs(snd)>=1).any()
    # 単体AACと最終コンテナで、編集リストやパディングがずれていないかを標本単位で確認。
    if src!=WORK/'master.m4a':
        assert np.array_equal(snd,decode(WORK/'master.m4a'))
    mix = read(WORK/'mix.json')
    assert mix['master_sha']==cli.digest(WORK/'master.wav')
    placed = read(WORK/'placements.json')
    assert len(placed)==198
    assert [p['event'] for p in placed]==read(WORK/'cues.json')['cues']
    for p in placed:
        c = p['event']
        assert p['start_sample']==sample(c['frame'])
        assert p['filter'].endswith(f"adelay={p['start_sample']}S:all=1")
        assert p['start_sample']+round(c['duration_sec']*R)<=len(snd)
        assert not c['label'].startswith('発射準備信号')
    origin = rights(placed)
    r = read(WORK/'radio.json')
    voice = np.zeros(len(snd),'f')
    i,j = r['gate']
    voice[i:j] = decode(WORK/'voice.wav',1).ravel()
    events = mix['word_clock']
    assert [(k['word'],k['G']) for k in events]==list(zip(WORDS,CALLS))
    assert all(e['over_db']>6. for e in events)
    assert events[0]['start_sample']==65*R and events[-1]['accent']==sample(EVENTS['ignition'])
    assert all(a['end_sample']<=b['start_sample'] for a,b in zip(events,events[1:]))
    offsets = []
    for e in events:
        i,j=e['start_sample'],e['end_sample']
        delay = int(np.argmax(np.correlate(snd[i-512:j+512].mean(1),ref[i:j].mean(1),'valid')))-512
        offsets.append(delay)
        assert delay==0
        assert rms(voice[e['accent']:e['accent']+1200])>.02
    body = read(WORK/'cues.json')['cues']
    for label,name in [('中央点火の衝撃','ignition'),('推力確立','full'),('ホールド解除','release'),
                       ('竿が刺さる振動','planting'),('ヘルメットの呼吸','moon')]:
        assert [c['frame'] for c in body if c['label']==label]==[EVENTS[name]]
    g = sample(EVENTS['moon'])
    a = sample(EVENTS['planting'])
    profile = [round(db(rms(snd[g+int(i*R):g+int((i+.1)*R)])),2) for i in np.arange(-1.5,.5,.1)]
    hit = db(rms(snd[a:a+4800])) - db(rms(snd[a-4800:a]))
    assert profile[11]<profile[2]-15 and hit>7.
    # 小型スピーカーの低域制限を想定。最初の100ms同士を比較し、過渡音のピークを採る。
    def band_level(samples):
        x=samples.mean(1).astype('d')
        transform=np.fft.rfft(x)
        transform[np.fft.rfftfreq(len(x),1/R)<190]=0
        return db(rms(np.fft.irfft(transform)))
    small=band_level(snd[a:a+4800])-band_level(snd[a-4800:a])
    peak_ms=int(np.argmax(np.abs(snd[a:a+4800].mean(1))))*1000/R
    assert small>9 and 0<peak_ms<1000/30
    report = dict(loudness_source=src.name,pcm_samples=len(snd),channels=2,rate=R,voice=TAKE['model'],
                  aac_offsets=offsets,sfx_events=len(placed),cc0_sources=origin,vacuum_rms_db=profile,
                  planting_rise_db=hit,planting_above190_db=small,planting_peak_ms=peak_ms,
                  words=events,peak_db=db(np.max(abs(snd))),**loudness(src))
    report['voice_passband'] = chart(snd,voice,events,report,WORK/'timeline.png')
    assert report['voice_passband']>.90
    write(WORK/'monitor.json',report)
    print({k:v for k,v in report.items() if k not in ('words','vacuum_rms_db')})


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('sound',nargs='?',type=Path,default=WORK/'master.m4a')
    audit(p.parse_args().sound)
