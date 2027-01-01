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
    names=("flame_screen.hidden","posture.LeftHand.scale","posture.RightHand.scale",
           "grip.index","grip.thumb","grip.other","stick.wax_mm","stick.flame_mm",
           "crown.wax_mm","crown.flame_mm","bed.rim_mm","bed.sand_mm","bed.table_mm",
           "holding.rim_mm","holding.sand_mm","holding.table_mm","polishing.rim_mm","polishing.table_mm",
           "polishing.sand_mm","hands.mm","pad_to_hold.mm","robe.desk.mm","robe.dish.mm","robe.wax.mm",
           "robe.floor_mm","robe.roll.mm","rag.rim_mm","rag.table_mm","rag.sand_mm","cuffs.desk.mm","cuffs.dish.mm","cuffs.wax.mm",
           "tube.lens.mm","tube.skin.mm","tube.robe.mm","tube.cuff.mm",
           "shield.lens.mm","shield.skin.mm","shield.robe.mm","shield.cuff.mm",
           "face.glass.mm","face.hand.mm",
           "tube.offer.forward_mm","tube.offer.lateral_mm","tube.offer.angle_deg",
           "tube.retainer_lens.mm","tube.retainer_skin.mm","palm_angle_deg",
           "patch.index.length_mm","patch.thumb.length_mm","patch.index.depth_mm","patch.thumb.depth_mm")

    def pick(d,name):
        for k in name.split('.'):
            if d is None:
                return None
            d=d.get(k)
        return d

    extrema={name:extremes((g,pick(d,name)) for g,d in rows.items()) for name in names}
    blocked=spans(g for g,d in rows.items() if pick(d,"face.line.visible") is False)
    for name in ("face.line.finger_px","face.line.cuff_px","face.line.sleeve_px"):
        extrema[name]=extremes((g,pick(d,name)) for g,d in rows.items() if 1804<=g<=1854)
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
                through=eyes,both=spans(both),both_count=len(both),index_over_eye=blocked)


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


def assembly(folder,take):
    """全動作の原画と同じ軌道で採寸された布の押し込み、研磨の運びと筒口を照合。"""
    import posixpath
    survey=load(HOME/take/"contacts.json")
    record=load(folder/'take.json')
    for key,digest in survey['code'].items():
        if key=='audit.py':
            continue
        path=posixpath.normpath('pattern13/bench/'+key)
        check(record['recipe'].get(path)==digest,f'採寸と原画のコードが異なる {path}')
    from continuity import verify, inspection_acceleration, verify_cell
    stages=range(1711,2011)
    plate={g:inspect(folder,g)[1]['camera'] for g in stages}
    for g in stages:
        verify_cell(survey['cell'],plate[g]['barrel']['cell'])
    contact={g:survey['rows'][str(g)] for g in stages}
    for g in stages:
        verify(g,plate[g],contact[g])
    def centre(g,kind):
        return np.array(plate[g][kind])[:3,3]*1000.
    rubbing=range(1902,1949)
    cloth=np.array([centre(g,'cloth') for g in rubbing])
    lens=np.array([centre(g,'lens') for g in rubbing])
    x,y=(cloth-lens)[:,:2].T
    system=np.column_stack([x,y,np.ones_like(x)])
    u,v,_=np.linalg.lstsq(system,(x*x+y*y)*.5,rcond=None)[0]
    theta=np.unwrap(np.arctan2(y-v,x-u))
    stroke=np.linalg.norm(np.diff(cloth,axis=0),axis=1)
    pressure=[-contact[g]['rag_to_glass_mm'] for g in rubbing]
    glance=[np.linalg.norm(np.array(plate[g]['performer']['goal'])*1000.-centre(g,'cloth'))
            for g in range(1906,1943)]
    def spread(vals):
        return np.round(np.percentile(vals,[0.,50.,100.]),4).tolist()
    polish=dict(held_mm=np.round(np.ptp(lens,axis=0),4).tolist(),
                centre_mm=np.round([u,v],4).tolist(),turns=round(float(abs(theta[-1]-theta[0])/(2.*np.pi)),4),
                travel_mm=round(float(stroke.sum()),3),speed_mm_s=spread(stroke*30.),
                gaze_error_mm=spread(glance),pressure_mm=spread(pressure))
    polish['inspection_peak']=inspection_acceleration(contact)
    polish['third_finger_mm']=spread([contact[g]['grip']['other'] for g in rubbing])
    polish['third_finger_contact']=spans([g for g in stages if contact[g]['grip']['other']<=.0])
    polish['hold_to_pad_mm']=extremes((g,contact[g]['pad_to_hold']['mm']) for g in rubbing
                                      if contact[g].get('pad_to_hold'))
    offering=range(1955,2001)
    points=np.array([centre(g,'lens') for g in offering])
    close={g:contact[g]['tube']['lens']['mm'] for g in offering}
    hand={g:contact[g]['tube']['skin']['mm'] for g in offering}
    reach=dict(lift_mm=round(float(np.ptp(points[:,2])),3),toward_mm=round(float(points[0,1]-points[-1,1]),3),
               speed_mm_s=spread(np.linalg.norm(np.diff(points,axis=0),axis=1)*30.),
               nearest_mm=extremes(close.items()),skin_mm=extremes(hand.items()))
    reach['cell']=survey['cell']
    reach['mouth']={g:contact[g]['tube']['offer'] for g in [1984,1988,1992,1996,2000]}
    return dict(survey=take,checked=len(stages),draft_survey=survey['draft'],draft_shot=record['draft'],polish=polish,reach=reach)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('--contacts',action='store_true')
    cli.add_argument('--survey',help='全動作の原画と照合する接触採寸のテイク名')
    args=cli.parse_args()
    check(re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]*',args.take),"テイク名")
    folder=HOME/args.take
    report=contact(folder) if args.contacts else footage(folder)
    if args.survey:
        check(not args.contacts and re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]*',args.survey),'採寸の指定')
        evidence=assembly(folder,args.survey)
        report['assembly']=evidence
        save(folder/'milling.json',evidence)
    save(folder/("audit.json" if args.contacts else "measure.json"),report)
    print(json.dumps({k:v for k,v in report.items() if k not in {"frames","trajectory"}},ensure_ascii=False))


if __name__=="__main__":
    main()
