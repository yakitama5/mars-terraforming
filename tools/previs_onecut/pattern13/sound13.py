"""パターン13の効果音。両端は改訂1の浮動小数標本を保ち、独立した新テイクに出力する。"""
import argparse
from collections import Counter
import re
import numpy as np
from film import OUT
from clock9 import (N, RATE, SPF, CUT, EXTRA, check, sample, load, save, sha, SFX)
from foley import Mix, SPLICE, EXTENT, raw, pcm, tracks, peak, rms, db, tone, ramp
from acoustics import contact

R1=OUT.parent/"FoleyR1"
R1_PCM="04a05dc7a30b8f8c667c64b8a84e8776d68ffe4c07923cb29090adb6d57c37e8"
R1_BOOK="d64847a147edebc218408cd98edd1ff99f637401a2b4ebb6946d90aeaa890ac7"
FIRST,NEXT=1291,2371


class Voyage(Mix):
    def __init__(self):
        super().__init__()
        check(sha(R1/"cues.json")==R1_BOOK and sha(R1/"master.wav")==R1_PCM,"改訂1の音声と編集票")
        self.book=load(R1/"cues.json")
        self.levels=[]

    def inherit(self,indices):
        for i in indices:
            src=self.book['insert'][i]
            self.lay(*(src[k] for k in ("label","source","G","frames","seconds","speed","band",
                                        "db","pan","attack","release")))
            check(self.log[-1]['sha256']==src['sha256'],src['label'])
            self.log[-1]['inherited']=i

    def local(self,label,material,g,frames,band,level,pan,attack=.0018,release=.092):
        n=SPF*frames
        x=sample(g)-SPLICE
        check(0<=x<x+n<=EXTENT,label)
        audio=contact(n,g,material)
        t=np.arange(n)/RATE
        env=ramp(t/attack)*ramp(t[::-1]/release)
        pos=np.broadcast_to(np.asarray(pan),(2,)).tolist()
        shift=np.linspace(*pos,n)
        image=np.stack([np.sqrt(1.-shift),np.sqrt(1.+shift)],1)
        signal=tone(audio,*band)*env[:,None]
        wave=signal*image*(10.**(level/20.)/rms(signal))
        self.audio[x:x+n]+=wave
        self.log.append(dict(label=label,source=material,G=g,start=sample(g),frames=frames,seconds=0.,
                     speed=1.,band=band,db=level,pan=pos,attack=attack,release=release,sha256=tracks(wave),
                     peak_db=db(peak(wave)),peak_G=g+int(np.argmax(np.abs(wave))//(2*SPF))))

    def duck(self,title,a,b,c,d,level):
        begin=sample(a)-SPLICE
        last=sample(d)-SPLICE
        t=np.arange(last-begin)/SPF+a
        f=ramp((t-a)/(b-a))*ramp((d-t)/(d-c))
        self.audio[begin:last]*=10.**(level/20.*f[:,None])
        self.levels.append(dict(label=title,start=a,full=b,until=c,stop=d,db=level,
                                prior=[q['label'] for q in self.log if q['G']<d and q['G']+q['frames']>a]))

    def cue(self):
        put=self.lay
        fx=self.local
        # 帆の向こうの夜気は改訂1と同じ録音位置。帆が抜ける直前に低い索の張りを置く。
        self.inherit(range(7))
        put("船腹を伝ううねり","surf",1306,216,40.8,.888,(39,6870),-28.3,(-.13,.14),.86,1.76)
        put("手前の砕波","surf",1335,74,20.61,1.221,(171,9628),-31.8,(-.31,.11),.19,1.26)
        put("船首に寄る泡","hose",1333,112,7.18,1.09,(417,9385),-41.,(.426,-.61),.86,.71)
        put("横風","grass",1338,211,1.43,.826,(44,1780),-42.6,(.09,-.33),1.04,2.15)
        put("波頭から甲板へ","surf",1393,251,10.1,.876,(62,3520),-33.4,(.09,-.223),1.49,2.94)
        put("梁の軋み","wood",1406,35,.0,1.,(84,2930),-39.3,(.175,-.445),.24,.41)
        put("揺れ戻す綱","cord",1431,25,.0,1.,(158,4010),-44.1,(-.271,.023),.15,.36)
        put("舷に当たる波","surf",1511,169,44.13,.74,(39,1688),-42.4,(-.33,.131),1.41,2.91)
        put("船尾の木組み","wood",1524,34,.0,1.,(64,2763),-42.4,(.137,-.19),.18,.31)
        put("遠のく甲板","wood",1596,43,.0,1.,(63,1479),-43.6,(-.153,.059),.27,.66)
        self.duck("星を捉えて動きが止まる",1455,1476,1499,1520,-4.82)
        self.duck("船尾灯へ寄り風除けを通る",1567,1588,1610,1643,-6.34)
        fx("測角器を上げる袖","wool",1436,27,(334,3131),-46.6,(-.162,.021),.12,.31)
        fx("測角器の吊り環","loop",1447,11,(279,7413),-42.7,-.181)
        fx("照準尺を押さえる","pivot",1474,10,(179,4689),-47.6,-.175)
        fx("手を返す袖","wool",1503,21,(227,5317),-42.8,(-.28,.116),.117,.297)
        fx("甲板を踏み替える","foot",1521,12,(61,1835),-42.1,.028)
        fx("体重を移す","foot",1540,11,(73,2247),-43.6,-.059)
        fx("両足で踏ん張る","foot",1563,11,(81,1760),-47.4,-.163)
        # 踏み替えから息をつくまで、甲板の低い軋みを引いて指針の先の音を残す。
        self.duck("裏の目盛りを読む",1526,1539,1552,1569,-3.15)
        self.duck("吊り環から船尾灯に顔を上げる",1550,1563,1573,1586,-3.75)
        fx("盤面を返した手の止まり","loop",1525,11,(223,6812),-44.1,.105)
        put("舷の上の真鍮","metal",1525,5,.002,.796,(950,6443),-57.1,.103,.0023,.131)
        fx("振れる環の戻り","pivot",1531,8,(311,3598),-49.9,.093)
        fx("刻みをなぞって指針を押さえる","index",1534,18,(309,7430),-44.9,(-.158,-.126),.051,.103)
        # 芯に寄るにつれ外の風は消える。同じ炎の揺れを工房側まで引き継ぐ。
        put("船尾灯の風除け","room",1593,154,21.,1.,(79,1820),-45.7,.0,1.29,1.96)
        fx("油がはぜる","wick",1582,171,(116,6910),-45.3,(.107,-.034),1.69,1.93)
        put("ガラスを撫でる風","grass",1641,106,3.864,.78,(49,1070),-47.7,(-.004,.017),1.224,1.09)
        put("工房に入る","room",1694,336,41.,.891,(91,4942),-45.4,.0,1.62,1.53)
        put("光が横切る空気","swish",1728,26,.028,.616,(206,2846),-49.4,(-.42,.359),.099,.637)
        fx("磨いた縁を指で支える","finger",1758,13,(337,4790),-50.6,.103)
        fx("硝子を傾ける袖","wool",1780,34,(267,2967),-49.2,(.35,.014),.113,.721)
        put("小さく灯る芯","room",1775,147,64.23,.91,(483,7420),-53.1,(-.324,-.615),1.41,1.26)
        fx("腕を下ろす袖","wool",1850,36,(183,3905),-45.4,(.03,-.063),.328,.46)
        fx("研磨皿にレンズを置く","grindstone",1895,13,(136,6565),-46.5,-.052)
        put("研磨皿の木口に伝わる重さ","ruler",1893,12,.091,.87,(121,2640),-47.6,-.076,.063,.221)
        fx("湿らせた布で磨く","slurry",1901,51,(187,6698),-40.9,(.04,-.117),.109,.158)
        put("机にかかる荷重","stand",1924,39,.0,1.,(106,2616),-46.1,(.143,-.203),.247,.538)
        fx("砂床から離れるレンズ","meniscus",1954,11,(149,5618),-52.7,.014,.056,.089)
        fx("ガラスを離す袖","wool",1955,39,(297,4379),-48.1,(-.105,-.46),.103,.478)
        fx("レンズを持ち直す指","finger",1971,11,(179,4029),-49.6,-.187)
        # 下受けにはフェルトがある。手応えを短く残し、指が離れるまで響かせない。
        fx("対物を下受けに収める","cell",1985,9,(156,6390),-45.1,-.032)
        # 本棚を通る間も同じ部屋の反射音。調整棒と接眼筒の音を手の動作に合わせる。
        put("窓際の夜気","room",1931,343,63.,.91,(56,3857),-44.6,(-.094,.103),1.487,2.21)
        put("柱の陰へ","vent",1980,79,25.3,.789,(46,571),-44.,(-.145,.176),.671,.947)
        put("架台の回頭","stand",2040,40,.0,1.,(131,1736),-45.1,(.057,.203),.278,.69)
        fx("調整棒の止め","brake",2076,10,(135,2984),-46.7,.079)
        fx("目を寄せる衣擦れ","wool",2083,52,(227,2340),-48.8,(.0,-.207),.57,.59)
        fx("握りを深める革","leather",2117,44,(129,2769),-50.6,(-.15,.04),.179,.347)
        fx("合焦環を回す","advance",2178,21,(146,3871),-47.6,(.14,.309),.093,.106)
        fx("合焦環を少し戻す","settle",2196,15,(161,3257),-50.3,(.304,.231),.064,.093)
        self.duck("発見の静けさ",2164,2181,2204,2226,-4.3)
        fx("顔を離す布の擦れ","wool",2207,32,(219,2270),-54.2,(-.043,-.473),.372,.487)
        fx("接眼筒から指を離す","lift",2210,16,(148,3370),-51.7,(.34,.173),.047,.267)
        fx("右手を下ろす袖","wool",2229,27,(137,1943),-52.1,(.239,.415),.258,.416)
        put("覗き込む吐息","mask",2128,41,.226,1.151,(303,2046),-55.1,(-.146,-.37),.315,.73)
        # 瞼、眉、開いた唇の順。息の始まりだけを間近に残し、筒へ向くとすぐに引く。
        put("わずかに息をのむ","mask",2213,25,10.341,1.193,(306,2642),-50.1,(-.079,-.374),.183,.491)
        put("鏡筒の奥","room",2227,101,61.6,.587,(78,613),-47.1,.0,.871,1.79)
        put("奥へ抜ける空気","vent",2254,71,9.3,.696,(44,829),-40.6,.0,.977,.81)
        put("対物の先で広がる光","thud",2289,45,10.47,.247,(29,585),-36.8,.0,.56,.871)
        put("消える音の縁","room",2283,62,45.,.674,(196,2945),-47.,.0,.519,1.46)
        # 既存の低域の減衰と次の部屋を維持。月面で新たな地上の環境音を立てない。
        self.inherit((25,28))
        self.overlap()


    def write(self,dest):
        dest.mkdir(parents=True,exist_ok=False)
        region=self.audio.astype("<f4")
        check(peak(region)<.83 and np.isfinite(region).all(),"効果音の最大値")
        film=np.concatenate((self.old[:SPLICE],region,self.old[SPLICE:]))
        before=raw(R1/"master.wav")
        check(film.shape==before.shape==(N*SPF,2),"全編の長さ")
        check(np.array_equal(film[:sample(FIRST)],before[:sample(FIRST)]) and
              np.array_equal(film[sample(NEXT):],before[sample(NEXT):]),"新36秒の外の波形")
        pcm(dest/"insert.wav",region)
        pcm(dest/"master.wav",film)
        check(np.array_equal(raw(dest/"master.wav"),film),"書き出し標本")
        self.log.sort(key=lambda x:x['G'])
        book=dict(self.book,insert=self.log,duck=self.levels,new_peak_db=db(peak(region)),
            new_rms_db=db(rms(region)),pcm=sha(dest/"master.wav"),base_revision=R1_PCM,
            interval=[FIRST,NEXT-1],unchanged=[tracks(film[:sample(FIRST)]),tracks(film[sample(NEXT):])],
            revision=2)
        save(dest/"cues.json",book)
        credits=['Dear Mars　OP V9 改訂2　音の出典','',
                 '管制音声　Google AI Studio / Gemini 3.8 Flash TTS / Charon',
                 'V8の6語を維持。パターン13の36秒は効果音のみ。',
                 '索、木組み、足、衣擦れ、燈芯、測角器、研磨と鏡筒の接触音は摩擦と反射、減衰を計算。',
                 '以下は権利台帳と原音を照合したCC0録音。件数はV8と第3章挿入の配置数。','']
        uses=Counter(t['source'] for t in self.log)
        for key,row in sorted(self.rights.items()):
            m=row['metadata']
            row['insert_count']=uses[key]
            credits.extend([f"{m['title']}　{m['author']}　{row['count']}＋{uses[key]}件",
                            m['url'],row['license'],""])
        save(dest/"rights.json",self.rights)
        (dest/"credits.txt").write_text("\n".join(credits)+"\n")
        print(len(self.log),len(film),round(db(peak(region)),2),round(db(rms(region)),2),book['pcm'])


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("take")
    args=cli.parse_args()
    check(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",args.take),"テイク名")
    mixer=Voyage()
    mixer.cue()
    mixer.write(OUT/"Sound"/args.take)
