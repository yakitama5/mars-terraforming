"""原画の明暗、艇基準と海上基準の運動、接眼と灯をまとめて検査する。"""
import argparse
import math
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parent.parent/'retake_v9')]
from clock9 import OUT, load, save, check, sha
from screen import label

cv.setNumThreads(1)


def unit(v):
    return np.asarray(v)/np.linalg.norm(v)


def angle(v,u):
    return float(np.degrees(np.arccos(np.clip(np.dot(unit(v),unit(u)),-1.,1.))))


def distance(a,b):
    return float(np.linalg.norm(np.subtract(a,b)))


def reserve(position,w,h):
    x,y,z=position
    if z<=0:
        return -float(max(w,h))
    return float(min(x,y,w-x,h-y))


def confusion(d,exposure,w):
    f=exposure['focal']
    focus=1000.*exposure['focus']
    if d<=0. or focus<=f:
        # 焦点よりもレンズの長い炎の演出用マクロでは薄レンズ式を使わない。
        return None
    coc=abs(d*1000.-focus)*f*f/(d*1000.*exposure['stop']*(focus-f))
    return coc*w/exposure['sensor']


def crop(image,pos,half):
    cx,cy=np.rint(pos[:2]).astype('i')
    side=np.rint(half).astype('i')
    thick=cv.copyMakeBorder(image,side[1],side[1],side[0],side[0],cv.BORDER_CONSTANT)
    return thick[max(0,cy):cy+2*side[1],max(0,cx):cx+2*side[0]]


def window(photo,pos,r):
    x,y=pos[:2]
    if pos[2]<=0. or not 0.<=x<photo.shape[1] or not 0.<=y<photo.shape[0]:
        return None
    roi=crop(photo,pos,[r,r])
    b,g,c=cv.split(roi.astype("f"))
    orange=(c-g>14.)&(g-b>8.)&(c>111.)
    return dict(warm=int(np.sum(orange)),strong=int(np.sum(orange&(c>170.))),
                brightest=float(np.max(c)))


