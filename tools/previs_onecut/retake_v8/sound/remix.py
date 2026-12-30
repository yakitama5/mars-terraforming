"""発射の試聴と本番。個人保管の原音を読み込み、送話と背景を分離して収録する。"""
import argparse
from pathlib import Path
import json
import shutil
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import clock8 as show
from clock8 import BASE, V6, V7, OUT, RATE, FPS, SAMPLES, N, HEAD, EVENTS, CALLS, sample
from transmission import arrange, duck
sys.path[:0] = [str(BASE/'retake_v6/audio'), str(BASE/'retake_v7/sound')]
from mix import cli, studio, ff, db, rms, decode, write, TAKE
from radio import process

CACHE = V6/'rescore/sfx_cache'
PULL = HEAD[3]+311
PARK = HEAD[3]+381
SWING, CAST = HEAD[1]+686, HEAD[1]+688
PUSH, RELEASE = HEAD[5]+125, HEAD[5]+141
# 旧 F67 で配管に初めて圧力が掛かる。V8 の周回は端の速度を変えずに詰めている。
SPRAY = HEAD[4]+next(f for f in range(1,51) if round(show.approach(f))>66)


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    channels = data.shape[1] if data.ndim == 2 else 1
    ff('-y','-f','f32le','-ar',RATE,'-ac',channels,'-i','-','-c:a','pcm_f32le',
       path,raw=data.astype('<f4').tobytes())


def paper(mixer):
    # V3 の手のキーを参照した配置 F332 を、再撮影で定規の頂点が動く F311〜380 に合わせる。
    # 次の「止まり」までは一本の擦過音。V7 の切り出しを繰り返さず、同じ原音の別の一筆を使う。
    source = mixer.rows['graphite']
    assert source['public_metadata']['sound_id']==650994
    mixer.layer(4,311,'定規の滑り','graphite',14.21,.58,(PARK-PULL)/FPS,
                220,4990,-20.,fi=.088,fo=.232,pan=.23,trigger=False)
    cue = mixer.cues.pop()
    assert cue['frame']==PULL
    cue['basis'] = 'S4 F311〜380　定規の移動開始から机上で止まる直前まで'
    return cue


def planting(mixer):
    # 初回の衝撃とは別に、竿をさらに押し込む抵抗が手袋を介して伝わる。
    # 砂粒ごとの高い音は抑え、呼吸より短い低域の振動だけを残す。
    assert mixer.rows['gravel']['public_metadata']['sound_id']==750797
    mixer.layer(6,PUSH-HEAD[5],'旗竿を押し込む振動','gravel',9.06,.55,(RELEASE-PUSH)/FPS,
                47,246,-24.5,fi=.13,fo=.34,pan=-.025,trigger=False)
    cue = mixer.cues.pop()
    assert cue['frame']==PUSH
    cue['basis'] = 'S6 F125〜140　竿の再加圧と砂の立ち上がり。手を通して感じる振動'
    return cue


def common_samples(current,prior):
    # 動作から置き直した音が前後の演技に漏れず、月面の呼吸は同時刻に残る。
    for a,b in ((1,1038),(SWING+9,PULL),(PARK,CALLS[0]-10)):
        assert np.array_equal(current[sample(a):sample(b)],prior[sample(a):sample(b)])
    offset = show.SHIFT*SAMPLES
    start,stop = sample(EVENTS['moon']),sample(PUSH)
    assert np.array_equal(current[start:stop],prior[start+offset:stop+offset])
    assert np.array_equal(current[sample(RELEASE):],prior[sample(RELEASE)+offset:])


