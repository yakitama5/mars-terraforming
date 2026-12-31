"""08。復号した月の極付近の縦筋、夜側の輪郭、月面の細部を同じ月面座標で追う。"""
import argparse
from pathlib import Path

import cv2 as cv
import numpy as np

from clock9 import OUT, check, load, save, sha


def profile(y, disk):
    """投影上の半径を1とする。照明と地形の影響を残し、左右の同じ高さで比較する。"""
    u,v,r = np.array(disk)*y.shape[1]/1280.

    def sample(x,z):
        px,py = np.broadcast_arrays(u+r*x-.5, v+r*z-.5)
        check(px.min()>=0 and py.min()>=0 and px.max()<y.shape[1]-1 and py.max()<y.shape[0]-1,
              "月面測定の範囲")
        return cv.remap(y,px.astype("f"),py.astype("f"),cv.INTER_LINEAR)

    # G2415では x=303 前後、G2440では x=312 前後（640px換算）。
    # 離れた緯度の模様の影響を避けるため範囲を3つに分け、平均値の差を残す。
    def valley(a,b):
        if v+a*r < 1 or v+b*r > y.shape[0]-1:
            return None  # 引きの前半は両極がまだフレーム外
        z=np.linspace(a,b,48)[:,None]
        x=np.linspace(.081,.132,10)[None,:]
        sides=(sample(x-.083,z)+sample(x+.083,z))*.5
        center=sample(x,z)
        return round(float((sides-center).mean()),2)

    z=np.linspace(-.57,.57,100)[:,None]
    edge=-np.sqrt(1.-z*z)
    step=np.linspace(.018,.059,8)[None,:]
    inside=sample(edge+step,z)
    sky=sample(edge-step,z)
    line=(inside-sky).mean(axis=1)
    # 月の海・高地を両方含む範囲を同じ角径で採り、縮小の影響と細部を分けて記録。
    field=sample(np.linspace(-.39,.57,168)[None,:],np.linspace(-.48,.48,168)[:,None])
    detail=np.mean(abs(field-cv.GaussianBlur(field,(7,7),1.17)))
    return dict(south=valley(.68,.942),equator=valley(.29,.603),north=valley(-.878,-.69),
                near_minus_sky=round(float(line.mean()),2),p10=round(float(np.percentile(line,10)),2),
                detail=round(float(detail),3))


def inspect(take,movie,first):
    cap=cv.VideoCapture(str(movie))
    check(cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-30)<1.e-5,"映像")
    start=2380
    if start>first:
        check(cap.set(cv.CAP_PROP_POS_FRAMES,start-first),"再生位置")
    measured=[]
    try:
        for g in range(start,2506):
            ok,image=cap.read()
            check(ok and int(cap.get(cv.CAP_PROP_POS_FRAMES))==g-first+1,f"復号 G{g}")
            y=cv.cvtColor(image,cv.COLOR_BGR2GRAY).astype("f")
            record=load(take/f"camera/{g}.json")
            check(record["G"]==g,"撮影票")
            measured.append(dict(G=g,**profile(y,record["camera"]["disk"])))
    finally:
        cap.release()
    night=[a for a in measured if a["G"]<=2415]
    band=[a for a in measured if 2400<=a["G"]<=2460]
    focus=[a for a in measured if a["G"]>=2440]
    slopes=np.diff([a["detail"] for a in focus])
    summary=dict(min_night=min(a["near_minus_sky"] for a in night),
                 min_night_p10=min(a["p10"] for a in night),
                 max_south=max(a["south"] for a in band),
                 mean_south=round(float(np.mean([a["south"] for a in band])),2),
                 max_detail_change=round(float(max(abs(slopes))),3))
    print(take.name, summary)
    return dict(movie=movie.name,sha256=sha(movie),first=first,width=y.shape[1],summary=summary,frames=measured)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("take")
    p.add_argument("movie",type=Path)
    p.add_argument("--first",type=int,default=1741)
    args=p.parse_args()
    path=OUT/args.movie
    check(1<=args.first<=2380,"開始コマ")
    save(path.parent/"limb.json",inspect(OUT/args.take,path,args.first))
