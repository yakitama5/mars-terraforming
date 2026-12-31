"""撮影票・輪郭・接触採寸を短い区間ごとに集計。原画の目視と一緒に使う。"""
import argparse
import json
import re

import cv2 as cv
import numpy as np
from proof import HOME,inspect,check,load,save


def spans(values):
    result=[]
    for g in sorted(values):
        if not result or result[-1][1]+1!=g:
            result.append([g,g])
        else:
            result[-1][1]=g
    return result


def extremes(pairs):
    values=[(v,g) for g,v in pairs if v is not None]
    if not values:
        return None
    lo,a=min(values)
    hi,b=max(values)
    return dict(low=lo,low_g=a,high=hi,high_g=b)


def contact(folder):
    source=load(folder/"contacts.json")
    rows={int(g):d for g,d in source["rows"].items()}
    names=("posture.LeftHand.scale","posture.RightHand.scale",
           "grip.index","grip.thumb","grip.other","stick.wax_mm","stick.flame_mm",
           "crown.wax_mm","crown.flame_mm","bed.rim_mm","bed.sand_mm","bed.table_mm",
           "holding.rim_mm","holding.sand_mm","holding.table_mm","polishing.rim_mm","polishing.table_mm",
           "polishing.sand_mm","hands.mm","robe.desk.mm","robe.dish.mm","robe.wax.mm",
           "robe.floor_mm","robe.roll.mm","rag.rim_mm","rag.table_mm","rag.sand_mm","cuffs.desk.mm","cuffs.dish.mm","cuffs.wax.mm",
           "tube.lens.mm","tube.skin.mm","tube.robe.mm","tube.cuff.mm")

    def pick(d,name):
        for k in name.split('.'):
            if d is None:
                return None
            d=d.get(k)
        return d

    extrema={name:extremes((g,pick(d,name)) for g,d in rows.items()) for name in names}
    extrema['pad_mm']=extremes((g,d["pad_mm"]) for g,d in rows.items() if 1902<=g<=1948)
    extrema['rag_to_glass_mm']=extremes((g,d.get('rag_to_glass_mm')) for g,d in rows.items() if 1902<=g<=1948)
    eyes={side:spans(g for g,d in rows.items() if (d["eyes"][side] or {}).get('through'))
          for side in "RL"}
    both=[g for g,d in rows.items() if all((eye or {}).get("through") for eye in d["eyes"].values())]
    movement={}
    for side in ('LeftHand','RightHand'):
        for marker in ('wrist','elbow'):
            points={g:np.array(d['posture'][side][marker]) for g,d in rows.items()}
            speed={g:30.*(p-points[g-1]) for g,p in points.items() if g-1 in points}
            acceleration={g:30.*(v-speed[g-1]) for g,v in speed.items() if g-1 in speed}
            def peak(x):
                return extremes((g,round(float(np.linalg.norm(v)),4)) for g,v in x.items())
            movement[side+'.'+marker]=dict(m_s=peak(speed),m_s2=peak(acceleration))
    return dict(g=spans(rows),count=len(rows),draft=source['draft'],extrema=extrema,movement=movement,
                through=eyes,both=spans(both),both_count=len(both))


def cores(im,card):
    """撮影票の画面投影を基に、肉眼の炎とガラス内の高輝度部を区別する。"""
    height,width=im.shape[:2]
    ratio=width/1280.
    p=np.array(card['plume'][:2])*ratio
    c=np.array(card['glass'][:2])*ratio
    mm=card['exposure']['focal']
    glass_mm=78.4
    r=width*mm/36.*glass_mm/2000./max(.001,card['glass'][2])
    y,x=np.ogrid[:height,:width]
    b,g,red=cv.split(im)
    regions={"fire":(abs(x-p[0])<max(3.,r*.29))&(abs(y-p[1])<r*.47),
             "glass":((x-c[0])**2+(y-c[1])**2<(r*.78)**2)}
    result={}
    for key,area in regions.items():
        hits=area&(red>=229)&(g>132)&(b>57)&(red>b*1.09)
        v,u=np.nonzero(hits)
        if len(v):
            result[key]={"pixels":len(v),"centre":[round(float(u.mean()),2),round(float(v.mean()),2)]}
        else:
            result[key]={"pixels":0,"centre":None}
    return result


def footage(folder):
    ids=[int(p.stem) for p in sorted((folder/"camera").glob("[0-9][0-9][0-9][0-9].json"))]
    samples={}
    last=None
    steps={}
    for g in ids:
        im,d=inspect(folder,g)
        c=d["camera"]
        eye=c["exposure"]
        lens=c['lens']
        row={"seconds":d["seconds"],"plume":c['plume'],"glass":c["glass"],"objective":c["objective"]}
        if 1757<=g<=1856:
            row["cores"]=cores(im,c)
        if last is not None and last[0]+1==g:
            a,b=np.array(eye["matrix"]),np.array(last[1]["matrix"])
            delta=a[:3,3]-b[:3,3]
            cd=np.clip(.5*(np.trace(a[:3,:3].T@b[:3,:3])-1.),-1.,1.)
            p=np.array(lens)
            q=np.array(last[2])
            rotation=.5*(np.trace(p[:3,:3].T@q[:3,:3])-1.)
            steps[g]=dict(lens_deg=round(float(np.degrees(np.arccos(np.clip(rotation,-1.,1.)))),4),
                          focus_mm=round(abs(eye["focus"]-last[1]["focus"])*1000.,4),
                          eye_mm=round(float(np.linalg.norm(delta)*1000.),3),
                          angle_deg=round(float(np.degrees(np.arccos(cd))),4),
                          mm=round(abs(eye["focal"]-last[1]["focal"]),5),
                          lens_mm=round(float(np.linalg.norm(np.array(lens)[:3,3]-np.array(last[2])[:3,3])*1e3),4),
                          mad=round(float(cv.absdiff(im,last[3]).mean()),4))
        last=(g,eye,lens,im)
        samples[g]=row
    both=[g for g,d in samples.items() if "cores" in d and
          all(r["pixels"]>=4 for r in d["cores"].values())]
    measure={label:extremes((g,d[label]) for g,d in steps.items())
             for label in ("eye_mm","angle_deg","mm","lens_mm","lens_deg","focus_mm","mad")}
    return dict(count=len(ids),g=spans(ids),warm_peaks=spans(both),changes=measure,
                avg_seconds=round(float(np.mean([d["seconds"] for d in samples.values()])),4),
                frames=samples,trajectory=steps)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('--contacts',action='store_true')
    args=cli.parse_args()
    check(re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]*',args.take),"テイク名")
    folder=HOME/args.take
    report=contact(folder) if args.contacts else footage(folder)
    save(folder/("audit.json" if args.contacts else "measure.json"),report)
    print(json.dumps({k:v for k,v in report.items() if k not in {"frames","trajectory"}},ensure_ascii=False))


if __name__=="__main__":
    main()
