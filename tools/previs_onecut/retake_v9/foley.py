"""挿入部の効果音。既存 CC0 録音と、摩擦・木の響きの計算。48 kHz、2ch。"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
import subprocess
import wave

import numpy as np
from clock9 import (RATE,SPF,EXTRA,N,V8_N,CUT,SFX,OUT,sample,save,load,check,
                    sha,from_v8)

OLD_WAV="fc5222335f584c0ea0307f93e2a48dcda07a5ff3649028803bc31bb66358adcd"
# V8 の復元 ZIP と制作機で列挙順だけが違う。値とキーを揃えて照合する。
OLD_BOOK="0b1cd22aee0e0d237b1ca8b8fad6dc79b163b978e6e24460b1ab0bb7b367de0a"
CACHE=SFX/"sfx_cache"
SPLICE=CUT*SPF
EXTENT=EXTRA*SPF
FIRST=CUT+1
FF=["ffmpeg","-nostdin","-v","error","-xerror"]


def db(x):
    return float(20.*np.log10(max(1.e-10,abs(x))))


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def peak(x):
    return float(np.max(np.abs(x)))


def raw(path):
    data=subprocess.check_output([*FF,"-i",str(path),"-map","0:a:0","-f","f32le","-"])
    return np.frombuffer(data,"<f4").reshape(-1,2)


def pcm(path,x):
    command=[*FF,"-f","f32le","-ar",str(RATE),"-ac","2","-i","-","-c:a","pcm_f32le","-y",str(path)]
    subprocess.run(command,input=x.astype("<f4").tobytes(),check=True)


def tracks(x):
    return sha256(x.astype("<f4").tobytes()).hexdigest()


def v8(path=SFX/"master.wav"):
    check(sha(path)==OLD_WAV,"V8の無圧縮音声")
    data=raw(path)
    check(data.shape==(V8_N*SPF,2),"V8の標本数")
    return data


def audit():
    path=CACHE/'sfx_manifest.json'
    items=load(path)
    canonical=json.dumps(items,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    check(sha256(canonical).hexdigest()==OLD_BOOK,"V8の音源台帳")
    labels=load(SFX/'rights.json')
    cache={}
    for key,row in items.items():
        file=CACHE/(row['cache_key']+'.wav')
        cache.setdefault(file,sha(file))
        check(cache[file]==row['sha256'],key)
        check(row['commercial_ok'] and not row['commercial_review_required']
              and '/publicdomain/zero/' in row['license'],key)
        check(row['provider'] in ('freesound','cc0_edit'),key)
        if row['provider']=='freesound':
            check(labels[key]['sha256']==row['sha256'] and
                  labels[key]['metadata']['license_url']==row['license'],key)
    check(len(items)==158 and len(labels)==23 and sum(r['count'] for r in labels.values())==199,
          "旧音源の件数")
    return items,labels


def segment(row,at,n,speed):
    start=round(at*RATE)
    with wave.open(str(CACHE/(row['cache_key']+'.wav')),'rb') as f:
        check((f.getnchannels(),f.getsampwidth(),f.getframerate())==(2,2,RATE),"原音形式")
        f.setpos(start)
        a=np.frombuffer(f.readframes(math.ceil(n*speed)+2),"<i2").reshape(-1,2).astype("f")/32768.
    positions=np.arange(n)*speed
    check(positions[-1]<len(a),row['cue_id'])
    index=np.arange(len(a))
    return np.stack([np.interp(positions,index,col) for col in a.T],-1)


def tone(x,lo,hi):
    # 前後に余白を取り、両端をつなげずに帯域を整える。
    n=len(x)+6400
    spectrum=np.fft.rfft(x,n,axis=0)
    hz=np.fft.rfftfreq(n,1./RATE)
    highpass=(1.+(lo/np.maximum(hz,.001))**6)**-.5
    lowpass=(1.+(hz/hi)**8)**-.5
    return np.fft.irfft(spectrum*(highpass*lowpass)[:,None],n,axis=0)[:len(x)]


def friction(n,key,material):
    # 綱は繊維の束、甲板は荷重のたまる継ぎ目。短い滑りが幾度か途切れる。
    rng=np.random.default_rng(key)
    a=np.arange(n)/n
    taps=np.zeros(n)
    pattern={
        1250: ((.19,.067,.30),(.46,.087,.67),(.61,.06,1.),(.8,.04,.42)),
        1497: ((.29,.10,.94),(.53,.053,.58),(.67,.082,.72)),
        1531: ((.17,.069,.4),(.31,.105,.66),(.58,.12,.92),(.79,.073,.43)),
        1573: ((.21,.092,.88),(.51,.125,.73),(.75,.08,.32)),
        1907: ((.31,.14,.85),(.53,.045,.29),(.7,.089,.57))
    }.get(key,((.29,.13,.89),(.57,.11,.67),(.76,.06,.25)))
    pressure=sum(h*np.exp(-.5*((a-x)/w)**2) for x,w,h in pattern)
    # 机の乾いた堅木に比べ、濡れた甲板は低く長く響かせる。
    gap,scale,loss,bundles,grit={
        "cord":(51,1.87,1.,5,.032),
        "wood":(24,.79,1.07,2,.029),
        "stand":(12,1.24,1.51,2,.012),
    }[material]
    for bundle in range(bundles):
        i=int(rng.integers(0,240))
        while i<n-95:
            impulse=rng.uniform(.18,1.08)/(1.+.71*bundle)
            taps[i]+=impulse
            taps[i+int(rng.integers(12,94))]-=impulse*rng.uniform(.21,.91)
            local=(.59+.9*pressure[i]+.22*math.sin(29.*a[i]+bundle))
            i+=round(RATE/(gap*local*rng.uniform(.64,1.6)))
    taps+=rng.standard_normal(n)*grit
    taps*=pressure**1.23
    # 短い反射は左右で遅れを変え、直達音の定位は pan で決める。
    t=np.arange(round(RATE*.11))/RATE
    impulse=np.zeros(len(t))
    for hz,level,decay in [(127,.43,66.),(216,.80,76.),(359,.75,91.),(457,.38,102.),
                            (611,.41,118.),(983,.21,156.),(1511,.15,212.),(2624,.13,332.),(4903,.081,598.)]:
        freq=hz*rng.uniform(.85,1.13)*scale
        impulse+=level*np.exp(-t*loss*decay)*np.sin(math.tau*freq*t)
    # 同じ厚みの板でも節・年輪で局所的に異なる響き。高い音ほど早く消える。
    for freq in np.exp(rng.uniform(np.log(230.),np.log(4000.),25)):
        impulse+=.208*np.exp(-t*loss*(102.+.164*freq))*np.sin(math.tau*freq*t)
    length=n+len(t)
    sig=np.fft.irfft(np.fft.rfft(taps,length)*np.fft.rfft(impulse,length),length)[:n]
    result=np.column_stack((sig,sig))
    for channel,delays in enumerate(((197,549,831),(273,417,996))):
        for lag,gain in zip(delays,(.162,.13,.068)):
            result[lag:,channel]+=sig[:-lag]*gain
    return result


def ramp(t):
    return np.sin(np.clip(t,0.,1.)*math.pi*.5)**2


class Mix:
    def __init__(self):
        self.old=v8()
        self.library,self.rights=audit()
        self.audio=np.zeros((EXTENT,2),float)
        self.log=[]

    def lay(self,label,key,g,frames,at,speed,band,level,pan,attack,release):
        n=frames*SPF
        start=sample(g)-SPLICE
        check(0<=start<start+n<=EXTENT,label)
        if key in ("wood","cord","stand"):
            sound=friction(n,g,key)
        else:
            check(key in self.rights,key)
            sound=segment(self.library[key],at,n,speed)
        shape=tone(sound,*band)
        # 動く音はカメラ内の位置を左右に反映。立ち上がりと残響を標本単位で切る。
        t=np.arange(n)/RATE
        env=ramp(t/attack)*ramp(t[::-1]/release)
        pan=np.broadcast_to(np.asarray(pan),(2,)).tolist()
        pos=np.linspace(*pan,n)
        gain=10.**(level/20.)/max(.000001,rms(shape*env[:,None]))
        pair=np.stack([np.sqrt(1.-pos),np.sqrt(1.+pos)],1)
        block=shape*(env[:,None]*gain)*pair
        self.audio[start:start+n]+=block
        self.log.append(dict(label=label,source=key,G=g,start=sample(g),frames=frames,seconds=at,
                       speed=speed,band=band,db=level,pan=pan,attack=attack,release=release,
                       peak_db=db(peak(block)),peak_G=g+int(np.argmax(np.abs(block))//(2*SPF)),
                       sha256=tracks(block)))

    def overlap(self):
        # 編集点の外側には手を加えない。44秒側にV8の前後を延長し、同じ波形で出入りする。
        for tag,n in (('in',19*SPF),('out',43*SPF)):
            if tag=='in':
                section=self.audio[:n]
                before=self.old[SPLICE:SPLICE+n]
            else:
                section=self.audio[-n:]
                before=self.old[SPLICE-n:SPLICE]
            d=np.linspace(0.,1.,n)
            p=ramp((d-.037)/.919)
            if tag=='out':
                p=p[::-1]
            section[:]=section*np.sqrt(p[:,None])+before*np.sqrt(1.-p[:,None])

    def cue(self):
        put=self.lay
        # 帆が開く前の一本のきしみと、月の最後の透過に合わせた船上の空気。
        put("夜気","room",1231,116,34.,1.,(83,3500),-48.,0.,.32,1.4)
        put("索が張る","cord",1250,21,0,1.,(153,5090),-36.9,(-.53,-.06),.102,.22)
        put("繊維の擦れ","graphite",1251,19,3.446,.82,(495,4520),-45.5,(-.42,-.12),.131,.204)
        put("帆の向こうの海","surf",1248,114,39.1,.74,(68,1720),-36.,-.08,1.52,1.1)
        put("帆布のはためき","grass",1269,60,1.8,1.47,(87,3600),-36.,(.49,-.29),.61,.93)
        put("風を受ける帆","swish",1319,23,.024,.57,(54,1480),-34.3,-.19,.011,.52)
        put("帆脚の張り","ruler",1318,17,.088,.55,(64,635),-34.6,-.23,.028,.39)
        # 主波を少し下げ、船首から抜けていく泡と木の共鳴を別々に動かす。
        put("水際のうねり","surf",1319,230,40.8,.85,(40,7070),-27.6,(-.21,.15),.49,1.69)
        put("打ち砕ける水","surf",1331,74,20.61,1.22,(188,8670),-31.,(-.14,.09),.25,1.)
        put("船首の泡","hose",1346,161,7.25,1.13,(500,9500),-39.,(.013,.69),1.21,.73)
        put("帆走","grass",1330,220,1.96,.81,(48,1460),-40.,-.24,1.34,1.98)
        put("甲板の下の波","surf",1460,248,10.27,.81,(63,3200),-35.4,(.12,-.21),1.51,2.93)
        put("木組み","wood",1497,34,0.,1.,(92,2790),-36.1,-.31,.22,.34)
        put("傾く甲板","wood",1531,30,0.,1.,(81,3870),-34.6,-.16,.21,.28)
        put("揺れ戻し","wood",1573,34,0.,1.,(93,2740),-37.,-.29,.19,.53)
        put("船室","room",1593,152,21.,1.,(79,1730),-46.,0.,1.29,1.12)
        put("測定具を開く","graphite",1642,31,3.25,.89,(297,3280),-44.4,(.33,.06),.25,.28)
        put("針の圧","ruler",1713,5,.159,.995,(145,2790),-38.5,-.18,.0021,.145)
        put("紙に残る点","graphite",1713,9,11.114,.77,(501,5250),-40.3,-.17,.006,.184)
        # 陸の乾いた紙、木の架台。月面に波や風を持ち越さない。
        put("紙から離れる針と袖","graphite",1751,33,14.012,.91,(333,4780),-42.7,(-.17,.003),.16,.51)
        put("書斎","room",1736,274,44.,1.,(95,4999),-45.,0.,.83,2.38)
        put("二枚目の素描","graphite",1815,24,3.138,.81,(235,4520),-43.2,(.21,-.15),.23,.37)
        put("木製の受け","stand",1907,32,0.,1.,(136,3272),-42.3,(.14,-.29),.165,.52)
        put("鏡筒の支点","ruler",1930,16,.087,.42,(98,930),-49.1,-.17,.057,.42)
        put("接眼部","room",1977,94,60.,.56,(80,357),-52.,0.,.71,1.36)
        # 同じ木の微かな残響を低域から解く。音高のある旋律は作らない。
        put("架台の余韻","room",2023,389,12.1,.57,(44,174),-50.6,0.,1.61,8.2)
        put("光がつながる","thud",2123,43,10.502,.237,(29,546),-36.5,-.18,.54,1.17)
        put("開ける視野","room",2123,118,45.,.66,(181,2445),-47.,0.,.523,3.21)
        put("夜へ戻る","room",2400,151,48.,1.,(55,1980),-47.,0.,2.38,.69)
        # 照準の12コマだけ木のきしみが途切れる。波は約5 dB引き、無音にはしない。
        stage=self.audio[sample(1551)-SPLICE:sample(1581)-SPLICE]
        stage*=10.**(-5.4/20.*ramp(np.linspace(0.,2.,len(stage)).clip(0.,1.))[:,None]*
                      ramp(np.linspace(2.,0.,len(stage)))[:,None])
        self.overlap()

    def save(self,dest):
        dest.mkdir(parents=True,exist_ok=False)
        original=self.old
        new=self.audio.astype("<f4")
        check(peak(new)<.83 and np.isfinite(new).all(),db(peak(new)))
        result=np.concatenate([original[:SPLICE],new,original[SPLICE:]])
        pcm(dest/"insert.wav",new)
        pcm(dest/"master.wav",result)
        out=raw(dest/"master.wav")
        check(len(out)==N*SPF and np.array_equal(out,result),"音声書き出し")
        check(np.array_equal(out[:SPLICE+1024],original[:SPLICE+1024]) and
              np.array_equal(out[SPLICE+EXTENT-1024:],original[SPLICE-1024:]),"V8音声端")
        old=load(SFX/"cues.json")["cues"]
        split=[]
        for row in old:
            start=sample(row['frame'])
            length=round(RATE*row['duration_sec'])
            if start<SPLICE<start+length:
                split.append(dict(label=row["label"],first=start,before=SPLICE-start,
                                  resume=SPLICE+EXTENT,after=start+length-SPLICE))
        check(len(old)==199 and [d['label'] for d in split]==["薄暮に鎮まる風","夜の凪"],"境界の既存音")
        for r in old:
            g=r["frame"]
            r.update(old_G=g,frame=from_v8(g),sample=sample(from_v8(g)))
        save(dest/"cues.json",dict(prior=old,insert=self.log,duck=dict(start=1551,at=1566,stop=1581,db=-5.4),splice=dict(start=SPLICE,
             length=EXTENT,in_frames=19,out_frames=43,split=split),pcm=sha(dest/"master.wav"),
             legacy=OLD_WAV,source_book_sorted_json=OLD_BOOK,new_peak_db=db(peak(new)),new_rms_db=db(rms(new)),
             head=tracks(original[:SPLICE]),tail=tracks(original[SPLICE:])))
        right=self.rights
        uses=Counter(t['source'] for t in self.log)
        credits=['Dear Mars　OP V9 改訂1　音の出典','',
                 '管制音声　Google AI Studio / Gemini 3.8 Flash TTS / Charon',
                 '既存 V8 の音声を維持。2026-12-29 収録の6語を含む。挿入部に楽曲・台詞なし。',
                 '船の索と木材のきしみは摩擦のパルスと共鳴を計算した効果音。',
                 '録音は以下の CC0 音源を使用。件数は V8 と挿入部の配置数。','']
        for key,row in sorted(right.items()):
            meta=row["metadata"]
            row["insert_count"]=uses[key]
            credits.extend([f"{meta['title']}　{meta['author']}　{row['count']}＋{uses[key]}件",
                            meta["url"],row['license'],""])
        save(dest/"rights.json",right)
        (dest/"credits.txt").write_text("\n".join(credits)+"\n")
        print(len(self.log),len(result),round(db(peak(new)),2),round(db(rms(new)),2),sha(dest/'master.wav'))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("tag",help="音声を保存する新しいフォルダ名")
    args=parser.parse_args()
    mixer=Mix()
    mixer.cue()
    mixer.save(OUT/args.tag)