def score(mixer):
    # 発射音はV7の打ち切り前の録音まで戻り、延長中も同じテイクを継続する。
    base = read(V7/'sound/cues.json')['cues']
    lengths = read(CACHE/'sfx_manifest.json')
    for c in base:
        g = c['frame']
        if g <= HEAD[4]:
            if c['label']=='槍の振り抜き':
                assert g==1038
                c.update(frame=SWING,basis='S2 F686　腕が前へ加速。次のコマに振り抜きの山')
            if c['label']=='定規の滑り' and g==1716:
                c.update(paper(mixer))
            if c['label']=='遠い射場の機械音':
                c['duration_sec'] -= show.EARLY/FPS
            continue
        if g >= 2281:
            c['frame'] -= show.SHIFT
            continue
        if c['label']=='放水の噴射':
            c.update(frame=SPRAY,fade_in=(EVENTS['water']-SPRAY)/FPS,
                     basis=f"S5 F{SPRAY-HEAD[4]}　初回の正圧から散水の全開まで")
            continue
        if c['label'] in ('煙幕に包まれる噴流', 'ヘルメットの吸気へ'):
            c['frame'] -= show.SHIFT
        else:
            c['frame'] -= show.EARLY
            if g + round(c['duration_sec']*FPS) == 2281 and c['fade_out']==0:
                c['duration_sec'] = (EVENTS['moon']-c['frame'])/FPS
        assert c['duration_sec'] <= lengths[c['cue_id']]['duration_sec'] + 1./RATE
        c['basis'] = f"S5 F{c['frame']-HEAD[4]}　V8 発射と煙の露光"
    assert [c['frame'] for c in base if c['label']=='定規の滑り']==[1575,PULL]
    assert [c['frame'] for c in base if c['label']=='放水の噴射']==[SPRAY]
    for tag, key in [('水の打ち付け','water'), ('中央点火の衝撃','ignition'),
                     ('推力確立','full'), ('ホールド解除','release'),
                     ('ヘルメットの呼吸','moon'), ('竿が刺さる振動','planting')]:
        assert [c['frame'] for c in base if c['label']==tag] == [EVENTS[key]]
    assert len(base)==198 and not any('発射準備信号' in c['label'] for c in base)
    assert [c['frame'] for c in base if c['label']=='槍の振り抜き']==[SWING]
    assert [c['frame'] for c in base if c['label']=='槍の風切り']==[CAST]
    base.append(planting(mixer))
    return sorted(base, key=lambda c:c['frame'])


def hush(bed, measurements):
    # ガスの中では高域が先に後退。中央の低い煙だけでは噴射の低域を消し切らない。
    start, cut = HEAD[4] + 382 - show.OFFSET, EVENTS['moon']
    frames = np.arange(start,cut+1)
    block = bed[sample(start):sample(cut)]
    if measurements:
        stats = {r['G']: r for r in read(measurements)['frames']}
        assert list(stats)==list(range(start,show.CLEAR))
        def curve(key):
            return np.maximum.accumulate([stats[g][key] for g in frames])
        alpha, floor = curve('mean'), curve('floor')
        assert alpha[0] == floor[0] == 0 and alpha[-1]>.999 and floor[-1]>.999
    else:
        # 撮影中の試聴だけに使い、納品には実測を必須とする。
        alpha = np.interp(frames, [cut-26,cut-14,cut-5], [0.,.4,1.])
        floor = np.interp(frames, [cut-62,cut-35,cut-22], [0.,.6,1.])
    age = frames[0]+np.arange(len(block))/SAMPLES
    def blend(a,b):
        t=np.clip((age-a)/(b-a),0,1)
        return t*t*(3.-2.*t)
    def coverage(m):
        return np.interp(age,frames,m)
    passage = blend(cut-36,cut-1)
    fraction = .20*coverage(floor) + .37*coverage(alpha) + .43*passage
    hz = 20500.*(73./20500.)**fraction
    gain = np.cos(.5*np.pi*(.27*coverage(alpha)+.73*passage))**2
    assert max(np.diff(gain)) <= 1.e-9 and gain[0] == 1 and gain[-1]<1.e-7
    # 左右で同じ係数。冒頭のクロスフェード中に二段のフィルターを暖機する。
    coef = (1.-np.exp(-2.*np.pi*hz/RATE)).tolist()
    filtered = block.copy()
    for ch in range(2):
        a = b = float(block[0,ch])
        for i,(k,x) in enumerate(zip(coef,block[:,ch].tolist())):
            a += k*(x-a)
            b += k*(a-b)
            filtered[i,ch] = b
    wet = blend(start+1, start+9)[:,None]
    block[:] = (block*(1.-wet) + filtered*wet)*gain[:,None]
    return [dict(G=int(g), mean=float(a), floor=float(b), hz=float(h), gain=float(w))
            for g,a,b,h,w in zip(frames[:-1],alpha[:-1],floor[:-1],hz[::SAMPLES],gain[::SAMPLES],strict=True)]


