"""上映ファイルを復号し、管制、遮蔽、呼吸、旗の同期と出典を検査する。"""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from remix import (decode, db, rms, read, write, cli, SPRAY, PULL, PARK,
                   SWING, CAST, PUSH, RELEASE, common_samples)
from clock8 import OUT, V7, RATE, FPS, SAMPLES, N, sample, EVENTS, WORDS, CALLS
from monitor import loudness, spectrogram

SOUND = OUT/'sound'
PRIOR = V7/'sound'


def inventory():
    placed = read(SOUND/'placements.json')
    assert len(placed)==199 and [p['event'] for p in placed]==read(SOUND/'cues.json')['cues']
    sources = Counter(p['source'] for p in placed)
    rights = read(PRIOR/'rights.json')
    assert len(sources)==len(rights)==23
    credits = (PRIOR/'credits.txt').read_text().replace('OP V7','OP V8',1)
    extra = rights['gravel']
    name,old = extra['metadata']['title'],extra['count']
    assert extra['metadata']['sound_id']==750797 and sources['gravel']==old+1
    line, = [s for s in credits.splitlines() if s.startswith(name+'　')]
    assert line.endswith(f'使用{old}件')
    extra['count'] += 1
    credits = credits.replace(line,line.replace(f'使用{old}件',f'使用{old+1}件'))
    for name,count in sources.items():
        assert rights[name]['count']==count
        assert 'zero' in rights[name]['metadata']['license_url'].lower()
    for row in placed:
        c = row['event']
        start = sample(c['frame'])
        assert row['start_sample']==start and row['filter'].endswith(f'adelay={start}S:all=1')
        assert start+round(c['duration_sec']*RATE)<=N*SAMPLES
        assert '発射準備信号' not in c['label']
    assert [r['start_sample'] for r in placed if r['event']['label']=='放水の噴射']==[sample(SPRAY)]
    slide, = [r for r in placed if r['event']['label']=='定規の滑り' and r['event']['frame']>1603]
    assert slide['start_sample']==sample(PULL)
    assert slide['start_sample']+round(slide['event']['duration_sec']*RATE)==sample(PARK)
    for tag,g in [('槍の振り抜き',SWING),('槍の風切り',CAST),('旗竿を押し込む振動',PUSH)]:
        assert [r['start_sample'] for r in placed if r['event']['label']==tag]==[sample(g)]
    for tag,key in [('水の打ち付け','water'),('中央点火の衝撃','ignition'),('推力確立','full'),
                    ('ホールド解除','release'),('ヘルメットの呼吸','moon'),('竿が刺さる振動','planting')]:
        assert [r['start_sample'] for r in placed if r['event']['label']==tag]==[sample(EVENTS[key])]
    write(SOUND/'rights.json',rights)
    (SOUND/'credits.txt').write_text(credits.replace('6語を編集し','V7の録音から6語の間隔を組み直し、',1))
    return len(placed),len(rights)


def tx(folder):
    head,tail = read(folder/'radio.json')['gate']
    out = np.zeros(tail,'f')
    out[head:tail] = decode(folder/'voice.wav',1)[:,0]
    return out


def compare(ref,snd,window):
    i,j = window
    base = ref[i:j].mean(1,dtype='d')
    test = snd[i-512:j+512].mean(1,dtype='d')
    assert np.max(np.abs(base))>1.e-5
    # 語頭で大きくなる窓の音量差が遅延に見えないよう、各位置のエネルギーで正規化。
    total = np.r_[0,np.cumsum(test*test)]
    power = total[len(base):]-total[:-len(base)]
    score = np.correlate(test,base,'valid')/np.sqrt(power*(base@base))
    lag = int(np.argmax(score))-512
    assert lag==0 and score[512]>.998,(i,j,lag,score[512])
    return lag


def hit(samples,lo=0.):
    cut = sample(EVENTS['planting'])
    def level(x):
        w = x.mean(1).astype('d')
        spectrum = np.fft.rfft(w)
        spectrum[np.fft.rfftfreq(len(w),1/RATE)<lo] = 0.
        return db(rms(np.fft.irfft(spectrum)))
    return level(samples[cut:cut+4800])-level(samples[cut-4800:cut])


def paper(samples):
    # 旧版の擦過音が入る前の18コマ。カメラの移動と定規自体の移動を区別する。
    desk = OUT/'workshop'
    order = read(desk/'order.json')
    def shape(f):
        take = order[f-1]['take']
        return read(desk/take/f'frames/{f:04}.json')['knuckle40']['sha256']['rule']
    assert shape(309)==shape(310)!=shape(311) and shape(380)!=shape(381)==shape(382)
    def band(x):
        mono = x[sample(1697):sample(1715)].mean(1)
        hz = np.fft.rfftfreq(len(mono),1./RATE)
        w = np.fft.rfft(mono)
        w[(hz<1050)|(hz>5000)] = 0.
        return db(rms(np.fft.irfft(w)))
    a,b = band(decode(PRIOR/'master.m4a')),band(samples)
    assert 1.5<b-a<4.
    return dict(start=PULL,park=PARK,window=[1697,1714],hz=[1050,5000],v7=a,v8=b)