def measure(folder,proof,begin,end):
    rows=[]
    strips={}
    prev=None
    last_axis=last_q=None
    for g in range(begin,end+1):
        img=cv.imread(str(proof/'plates'/f"{g}.png"))
        check(img is not None,g)
        h,w=img.shape[:2]
        s=w/1280.
        grey=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
        row=dict(G=g,mean=float(np.mean(grey)),peak=int(np.max(grey)),
                 clipped=float(np.count_nonzero(grey>=250))/grey.size)
        if prev is not None:
            row['pixel_delta']=float(np.mean(cv.absdiff(prev,grey)))
        prev=grey
        def detail(name,tile,columns):
            if name not in strips:
                strips[name]=([],columns)
            strips[name][0].append(label(tile.copy(),str(g)))
        if 1290<=g<=1325:
            detail("canvas",cv.resize(img,(320,180),interpolation=cv.INTER_AREA),4)
        if g<=1290:
            rows.append(row)
            continue
        stamp=load(folder/f'camera/{g}.json')
        card = stamp['camera']
        exposure=card['exposure']
        view=card['view']
        pos=np.asarray(view['eye'])
        deck=np.asarray(card['deck_local'])
        axis=np.asarray(view['rotation']).reshape(3,3)
        world=pos+[card['ship_x'],0.,0.]
        row.update(ocean_position=world.tolist(),deck_position=deck.tolist(),
                   lens=exposure['focal'],focus=exposure['focus'],fstop=exposure['stop'],
                   water_m=card['clearance'],seconds=stamp['seconds'])
        if last_axis is not None:
            a=last_axis.T@axis
            row.update(ocean_step_m=distance(world,last_world),deck_step_m=distance(deck,last_deck),
                       camera_step_deg=math.degrees(math.acos(np.clip((np.trace(a)-1.)*.5,-1.,1.))))
        last_axis,last_world,last_deck=axis,world,deck
        if g<1342:
            row['sail_width_approx_m']=-card['sail_local'][1]*36./exposure['focal']
        plume=np.asarray(card['plume'])*[s,s,1.]
        row.update(plume_xy=plume.tolist(),fire=window(img,plume,round(28*s)),
                   lamp_reserve_px=reserve(plume,w,h),lamp_coc_px=confusion(plume[2],exposure,w))
        if 1310<=g<=1415:
            b,green,r=cv.split(img.astype('f'))
            water=(r>137.)&(r>b+35.)&(green>75.)&(np.ogrid[:h,:w][0]>h*.71)
            row.update(amber_lower=int(np.count_nonzero(water)),
                       bow_px=(np.array(card["bow"])*[s,s,1.]).tolist())
            if 'beacon' in card:
                signal=np.asarray(card["beacon"])*[s,s,1.]
                row.update(beacon_xy=signal.tolist(),beacon=window(img,signal,round(21*s)))
        if g>=1400 and 'navigator' in card:
            act=card['navigator']
            q={label:np.asarray(x) for label,x in act['deck'].items()}
            p={label:np.asarray(x)*[s,s,1.] for label,x in act['frame'].items()}
            eye=(q['eye.L']+q['eye.R'])*.5
            hand=act['actor_pose']
            radius=max(distance(p['centre'][:2],p['rim'][:2]),
                       .096/.11494*distance(p['centre'][:2],p['ring'][:2]))
            normal=unit(np.cross(q['rim']-q['centre'],q['ring']-q['centre']))
            lamp=np.array([-8.14,-.64,4.825])
            catcher=(p['eye.L']+p['eye.R'])*.5
            row.update(wheel=window(img,p['centre'],max(5,min(180,round(radius)))),
                       normal=normal.tolist(),wheel_centre_px=p['centre'][:2].tolist(),
                       eye_centre_px=catcher[:2].tolist(),
                       wheel_reserve_px=reserve(p['centre'],w,h)-radius,
                       eye_reserve_px=reserve(catcher,w,h),
                       eye_coc_px=confusion(catcher[2],exposure,w),
                       wheel_coc_px=confusion(p['centre'][2],exposure,w),
                       dial_to_belt_m=float((q['centre']-q['pelvis'])[2]),
                       eye_to_dial_height_m=float((eye-q['centre'])[2]),
                       eye_to_lamp_height_m=float((eye-lamp)[2]),
                       radius_px=radius,wheel_face=float(normal.dot(unit(deck-q['centre']))),
                       wheel_to_eye=float(normal.dot(unit(eye-q['centre']))),
                       aimed_at_wheel_deg=angle(q['look']-eye,q['centre']-eye),
                       aimed_at_lamp_deg=angle(q['look']-eye,lamp-eye),
                       eye_to_lamp_m=distance(eye,lamp),eye_to_wheel_m=distance(eye,q['centre']),
                       arm_leg_scales={k:v['scale'] for k,v in hand.items() if k!='G'})
            if 'readout' in act:
                readout=act['readout']
                tip=np.asarray(readout['pointer'])*[s,s,1.]
                if 1546<=g<=1567 and 'front_pointer_deck' in readout:
                    row['toward_mark_deg']=bearing_at_mark(readout,q,deck)
                # 指先の中心と指針の先は異なる。画面で近づく量と、器具上での回転を分ける。
                if 1530<=g<=1564:
                    finger=np.asarray(readout['finger'][:2])*s
                    row['index_xy']=finger.tolist()
                    row['index_gap_px']=distance(tip[:2],finger)
                    row['index_angle_deg']=angle(np.asarray(readout['pointer_deck'])-q['centre'],
                                                 np.asarray(readout['index_deck'])-q['centre'])
                row.update(pointer_xy=tip.tolist(),pointer_reserve_px=reserve(tip,w,h),
                           aimed_at_pointer_deg=angle(q['look']-eye,np.asarray(readout['pointer_deck'])-eye))
                if 1532<=g<=1570 and reserve(tip,w,h)>0.:
                    tile=crop(img,tip,[round(96*s),round(84*s)])
                    detail("pointer",cv.resize(tile,(240,210),interpolation=cv.INTER_CUBIC),5)
            if 1477<=g<=1498:
                n,f=map(np.array,act['hole'])
                row.update(sight_delta_mm=act['sight_delta_mm'],sight_error_deg=angle(f-n,act['star']),
                           sight_clear=not act['view_block'] and not act['sky_obstacle'])
            if last_q is not None:
                for mark in ('wheel','eye'):
                    if min(row[mark+'_reserve_px'],rows[-1].get(mark+'_reserve_px',-1.))>=0.:
                        row[mark+'_step_px']=distance(row[mark+'_centre_px'],rows[-1][mark+'_centre_px'])
                row['human_step_mm']={k:distance(q[k],last_q[k])*1000. for k in (
                    'eye.R','elbow.R','elbow.L','wrist.R','wrist.L','centre','ankle.R','ankle.L')}
                row['wheel_step_deg']=angle(last_normal,normal)
            if 1475<=g<=1498 or 1543<=g<=1575:
                tile=crop(img,p['centre'],[round(194*s),round(161*s)])
                detail("reading" if g>1500 else "sighting",cv.resize(
                    tile,(320,266),interpolation=cv.INTER_CUBIC),4)
            if 1547<=g<=1573:
                eye_pos=(p['eye.L']+p['eye.R'])*.5
                tile=crop(img,eye_pos,[round(136*s),round(131*s)])
                detail("reaction",cv.resize(tile,(276,266),interpolation=cv.INTER_CUBIC),6)
            last_normal,last_q=normal,q
        rows.append(row)
    for key,(tiles,columns) in strips.items():
        tiles += [np.zeros_like(tiles[0]) for _ in range(-len(tiles)%columns)]
        roll=np.vstack([np.hstack(tiles[i:i+columns]) for i in range(0,len(tiles),columns)])
        check(cv.imwrite(str(proof/f'{key}_detail.jpg'),roll,[cv.IMWRITE_JPEG_QUALITY,97]),key)
    return rows


