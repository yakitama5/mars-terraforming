"""上映画で満月の輪郭を全周から測る。対物の円や照り返しを月の縁として数えない。"""
import argparse
import math
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import OUT, inside, folder, name, load, check, sha, once


def rim(image,center,opening):
    """明るい内側と暗い空との境界を256方向で探す。判定に月の撮影倍率を使わない。"""
    h,w=image.shape
    span=min(opening*.94,min(h,w)*.5)
    ray=np.linspace(0.,math.tau,256,endpoint=False,dtype='f')[:,None]
    rad=np.arange(.33*span,span,.25,dtype='f')[None,:]
    x,y=center
    field=cv.remap(image.astype('f'),(x-.5)+rad*np.cos(ray),(y-.5)+rad*np.sin(ray),cv.INTER_LINEAR)
    half=max(5,int(round(span*.017*4)))
    delta=field[:,:-2*half]-field[:,2*half:]
    avg=np.median(delta,axis=0)
    middle=np.flatnonzero(avg==avg.max())
    peak=int(middle[len(middle)//2])
    shell=float(rad[0,peak+half])
    # 先に全周の中央値で候補を絞り、模様や鋲の反射に引かれないよう各方位を検査。
    a=max(0,peak-half*2)
    b=min(delta.shape[1],peak+half*2+1)
    local=delta[:,a:b]
    contrast=local.max(axis=1)
    good=contrast>=32.
    # 急峻な輪郭でも最大の差が帯として続く。手前の端に寄せず、傾きの重心を使う。
    weight=np.maximum(0.,local-.72*contrast[:,None])
    edge=(weight*rad[:,a+half:b+half]).sum(axis=1)/np.maximum(weight.sum(axis=1),.0001)
    radius=float(np.median(edge[good])) if good.any() else 0.
    residual=float(np.percentile(np.abs(edge[good]-radius),95)) if good.any() else float('inf')
    return dict(radius=round(radius,2),support=int(good.sum()),p95_px=round(residual,2),
                contrast=round(float(avg[peak]),2),aperture=round(opening,2),
                margin=round(min(x,y,w-x,h-y)-shell,2),inside=round(shell/opening,5))


def plate(root,g):
    ticket=load(inside(root,f'camera/{g}.json'))
    path=inside(root,f'plates/{g}.png')
    check(ticket['G']==g and ticket['sha256']==sha(path),f'満月の上映原画 G{g}')
    for key in ('moon','window'):
        source=ticket['sources'][key]
        roll=inside(OUT,source['take'])
        card=inside(roll,f'camera/{g}.json')
        record=load(card)
        check(sha(card)==source['camera'] and record['G']==g and record['camera']==ticket['camera'][key] and
              sha(inside(roll,f'raw/{g}.png'))==source['raw']==record['raw'],f'二重露光 G{g} {key}')
    aperture=ticket['camera']['window']
    x,y,d=aperture['objective']
    inner=.91*abs(aperture['objective_edge'][0][1]-y)
    image=cv.imread(str(path),cv.IMREAD_GRAYSCALE)
    check(image is not None and image.shape==(720,1280) and d>0. and inner>=30.,f'対物の投影 G{g}')
    return rim(image,(x,y),inner)

def sustain(rows):
    """露光の再利用、途中での逆行、反射で切れた輪郭を除く。画寸は上映時の720p。"""
    large=[]
    speed=[]
    previous=None
    for g,d in rows.items():
        r=d['radius']
        check(d['support']>=230 and d['contrast']>=55. and .45<d['inside']<.9 and
              d['margin']>0. and d['p95_px']<=max(1.5,.024*r),f'満月の輪郭 G{g}')
        if previous is not None:
            u=math.log(r/previous)
            check(.019<u<.21,f'月の拡大の止まり、逆転、飛び G{g}')
            if speed:
                check(abs(u-speed[-1])<.04,f'月の拡大の段差 G{g}')
            speed.append(u)
        previous=r
        if r>=.2*720:
            large.append(g)
    check(len(large)>=9 and large==list(range(large[0],2307)),f'満月を見渡す時間 {large}')
    return dict(first=large[0],last=large[-1],frames=len(large),rays=256,
                log_step=[min(speed),max(speed)],discs=rows)


def run(root):
    return sustain({g:plate(root,g) for g in range(2285,2307)})


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('printing',type=name)
    root=folder('Print',cli.parse_args().printing)
    result=run(root)
    once(inside(root,'disc.json'),result)
    print(result['first'],result['last'],result['frames'],result['log_step'])