def pressure(ref,prior,snd):
    # 元の足音と呼吸が重なるので、同じ動作をするV7のPCMを引いて調べる。
    def energy(x):
        frames = x.reshape(-1,SAMPLES,2).astype('d')
        return np.sqrt(np.mean(frames**2,axis=(1,2)))
    def levels(x):
        return [round(db(v),2) for v in energy(x)]
    first,last = sample(1038),sample(SWING+8)
    wind = ref[first:last]-prior[first:last]
    peak = np.argmax(energy(wind[:8*SAMPLES]))
    assert peak==1
    # 元音が終わる0.1コマだけが両方に含まれる。
    left = wind[:8*SAMPLES].astype('d')
    right = wind[-8*SAMPLES:].astype('d')
    assert np.corrcoef(left.ravel(),right.ravel())[0,1]<-.999
    a,b = sample(PUSH),sample(RELEASE)
    old = sample(PUSH+16)
    rod = ref[a:b]-prior[old:old+b-a]
    maximum = int(np.argmax(energy(rod)))+PUSH
    assert 2392<=maximum<=2394
    base = sample(EVENTS['planting'])
    press,plant = max(levels(snd[a:b])),max(levels(snd[base:base+5*SAMPLES]))
    assert 8.<plant-press<21. and press-max(levels(snd[a-5*SAMPLES:a]))>7.
    assert levels(rod)[-1]<press-20.
    return dict(swing_max_G=int(SWING+peak),swing_from_G=SWING,release_G=CAST,
                press_G=[PUSH,RELEASE-1],press_max_G=maximum,
                isolated_db=levels(rod),mix_db=levels(snd[a:b]),plant_db=plant,press_db=press)


def chart(snd,voice,words,report):
    board = Image.new('RGB',(1730,1138),'#0c121d')
    ink = ImageDraw.Draw(board)
    fonts = Path('/System/Library/Fonts')
    japan = next(fonts.glob('*角*シック W5.ttc'),None) or next(fonts.glob('* W5.ttc'))
    pale,mute,blue,gold = '#e7eceb','#94abbc','#75d1d9','#ffc184'
    left,right = 158,1656
    width = right-left
    def label(x,y,value,size=17,color=pale,align='lm',number=False):
        font = ImageFont.truetype(str(fonts/'Menlo.ttc' if number else japan),size)
        ink.text((x,y),str(value),font=font,fill=color,anchor=align)
    def line(x1,y1,x2,y2,color='#2b4153',size=1):
        ink.line((x1,y1,x2,y2),color,size)
    def wave(y,sound,h,color,power=.68):
        idx = np.rint(np.linspace(0,len(sound),width+1)).astype(int)[:-1]
        lo = np.minimum.reduceat(sound,idx)
        hi = np.maximum.reduceat(sound,idx)
        def pos(v):
            return y-h*np.sign(v)*abs(v)**power
        line(left,y,right,y)
        for j,(a,b) in enumerate(zip(pos(lo),pos(hi))):
            if a-b>.18:
                line(left+j,b,left+j,a,color)
    label(62,49,'DEAR MARS   /   08       SOUND   •   48 kHz  /  30 fps',18,blue,number=True)
    label(62,105,'管制から点火へ、噴流から呼吸へ',36)
    label(right,53,f"{report['integrated_lufs']:.1f} LUFS    {report['truepeak_dbtp']:.1f} dBTP",22,pale,'rm',True)
    label(right,102,'AAC 復号後のずれ    6 語とも 0 標本',21,mute,'rm')
    line(62,149,right,149)
    start = sample(CALLS[0])-int(.34*RATE)
    end = sample(CALLS[-1])+int(.53*RATE)
    def x(t):
        return left+round((t-start)*width/(end-start))
    prev = tx(PRIOR)
    offset = sample(2053)-sample(EVENTS['ignition'])
    label(58,242,'V7',21,mute,number=True)
    wave(242,prev[start+offset:end+offset],47,'#728699')
    label(58,390,'V8',21,gold,number=True)
    wave(390,voice[start:end],64,gold)
    label(58,508,'合成',18,blue)
    wave(508,snd[start:end].mean(1),58,blue)
    spectrum,ratio = spectrogram(voice[start:end])
    board.paste(spectrum.resize((width,167),Image.Resampling.LANCZOS),(left,587))
    for hz in (3000,300):
        y = round(587+167*np.log(7200/hz)/np.log(80))
        label(left-20,y,str(hz)+' Hz',16,mute,'rm',True)
        for a in range(left,right-3,10):
            line(a,y,a+3,y,'#69859b')
    for row in words:
        t = row['start_sample']
        a = x(t)
        line(a,323,a,566,'#755a46')
        text_x = x(sample(CALLS[-1]))+10 if row['word']=='ignition' else a+6
        label(text_x,304,row['word'],19,gold,number=True)
        label(text_x,333,f"{t/RATE:.3f}",15,pale,number=True)
    pulse = x(sample(CALLS[-1]))
    line(pulse,189,pulse,754,pale,2)
    label(pulse-12,177,'強勢・点火光・衝撃音     66.867 秒',17,pale,'rm')
    label(left,182,'点火を揃えた声の比較    V7  約 0.65 秒間隔    ／    V8  1 秒間隔',18,mute)
    label(60,817,'煙と音',19)
    start = sample(2190)
    end = sample(RELEASE)+RATE//3
    profile = read(SOUND/'attenuation.json')['profile']
    half = next(r['G'] for r in profile if r['mean']>=.5)
    for t,title in ((half,'半分を覆う'),(EVENTS['moon'],'月面・呼吸'),
                    (EVENTS['planting'],'旗の接地'),(PUSH,'押し込み')):
        a = x(sample(t))
        line(a,859,a,1070,'#486078')
        label(a,836,title,17,pale,'mm')
        label(a,1092,f"G{t}",17,mute,'mm',True)
    for name,color in [('mean',gold),('gain',blue)]:
        line(left,931,right,931)
        ink.line([(x(sample(r['G'])),round(931-67*r[name])) for r in profile if r['G']>=2190],color,3)
    label(left,808,'視界を覆う割合（累積最大）',17,gold)
    label(left+274,808,'噴射音のゲイン',17,blue)
    label(right,808,'小さな音を拡大表示',16,mute,'rm')
    wave(1003,snd[start:end].mean(1),80,blue,.36)
    board.save(SOUND/'timeline.png')
    return ratio


