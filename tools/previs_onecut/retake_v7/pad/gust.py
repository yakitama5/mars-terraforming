"""前景の蒸気だけがカメラへ届く時刻を変える。流れと同時に露光中の遮蔽と影も再積分する。"""
from pathlib import Path
import argparse
import sys
import time

import cv2
import numpy as np
import silver
from silver import ROOT,OUT,tl,START,COVER,OFFSET

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'finish'))
import edit
import ascent

DEFER=12.75
RECOVER=344.75
SOURCE=OUT/'pad'/edit.FLIGHT/'prints'


def age(f):
    # 先頭から加速しながら立ち上がり、煙で画面が隠れた後は本線と同じ速度に戻る。
    u=ascent.smooth(f,START+DEFER,RECOVER)
    return f-DEFER*(1.-u)


def sources():
    return {s.name:tl.sha(s) for s in (*silver.sources(),Path(silver.__file__),Path(__file__))}


def simulate(f,width,workers):
    base=silver.engine
    raytrace=base()
    def sample(tick,w,h,n,projection,target):
        if age(tick)<=START:
            target.fill(0.)
            return 0
        return raytrace(age(tick),w,h,n,projection,target)
    # カメラに与えるのは各サブフレームの実時刻。煙の流れのみを変更。
    try:
        silver.engine=lambda:sample
        data,stats=silver.trace(f,width,workers)
    finally:
        silver.engine=base
    return data,dict(stats,tick=age(f),width=width,height=width*9//16,recipe=sources())


def shots(take,trial,workers):
    width=512 if trial else 1280
    home=ROOT/take
    home.mkdir(parents=True,exist_ok=True)
    for f in range(START+1,COVER):
        born=time.monotonic()
        dst=home/f'{f:04}.npy'
        log=dst.with_suffix('.json')
        if log.exists():
            row=tl.read(log)
            assert row['sha256']==tl.sha(dst) and row['recipe']==sources() and row['width']==width
        else:
            layer,info=simulate(f,width,workers)
            np.save(dst,layer,allow_pickle=False)
            row=dict(info,sha256=tl.sha(dst),seconds=time.monotonic()-born)
            tl.dump(log,row)
            print(f,round(row['tick'],3),*[round(row[k],4) for k in ('minimum','mean','bottom')],flush=True)
            if trial:
                nearest=min((305,318,329),key=lambda i:abs(i-f))
                demo=OUT/f'pad/Test01/prints/{nearest:04}.png'
                real=SOURCE/edit.file_code(f)
                src=tl.get(real if real.exists() else demo)
                thumb=cv2.resize(src,(512,288),interpolation=cv2.INTER_AREA)
                assert cv2.imwrite(str(dst.with_suffix('.png')),silver.compose(thumb,layer,f))
    rows=[tl.read(home/f'{k:04}.json') for k in range(START+1,COVER)]
    alpha=np.array([r['mean'] for r in rows])
    assert np.min(np.diff(alpha))>-.0003 and rows[-1]['minimum']>.998
    tl.dump(home/'summary.json',dict(clock=[r['tick'] for r in rows],alpha=alpha.tolist(),
            first=next(r['G'] for r in rows if r['mean']>.005),
            covered=next(r['G'] for r in rows if r['minimum']>.995),
            max_change=float(np.diff(alpha).max()),first_half=next(r['G'] for r in rows if r['mean']>.5)))


def compose(take):
    out=OUT/'changed'/take
    (out/'plates').mkdir(exist_ok=True,parents=True)
    rows=[]
    for f in range(START+1,COVER):
        item=edit.ORDER[edit.HEAD[4]+f-1]
        g=item['G']
        original,_=edit.source(item)
        base,receipt=edit.base_plate(item)
        path=ROOT/take/f'{f:04}.npy'
        info=tl.read(path.with_suffix('.json'))
        assert info['tick']==age(f) and info['width']==1280 and info['recipe']==sources()
        assert info['G']==g and info['sha256']==tl.sha(path)
        assert np.isclose(silver.pose(f,1280,720),info['pose'],atol=1.e-6).all()
        plate=tl.read((SOURCE/edit.file_code(f)).with_suffix('.json'))
        assert plate['atmosphere']['embers']['count']==0 and plate['scatter']==0.
        alpha=np.load(path,allow_pickle=False)
        assert np.isclose(alpha[:,:,3].mean(),info['mean'])
        result=silver.compose(base,alpha,f) if info['mean']>0. else base
        dst=out/'plates'/edit.file_code(g)
        assert cv2.imwrite(str(dst),result,[cv2.IMWRITE_PNG_COMPRESSION,2])
        row=dict(item,take=take,before=tl.sha(original),raw=receipt['input'],input_sha=receipt['source'],
                 sha256=tl.sha(dst),recipe=tl.sha(__file__),steam=info['sha256'],opacity=info['mean'])
        rows.append(row)
    tl.dump(out/'index.json',rows)
    print('現像',len(rows),'枚',flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('operation',choices=['trial','simulate','compose'])
    cli.add_argument('--workers',type=int,default=3)
    args=cli.parse_args()
    assert args.take.isidentifier()
    if args.operation=='compose':
        compose(args.take)
    else:
        shots(args.take,args.operation=='trial',args.workers)
