"""監督用の索引。私用の通し版から復号したコマだけを使い、画像外に時刻を記す。"""
import argparse
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageFont, ImageDraw
from clock9 import OUT, FILM, N, TITLES, check, load, sha, save, timecode

INK = '#f7f0e0'
LIGHT = '#c2ced5'
TIME = '#9fd5e6'
GOLD = '#ecc183'
LINE = '#34424d'
PAPER = '#0a1119'
WIDTH, HEIGHT = 2064, 2134
X, COL, W, H = 74, 484, 464, 261
NAME = 'Dear_Mars_v9_changes.jpg'


@lru_cache(maxsize=32)
def face(kind, size):
    root = Path('/System/Library/Fonts')
    pattern = {'title':'Supplemental/Georgia Italic.ttf','serif':'*明朝*.ttc',
               'text':'*角*W4.ttc','mono':'Menlo.ttc'}[kind]
    return ImageFont.truetype(str(next(root.glob(pattern))),size)


def folio(folder, view, dest):
    dest.mkdir(parents=True,exist_ok=True)
    source = folder/FILM
    spec = load(view/'decode.json')
    check(spec['frames']==N and spec['sha256']==sha(source),'復号した通し版')
    card = Image.new('RGB',(WIDTH,HEIGHT),PAPER)
    draw = ImageDraw.Draw(card)
    used = []
    def title(x,y,words,kind,size,color=INK,align='l',limit=None):
        font = face(kind,size)
        bounds = draw.textbbox((x,y),words,font=font,anchor=align+'m')
        check(0<=bounds[0] and bounds[2]<=WIDTH and 0<=bounds[1] and bounds[3]<=HEIGHT,words)
        if limit:
            check(bounds[2]-bounds[0]<=limit,words)
        draw.text((x,y),words,font=font,fill=color,anchor=align+'m')
    def rule(y):
        draw.line((X,y,WIDTH-X,y),fill=LINE,width=2)
    def row(y, numbers, labels, first=0):
        for i,(g,label) in enumerate(zip(numbers,labels,strict=True)):
            x = X+i*COL
            still = view/f'G{g:04}.png'
            with Image.open(still) as img:
                check(img.size==(1280,720),g)
                card.paste(img.resize((W,H),Image.Resampling.LANCZOS),(x,y))
            used.append(dict(G=g,time=timecode(g),sha256=sha(still)))
            shift = 0
            if first:
                title(x,y+H+31,f'{first+i:02}','mono',25,GOLD)
                shift = 53
            title(x+shift,y+H+30,label,'text',25,limit=W-shift)
            title(x,y+H+72,timecode(g),'mono',22,TIME)
            title(x+W,y+H+72,f'G{g}','mono',21,LIGHT,'r')
    def section(y,number,head,sub):
        rule(y)
        title(X,y+48,number,'mono',23,GOLD)
        title(X+59,y+48,head,'serif',35)
        title(WIDTH-X,y+48,sub,'text',22,LIGHT,'r',1000)
    title(X,83,'Dear Mars','title',75)
    title(X+461,86,'航海と天体観測','serif',50)
    title(WIDTH-X,65,'V9 R1   /   A   /   30 fps','mono',24,GOLD,'r')
    title(WIDTH-X,112,'試写用　　02:30:04　　4,504コマ','text',23,LIGHT,'r')
    section(161,'I','月明かりをたどる8カット','本編の 00:41:00 から44秒間。時刻は各画像の分・秒・コマ。Gは本編の通し番号。')
    row(250,[1275,1396,1566,1640],TITLES[:4],1)
    row(620,[1855,1955,2201,2492],TITLES[4:],5)
    section(994,'II','白い点が山に変わる','白点の位置を保ち、右からの光が山腹を照らすのを待つ。')
    row(1084,[2035,2095,2138,2162],['暗い側に離れた光','頂上に光が広がる','稜線が明るい側に届く','左に落ちる山の影'])
    section(1457,'III','満月の引きをつなぐ','左の2枚は旧G1230からの入り。右の2枚は旧G1231への戻り。')
    row(1547,[1230,1231,2550,2551],['元の満月','帆が入る前の月','月相を送り終えた満月','元の夜の海へ'])
    rule(1928)
    title(X,1981,'後半の音と動き','serif',33)
    for i,(g,name) in enumerate([(3177,'管制の five'),(3327,'点火'),(3453,'固定解除'),(3678,'旗竿の接地')]):
        x = X+385+i*391
        title(x,1976,timecode(g),'mono',24,TIME)
        title(x,2020,name,'text',24,INK)
        title(x+174,1976,'G'+str(g),'mono',21,LIGHT)
    title(X,2091,'本人試写用　　採用済みの構成に基づく演出確認版','text',20,GOLD)
    title(WIDTH-X,2091,FILM,'mono',20,LIGHT,'r')
    output = dest/NAME
    card.save(output,quality=96,subsampling=0,optimize=True)
    with Image.open(output) as img:
        img.verify()
    save(folder/'review/folio.json',dict(source=spec['sha256'],name=NAME,sha256=sha(output),frames=used))
    print(NAME,sha(output),flush=True)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('tag')
    args = p.parse_args()
    home = OUT/args.tag
    folio(home,home/'view'/Path(FILM).stem,home)