def soundtrack(folder, measurements):
    # 採用した音だけを集める。V6、V7 の保管場所には書き込まない。
    cache = folder/'sfx_cache'
    studio.OUT,studio.CACHE = folder,cache
    mixer = studio.Studio(show.FRAMES[4])
    archive = read(CACHE/'sfx_manifest.json')
    def copy(key):
        row = archive[key]
        if key not in mixer.rows:
            src = cli.wav_path(CACHE,row)
            assert row['sha256']==cli.digest(src)
            shutil.copyfile(src,cache/src.name)
            mixer.rows[key] = row
    copy('graphite')
    copy('gravel')
    cues = score(mixer)
    for c in cues:
        key = c['cue_id']
        if key not in mixer.rows:
            copy(key)
        for parent in mixer.rows[key]['source_cues']:
            copy(parent)
    assert len(mixer.rows)==158
    write(cache/'sfx_manifest.json',mixer.rows)
    mixer.cues = cues
    assert mixer.n == sample(N+1)
    audit = json.loads(subprocess.check_output([sys.executable,'-B',cli.__file__,'audit','--cache-dir',cache]))
    assert audit == []
    write(folder/'audit.json', audit)
    write(folder/'cues.json',dict(fps=FPS,cues=cues))
    bed = mixer.render().copy()
    # ヘルメット内の先行吸気だけは屋外の遮蔽を通らない。章境界で突然開かず、
    # 煙の中から10コマで立ち上がる。月面側のPCMには手を加えない。
    inhale, = [c for c in cues if c['label']=='ヘルメットの吸気へ']
    row = mixer.rows[inhale['cue_id']]
    head = sample(inhale['frame'])
    cut = sample(EVENTS['moon'])
    assert cut-head==10*SAMPLES
    chain,delay = cli.filters(inhale,FPS,row).rsplit(',',1)
    assert delay==f'adelay={head}S:all=1'
    inside = ff('-i',cli.wav_path(cache,row),'-af','aformat=sample_fmts=fltp,'+chain,'-f','f32le','-')
    bridge = np.frombuffer(inside,'<f4').reshape(-1,2)[:cut-head]
    bed[head:cut] -= bridge
    profile = hush(bed, measurements)
    bed[head:cut] += bridge
    write(folder/'attenuation.json',dict(measured=bool(measurements),profile=profile,
          source=cli.digest(measurements) if measurements else None))
    save(folder/'effects.wav',bed)
    original = decode(V7/'sound/master.wav')
    common_samples(bed,original)
    return bed


def compose(measurements=None):
    folder = OUT/('sound' if measurements else 'tests/Listen')
    folder.mkdir(parents=True, exist_ok=True)
    show.verify()
    raw = V7/'sound/charon.wav'
    assert cli.digest(raw)==TAKE['sha256']
    shutil.copyfile(raw,folder/'charon.wav')
    process(raw,folder/'filtered.wav')
    assert cli.digest(folder/'filtered.wav') == cli.digest(V7/'sound/filtered.wav')
    tx = arrange(decode(folder/'filtered.wav',1).ravel(),CALLS)
    events = tx['events']
    i = tx['gate_start']
    j = i+len(tx['voice'])
    assert events[-1]['accent']==sample(EVENTS['ignition'])
    save(folder/'voice.wav',tx['voice'])
    save(folder/'dispatch.wav',tx['dispatch'])
    write(folder/'radio.json',dict(take=TAKE,gate=[i,j],events=events,processed=cli.digest(folder/'filtered.wav')))
    bed = duck(soundtrack(folder,measurements),events)
    save(folder/'background.wav',bed)
    for line in events:
        a,b = line['start_sample'],line['end_sample']
        line['sfx_db'] = db(rms(bed[a:b]))
        line['over_db'] = line['rms_db']-line['sfx_db']
    bed[i:j] += tx['dispatch'][:,None]
    assert np.isfinite(bed).all() and abs(bed).max() < .95
    save(folder/'master.wav',bed)
    check = decode(folder/'background.wav').copy()
    check[i:j] += decode(folder/'dispatch.wav',1)
    assert np.array_equal(check,decode(folder/'master.wav'))
    ff('-y','-i',folder/'master.wav','-c:a','aac','-b:a','320k','-movie_timescale',RATE,folder/'master.m4a')
    snd = decode(folder/'master.m4a')
    assert len(snd)==len(bed)==sample(N+1) and np.max(abs(snd))<1.
    for line in events:
        a,b = line['start_sample'],line['end_sample']
        lag = np.argmax(np.correlate(snd[a-512:b+512].mean(1),bed[a:b].mean(1),'valid')) - 512
        assert lag==0
        line['aac_delay'] = int(lag)
    write(folder/'mix.json', dict(measured=bool(measurements),samples=len(bed),rate=RATE,
          word_clock=events,peak_db=db(abs(bed).max()),decoded_peak_db=db(abs(snd).max()),
          master_sha=cli.digest(folder/'master.wav'),aac_sha=cli.digest(folder/'master.m4a'),
          voice_sample=i,end_sample=j,effect_sha=cli.digest(folder/'background.wav'),
          tx_sha=cli.digest(folder/'dispatch.wav'),pcm_equal=True))
    print(folder.name, db(abs(snd).max()), [(x['word'],round(x['over_db'],2)) for x in events])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--measurements', type=Path, help='煙の露光記録。省略時は仮の減衰で試聴のみ。')
    compose(**vars(parser.parse_args()))
