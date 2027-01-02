"""上映画で満月の輪郭を全周から測る。対物の円や照り返しを月の縁として数えない。"""
import argparse
import math
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import DISSOLVE, OUT, inside, folder, name, load, check, sha, once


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


def screen(root,g):
    ticket=load(inside(root,f'camera/{g}.json'))
    path=inside(root,f'plates/{g}.png')
    check(ticket['G']==g and ticket['sha256']==sha(path),f'満月の上映原画 G{g}')
    keys=('moon','window') if g>=DISSOLVE else ('window',)
    check(set(ticket['sources'])==set(keys),f'鏡筒の露光 G{g}')
    for key in keys:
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
    return image,(x,y),inner


def plate(root,g):
    return rim(*screen(root,g))


def glint(image,center,opening):
    """対物面の中央とその周りを、木枠や真鍮の反射を除いて測る。"""
    x,y=center
    v,u=np.ogrid[:image.shape[0],:image.shape[1]]
    rr=((u+.5-x)**2+(v+.5-y)**2)/opening**2
    core=image[rr<.13**2]
    rim=image[(.76**2<rr)&(rr<.92**2)]
    check(len(core)>=36 and len(rim)>len(core),'接眼から対物を見通せない')
    return dict(core=round(float(core.mean()),3),surround=round(float(rim.mean()),3))


def entrance(data):
    # カメラが光軸についた直後から、白い点が月の像に変わるまでを切れ目なく照合。
    check(set(data)==set(range(2256,2281)),'接眼から月への露光区間')
    fall=0.
    high=0.
    for g,row in sorted(data.items()):
        core=row['core']
        # G2256は対物の中心がまだ画面中心から投影半径以上離れている。
        # 光軸に入る2コマは映り込み越し、G2258以降は芯を直接見せる。
        low=105. if g<2258 else 128.
        check(low<core<218. and core-row['surround']>43.,f'接眼から拾う月光 G{g}')
        high=max(core,high)
        fall=max(fall,high-core)
        check(fall<13.,f'接眼から対物の間で月光が弱くなった G{g}')
    return dict(max_fall=round(fall,3),samples=data)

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
    cli.add_argument('--entry',action='store_true',help='接眼から筒の奥の月光までを含める')
    args=cli.parse_args()
    root=folder('Print',args.printing)
    result=run(root)
    if args.entry:
        result['entry']=entrance({g:glint(*screen(root,g)) for g in range(2256,2281)})
    once(inside(root,'disc.json'),result)
    print(result['first'],result['last'],result['frames'],result['log_step'])
