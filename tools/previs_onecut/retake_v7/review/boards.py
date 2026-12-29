"""旧・新上映ファイルの復号結果から、クロスレビュー用の定位置比較とコマ送りを作る。"""
from collections import defaultdict
from pathlib import Path
import argparse
import json
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

import extract

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'room'))
import media
from media import OLD_MOVIE, OLD_SHA, FILM, tl, watch, clk, OUT, edit
from segments import CLIPS
import stitch

# Gは通しの1始まり。順序は元の上映順。2本の長さが違うので発射からは演技の同時点を使う。
def corresponding(g):
    return g if g <= 2000 else clk.v6(g)


def group(seq, box=None, w=472):
    return dict(pairs=[(corresponding(g),g) for g in seq],crop=box,width=w)


PAIRS = {
    'Chin':group([1451,1462,1471,1490,1517],(796,264,484,328),484),
    'Lower':group([1526,1536,1545,1553,1562],(686,218,577,404),478),
    'Window':group([1429,1451,1471,1529,1560,1602]),
    'Count':group([1951,1990,2030,2053,2061]),
    'Frost':dict(pairs=[(2221,2221),*[(clk.v6(g),g) for g in (2192,2209,2221,2231,2245)]],
                 crop=(266,0,788,438),width=552),
    'Smoke':dict(pairs=[(2198,2243),(2337,2259),(2468,2269),(2536,2280),(2566,2310)],
                 width=480,crop=None),
    'Soil':group([2311,2342,2369,2374,2380]),
    'Flag':group([2392,2429,2453,2488,2541,2600]),
    'Visor':group([2638,2644,2674,2695,2717,2739]),
    'Horizon':group([612,656,681,731,809,872]),
    'Light':group([980,1051,1149,1208,1351,1385]),
    'Range':group([1898,1921,1934,1950,1980,1995]),
    'Aurora':group([85,125,184,2888,2950,3012]),
    'Wing':group(range(227,235),(365,410,174,86),350),
}

# ブラーで読めない1枚と、複数コマに続く姿勢の問題を分ける。幅240は実機表示の読みやすさ。
def grid(seq, cols=5, width=240, box=(0,0,1280,720)):
    return dict(numbers=list(seq),cols=cols,width=width,box=box)


GRIDS = {
    'Footfall':grid(range(892,928),6,204),
    'Fingers':grid(range(1449,1529,4),4,302,(797,298,1280,619)),
    'Reach':grid(range(1524,1572,2),4,296,(665,237,1199,625)),
    'Contact':grid(range(1525,1537),3,390,(748,230,1178,558)),
    'Ignition':grid(range(2047,2067),4,320,(223,213,1059,592)),
    'Thrust':grid([1951,1971,1990,2011,2030,2047,2053,2056,2059,2065,
                   2070,2085,2100,2112,2122,2134,2152,2162,2179,2190]),
    'Shed':grid(range(2181,2253,3),4,306,(336,0,939,504)),
    'Oblique':grid(range(2221,2261,2),4,308),
    'Wipe':grid(range(2243,2313,2)),
    'Cover':grid(range(2271,2291),4,302),
    'Impact':grid(range(2362,2390),4,304,(76,98,891,630)),
    'Dust':grid([2310,2367,2371,2374,2378,2382],2,545,(150,205,764,646)),
    'Pullback':grid(range(2373,2453,2)),
    'Orbit':grid(range(2455,2635,5),6,229),
    'Insignia':grid([2425,2440,2455,2470,2488,2500,2517,2532,2549,2561,2578,2590,2602,2616,2632],
                    3,392,(666,0,1280,370)),
    'Through':grid(range(2610,2670,2)),
    'Splices':grid([head+k for head in clk.HEAD[1:-1] for k in (-6,-2,0,1,3,7)],6,236),
    'ActOne':grid([18,75,96,135,185,233,278,330,360,425,488,501,531,563,609,653,685,711,729,742,
                   785,839,877,896,912,922,942,987,1015,1046,1062,1084,1119,1149,1183]),
    'ActTwo':grid([1195,1207,1220,1269,1322,1351,1379,1400,1425,1451,1471,1505,1531,1548,1561,1584,
                   1620,1650,1684,1710,1742,1800,1844,1865,1891,1918,1933,1945,1963,1981]),
    'ActThree':grid([1998,2030,2053,2066,2091,2122,2179,2203,2221,2245,2256,2269,2281,2291,2310,
                     2367,2375,2386,2404,2430,2461,2488,2511,2541,2570,2595,2611,2634,2642,2668]),
    'ActFour':grid([2683,2708,2735,2768,2810,2830,2867,2900,2945,2978,3012,3060,3094,3152,3198]),
}


def wanted(side):
    ids = {pair[side] for page in PAIRS.values() for pair in page['pairs']}
    if side:
        ids.update(g for page in GRIDS.values() for g in page['numbers'])
    return sorted(ids)


