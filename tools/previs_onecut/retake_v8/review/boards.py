"""上映MP4を復号した画素から新旧の対、等倍切り出し、全編の連続コマを作る。"""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import shutil
import sys

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'room'))
from media import OUT,clk,tl,peer,EXPECTED,OLD_FILM,FILM,watch
from catalog import OLD_HEADS

PRIOR_CUTS = (*OLD_HEADS,3200)

BANDS = [
    (1,[(80,740,398),(105,831,381),(122,691,400),(231,449,478),(308,648,323)]),
    (2,[(479,669,313),(538,364,431),(567,364,431),(595,340,475),(606,875,242),(610,327,442),
        (630,413,443),(658,511,400),(682,584,401),(703,721,389),(738,910,317),
        (816,641,341),(906,515,505),(909,557,543),
        (912,557,548),(915,552,438),(920,355,446),(922,355,446),(946,490,432),(1006,478,401),
        (1038,312,386),(1044,920,461),(1045,336,367),(1046,336,352),(1047,374,358),(1048,396,370),(1049,920,447),(1051,920,437),(1071,686,368),(1083,749,393)]),
    (3,[(1111,554,433),(1128,916,154),(1132,960,154),(1133,960,154),(1134,960,154),
        (1135,916,154),(1139,916,154),(1143,916,154),
        (1146,839,238),(1190,663,362),(1308,604,505),(1384,652,519)]),
    (4,[(1449,1040,395),(1509,930,343),(1532,911,421),(1545,888,475),(1562,956,492),
        (1603,957,484),(1654,734,458),(1682,725,453),(1695,747,457),(1704,748,467),(1712,757,474),
        (1721,789,424),(1819,640,352),(1843,649,361),(1857,649,361),(1887,654,373),
        (1917,638,402),(1924,638,422),(1933,638,439)]),
    (5,[(1934,639,431),(1936,637,444),(1940,634,447),(1946,645,365),(1953,676,365),
        (1962,676,365),(1976,708,378),(1990,673,500),(2006,603,450),
        (2007,603,450),(2008,603,450),(2013,603,450),(2076,621,409),(2133,593,358),
        (2176,629,289),(2190,637,561),(2198,637,561),(2209,637,561),(2223,631,422),
        (2231,617,390),(2262,630,390),(2264,630,390)]),
    (6,[(2269,640,347),(2288,558,466),(2336,538,456),(2357,450,418),(2358,450,418),
        (2359,450,418),(2365,450,418),(2389,492,402),(2392,511,402),(2394,540,360),(2396,547,360),(2400,536,364),(2434,755,434),(2476,700,362),
        (2517,660,300),(2562,676,349),(2601,700,362)]),
    (7,[(2651,734,362),(2690,621,380),(2733,644,374),(2743,653,367),(2795,715,369),
        (2811,639,358),(2854,522,409),(2870,760,360),(2894,580,371),(2920,603,385),
        (2960,611,392),(3038,684,373),(3117,646,330)])]

# 特に速い動作と切替。フレームは飛ばさず、左上から右下に読む。
RUNS = {
    1:[(70,99),(214,243),(346,375)],
    2:[(531,560),(561,590),(595,624),(667,696),(729,758),(802,831),(888,917),(918,947),(1029,1058),(1070,1099)],
    3:[(1101,1130),(1131,1160),(1201,1230),(1370,1399)],
    4:[(1450,1479),(1511,1540),(1541,1570),(1647,1676),(1677,1706),(1707,1736),(1810,1839),(1840,1869),
       (1870,1899),(1900,1929),(1930,1959)],
    5:[(1960,1989),(1990,2019),(2057,2086),(2124,2153),(2154,2183),(2184,2213),
       (2214,2243),(2244,2273)],
    6:[(2262,2291),(2292,2321),(2344,2373),(2374,2403),(2404,2433),(2465,2494),
       (2545,2574),(2610,2639)],
    7:[(2670,2699),(2726,2755),(2778,2807),(2856,2885),(2886,2915),(3035,3064),(3155,3184)]}
