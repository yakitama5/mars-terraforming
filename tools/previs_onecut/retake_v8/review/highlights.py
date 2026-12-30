"""復号後の画と同じタイムコードで、試写で開きたい瞬間を1枚にまとめる。"""
from functools import lru_cache
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

from boards import Frames,tiles,peer,timecode,clk,OUT
from catalog import CHANGES

BG = '#101115'
PAPER = '#f3eee9'
SOFT = '#bcbcc6'
ROSE = '#ffb184'
RULE = '#414249'
W,L,R = 1992,96,1896
FONTS = Path('/System/Library/Fonts')


@lru_cache
def face(size,weight):
    if weight=='mono':
        path = FONTS/'Menlo.ttc'
    elif weight=='title':
        path = FONTS/'Supplemental/Baskerville.ttc'
    else:
        path = next(FONTS.glob(f'*角*シック W{weight}.ttc'))
    return ImageFont.truetype(str(path),size)


def poster(get):
    image = Image.new('RGB',(W,2688),BG)
    ink = ImageDraw.Draw(image)

    def text(x,y,message,size=27,color=PAPER,weight=5,right=False,width=None):
        coords = x,y
        params = dict(font=face(size,weight),anchor='rm' if right else 'lm')
        x0,y0,x1,y1 = ink.textbbox(coords,message,**params)
        assert 0<=x0 and y0>=0 and x1<W and y1<image.height and (width is None or x1-x0<width),message
        ink.text(coords,message,fill=color,**params)

    def rule(y):
        ink.line((L,y,R,y),RULE,2)

    def row(n,y,label,note):
        text(L,y,f'{n:02d}',26,ROSE,'mono')
        text(L+84,y,label,40,PAPER,6)
        text(R,y,note,24,SOFT,3,True)

    def still(x,y,w,g,v=8):
        h = round(w*9/16)
        image.paste(tiles(get(v,g),(w,h)),(x,y))
        return y+h

    text(L,119,'Dear Mars',104,PAPER,'title')
    text(L+523,124,'監督試写版   V8',35,ROSE,5)
    text(R,94,'01:46:04    /    3,184 FRAMES',27,PAPER,'mono',True)
    text(R,148,'1280 × 720     30 fps     STEREO',23,SOFT,'mono',True)
    rule(205)
    row(1,275,'煙の向こうに、もう1秒の上昇','左が V7、右が V8。機体が同じ高さに達した瞬間。')
    for x,v,g in [(L,7,peer(2222)),(L+912,8,2222)]:
        bottom = still(x,340,888,g,v)
        text(x,bottom+36,f'V{v}',32,ROSE if v==8 else PAPER,'mono')
        text(x+888,bottom+36,timecode(g),24,SOFT,'mono',True)
    rule(943)
    row(2,1012,'設計図からの起立と点火','数字の語頭と ignition の強勢を1秒ごとに。')
    for i,(g,word) in enumerate(zip(clk.CALLS,clk.WORDS,strict=True)):
        x = L+i*302
        y = still(x,1075,290,g)
        text(x,y+37,word,29,ROSE,'mono')
        text(x,y+86,timecode(g),22,SOFT,'mono',width=290)
    rule(1380)
    row(3,1447,'床の反射が隠れ、噴流が遠のく','左右と中央の煙が手前へ進み、吸気の音に切り替わる。')
    for i,(g,label) in enumerate([(2187,'中央の金具'),(2209,'濡れた床'),(2246,'レンズの前'),(2265,'煙の中で月面へ')]):
        x = L+i*456
        y = still(x,1510,432,g)
        text(x,y+37,label,27)
        text(x+432,y+37,f'G{g}',23,SOFT,'mono',True)
    rule(1862)
    row(4,1929,'視線を追って','時刻は分・秒・コマ。G は冒頭から数えたコマ番号。')
    shots = [(106,'太陽電池と居住区'),(947,'草をかき分ける足元'),(1308,'月明かりと波頭'),
             (1471,'窓辺の横顔'),(2358,'旗竿が砂に触れる瞬間'),(2743,'計器の光が映るバイザー')]
    for i,(g,label) in enumerate(shots):
        x = L+i%3*608
        y = 1990+i//3*323
        pic = tiles(get(8,g),(584,329))
        # 最後の6枚は窓の高さを揃え、接地や手の位置を残して上下だけトリミング。
        a = {106:63,947:74,1308:49,1471:37,2358:58,2743:37}[g]
        image.paste(pic.crop((0,a,584,a+240)),(x,y))
        text(x,y+275,label,25,PAPER,5,width=421)
        text(x+584,y+275,timecode(g).split()[0],21,SOFT,'mono',True)
    return image


def make(name):
    source = Frames(name)
    board = poster(source.get)
    board.save(OUT/'review'/name/CHANGES,quality=96,subsampling=0,optimize=True)


if __name__=='__main__':
    name, = sys.argv[1:]
    assert name.isidentifier()
    make(name)
