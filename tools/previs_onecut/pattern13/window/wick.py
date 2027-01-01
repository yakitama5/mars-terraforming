"""窓に抜ける燭火。生のRGBAで透明な発光部を特定し、現像画の同じ座標と突き合わせる。"""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import check, folder, load, once, sha


def measure(raw,print_rgb):
    check(raw.ndim==3 and raw.shape[-1]==4 and print_rgb.shape==raw.shape[:2]+(3,),
          "燭台の原画と現像画の寸法")
    b,g,r,a=cv.split(raw)
    sky=(a==0)&(r>=202)&(g>116)&(r>b*1.1)
    if not np.any(sky):
        return dict(pixels=0,retained=0)
    b,g,r=cv.split(print_rgb[sky].reshape(-1,1,3))
    lit=(r>114)&(g>65)&(r>b*1.04)
    return dict(pixels=int(sky.sum()),retained=int(lit.sum()),
                min_red=int(r.min()),median_red=float(np.median(r)))


def inspect(title):
    print_dir=folder('Print',title)
    rows={}
    for g in range(2011,2027):
        ticket=load(print_dir/f"camera/{g}.json")
        source=ticket['sources']['window']
        group,name=source['take'].split('/')
        take=folder(group,name)
        photo=take/f"raw/{g}.png"
        plate=print_dir/f"plates/{g}.png"
        check(group=='Window' and ticket['G']==g and sha(photo)==source['raw']
              and sha(plate)==ticket['sha256'] and sha(take/f"camera/{g}.json")==source['camera'],
              f"窓 G{g} 原画・撮影票・現像画の照合")
        rows[g]=measure(cv.imread(str(photo),-1),cv.imread(str(plate),-1))
    total=sum(row['pixels'] for row in rows.values())
    kept=sum(row['retained'] for row in rows.values())
    # 発光部のない露光を「全発光部を捕捉」と数えない。撮影範囲を変えた場合も見直す。
    check(total>0,"窓を背景にした燭火が写る時刻を再確認")
    check(kept>=.99*total and all(row['retained']>=.97*row['pixels'] for row in rows.values()),
          f"窓辺の燭火を喪失 {total-kept}/{total}")
    once(print_dir/'wick.json',dict(print=title,code=sha(Path(__file__)),
                                    retained=kept,pixels=total,rows=rows))
    print(title,kept,total,[g for g,r in rows.items() if r['pixels']])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('title')
    inspect(cli.parse_args().title)
