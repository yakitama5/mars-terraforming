"""引き継いだ月の夜側が、同じ投影の空より暗くなるか、原画・試写で追う。"""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import OUT, TABLE, baseline, check, inside, load, once, sha
from clock9 import OUT as R1, smooth
from develop import to_frame
from voyage_optics import decode_709


def regions(shape,disk):
    x,y,r=disk
    yy,xx=np.ogrid[.5:shape[0],.5:shape[1]]
    radius=np.hypot(xx-x,yy-y)
    return dict(limb=(np.abs(radius-r)<=16.)&(xx<x),
                shade=(radius<r-2.)&(xx<x))


def compare(image,sky,zones):
    # 改訂1の昼夜境界の検査と同じ緑の差、同じ幅のぼかし。月縁は左右の法線でなく
    # 画面内に見える左半球の円周全体から内外16画素の帯を取る。
    delta=cv.GaussianBlur(image[:,:,1].astype('f')-sky,(5,5),.94)
    result={}
    for key,zone in zones.items():
        offset=delta[zone]
        check(offset.size>0,key)
        result[key]=dict(count=int(offset.size),below=int((offset<-3.).sum()),
                         minimum=round(float(offset.min()),4),mean=round(float(offset.mean()),4))
    return result


def review(movie,first,last):
    version=baseline()
    data=load(TABLE)
    digest=sha(movie)
    rows={}
    for g,frame in decode_709(movie,first,2371,last):
        row=data['order'][g-1]
        path=inside(R1,f"{data['edition']}/plates/{g}.png")
        check(g==row['G'] and sha(path)==row['sha256'],f"引きの原画 G{g}")
        image=cv.imread(str(path))
        check(image.shape==frame.shape,g)
        camera=inside(R1,f"{data['exposure']}/camera/{g}.json")
        disk=load(camera)['camera']['disk']
        bare=to_frame(1213,disk,1280,empty=True)
        sky=bare[:,:,1].astype('f')*smooth(2352.,2450.,g)
        zones=regions(sky.shape,disk)
        rows[g]=dict(camera=sha(camera),original=row['sha256'],disk=disk,
                     plate=compare(image,sky,zones),decode=compare(frame,sky,zones))
    check(sha(movie)==digest and len(rows)==last-2370,"引きの照合範囲")
    def summary(lo,hi,mode,key):
        values=[(rows[g][mode][key],g) for g in range(lo,hi+1)]
        count=sum(v['count'] for v,_ in values)
        below=sum(v['below'] for v,_ in values)
        return dict(samples=count,negative_3=below,fraction=round(below/count,9),
                    minimum_G=min((v['minimum'],g) for v,g in values))
    stats={f"{a}-{b}":{mode:{key:summary(a,b,mode,key) for key in ('shade','limb')}
                        for mode in ('plate','decode')} for a,b in [(2376,2392),(2371,last)]}
    return dict(source=sha(Path(__file__)),movie=digest,first=first,edition=version,
                summary=stats,frames=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('first',type=int)
    p.add_argument('output',type=Path)
    p.add_argument('--last',type=int,default=2433)
    a=p.parse_args()
    check(1<=a.first<=2371 and 2392<=a.last<=2445,"再計測はG2371から雲を追加する直前まで")
    check(a.output.suffix=='.json' and a.output.resolve().is_relative_to(OUT),"検査票の場所")
    result=review(a.movie,a.first,a.last)
    once(a.output,result)
    print(result['summary'])
