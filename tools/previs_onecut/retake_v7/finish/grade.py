"""上映順に原画を集めて最終の色を決める。試験現像と本編は出力先も必要な原画も区別する。"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import argparse
import collections

import cv2
import numpy as np

import edit
import regions
import sidelight
import response
from edit import tl, clk, BASE, OUT
from ocean import glints

HERE=Path(__file__).resolve().parent
GULF='Jetty01'
LAND='Terrace04'
GRASS='Tension02'
SLIDE='Slide01'
PULL='Retreat02'
ORBIT='Traverse01'
SKY='Gold03'
GLOW='Sable02'
HULL='Refined'
FLASH='Flash01'
STEAM='Key05'
HELMET='Shield01'
HAND='Cloth02'
HAND_ROOT=OUT/'workshop'/HAND
SEA_PROOF=glints.ROOT/'review03.json'


def register():
    table={}
    def slot(branch,take,first,last):
        folder=OUT/branch/take
        for g in range(first,last+1):
            if g in table:
                raise ValueError(g)
            table[g]=folder
    slot('hull',HULL,61,254)
    slot('hull',HULL,2825,3199)
    slot('skies',SKY,953,1074)
    slot('skies',SKY,1101,1194)
    for take in (LAND,GRASS,GULF,FLASH,SLIDE,PULL,ORBIT,HELMET):
        if take:
            a,b,_=regions.SCENES[regions.series(take)]
            slot('changed',take,a,b)
    return table


TABLE=register()


@lru_cache
def index(folder):
    rows=tl.read(folder/'index.json')
    ids=[g for g,home in sorted(TABLE.items()) if home==folder]
    assert [r['G'] for r in rows]==ids,(folder,len(rows),ids[:2],ids[-2:])
    return {r['G']:r for r in rows}


@lru_cache
def sea(revised):
    path=SEA_PROOF if revised else glints.ROOT/'review.json'
    rows=tl.read(path)['frames']
    assert [r['g'] for r in rows]==list(range(1278,1629))
    for r in rows:
        assert not any(r['protected'].values()) and r['new_clip']==0
    return {r['g']:r for r in rows}


@lru_cache
def hand():
    record=tl.read(HAND_ROOT/'development.json')
    assert (record['take'],record['width'],record['height'],record['fps'])==(HAND,1280,720,clk.FPS)
    rows=record['frames']
    assert [(r['F'],r['G']) for r in rows]==[(i,i+1384) for i in range(45,178)]
    return {r['G']:r for r in rows}


def workshop_frame(item,data):
    g,f=item['G'],item['F']
    assert item['scene']==4 and data['take']==edit.WORKSHOP
    row=hand()[g]
    src=HAND_ROOT/'plates'/edit.file_code(f)
    receipt=HAND_ROOT/f'frames/{f:04}.json'
    matte=HAND_ROOT/f'mattes/{f:04}.npz'
    assert row['F']==f and src.name==row['file'] and tl.sha(src)==row['sha256']
    assert tl.sha(receipt)==row['receipt']
    assert tl.sha(matte)==row['matte_sha256']==tl.read(receipt)['foreground']['sha256']
    data.update(take=HAND,negative=src,negative_sha=row['sha256'],branch='workshop',
                receipt_sha=row['receipt'],matte_sha=row['matte_sha256'])
    return src


@lru_cache
def dusk():
    root=OUT/'skies'/GLOW
    rows=tl.read(root/'index.json')
    assert [r['G'] for r in rows]==list(range(1113,1401))
    assert max(r['overlap'] for r in rows)==0
    assert {r['recipe'] for r in rows}=={tl.sha(HERE.parent/'skies/nightfall.py')}
    return {r['G']:r for r in rows}


def source(item,testing=False):
    g=item['G']
    src,take=edit.source(item)
    data=dict(origin=src,origin_sha=tl.sha(src),take=take)
    folder=TABLE.get(g)
    if folder and testing and not (folder/'index.json').is_file():
        data.update(omitted=folder.name)
        folder=None
    if folder:
        src=folder/'plates'/edit.file_code(g)
        row=index(folder)[g]
        branch=folder.parent.name
        assert tl.sha(src)==row['sha256']
        if branch=='changed':
            program=Path(regions.__file__)
            assert row['recipe']==tl.sha(program) and row['before']==data['origin_sha']
        elif branch=='hull':
            assert row['F']==item['F'] and row['scene']==item['scene'] and row['v6']==item['v6']
            assert row['v6_sha256']==data['origin_sha'] and row['raw_sha256']==tl.sha(BASE/row['input'])
        else:
            assert branch=='skies' and row['input_sha']==data['origin_sha']
        data.update(take=row.get('take',folder.name),negative=src,negative_sha=row['sha256'],branch=branch)
    if GLOW and 1113<=g<=1400:
        if testing and not (OUT/'skies'/GLOW/'index.json').exists():
            data['omitted_sky']=GLOW
        else:
            night=dusk()[g]
            assert night['base']==tl.sha(src)
            src=OUT/'skies'/GLOW/'plates'/edit.file_code(g)
            assert night['sha256']==tl.sha(src)
            data.update(take=GLOW,sky=src,sky_sha=night['sha256'])
    revised=not testing or SEA_PROOF.is_file()
    if 1429<=g<=1561:
        if revised:
            src=workshop_frame(item,data)
        else:
            data['omitted']=HAND
    t=g-clk.HEAD[4]
    if t in sidelight.RANGE:
        if folder is None:
            bgr=sidelight.develop(STEAM,item,data)
        else:
            # 全面被覆中は発射台も月面も使用しない。煙が薄れ始めてから横移動の原画を置く。
            assert clk.SMOKE[2]<t<clk.SMOKE[3] and item['scene']==6 and data['take']==SLIDE
            layer,vapour=sidelight.verify(STEAM,t)
            assert vapour['G']==g
            data.update(underlay=SLIDE,take=STEAM,steam=vapour['sha256'],
                        opacity=vapour['mean'],smoke_only=False)
            ground=tl.get(src)
            bgr=edit.silver.compose(ground,layer,t) if vapour['mean']>0. else ground
    else:
        bgr=tl.get(src)
    sea_frame=glints.number(item['scene'],item['F'])
    if sea_frame is not None:
        # 海は空の差し替えと別の層。前景マットは当該テイクに合わせる。
        if revised:
            from ocean import cloth as waves
        else:
            waves=glints
        row=sea(revised)[g]
        expected=data.get('negative_sha',data['origin_sha'])
        assert sea_frame==g and expected==row['source_sha256'] and folder is None
        delta=waves.MAPS/edit.file_code(g)
        assert row['map_sha256']==tl.sha(delta)
        bgr=waves.apply(bgr,item['scene'],item['F'])
        data.update(waves=delta,waves_sha=row['map_sha256'])
    return bgr,data


def develop(home,item,sources,testing):
    g=item['G']
    path=home/'plates'/edit.file_code(g)
    card=home/f'log/{g:04}.json'
    frame,data=source(item,testing)
    if card.exists():
        row=tl.read(card)
        assert row['source']==tl.sha(path) and row['recipe']==sources
        assert all(row[k]==(str(v.relative_to(BASE)) if isinstance(v,Path) else v) for k,v in data.items())
        assert all(row[k]==v for k,v in item.items())
        return row
    result=response.transform(frame,g)
    values=response.metrics(frame,result)
    if g in (1,clk.N) or 2273<=g<=2296:
        assert values['peak']==0
    if testing:
        proof=home/'before'/edit.file_code(g)
        assert cv2.imwrite(str(proof),frame,[cv2.IMWRITE_PNG_COMPRESSION,2])
    if not cv2.imwrite(str(path),result,[cv2.IMWRITE_PNG_COMPRESSION,2]):
        raise IOError(path)
    row=dict(item,**data,frame=item['F'],source=tl.sha(path),
             grade=values,preset=response.preset(g).tolist(),recipe=sources)
    tl.dump(card,row)
    return row


def report(home,rows):
    current=np.array([[r['grade'][key] for key in ('mae','peak','before','after')] for r in rows])
    assert current.shape==(clk.N,4)
    slope=np.diff(current[:,3]-current[:,2])
    assert max(abs(slope))<2.
    info=dict(count=len(rows),shots=dict(collections.Counter(r['take'] for r in rows)),
              waves=sum('waves' in r for r in rows),altered=int(np.sum(current[:,0]>0)),
              mean_abs=float(current[:,0].mean()),peak=int(current[:,1].max()),
              max_change_step=float(max(abs(slope))),peak_step_at=int(2+abs(slope).argmax()),
              added_black=sum(r['grade']['added_black'] for r in rows),
              added_white=sum(r['grade']['added_white'] for r in rows))
    assert info['added_white']==info['added_black']==0 and info['waves']==351
    assert all('omitted' not in r and 'omitted_sky' not in r for r in rows) and len({r['source'] for r in rows})==clk.N
    assert [r['G'] for r in rows if r['take']==HAND]==list(range(1429,1562))
    assert [r['G'] for r in rows if r['take']==STEAM]==[1933+f for f in sidelight.RANGE]
    assert [r['G'] for r in rows if r.get('smoke_only')]==list(range(2278,2286))
    if SLIDE:
        assert [r['G'] for r in rows if r.get('underlay',r['take'])==SLIDE]==list(range(2286,2368))
    tl.dump(home/'order.json',rows)
    tl.dump(home/'color.json',dict(info,order=tl.sha(home/'order.json')))
    print(info,flush=True)


def build(name,spec=None,testing=False,workers=3):
    assert name.isidentifier() and not (testing and not spec)
    clk.verify()
    home=OUT/('color' if testing else 'prints')/name
    (home/'plates').mkdir(parents=True,exist_ok=True)
    if testing:
        (home/'before').mkdir(exist_ok=True)
    else:
        assert tl.read(OUT/'sound/mix.json')['steam']==STEAM
        light=tl.read(OUT/'vapour'/STEAM/'summary.json')
        assert light['take']==STEAM and len(light['frames'])==len(sidelight.RANGE)
        assert len(tl.read(edit.PRIMARY/'prints.json'))==840
        if GLOW:
            dusk()
        for group in set(TABLE.values()):
            index(group)
    seq=[edit.ORDER[g-1] for g in edit.parts(spec)] if spec else edit.ORDER
    sources={f.name:tl.sha(f) for f in (Path(__file__),Path(response.__file__),Path(glints.__file__))}
    if not testing or SEA_PROOF.is_file():
        from ocean import cloth
        sources['cloth.py']=tl.sha(cloth.__file__)
        # 手元の前景と対になる海面だけは、同じ撮影の現像票が揃ってから処理する。
        # 別区間の分割現像ではここに依存しない。全編の確定時は必ず再照合する。
        if not spec or any(glints.number(item['scene'],item['F']) is not None for item in seq):
            hand()
            sea(True)
    rows=[]
    with ThreadPoolExecutor(workers) as pool:
        for i,r in enumerate(pool.map(lambda item:develop(home,item,sources,testing),seq)):
            rows.append(r)
            if testing or i%96==0:
                print(r['G'],r['take'],round(r['grade']['mae'],2),r['grade']['peak'],flush=True)
    if not spec:
        report(home,rows)
    print(name,'現像済み',len(rows),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('--spec')
    parser.add_argument('--testing',action='store_true')
    parser.add_argument('--workers',type=int,default=3)
    build(**vars(parser.parse_args()))
