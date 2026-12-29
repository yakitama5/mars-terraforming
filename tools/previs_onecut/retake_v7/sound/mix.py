"""旧版の原音と英語6語を新しい発射時計に置く。旧版の波形とSE台帳は読取専用。"""
import argparse
from pathlib import Path
import json
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE, OLD, OUT, FRAMES, HEAD, DELAY, TRIM, RATE, N, CALLS, WORDS, EVENTS, sample
sys.path.insert(0,str(BASE/'retake_v6/audio'))
import studio
from studio import cli, ff, write
from radio import process
import hush

WORK = OUT/'sound'
CACHE = OLD/'rescore/sfx_cache'
studio.OUT,studio.CACHE = WORK,CACHE
TAKE = json.loads((HERE/'take.json').read_text())
R = RATE
# 子音の開始と余韻の末尾。英語のアクセントを崩さず、間だけを短くする。
CUTS = [(0.,.633), (1.305,1.878), (2.619,3.183), (4.081,4.536),
        (5.339,5.835), (6.451,7.)]
# 母音の頭の標本位置（録音で測定した主な強勢）。最後は最初の母音ではなく「ni」。
VOWELS = (6720,6720,7680,4320,5280,5760)
LEVELS = [-20.2,-20.,-19.7,-19.3,-18.8,-18.55]


def db(x):
    return float(20.*np.log10(max(x,1.e-10)))


def rms(x):
    return np.sqrt(np.mean(x.astype('d')**2))


def decode(file,channels=2):
    return np.frombuffer(ff('-i',file,'-ar',R,'-ac',channels,'-f','f32le','-'),'<f4').reshape(-1,channels)


def save(name,x):
    ff('-y','-f','f32le','-ar',R,'-ac',x.shape[1] if x.ndim==2 else 1,'-i','-','-c:a','pcm_f32le',
       WORK/name,raw=x.astype('<f4').tobytes())


def noise(rng,n,low,high):
    # 無線機の搬送雑音。音量は発話と独立に決める。
    x = np.fft.rfft(rng.standard_normal(n))
    hz = np.fft.rfftfreq(n,1./R)
    x *= ((hz/low)**4/(1+(hz/low)**4))/(1+(hz/high)**6)
    result = np.fft.irfft(x,n)
    return result/rms(result)


def radio():
    src = WORK/'charon.wav'
    assert cli.digest(src)==TAKE['sha256']
    pro = WORK/'filtered.wav'
    if not pro.exists():
        process(src,pro)
    x = decode(pro,1)[:,0]
    assert len(x)==7*R
    vox = np.zeros(sample(N+1),'f')
    fx = np.zeros_like(vox)
    lines = []
    for word,g,(a,b),level,lead in zip(WORDS,CALLS,CUTS,LEVELS,VOWELS):
        start,stop = round(R*a),round(R*b)
        y = x[start:stop].copy()
        y[:96] *= np.sin(np.linspace(0,np.pi/2,96))**2
        y[-960:] *= np.cos(np.linspace(0,np.pi/2,960))**2
        # ignition の最初の弱母音を120 ms先行。強勢の立ち上がりが点火の瞬間。
        at = sample(g)-(lead if word=='ignition' else 0)
        assert not vox[at:at+len(y)].any()
        gain = level-db(rms(y))
        y *= 10**(gain/20.)
        vox[at:at+len(y)] = y
        lines.append(dict(word=word,G=g,start_sample=at,end_sample=at+len(y),accent=at+lead,
                          source=[start,stop],gain_db=gain,peak_db=db(abs(y).max()),rms_db=db(rms(y))))
    rng = np.random.default_rng(735907)
    first = lines[0]['start_sample']-round(.124*R)
    last = lines[-1]['end_sample']+round(.152*R)
    t = np.arange(last-first)/R
    env = np.minimum(1.,np.minimum(t/.009,(t[::-1])/.021))
    hiss = noise(rng,len(t),492.,2780.)
    # 按鍵時の接点、リミッターが閉じる短い雑音。語間には両方とも足さない。
    for origin,decay,amp in ((.011,.021,.041),(t[-1]-.126,.034,.033)):
        dt = t-origin
        delta = np.maximum(dt,0.)
        gate = (1.-np.exp(-delta/.0013))*np.exp(-delta/decay)
        burst = noise(rng,len(t),840.,3150.)
        fx[first:last] += (burst+.44*np.sin(2.*np.pi*765.*dt))*gate*amp
    fx[first:last] += env*hiss*.0059*(.87+.13*np.cos(7.95*t))
    save('voice.wav',vox[first:last])
    save('dispatch.wav',(vox+fx)[first:last])
    write(WORK/'radio.json',dict(take=TAKE,processed=cli.digest(pro),gate=[first,last],events=lines))
    intervals = np.diff([line['accent'] for line in lines])/R
    assert lines[-1]['accent']==sample(CALLS[-1]) and np.max(abs(intervals-.652))<1/30
    return vox,fx,lines


