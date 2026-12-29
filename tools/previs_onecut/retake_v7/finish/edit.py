"""手、発射、旗の撮影素材を上映順に現像し、煙の内側で原画を切り替える。"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import argparse
import sys

import numpy as np
import cv2

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parent/'pad')]
import clock7 as clk
from clock7 import OLD, OUT, BASE, SMOKE, FRAMES, HEAD
import silver
from silver import tl,stock
from timeline import film

WORKSHOP = 'Support02'
FLIGHT = 'Flight02'
LUNAR = 'Landing01'
FOG = 'Silver02'
HAND = (45,177)
PREVIOUS = OLD/'C/01/show'
PRIMARY = OUT/'splices/Cut02'
PLATES = PRIMARY/'plates'
ORIGIN = tuple(tl.read(PREVIOUS/'frames.json'))
ORDER = tuple(clk.sequence())
START,COVER,INSIDE,CLEAR = SMOKE
cv2.setNumThreads(1)


def file_code(g):
    return f'{g:04}.png'


def parts(s):
    seen=set()
    for token in s.split(','):
        a,b = map(int,(token.split('..')+[token])[:2])
        if not 1<=a<=b<=clk.N:
            raise ValueError(token)
        for g in range(a,b+1):
            if g not in seen:
                yield g
            seen.add(g)


def old(g):
    src = PREVIOUS/'plates'/file_code(g)
    row = ORIGIN[g-1]
    assert row['G']==g and tl.sha(src)==row['source']
    return src


def splice(item):
    s,f=item['scene'],item['F']
    return s in (5,6) or (s==4 and HAND[0]<=f<=HAND[1])


@lru_cache
def workshop():
    src = OUT/'workshop'/'development.json'
    data = tl.read(src)
    assert (data['fps'],data['width'],data['height'])==(30,1280,720)
    mapping = {r['F']:r for r in data['frames']}
    assert sorted(mapping)==list(range(HAND[0],HAND[1]+1))
    return mapping


def lunar(plate,f):
    # 微粒子そのものが見える距離では乳剤による軟調化を減らす。
    # バイザーに近付くにつれ、第7章まで継続する記録フィルムの露光へ滑らかに戻す。
    archive = film.develop(plate,f)
    q = .245+.210*film.smooth(f,104,182)+.545*film.smooth(f,292,348)
    base = cv2.addWeighted(plate,1.-q,archive,q,0.)
    return stock.finish(base,6,f), q


def base_plate(item):
    s,f,g=item['scene'],item['F'],item['G']
    name=file_code(f)
    assert splice(item)
    if s==4:
        src=OUT/'workshop'/'plates'/name
        row=workshop()[f]
        assert g==row['G'] and row['sha256']==tl.sha(src)
        return tl.get(src),dict(input=src,raw=row['input'],source=row['sha256'],take=WORKSHOP)
    t=g-HEAD[4]
    if COVER<=t<=INSIDE:
        return None,dict(take=FOG)
    if s==5 and f<96:
        src=OLD/'C/01/plates'/file_code(g)
        row=tl.read(OLD/f'C/01/log/{g:04}.json')
        assert row['source']==tl.sha(src) and row['frame']==f and row['scene']==s
        return tl.get(src),dict(input=src,source=row['source'],take='masterV6_01',raw=row['input_hash'])
    if s==5:
        src=OUT/'pad'/FLIGHT/'prints'/name
        row=tl.read(src.with_suffix('.json'))
        assert row['F']==f and row['G']==g and row['p']==f+clk.OFFSET
        assert row['sha256']==tl.sha(src)
        assert tl.sha(BASE/row['raw'])==row['input_sha']
        assert row['recipe']==tl.sha(HERE.parent/'pad/expose.py')
        return tl.get(src),dict(input=src,source=row['sha256'],take=FLIGHT,raw=row['input_sha'],
                                camera=row['camera'],p=row['p'],thrust=row['thrust'],ice=row['ice'])
    src=OUT/'lunar/scene06'/LUNAR/'frames'/name
    row=tl.read(src.with_suffix('.json'))
    assert row['frame']==f and row['G']==g and row['variant']=='main'
    assert row['sha256']==tl.sha(src)
    plate,q=lunar(tl.get(src),f)
    return plate,dict(input=src,source=row['sha256'],take=LUNAR,archive=q,record=tl.sha(src.with_suffix('.json')))


def roll(plate,t):
    path=OUT/'vapour'/FOG/f'{t:04}.npy'
    row=tl.read(path.with_suffix('.json'))
    assert row['F']==t and row['sha256']==tl.sha(path)
    assert row['recipe']=={p.name:tl.sha(p) for p in [*silver.sources(),Path(silver.__file__)]}
    data=np.load(path,allow_pickle=False)
    assert data.shape==(720,1280,4)
    assert abs(float(data[:,:,3].mean())-row['mean'])<1.e-6
    pure=COVER<=t<=INSIDE
    assert pure==(plate is None)
    if pure:
        assert row['minimum']>.998
    result=silver.compose(plate,data,t)
    if pure:
        assert np.max(np.ptp(result.astype('i'),axis=2))<=5
    return result,dict(path=path,source=row['sha256'],only_smoke=pure,
                       opacity=row['mean'],minimum=row['minimum'],maximum=row['maximum'])


def make(item):
    g=item['G']
    t=g-HEAD[4]
    path=PLATES/file_code(g)
    log=PRIMARY/f'log/{g:04}.json'
    if log.exists():
        row=tl.read(log)
        assert row['sha256']==tl.sha(path) and row['recipe']==tl.sha(__file__)
        assert row['G']==g
        return row
    bgr,row=base_plate(item)
    if START<t<CLEAR:
        bgr,smoke=roll(bgr,t)
        row.update(smoke=smoke)
    assert bgr.shape==(720,1280,3) and bgr.dtype==np.uint8
    if not cv2.imwrite(str(path),bgr,[cv2.IMWRITE_PNG_COMPRESSION,2]):
        raise IOError(path)
    saved=dict(item,**row,sha256=tl.sha(path),recipe=tl.sha(__file__))
    tl.dump(log,saved)
    return saved


def source(item):
    g=item['G']
    if splice(item):
        meta=tl.read(PRIMARY/f'log/{g:04}.json')
        plate=PLATES/file_code(g)
        assert meta['sha256']==tl.sha(plate)
        assert meta['G']==g and meta['recipe']==tl.sha(__file__)
        return plate,meta['take']
    return old(item['v6']),'V6'


def build(spec,threads):
    clk.verify()
    PLATES.mkdir(parents=True,exist_ok=True)
    seq = [ORDER[g-1] for g in parts(spec)] if spec else ORDER
    fresh = [item for item in seq if splice(item)]
    with ThreadPoolExecutor(threads) as pool:
        rows=[]
        for i,r in enumerate(pool.map(make,fresh)):
            rows.append(r)
            if i%35==0:
                print(r['G'],r['take'],i+1,len(fresh),flush=True)
    if not spec:
        assert len(rows)==840 and len({r['sha256'] for r in rows})==840
        assert [r['G'] for r in rows if r.get('smoke',{}).get('only_smoke')]==list(range(2278,2286))
        tl.dump(PRIMARY/'prints.json',rows)
    print(f'{len(rows)}枚 現像完了',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--spec')
    parser.add_argument('--threads',type=int,default=3)
    build(**vars(parser.parse_args()))