def peak(rows,key,low=False):
    fn=min if low else max
    found=fn([r for r in rows if key in r],key=lambda p:p[key])
    return dict(G=found['G'],value=found[key])


def bearing_at_mark(readout,points,deck):
    """裏指針の先から、撮影機と左右の眼に向かう光線が盤の法線となす角度。"""
    mark=np.asarray(readout['pointer_deck'])
    # 表裏の針は盤上の同じ角度と半径にある。二点を結べば、刻みの面の外向きを特定できる。
    normal=mark-np.asarray(readout['front_pointer_deck'])
    check(np.linalg.norm(normal)>.005,'表裏の針先を区別できない')
    return {name:angle(p-mark,normal)
            for name,p in [('camera',deck),('L',points['eye.L']),('R',points['eye.R'])]}


def reading_hold(rows):
    """接触から22コマ。針の位置と盤の大きさが動いた分を、撮影時の画寸に依らず測る。"""
    start=rows[1546]
    ref=start['radius_px']
    check(ref>0.,'読取時の盤が画面上で点になった')
    order=range(1546,1568)
    def test(g):
        r=rows[g]
        move=distance(r['pointer_xy'][:2],start['pointer_xy'][:2])/ref
        scale=r['radius_px']/ref
        return float(move),float(scale)
    samples={g:test(g) for g in order}
    tilts={name:[rows[g]['toward_mark_deg'][name] for g in order] for name in ('camera','L','R')}
    return dict(G=[order.start,order.stop-1],peak_shift_radii=max((m,g) for g,(m,_) in samples.items()),
                scale_range=[min(r for _,r in samples.values()),max(r for _,r in samples.values())],
                tilt_deg={k:[min(v),max(v)] for k,v in tilts.items()})


def approach(dial):
    """手と盤のどちらが画面上の間隔を縮めたのか、出発時の指から針への軸で分ける。"""
    far=max(range(1531,1546),key=lambda g:dial[g]['index_angle_deg'])
    start,at=dial[far],dial[1546]
    def xy(row,key):
        return np.array(row[key][:2])
    gap=xy(start,'pointer_xy')-xy(start,'index_xy')
    check(np.linalg.norm(gap)>1.e-6,'指針と指先を区別できない')
    towards=unit(gap)
    def delta(key):
        return xy(at,key)-xy(start,key)
    finger=float(delta('index_xy').dot(towards))
    rule=-float(delta('pointer_xy').dot(towards))
    return dict(
        G=[far,1546,1563],
        travel_deg=round(start['index_angle_deg']-at['index_angle_deg'],4),
        travel_px=round(start['index_gap_px']-at['index_gap_px'],3),
        finger_px=round(finger,3),pointer_px=round(rule,3),
        finger_leads=finger>abs(rule),
        drift_deg=round(max(abs(dial[g]['index_angle_deg']-at['index_angle_deg'])
                            for g in range(1546,1564)),4))


