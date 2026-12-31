"""船尾灯から工房、柱を抜けた窓辺までを共通現像でつなぎ、接続前後の値を残す。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys

import cv2 as cv
import numpy as np

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1])]
from film import OUT
from develop13 import develop,START
from rehearsal import expose
from screen import reel,label
from clock9 import check,save
from review import spans


def keyframe(image,g):
    h,w=image.shape[:2]
    frame=cv.resize(image,(240,135),interpolation=cv.INTER_AREA)
    foot=label(np.zeros((18,240,3),dtype='uint8'),f'G{g}  {w} x {h}')
    return np.vstack((frame,foot))


def readings(folder,first,last):
    """連続性の点検用に現像後の輝度・色差・前後の分布を記録する。"""
    rows={}
    joins=[g for g in START if first<g<=last]
    chosen=set(g+offset for g in joins for offset in range(-3,3))
    board={}
    prior=None
    for g in range(first,last+1):
        im=cv.imread(str(folder/f'plates/{g}.png'))
        if g in chosen:
            board[g]=keyframe(im,g)
        y=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
        q=np.percentile(y,[5.,50.,95.])
        b,green,r=cv.split(im)
        bright=(r>231)&(green>178)&(b>61)
        row=dict(mean=round(float(y.mean()),3),
                 y05=round(float(q[0]),2),median=round(float(q[1]),2),
                 y95=round(float(q[2]),2),sd=round(float(y.std()),3),
                 channel=np.round(np.mean(im,axis=(0,1))[::-1],3).tolist(),
                 hot=round(float(bright.mean()),6))
        if prior is not None:
            check(prior.shape==im.shape,'接続時の画寸')
            diff=cv.absdiff(im,prior)
            row['delta']=round(float(diff.mean()),4)
            row['changed']=round(float(np.mean(np.max(diff,axis=2)>15)),5)
        prior=im
        rows[g]=row
    cuts={}
    bands=[]
    for g in joins:
        ref=[rows[k]['delta'] for k in range(max(first+1,g-5),min(last,g+5)+1) if k!=g]
        median=float(np.median(ref)) if ref else .0
        cuts[g]=dict(mean_jump=round(rows[g]['mean']-rows[g-1]['mean'],3),
                     delta=rows[g]['delta'],neighbours=round(median,3),
                     ratio=round(rows[g]['delta']/max(.001,median),4))
        bands.append(np.hstack([board.get(k,np.zeros((153,240,3),dtype='uint8')) for k in range(g-3,g+3)]))
    if bands:
        check(cv.imwrite(str(folder/'joins.png'),np.vstack(bands)),'接続一覧')
    result=dict(first=first,last=last,
                almost_blank=spans(g for g,d in rows.items() if d['sd']<3.),
                near_white=spans(g for g,d in rows.items() if d['hot']>.97),
                cuts=cuts)
    save(folder/'joins.json',dict(**result,rows=rows))
    print(result,flush=True)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('name')
    cli.add_argument('first',type=int)
    cli.add_argument('last',type=int)
    for key in ('sea','bench','window'):
        cli.add_argument('--'+key)
    args=cli.parse_args()
    check(1589<=args.first<args.last<=2099,'接続の区間')
    picks=range(args.first,args.last+1)
    keys={('sea' if g<1711 else 'bench' if g<2011 else 'window') for g in picks}
    takes={}
    def path(unit,name):
        check(name and re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',name),unit)
        folder=OUT/unit/name
        check(folder.resolve().is_relative_to(OUT/unit),folder)
        return folder
    for key in keys:
        takes[key]=path(key.title(),getattr(args,key))
    home=path('Bench',args.name)
    check(not (home/'raw').exists(),'撮影テイクと異なる名前を指定')
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda g:develop(home,g,takes),picks))
    readings(home,args.first,args.last)
    movie=expose(home,args.first,args.last)
    reel(movie,args.first,len(picks),live=True,columns=6,step=7,size=224)


if __name__=='__main__':
    main()