PRIOR = {1:[(85,114)],2:[(595,624),(667,696),(890,919),(1031,1060)],3:[(1101,1130),(1131,1160),(1370,1399)],
         4:[(1511,1540),(1689,1718),(1840,1869),(1870,1899),(1900,1929),(1930,1959)],
         5:[(1943,1972),(2019,2048),(2049,2078),(2175,2204),(2213,2242),(2243,2272),(2273,2302)],
         6:[(2360,2389),(2390,2419),(2420,2449),(2481,2510)],7:[(2742,2771),(2897,2926)]}

INK = (224,230,237)
GRAY = (160,177,191)
GOLD = (255,190,145)
BG = (12,15,19)
cv2.setNumThreads(1)


def timecode(g):
    f = g-1
    return f'{f//1800:02}:{f//30%60:02}:{f%30:02}   G{g:04}'


def pages(items,count):
    return (items[i:i+count] for i in range(0,len(items),count))


@lru_cache
def font(size):
    return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',size)


def picture(width,height,heading):
    img = Image.new('RGB',(width,height),BG)
    draw = ImageDraw.Draw(img)
    draw.text((12,8),heading,fill=INK,font=font(18))
    return img,draw


def tiles(image,size):
    if image.size==size:
        return image
    return image.resize(size,Image.Resampling.LANCZOS)