def summary(rows):
    result={}
    for a,b in ((1291,1380),(1381,1500),(1501,1620),(1621,1710)):
        data=[r for r in rows if a<=r['G']<=b]
        if not data:
            continue
        key=f'{data[0]["G"]}-{data[-1]["G"]}'
        result[key]={k:peak(data,k) for k in ('pixel_delta','clipped','ocean_step_m','deck_step_m',
                       'camera_step_deg','seconds') if any(k in r for r in data)}
        result[key]['minimum_water_m']=peak(data,'water_m',True)
        elapsed=[r['seconds'] for r in data]
        result[key]['render_seconds']=dict(total=sum(elapsed),mean=float(np.mean(elapsed)),
                                          median=float(np.median(elapsed)),count=len(elapsed))
        if any('arm_leg_scales' in r for r in data):
            keys=('RightHand','LeftHand','RightFoot','LeftFoot')
            result[key]['scale']={k:max((r['arm_leg_scales'][k],r['G']) for r in data if
                                  'arm_leg_scales' in r) for k in keys}
            if any('human_step_mm' in r for r in data):
                result[key]['fastest']={k:max((r['human_step_mm'][k],r['G']) for r in data if
                                     'human_step_mm' in r) for k in ('eye.R','wrist.R','wrist.L','centre')}
                result[key]['wheel_step_deg']=peak(data,'wheel_step_deg')
                for name in ('wheel_step_px','eye_step_px'):
                    if any(name in r for r in data):
                        result[key][name]=peak(data,name)
    dial={r['G']:r for r in rows if 'index_angle_deg' in r}
    if set(range(1531,1564))<=dial.keys():
        result['index_approach']=approach(dial)
    settle={r['G']:r for r in rows if 'toward_mark_deg' in r}
    if set(range(1546,1568))<=settle.keys():
        result['reading_hold']=reading_hold(settle)
    aligned=[r for r in rows if 'sight_delta_mm' in r]
    if aligned:
        result['alignment']=dict(count=len(aligned),clear=all(r['sight_clear'] for r in aligned),
                                 peak_mm=max(max(r['sight_delta_mm']) for r in aligned),
                                 peak_angle_deg=peak(aligned,'sight_error_deg'))
    for first,last,label in ((1477,1498,"sighting"),(1534,1563,"reading"),(1564,1575,"turn")):
        span=[r for r in rows if first<=r['G']<=last and 'wheel_face' in r]
        if span:
            result[label]=dict(first=span[0]['G'],last=span[-1]['G'],
                eye_and_wheel=sum(r['wheel_reserve_px']>=0. and r['eye_reserve_px']>=0. for r in span),
                lamp_visible=sum(r['fire'] is not None and r['fire']['strong']>8 for r in span),
                min_wheel_cosine=min(abs(r['wheel_face']) for r in span),
                max_eye_coc=max((r['eye_coc_px'] or 0.) for r in span),
                max_wheel_coc=max((r['wheel_coc_px'] or 0.) for r in span))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('take')
    p.add_argument('--proof',default='Proof')
    p.add_argument('--first',type=int,default=1261)
    p.add_argument('--last',type=int,default=1626)
    args=p.parse_args()
    home=OUT/"Pattern13"/"Sea"
    folder=home/args.take
    proof=folder/args.proof
    dest=proof/f'motion_{args.first}-{args.last}.json'
    check(dest.resolve().is_relative_to(home) and not dest.exists(),"運動検査の出力")
    rows=measure(folder,proof,args.first,args.last)
    totals=summary(rows)
    save(dest,dict(summary=totals,rows=rows,code=sha(Path(__file__))))
    print(totals)
