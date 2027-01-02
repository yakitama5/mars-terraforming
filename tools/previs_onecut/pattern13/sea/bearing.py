"""二孔と裏指針の実座標から角度を独立に復元し、甲板上の回転と区別する。"""
import argparse
import math
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent.parent/'retake_v9')]
from clock9 import check, load, save, sha
from film import OUT
from sea.glints import xyz


def unit(v):
    length=np.linalg.norm(v)
    check(length>1.e-6,"観測器の軸")
    return v/length


def bearing(v):
    return math.degrees(math.atan2(v[1],v[0]))


def angle(a,b):
    return math.degrees(math.atan2(np.linalg.norm(np.cross(a,b)),np.dot(a,b)))


def star_view(card):
    """測る星と撮影機の光軸がなす角。後方の星を前方へ投影しない。"""
    shot=card['exposure']
    camera=np.asarray(shot['matrix'])[:3,:3]
    ray=unit(np.asarray(card['navigator']['star'])@camera)
    theta=angle(ray,[0.,0.,-1.])
    point=None
    if ray[2]<-1.e-8:
        centre=np.array([640.,360.])+np.array(shot['shift'])*(-1280.,1280.)
        scale=1280.*shot['focal']/shot['sensor']
        point=(centre+ray[:2]*np.array([-scale,scale])/ray[2]).tolist()
    return dict(axis_deg=theta,px=point,
                in_frame=point is not None and 0<=point[0]<1280 and 0<=point[1]<720)


def sight_line(card):
    """横から見た2孔を画面上で延長し、照準側の眼の投影位置と比べる。"""
    eye=card['navigator']
    shot=card['exposure']
    view=np.asarray(shot['matrix'])
    xyz=(np.asarray(eye['hole'])-view[:3,3])@view[:3,:3]
    check(bool(np.all(xyz[:,2]<0.)),'照準孔の奥行き')
    centre=np.array([640.,360.])+np.array(shot['shift'])*(-1280.,1280.)
    scale=1280.*shot['focal']/shot['sensor']
    ab=centre+xyz[:,:2]*np.array([-scale,scale])/xyz[:,2:]
    marker=eye['frame']['eye.'+eye['sighting_eye']]
    check(marker[2]>0.,'照準する眼の奥行き')
    offset=np.array(marker[:2])-ab[0]
    u=unit(ab[1]-ab[0])
    return dict(holes_px=ab.tolist(),eye_px=marker[:2],separation_px=float(np.linalg.norm(ab[1]-ab[0])),
                eye_before_px=float(-offset@u),line_error_px=abs(float(offset@[-u[1],u[0]])))


def measure(card):
    actor=card['navigator']
    pose=xyz(card['pose'])
    p={k:np.asarray(v) for k,v in actor['deck'].items()}
    read=actor['readout']
    # 撮影票上の指示角は答え合わせにだけ使用。二孔は世界座標、
    # 盤の直交軸と指針の面は甲板座標。裏面の厚さは平面への射影で除く。
    centre=p['centre']
    x=unit(p['rim']-centre)
    y=unit(p['ring']-centre)
    n=unit(np.cross(x,y))
    sight=unit(np.subtract(actor['hole'][1],actor['hole'][0]))
    rule=pose.T@sight
    needle=np.asarray(read['pointer_deck'])-centre
    needle=unit(needle-np.dot(needle,n)*n)
    # 照準定規は水平が0度。直角の指針は吊り軸方向が0度。
    rule_deg=math.degrees(math.atan2(abs(rule@y),abs(rule@x)))
    back=math.degrees(math.atan2(abs(needle@x),abs(needle@y)))
    axis_gap=angle(rule,needle)
    front=rule_deg
    needles={}
    if 'front_pointer_deck' in read:
        steel=np.asarray(read['front_pointer_deck'])-centre
        steel=unit(steel-np.dot(steel,n)*n)
        front=math.degrees(math.atan2(abs(steel@x),abs(steel@y)))
        needles=dict(front_back_parallel_deg=angle(steel,needle))
    eyes=(p['eye.R']+p['eye.L'])*.5
    camera=np.asarray(card['deck_local'])
    observer=camera-eyes
    legs=p['ankle.L']-p['ankle.R']
    return dict(
        front_deg=front,back_deg=back,rule_deg=rule_deg,printed_deg=read['altitude_deg'],**needles,
        front_back_error_deg=abs(front-back),right_angle_error_deg=abs(axis_gap-90.),
        star_error_deg=angle(actor['star'],sight),gravity_error_deg=angle(pose@y,[0.,0.,1.]),
        camera_from_face_deg=bearing(observer),camera_from_feet_deg=bearing(camera-p['pelvis']),
        eye_height_diff_m=float(observer[2]),
        camera_pitch_deg=math.degrees(math.atan2(observer[2],np.linalg.norm(observer[:2]))),
        shoulders_deg=bearing(p['shoulder.L']-p['shoulder.R']),ankles_deg=bearing(legs),
        face_deg=bearing(p['eye.L']-p['eye.R']),dial_height_above_belt_m=float((centre-p['pelvis'])[2]),
        camera_side=float(n@unit(camera-centre)))