def audit(src):
    count,rights = inventory()
    data = read(SOUND/'mix.json')
    assert data['measured'] and data['master_sha']==cli.digest(SOUND/'master.wav')
    snd = decode(src)
    ref = decode(SOUND/'master.wav')
    assert snd.shape==ref.shape==(N*SAMPLES,2)
    assert np.array_equal(snd,decode(SOUND/'master.m4a'))
    voice = tx(SOUND)
    words = data['word_clock']
    assert [(e['word'],e['G']) for e in words]==list(zip(WORDS,CALLS))
    assert [e['start_sample'] for e in words[:-1]]==[sample(g) for g in CALLS[:-1]]
    assert words[-1]['accent']==sample(EVENTS['ignition'])
    assert all(e['over_db']>6 and rms(voice[e['accent']:e['accent']+1200])>.02 for e in words)
    assert all(a['end_sample']<b['start_sample'] for a,b in zip(words,words[1:]))
    offsets = [compare(ref,snd,(e['start_sample'],e['end_sample'])) for e in words]
    sync = {}
    for name,g in dict(**EVENTS,spray=SPRAY,pull=PULL,park=PARK,swing=SWING,cast=CAST,push=PUSH).items():
        i = sample(g)
        sync[name] = compare(ref,snd,(i-1200,i+4800))
    air = sample(EVENTS['moon'])
    lunar = sample(EVENTS['planting'])
    prior = decode(PRIOR/'master.wav')
    common_samples(ref,prior)
    changes = pressure(ref,prior,snd)
    envelope = [round(db(rms(snd[i:i+SAMPLES])),2) for i in range(air-60*SAMPLES,air+15*SAMPLES,SAMPLES)]
    assert min(envelope)>-75. and max(envelope[54:61])<max(envelope[:20])-24
    step = hit(snd)
    small = hit(snd,190.)
    peak = int(np.argmax(abs(snd[lunar:lunar+4800].mean(1))))*1000/RATE
    assert step>7 and small>9 and 0<peak<1000/FPS
    result = dict(source=src.name,audio_sha=cli.digest(SOUND/'master.m4a'),samples=len(snd),
        aac_offsets=offsets,events=sync,word_clock=words,planting_rise_db=step,planting_above190_db=small,
        peak_ms=peak,air_start=EVENTS['moon']-60,rms_db=envelope,cc0=rights,cues=count,**loudness(src))
    result['paper'] = paper(snd)
    result['motion_audio'] = changes
    result['passband'] = chart(snd,voice,words,result)
    assert result['passband']>.9
    write(SOUND/'meter.json',result)
    print({k:v for k,v in result.items() if k not in ('word_clock','rms_db')})


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('src',type=Path,nargs='?',default=SOUND/'master.m4a')
    audit(**vars(p.parse_args()))