def effects(steam):
    master = studio.Studio(FRAMES[4])
    master.rows = json.loads((CACHE/'sfx_manifest.json').read_text())
    assert master.n==sample(N+1)
    cues = json.loads((BASE/'retake_v6/rescore/audio_cues_v6.json').read_text())['cues']
    cut = HEAD[5]+1
    for c in cues:
        g = c['frame']
        if c['label'].startswith('発射準備信号'):
            continue
        if g>=2441:
            c['frame'] = g-TRIM
            if g<2537:
                c['basis'] = f"S5 F{c['frame']-HEAD[4]}　煙を境に服内へ"
        elif g>1933:
            c['frame'] = g+DELAY
            c['basis'] = f"S5 F{c['frame']-HEAD[4]}　V6と同じ物理時計"
            if g+DELAY+30*c['duration_sec'] > cut:
                c['duration_sec'] = (cut-c['frame'])/30.
                c['fade_in'] = min(c['fade_in'],c['duration_sec']*.48)
                c['fade_out'] = 0.
        if c['label']=='竿が刺さる振動':
            assert c['frame']==EVENTS['planting'] and c['lowpass_hz']==155
            # 手袋から伝わる打撃。低音が出にくい小型スピーカーにも立ち上がりを残す。
            c.update(lowpass_hz=420,volume_db=-13.,basis='S6 F94　V7の旗の先端と地面の初接触')
        master.cues.append(c)
    master.cues.sort(key=lambda c: c['frame'])
    assert len(master.cues)==len(cues)-5
    grouped = {'中央点火の衝撃':2053,'推力確立':2122,'ホールド解除':2179,'竿が刺さる振動':2374}
    assert all([c['frame'] for c in master.cues if c['label']==label]==[g] for label,g in grouped.items())
    write(WORK/'cues.json',dict(fps=30,cues=master.cues))
    audit = json.loads(subprocess.check_output([sys.executable,'-B',cli.__file__,'audit','--cache-dir',CACHE]))
    assert not audit
    write(WORK/'audit.json',audit)
    mix=master.render().copy()
    # 新しい煙の厚みに合わせて高域から絞る。最終コマ前の吸気は後で同じ音量に復帰。
    stop = sample(cut)
    start = stop-46*1600
    if steam=='Silver02':
        mix[start:stop] = studio.vacuum(mix[start:stop])
        profile = dict(smoke=steam)
    else:
        mix[start:stop],profile = hush.render(mix[start:stop],steam)
    write(WORK/'attenuation.json',profile)
    original = decode(OLD/'rescore/master.wav')
    assert np.array_equal(mix[:sample(1858)],original[:sample(1858)])
    after=original[sample(2537):]
    first=sample(EVENTS['planting'])-stop
    last=first+round(R*next(c['duration_sec'] for c in master.cues if c['label']=='竿が刺さる振動'))
    assert np.array_equal(mix[stop:stop+first],after[:first])
    assert np.array_equal(mix[stop+last:],after[last:])
    assert not np.array_equal(mix[stop+first:stop+last],after[first:last])
    save('effects.wav',mix)
    return mix


def compose(fresh,steam=hush.TAKE):
    if not fresh:
        assert json.loads((WORK/'attenuation.json').read_text())['smoke']==steam
    bed = effects(steam) if fresh else decode(WORK/'effects.wav').copy()
    voice,fx,lines = radio()
    # 数字を言い切った直後に散水を上げ、点火語の後で低音の音量を復帰する。
    sa,sb = 64*R,71*R
    t = np.arange(sa,sb)/R
    duck = np.interp(t,[64.0,64.74,64.95,67.51,67.77,68.24,68.4,68.68,68.85,69.19,71.],
                     [0.,0.,-2.8,-2.8,-4.8,-5.8,-5.8,-5.,-3.7,0.,0.])
    bed[sa:sb] *= 10**(duck[:,None]/20.)
    for line in lines:
        i,j = line['start_sample'],line['end_sample']
        line['sfx_db'] = db(rms(bed[i:j]))
        line['over_db'] = line['rms_db']-line['sfx_db']
    tx=voice+fx
    mix=bed+tx[:,None]
    assert mix.shape==(sample(N+1),2) and np.isfinite(mix).all()
    peak = float(abs(mix).max())
    print('peak',db(peak),'dBFS',[(k['word'],round(k['over_db'],1)) for k in lines],flush=True)
    assert peak<.95
    save('master.wav',mix)
    ff('-y','-i',WORK/'master.wav','-c:a','aac','-b:a','320k','-movie_timescale',R,WORK/'master.m4a')
    result = decode(WORK/'master.m4a')
    assert len(result)==len(mix)
    for line in lines:
        i,j = line['start_sample'],line['end_sample']
        ref = mix[i:j].mean(1)
        src = result[i-256:j+256].mean(1)
        lag=int(np.argmax(np.correlate(src,ref,'valid')))-256
        line['aac_delay']=lag
        assert abs(lag)<2
    assert not (np.abs(result)>=1.).any()
    save('launch.wav',result[62*R:81*R])
    write(WORK/'mix.json',dict(steam=steam,stereo=True,samples=len(mix),rate=R,word_clock=lines,
            peak_db=db(peak),decoded_peak_db=db(abs(result).max()),clips=int((np.abs(result)>=1.).sum()),
            master_sha=cli.digest(WORK/'master.wav'),aac_sha=cli.digest(WORK/'master.m4a')))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--reuse-effects',action='store_true')
    parser.add_argument('--steam',choices=('Silver02',hush.TAKE),default=hush.TAKE)
    args=parser.parse_args()
    compose(not args.reuse_effects,args.steam)
