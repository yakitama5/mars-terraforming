"""船尾灯から工房の蝋燭まで。実寸を替える境界で炎の倍率と明部の動きを測る。"""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parent.parent/"retake_v9")]
from clock9 import check, load, save, sha
from film import OUT
from develop13 import develop
from screen import label


def projection(g,card,width):
    camera=card["exposure"]
    # 位置は芯の底を基準に、発光気体の高さの39%を注視。周囲へ投光する補助灯
    # (card.plume) は油灯と蝋燭で高さが違うので、発光気体の照合点に含めない。
    if g<=1710:
        scale=.046
        eye=np.asarray(card["lamp_local"])-[0.,0.,.1165+.39*.086]
    else:
        scale=.0158
        eye=np.asarray(camera["matrix"])[:3,3]-[-.24,-.07,.78+.312+.39*.044]
    focal=camera["focal"]
    field=camera["sensor"]*camera["focus"]/focal
    return dict(eye_mm=(eye*1000.).tolist(),eye_over_width=(eye/scale).tolist(),
                lens_mm=focal,field_mm=field*1000.,diameter_px=width*scale/field,
                stop=camera["stop"],bounce_xy_at_1280=card["plume"][:2])


def luminous(im):
    h,w=im.shape[:2]
    y=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
    b,green,r=cv.split(im.astype('f'))
    # 明部の中心は飽和した赤一色を避け、緑の強度で重み付けする。
    weight=np.maximum(0.,green-164.)**2
    yy,xx=np.ogrid[:h,:w]
    check(weight.sum()>0.,"発光中心")
    centre=[float((weight*(u+.5)).sum()/weight.sum()) for u in (xx,yy)]
    # 白に近い芯の向こうで光だけが切り替わるのを見落とさないよう、色味は
    # 飽和域を含めた全面で、明るさは左右それぞれ端から画幅の1/5でも追う。
    edge=max(1,w//5)
    rgb=cv.mean(im)[:3][::-1]
    return dict(mean_y=float(y.mean()),rgb=list(rgb),red_minus_blue=rgb[0]-rgb[2],
                left_y=float(y[:,:edge].mean()),right_y=float(y[:,-edge:].mean()),
                warm_fraction=float(((r>185.)&(r>b+12.)&(green>95.)).mean()),
                bright_fraction=float((green>=208.).mean()),
                p05_p50_p95_y=np.percentile(y,[5,50,95]).tolist(),centre=centre)


def compare(sea,bench,dest,begin=1706,end=1715):
    check(dest.resolve().is_relative_to(OUT/"Sea") and not dest.exists(),"新しい照合先")
    takes=dict(sea=sea,bench=bench)
    check(1650<=begin<=1709 and 1712<=end<1740,"炎の接続区間")
    rows={}
    images=[]
    for g in range(begin,end+1):
        develop(dest,g,takes)
        snap=load(dest/f"camera/{g}.json")
        path=dest/f"plates/{g}.png"
        check(snap["sha256"]==sha(path),g)
        im=cv.imread(str(path))
        h,w=im.shape[:2]
        record=luminous(im)
        pick="sea" if g<=1710 else "bench"
        record.update(projection(g,snap["camera"][pick],w))
        if g>begin:
            check(previous.shape==im.shape,"接続の画寸")
            before=rows[g-1]
            delta=cv.absdiff(im,previous)
            for key in ("red_minus_blue","left_y","right_y"):
                record[key+"_step"]=record[key]-before[key]
            record.update(mad=float(delta.mean()),green_mad=float(delta[:,:,1].mean()),
                          mean_step_y=record["mean_y"]-before["mean_y"],
                          step_percent=100.*(record["diameter_px"]/before["diameter_px"]-1.),
                          field_shift_px=np.subtract(record["centre"],before["centre"]).tolist(),
                          field_step_px=float(np.linalg.norm(np.subtract(record["centre"],before["centre"]))))
        rows[g]=record
        previous=im
        if 1706<=g<=1715:
            tile=cv.resize(im,(288,162),interpolation=cv.INTER_AREA)
            images.append(label(tile,f"G{g}"))
    n=(len(images)+1)//2
    images+=[np.zeros_like(images[0]) for _ in range(2*n-len(images))]
    board=np.vstack((np.hstack(images[:n]),np.hstack(images[n:])))
    check(cv.imwrite(str(dest/"comparison.png"),board),"比較")
    join=rows[1711]
    stats={}
    for name in ("mad","mean_step_y","field_step_px","step_percent",
                 "red_minus_blue_step","left_y_step","right_y_step"):
        others=[abs(data[name]) for g,data in rows.items() if g not in (begin,1711)]
        stats[name]=dict(join=join[name],neighbours_median=float(np.median(others)),
                         neighbours_max=float(max(others)))
    save(dest/"report.json",dict(first=begin,last=end,rows=rows,summary=stats,code=sha(Path(__file__)),
         develop=sha(HERE.parent/"develop13.py"),takes={k:sha(d/"take.json") for k,d in takes.items()}))
    print(stats)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sea")
    p.add_argument("bench")
    p.add_argument("--first",type=int,default=1706)
    p.add_argument("--last",type=int,default=1715)
    args=p.parse_args()
    for name in (args.sea,args.bench):
        check(Path(name).name==name and name[0].isalpha(),name)
    take=OUT/"Sea"/args.sea
    compare(take,OUT/"Bench"/args.bench,take/("FlameTo"+args.bench),args.first,args.last)
