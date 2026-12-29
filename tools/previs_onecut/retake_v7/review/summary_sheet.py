"""監督が指定した5点を、上映ファイルの抽出画像と実際の通信波形で一枚に並べる。"""
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont
import boards
from boards import OUT,tl,media,extract,clk

NAME='Dear_Mars_v7_changes.jpg'
FONTS=Path('/System/Library/Fonts')
INK='#f7f4ef'
PAPER='#0f1115'
MUTED='#b0b6be'
AMBER='#f8a67a'
LINE='#373c45'
W,H=1920,3100
LEFT,RIGHT=414,1150
FULL=(0,0,1280,720)

# 4行目は旧版と新版の「発射の最終コマ」。ほかは共通の時刻または同じ動作。
MOMENTS=[
    ('左手','00:49','顎を下から支える姿勢。|親指と人差し指、|手首の角度を比較。',1471,1471,(746,235,1274,532)),
    ('発射管制','01:05','英語のカウント開始。|最後の強勢で点火。|写真はその８コマ後。',2016,2061,FULL),
    ('氷片','01:14','離床から同じ時間、|同じ画角で機体に沿って|降る霜を比較。',2176,2221,(214,0,1142,522)),
    ('煙の切り替え','01:16','発射の最後のコマ。|斜め下の視点を保ち、|煙だけで画面を覆う。',2536,2280,FULL),
    ('月面の接写','01:18','旗が入る前の砂。|約 9.8 cm の範囲に寄り、|影と足跡を外す。',2598,2342,FULL),
]


@lru_cache
def face(style,size):
    font={'mono':'Menlo.ttc','title':'Supplemental/Baskerville.ttc'}.get(style)
    if font:
        path=FONTS/font
    else:
        path=next(FONTS.glob(f'*角*シック W{style}.ttc'),None) or next(FONTS.glob(f'* W{style}.ttc'))
    return ImageFont.truetype(str(path),size)


def compose(reader,target,testing=False):
    canvas=Image.new('RGB',(W,H),PAPER)
    draw=ImageDraw.Draw(canvas)
    def label(x,y,msg,size=23,color=INK,style=5,anchor='lm',maximum=None):
        font=face(style,size)
        box=draw.textbbox((x,y),msg,font=font,anchor=anchor)
        assert box[0]>=0 and box[2]<=W and 0<=box[1]<box[3]<=H,msg
        if maximum:
            assert box[2]-box[0]<=maximum,(msg,box)
        draw.text((x,y),msg,fill=color,font=font,anchor=anchor)
    def rule(y):
        draw.line((50,y,W-50,y),fill=LINE,width=2)
    def picture(side,g,x,y,box,size):
        frame=reader(side,g)
        assert frame.size==(1280,720) and frame.mode=='RGB'
        canvas.paste(frame.crop(box).resize(size,Image.Resampling.LANCZOS),(x,y))

    label(50,82,'Dear Mars',86,INK,'title')
    label(496,84,'オープニング　改訂５点',33,INK,6)
    label(W-50,85,'V7   /   01:46:20      30 fps     1280 × 720' if not testing else 'LAYOUT TEST',24,AMBER,'mono','rm')
    rule(150)
    label(50,198,'分・秒・コマ',21,MUTED)
    label(LEFT,197,'V6',26,MUTED,'mono')
    label(LEFT+66,198,'改訂前',22,MUTED)
    label(RIGHT,197,'V7',26,AMBER,'mono')
    label(RIGHT+66,198,'今回の試写',22,AMBER)
    y=235
    for n,(title,cue,copy,a,b,rect) in enumerate(MOMENTS,1):
        label(50,y+41,f'0{n}    /    {cue}',24,AMBER,'mono')
        label(50,y+114,title,39,INK,6,maximum=348)
        for i,line in enumerate(copy.split('|')):
            label(50,y+194+i*44,line,23,MUTED,maximum=340)
        for ver,(g,x) in enumerate(((a,LEFT),(b,RIGHT))):
            picture(ver,g,x,y,rect,(720,405))
            label(x,y+429,extract.timecode(g)+'    G'+str(g),21,AMBER if ver else MUTED,'mono')
        y+=465
        if n==2:
            observed=tl.read(OUT/'sound/monitor.json')
            cues=observed['words']
            stems=tl.read(OUT/'sound/stems.json')
            radio=OUT/'sound/dispatch.wav'
            assert stems['tx_sha']==tl.sha(radio)
            signal=np.frombuffer(subprocess.check_output([*media.START,'-i',str(radio),'-f','f32le',
                '-ac','1','-ar','48000','pipe:1']),'<f4')
            start=stems['voice_sample']
            assert len(signal)==stems['end_sample']-start
            label(50,y+27,'管制の声',24,INK)
            label(50,y+75,'点火   01:08.400',22,AMBER)
            line=y+68
            width=W-50-LEFT
            def offset(s):
                return LEFT+int(round((s-start)/len(signal)*width))
            samples=np.linspace(0,len(signal),width,endpoint=False,dtype=int)
            draw.line((LEFT,line,W-50,line),fill=LINE,width=2)
            gain=43/np.max(abs(signal))
            for j,(bot,top) in enumerate(zip(np.minimum.reduceat(signal,samples),np.maximum.reduceat(signal,samples))):
                draw.line((LEFT+j,line-top*gain,LEFT+j,line-bot*gain),fill='#ecbb9b')
            for c in cues:
                x=offset(c['accent'])
                label(x,y+10,c['word'],22,INK,'mono','mm')
            x=offset(clk.sample(clk.EVENTS['ignition']))
            assert cues[-1]['accent']==clk.sample(clk.EVENTS['ignition'])
            draw.line((x,y+29,x,y+112),fill=INK,width=3)
            y+=135
        if n<5:
            rule(y-5)
            y+=14
    label(50,y+67,'接地から全景へ',32,INK,6)
    label(50,y+131,'ポールが刺さった後に',23,MUTED)
    label(50,y+173,'引き、影を入れる。',23,MUTED)
    for i,(g,text) in enumerate(((2380,'飛砂'),(2429,'人影'),(2453,'全景'))):
        x=LEFT+i*496
        picture(1,g,x,y,FULL,(464,261))
        label(x,y+291,'V7   '+extract.timecode(g),21,AMBER,'mono')
        label(x+464,y+291,text,21,MUTED,5,'rm')
    target.parent.mkdir(exist_ok=True,parents=True)
    canvas.save(target,quality=96,subsampling=0,optimize=True)


def publish(take):
    assert take.isidentifier()
    review=OUT/'review'/take
    contact=tl.read(review/'contact.json')
    assert contact['film']==tl.sha(OUT/'prints'/take/boards.FILM)
    assert contact['baseline']==boards.OLD_SHA
    roots=[OUT/'reference/selected',review/'selected']
    index=[tl.read(folder/'frames.json') for folder in roots]
    used=[]
    def read(side,g):
        row=index[side][str(g)]
        file=roots[side]/f'{g:04}.png'
        assert tl.sha(file)==row['sha256']
        used.append(dict(version=6+side,G=g,sha256=row['sha256']))
        with Image.open(file) as source:
            return source.convert('RGB')
    compose(read,review/NAME)
    receipt=dict(file=NAME,sha256=tl.sha(review/NAME),film=contact['film'],frames=used)
    tl.dump(review/'changes.json',receipt)
    print(NAME,'上映用の抽出原画',len(used),flush=True)


if __name__=='__main__':
    publish(sys.argv[1])