def compare(rows):
    check(rows,"少なくとも一枚の測角器を指定")
    result={}
    def maximum(key,data):
        return max((r[key],g) for g,r in data.items())
    for item in ('front_deg','back_deg'):
        result[item]=[min(r[item] for r in rows.values()),max(r[item] for r in rows.values())]
    result['front_back_max']=maximum('front_back_error_deg',rows)
    if all('front_back_parallel_deg' in row for row in rows.values()):
        result['pointer_parallel_max']=maximum('front_back_parallel_deg',rows)
    result['perpendicular_max']=maximum('right_angle_error_deg',rows)
    result['coincidence_max']=max((abs(r[key]-r['printed_deg']),g,key)
                                  for g,r in rows.items() for key in ('front_deg','back_deg','rule_deg'))
    sighting={g:r for g,r in rows.items() if 1477<=g<=1498}
    if sighting:
        result['n_sightings']=len(sighting)
        result['axis_deg_min']=min((r['star_view']['axis_deg'],g) for g,r in sighting.items())
        result['in_frame']=[g for g,r in sighting.items() if r['star_view']['in_frame']]
        result['line_error_max_px']=maximum('line_error_px',sighting)
        result['separation_min_px']=min((v['separation_px'],g) for g,v in sighting.items())
        result['eye_before_min_px']=min((v['eye_before_px'],g) for g,v in sighting.items())
        result['star_max']=maximum('star_error_deg',sighting)
        result['gravity_max']=maximum('gravity_error_deg',sighting)
    for a,b in ((1478,1548),(1498,1541),(1505,1518),(1518,1525),(1525,1548)):
        if not all(g in rows for g in range(a,b+1)):
            continue
        metrics={}
        for k in ('camera_from_face_deg','camera_from_feet_deg','face_deg','shoulders_deg','ankles_deg'):
            raw=np.array([rows[g][k] for g in range(a,b+1)])
            motion=np.diff(np.unwrap(raw,period=360.))
            peak=int(np.argmax(abs(motion)))
            metrics[k]=dict(turn=float(motion.sum()),peak_G=a+1+peak,peak_deg_s=float(30.*motion[peak]))
        metrics['eye_height_diff_m']=[rows[a]['eye_height_diff_m'],rows[b]['eye_height_diff_m']]
        metrics['camera_pitch_deg']=[rows[a]['camera_pitch_deg'],rows[b]['camera_pitch_deg']]
        metrics['dial_drop_m']=rows[a]['dial_height_above_belt_m']-rows[b]['dial_height_above_belt_m']
        result[f'{a}-{b}']=metrics
    return result


def record(take,tag,selection):
    output=take/(tag+'.json')
    check(output.resolve().is_relative_to(OUT/'Sea') and not output.exists(),"測角器の検証先")
    stamp=load(take/'take.json')
    rows={}
    for g in range(1477,1571):
        photo=take/f'camera/{g}.json'
        if selection and not photo.exists():
            continue
        receipt=load(photo)
        check(receipt['G']==g and receipt['stamp']==stamp and
              receipt['raw']==sha(take/f'raw/{g}.png'),g)
        rows[g]=measure(receipt['camera'])
        if 1477<=g<=1498:
            rows[g].update(sight_line(receipt['camera']))
            rows[g]['star_view']=star_view(receipt['camera'])
    summary=compare(rows)
    save(output,dict(summary=summary,rows=rows,selection=selection,stamp=sha(take/'take.json'),
                     code=sha(Path(__file__)),projection=sha(HERE/'glints.py')))
    # 撮影票の有限精度を考慮。誤差の量は検査失敗時にも記録する。
    check(summary['coincidence_max'][0]<.01 and summary['perpendicular_max'][0]<.01,"盤面の読取")
    if 'pointer_parallel_max' in summary:
        check(summary['pointer_parallel_max'][0]<.01,'表と裏の指針の向き')
    if 'n_sightings' in summary:
        check(summary['line_error_max_px'][0]<.05 and summary['eye_before_min_px'][0]>0.,
              '照準側の眼と孔の投影')
        check(summary['star_max'][0]<.01 and summary['gravity_max'][0]<.01,"天体と鉛直")
    print(summary)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("take")
    cli.add_argument("--tag",default="bearing")
    cli.add_argument("--selection",action="store_true")
    args=cli.parse_args()
    record(OUT/'Sea'/args.take,args.tag,args.selection)
