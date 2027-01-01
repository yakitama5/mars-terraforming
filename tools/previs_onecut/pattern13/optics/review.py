"""月面の撮影票と上映原画を照合し、地平線、陰影、最接近の位置と速度を残す。"""
import argparse
import math
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import OUT, check, load, sha, inside, name, folder, once, scene_number
from optics.path import R


def plate(printing,g):
    card=load(inside(printing,f"camera/{g}.json"))
    shot=card["sources"]["moon"]
    base=inside(OUT,shot['take'])
    check(base.parent==OUT/'Camera' and card['G']==g and (card['cut'],card['F'])==scene_number(g),g)
    source=inside(base,f'camera/{g}.json')
    ticket=load(source)
    raw=inside(base,f'raw/{g}.png')
    dest=inside(printing,f'plates/{g}.png')
    check(ticket['G']==g and sha(source)==shot['camera'] and
          sha(raw)==ticket['raw']==shot['raw'] and sha(dest)==card['sha256'],f'月の原画 G{g}')
    cam=ticket['camera']
    matrix=np.array(cam['exposure']['matrix'])
    position=matrix[:3,3]
    centre=np.asarray(cam['center'])
    axis=centre-position
    origin=np.linalg.norm(position)
    # カメラの後方がローカルZ軸。保存された姿勢と注視点から別々に方位を得る。
    gap=float(np.linalg.norm(position-np.array(cam['location'])))
    distance=float(np.linalg.norm(axis))
    miss=float(np.linalg.norm(axis/distance+matrix[:3,2]))
    check(origin>R and gap<max(.001,origin*1.e-6) and miss<.000025 and
          abs(distance-cam['distance'])<.001+distance*1.e-6,f'月の位置と向き G{g}')
    exposed=cv.imread(str(raw),cv.IMREAD_UNCHANGED)
    image=cv.imread(str(dest))
    check(exposed.shape==(720,1280,4) and image.shape==(720,1280,3),f'月の画寸 G{g}')
    alpha=exposed[:,:,3]
    # 輝度では真っ黒な影と宇宙を区別できない。Cyclesの被覆率から各列の最初の着地を得る。
    mask=alpha>=128
    check(np.all(mask.any(axis=0)),f'地表が届かない列 G{g}')
    edge=mask.argmax(axis=0)
    high=np.percentile(edge,[5,50,95])
    grey=cv.cvtColor(image,cv.COLOR_BGR2GRAY)
    mid=(alpha>250)&(np.arange(720)[:,None]>edge[None,:]+4)
    shade=grey[mid]
    bias=image[:,:,2].astype('i')-image[:,:,0]
    return dict(take=base.name,position=position.tolist(),altitude_km=round(float(origin-R),5),
                toward_deg=round(math.degrees(cam['pitch']),4),sun_deg=round(cam['sun'],4),
                direction_error=miss,horizon_px=high.tolist(),land=float(np.mean(mask)),
                shadow_fraction=round(float(np.mean(shade<51)),6),
                grey=np.percentile(shade,[1,10,50,90,99]).tolist(),
                max_r_minus_b=int(np.max(bias[mid])),picture=card['sha256'])


def survey(printing,picks):
    rows={}
    for g in picks:
        item=plate(printing,g)
        previous=rows.get(g-1)
        if previous:
            item['travel_km']=round(math.dist(previous['position'],item['position']),5)
        rows[g]=item
    near=min(rows,key=lambda g:rows[g]['altitude_km'])
    visible=[g for g,p in rows.items() if p['horizon_px'][1]>=36]
    summary=dict(nearest=near,altitude_km=rows[near]['altitude_km'],
                 horizon=visible,max_r_minus_b=max(p['max_r_minus_b'] for p in rows.values()))
    return dict(summary=summary,frames={str(k):v for k,v in rows.items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("printing",type=name)
    parser.add_argument("--samples",action='store_true',help="部分試写で撮ったGだけを計測する")
    a=parser.parse_args()
    root=folder('Print',a.printing)
    picks=list(range(2314,2348))
    if a.samples:
        picks=[g for g in picks if inside(root,f'camera/{g}.json').is_file()]
    check(picks,'月面区間の原画がない')
    evidence=survey(root,picks)
    if not a.samples:
        frames=evidence['summary']['horizon']
        check(frames and frames==list(range(frames[0],frames[-1]+1)),'地平線が途中で切れる')
        check(evidence['summary']['nearest'] in frames,'最接近の地平線')
    once(root/('horizon_samples.json' if a.samples else 'horizon.json'),evidence)
    print(evidence['summary'])