def extract_reel(source, rows, directory, side):
    numbers = wanted(side)
    directory.mkdir(exist_ok=True,parents=True)
    indices = {}
    for g,data in extract.selected(source,numbers):
        row = rows[g-1]
        assert row['G']==g and watch.digest(data)==row['rgb']
        assert row.get('PTS',row.get('pts'))==512*(g-1)
        target = directory / f'{g:04}.png'
        extract.bitmap(data).save(target,compress_level=2)
        indices[g] = dict(file=target,sha256=tl.sha(target),decoded=row['rgb'])
    assert list(indices)==numbers
    tl.dump(directory/'frames.json',indices)
    print('照合',source.name,len(numbers),flush=True)
    return indices


def tile(read,dest,spec):
    x,y,a,b=spec['box']
    numbers=spec['numbers']
    cols=spec['cols']
    assert 0<=x<a<=1280 and 0<=y<b<=720 and all(1<=g<=clk.N for g in numbers)
    width=min(a-x,spec['width'])
    height=round(width*(b-y)/(a-x))
    pad=9
    line=height+pad+26
    sheet=Image.new('RGB',((pad+width)*cols+pad,((len(numbers)+cols-1)//cols)*line+pad),'#10161b')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.load_default(size=15)
    for k,g in enumerate(numbers):
        dx=pad+(pad+width)*(k%cols)
        dy=pad+line*(k//cols)
        item=edit.ORDER[g-1]
        short=f"{extract.timecode(g)}    G{g}    {item['scene']}/{item['F']}"
        draw.text((dx+2,dy+2),short,font=font,fill='#f4ca91' if g in clk.EVENTS.values() else '#ccdae2')
        img=read(1,g).crop((x,y,a,b)).resize((width,height),Image.Resampling.LANCZOS)
        sheet.paste(img,(dx,dy+26))
    sheet.save(dest,compress_level=3)


def review(take,ref):
    root=OUT/'prints'/take
    film=root/FILM
    home=OUT/'review'/take
    rows=tl.read(root/'frames.json')
    receipt=tl.read(root/'encoded.json')
    qc=tl.read(root/'qc.json')
    assert qc['film']==receipt['sha256']==tl.sha(film) and qc['frames']==tl.sha(root/'frames.json')
    assert qc['decoded']==len(rows)==clk.N
    current=extract_reel(film,rows,home/'selected',1)
    sheets=home/'boards'
    sheets.mkdir(parents=True,exist_ok=True)

    def read(side,n):
        item=(ref,current)[side][n]
        with Image.open(item['file']) as img:
            return img.convert('RGB')

    for key,page in PAIRS.items():
        extract.board(OLD_MOVIE,film,dst=sheets/f'{key}.png',cache=read,**page)
    for key,page in GRIDS.items():
        tile(read,sheets/f'{key}.png',page)
    assert tl.read(OUT/'sound/monitor.json')==receipt['monitor']
    shutil.copyfile(OUT/'sound/timeline.png',sheets/'Timeline.png')
    motion=tl.read(home/'cadence.json')
    chart=home/'cadence.png'
    assert motion['film']==qc['film'] and motion['previous']==OLD_SHA
    assert tl.sha(chart)==motion['chart']
    shutil.copyfile(chart,sheets/'Cadence.png')
    sample=stitch.compare(root,rows,sheets/'Stitch.png')
    tl.dump(home/'stitch.json',dict(sample,film=qc['film'],baseline=OLD_SHA,chart=tl.sha(sheets/'Stitch.png')))
    data={}
    for key,bounds in CLIPS.items():
        path=home/'clips'/f'Dear_Mars_v7_{key}.mp4'
        r=tl.read(path.with_suffix('.json'))
        a,b=bounds
        assert (r['first'],r['last'])==bounds and not r['testing']
        assert r['picture']==[x['source'] for x in rows[a-1:b]] and r['sha256']==tl.sha(path)
        assert r['source_sound']==tl.sha(OUT/'sound/master.wav')
        data[key]=dict(frames=bounds,samples=r['samples'],sha256=r['sha256'])
    patches={name:tl.sha(sheets/f'{name}.png') for name in (*PAIRS,*GRIDS,'Timeline','Cadence','Stitch')}
    tl.dump(home/'contact.json',dict(film=qc['film'],baseline=OLD_SHA,decode=len(current),reference=len(ref),
            pairs=PAIRS,timelines=GRIDS,pages=patches,clips=data))
    print('比較',len(PAIRS),'コマ送り',len(GRIDS),'全検査図',len(patches),'音声付き',len(data),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('take',nargs='?')
    args=parser.parse_args()
    assert OLD_SHA==tl.sha(OLD_MOVIE)
    baseline=extract_reel(OLD_MOVIE,edit.ORIGIN,OUT/'reference/selected',0)
    if args.take:
        assert args.take.isidentifier()
        review(args.take,baseline)
