"""各担当の撮影票と V7 の比較元を照合し、1始まりの上映番号で原版を組む。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import re

import cv2
import numpy as np

import pad
from pad import clk, tl, BASE, OUT, HEAD, COVER, INSIDE, CLEAR, EVENTS
import space

HERE = Path(__file__).resolve().parent
ORDER = tuple(clk.sequence())
REFERENCE = tl.read(clk.OLD/'order.json')
DEPARTMENTS = {'landscape':(361,1384),'workshop':(1385,1933)}
cv2.setNumThreads(1)


def peer(g):
    # 振付の比較。延長分だけは比較可能な旧画がない。旧版を静止・減速しない。
    if EVENTS['water']<=g<COVER:
        return g+clk.EARLY if clk.physical(g)<=443 else None
    return clk.v7(g)


def parts(spec):
    if spec=='all':
        return range(1,clk.N+1)
    gs = set()
    for token in spec.split(','):
        m = re.fullmatch(r'([0-9]+)(?:\.\.([0-9]+))?',token)
        if not m:
            raise ValueError(token)
        a = int(m[1])
        b = int(m[2] or m[1])
        assert 1<=a<=b<=clk.N
        gs.update(range(a,b+1))
    return sorted(gs)


def target(name):
    assert name.isidentifier()
    folder = OUT/'prints'/name
    for sub in ('log','plates'):
        (folder/sub).mkdir(exist_ok=True,parents=True)
    return folder


@lru_cache
def team(name):
    a,b = DEPARTMENTS[name]
    lines = tl.read(OUT/name/'order.json')
    assert [r['G'] for r in lines]==list(range(a,b+1))
    assert len(set(r['source'] for r in lines))==len(lines)
    return {r['G']:r for r in lines}


def actual(g):
    ref = REFERENCE[g-1]
    assert ref['G']==g
    src = clk.OLD/f'plates/{g:04}.png'
    assert tl.sha(src)==ref['source']
    return src


def printable(item):
    s,f,g = item['scene'],item['F'],item['G']
    if HEAD[4]<g<CLEAR:
        bgr,data = pad.project(g)
    else:
        dept = 'landscape' if s in (2,3) else 'workshop' if s==4 else None
        old = actual(item['v7'])
        if dept:
            r = team(dept)[g]
            src = OUT/dept/f'plates/{g:04}.png'
            assert r['from_sha']==REFERENCE[g-1]['source']
            assert tl.sha(src)==r['source']
            bgr = tl.get(src)
            data = dict(take=dept,input=src,sha=r['source'])
        elif space.take(s,f):
            bgr,data = space.develop(s,f,tl.get(old))
        else:
            bgr = tl.get(old)
            data = dict(take='V7',input=old,sha=REFERENCE[item['v7']-1]['source'])
        bgr,mars = space.globe(bgr,s,f)
        if mars:
            data['terrain'] = mars
    assert bgr.dtype==np.uint8 and bgr.shape==(720,1280,3)
    return bgr,data


@lru_cache
def recipe():
    files = (HERE/'cut.py',HERE/'pad.py',HERE/'space.py',HERE.parent/'clock8.py',
             HERE.parent/'pad/steam.py',HERE.parent/'pad/wash.cpp',
             BASE/'retake_v7/finish/response.py',BASE/'retake_v6/master/stock.py',
             BASE/'retake_v6/master/skyplate.py')
    return {str(p.relative_to(BASE)):tl.sha(p) for p in files}


def identify(g):
    item = ORDER[g-1]
    ref = peer(g)
    return dict(**item,frame=item['F'],peer=ref,from_sha=REFERENCE[ref-1]['source'] if ref else None)


def validate(folder,g):
    meta = tl.read(folder/f'log/{g:04}.json')
    assert all(meta[k]==v for k,v in identify(g).items())
    assert meta['source']==tl.sha(folder/f'plates/{g:04}.png')
    assert meta['recipe']==recipe()
    info = meta['capture']
    if 'input' in info:
        assert tl.sha(BASE/info['input'])==info['sha']
    if 'steam' in info:
        assert info['steam']==pad.steam()[g]['sha256']==tl.sha(pad.BANK/f'{g:04}.npy')
    if 'record' in info:
        assert tl.sha((BASE/info['input']).with_suffix('.json'))==info['record']
    return meta


def develop(folder,g,force):
    label = folder/f'log/{g:04}.json'
    if not force and label.is_file():
        return validate(folder,g)
    item = identify(g)
    bgr,data = printable(item)
    dest = folder/f'plates/{g:04}.png'
    candidate = dest.with_suffix('.writing.png')
    assert cv2.imwrite(str(candidate),bgr,[cv2.IMWRITE_PNG_COMPRESSION,2])
    candidate.replace(dest)
    result = dict(**item,capture=data,source=tl.sha(dest),recipe=recipe())
    tl.dump(label,result)
    return result


def bind(folder,rows):
    assert len(rows)==len(set(r['source'] for r in rows))==clk.N
    assert [r['G'] for r in rows]==list(range(1,clk.N+1))
    assert [r['G'] for r in rows if not r['peer']]==list(range(COVER-30,COVER))
    assert [r['G'] for r in rows if r['capture'].get('pure')]==list(range(COVER,INSIDE+1))
    heights = [r['capture']['height'] for r in rows if r['G']>=EVENTS['release'] and r['G']<COVER]
    assert all(a<b for a,b in zip(heights[1:],heights[2:]))
    assert len(heights)==COVER-EVENTS['release']
    cards = [r['capture'] for r in rows[EVENTS['water']-1:COVER-1]]
    assert [r['p'] for r in cards]==list(range(195,474))
    tl.dump(folder/'order.json',rows)
    print(folder.name,len(rows),tl.sha(folder/'order.json'))


if __name__=='__main__':
    clk.verify()
    parser = argparse.ArgumentParser()
    parser.add_argument('version')
    parser.add_argument('which',nargs='?',default='all')
    parser.add_argument('--threads',type=int,default=2)
    parser.add_argument('--refresh',action='store_true',help='該当コマを原板から再現像')
    parser.add_argument('--verify',action='store_true',help='新規作成せず入力と出力を照合')
    options = parser.parse_args()
    dest = target(options.version)
    def print_one(g):
        return validate(dest,g) if options.verify else develop(dest,g,options.refresh)
    results = []
    with ThreadPoolExecutor(options.threads) as pool:
        for row in pool.map(print_one,parts(options.which)):
            results.append(row)
            if len(results)%30==1:
                print(row['G'],row['capture']['take'],flush=True)
    if options.which=='all':
        bind(dest,results)