class Frames:
    def __init__(self,take):
        self.v8 = OUT/'prints'/take
        self.sources = {7:clk.OLD,8:self.v8}
        self.rows = {v:tl.read(f/'frames.json') for v,f in self.sources.items()}
        self.movie = {v:tl.read(f/'encoded.json')['sha256'] for v,f in self.sources.items()}
        assert self.movie[7]==tl.sha(OLD_FILM)==EXPECTED
        assert self.movie[8]==tl.sha(self.v8/FILM)
        self.series = defaultdict(set)
        self.selected = {}
        self.here = OUT/'review'/take
        self.verify = {7:tl.read(OUT/'reference/baseline/log.json')['frames'],
                       8:tl.read(self.here/'extract/log.json')['frames']}
        self.output = self.here/'evidence'
        self.output.mkdir(exist_ok=True,parents=True)

    @lru_cache(maxsize=48)
    def get(self,v,g):
        row = self.rows[v][g-1]
        assert row['G']==g and row['PTS']==(g-1)*512 and row['sample']==(g-1)*1600
        src = self.sources[v]/f'decoded/{g:04}.png'
        a = tl.get(src)
        code = watch.digest(a)
        assert code==row['rgb'] and a.shape==(720,1280,3)
        self.selected[v,g] = code
        rgb = cv2.cvtColor(a,cv2.COLOR_BGR2RGB)
        check = self.verify[v][g-1]
        assert check['G']==g and check['sha256']==hashlib.sha256(rgb).hexdigest()
        return Image.fromarray(rgb)

    def save(self,canvas,key,seq,lossless=False):
        name = key+('.png' if lossless else '.jpg')
        if lossless:
            canvas.save(self.output/name,compress_level=3)
        else:
            canvas.save(self.output/name,quality=95,subsampling=0)
        self.series[name].update(seq)

    def compare(self,s):
        group = dict(BANDS)[s]
        for detail in (False,True):
            w,h = (710,308) if detail else (704,396)
            for k,samples in enumerate(pages(group,4 if detail else 3),1):
                name = ('detail' if detail else 'pair')+f'{s}_{k:02}'
                mode = '1:1 / crop' if detail else 'full view'
                top = f'CUT {s:02}    V7   /   V8     {mode}'
                board,d = picture(2*w+30,50+(h+38)*len(samples),top)
                pairs = []
                for j,(g,cx,cy) in enumerate(samples):
                    y = 43+j*(h+38)
                    for i,(v,n) in enumerate([(7,peer(g)),(8,g)]):
                        img = self.get(v,n)
                        if detail:
                            x = max(0,min(1280-w,cx-w//2))
                            z = max(0,min(720-h,cy-h//2))
                            img = img.crop((x,z,x+w,z+h))
                        x = 10+i*(w+10)
                        d.text((x,y),f'V{v}    {timecode(n)}',fill=GOLD if i else GRAY,font=font(15))
                        board.paste(tiles(img,(w,h)),(x,y+24))
                        pairs.append((v,n))
                self.save(board,name,pairs,detail)

    def steam(self):
        # 追加撮影には同じ物理時刻の旧原画がない。煙に包まれる瞬間までの残り時間を揃える。
        for j,series in enumerate(((2246,2248,2249,2250),(2251,2252,2253,2254),(2255,2257,2259,2261)),1):
            w,h = 710,308
            board,d = picture(w*2+30,50+4*(h+38),
                              'CUT 05    V7   /   V8     1:1 / same time until full cover (different heights)')
            seq = []
            for i,g in enumerate(series):
                y = 43+i*(h+38)
                assert peer(g) is None
                for side,(v,n) in enumerate(((7,g+clk.SHIFT),(8,g))):
                    x = 10+side*(w+10)
                    d.text((x,y),f'V{v}    {timecode(n)}    {clk.COVER-g}f to cover',
                           fill=GOLD if side else GRAY,font=font(15))
                    img = self.get(v,n)
                    board.paste(img.crop((285,0,285+w,h)),(x,y+24))
                    seq.append((v,n))
            self.save(board,f'detail5_{90+j:02}',seq,True)

    def strip(self,s,v,group,tag,cols,w):
        h = w*9//16
        n = (len(group)+cols-1)//cols
        header = f'CUT {s:02}   V{v}    {timecode(group[0])}  -  {timecode(group[-1])}    30 fps'
        board,d = picture((w+3)*cols+9,(h+25)*n+46,header)
        for i,g in enumerate(group):
            row,col = divmod(i,cols)
            x,y = 6+col*(w+3),41+row*(h+25)
            board.paste(tiles(self.get(v,g),(w,h)),(x,y))
            d.text((x+3,y+h+2),f'G{g:04}',fill=GRAY if v==7 else GOLD,font=font(14))
        self.save(board,tag,[(v,g) for g in group])

    def assemble(self):
        for s in range(1,8):
            self.compare(s)
            if s==5:
                self.steam()
            for i,batch in enumerate(pages(range(clk.HEAD[s-1]+1,clk.HEAD[s]+1),64),1):
                self.strip(s,8,batch,f'roll{s}_{i:02}',8,192)
            for i,batch in enumerate(pages(range(PRIOR_CUTS[s-1]+1,PRIOR_CUTS[s]+1),64),1):
                self.strip(s,7,batch,f'old{s}_{i:02}',8,192)
            for version,seq in ((7,PRIOR),(8,RUNS)):
                for i,(a,b) in enumerate(seq[s],1):
                    self.strip(s,version,range(a,b+1),f'run{s}_v{version}_{i:02}',5,304)
            print('CUT',s,len(self.series),flush=True)
        assert len([g for v,g in self.selected if v==8])==clk.N
        assert len([g for v,g in self.selected if v==7])==3200
        assert sorted(g for name,gs in self.series.items() if name.startswith('roll')
                      for v,g in gs if v==8)==list(range(1,clk.N+1))
        # どの表にも評価や合否は入れない。
        shutil.copyfile(OUT/'sound/timeline.png',self.output/'waveform.png')
        tl.dump(self.here/'boards.json',dict(movies=self.movie,
            tables={key:dict(sha256=tl.sha(self.output/key),frames=sorted(seq)) for key,seq in self.series.items()},
            reviewed={v:sum(1 for k,g in self.selected if k==v) for v in (7,8)}))


if __name__=='__main__':
    name, = sys.argv[1:]
    assert name.isidentifier()
    Frames(name).assemble()
