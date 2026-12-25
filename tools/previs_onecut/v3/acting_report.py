"""演技の描画前検査。完成リグ・変形後の接触から着地、振り幅、遅れを復元する。"""
import json
import sys
from itertools import groupby
from math import atan2, degrees, cos, sin, radians, hypot

import numpy as np
from run import OUT


def bounds(values):
    return [float(min(values)),float(max(values))]


def contact_starts(samples):
    # 最小隙間が3mm以下の連続二標本。左右の交代は支持点で確認する。
    for close,run in groupby(samples,lambda s:s['gap_mm']<=3.):
        if close:
            series=list(run)
            if len(series)>=2 and series[0]!=samples[0]:
                yield series[0]


def flat_ground(x,y,z):
    # s02_terrain.height の半径13m内。補助情報のない旧テイクとの照合専用。
    a=radians(40.5)
    x,y=x*cos(a)-y*sin(a),y*cos(a)+x*sin(a)
    if hypot(x,.78*y)>=13:
        raise ValueError('地形の実測が必要')
    return -24.+.038*sin(x*.33+y*.21)+.031*cos(y*.48-x*.19)


def actor_sample(r,index):
    p=r['hunters'][index]
    b={k:np.asarray(v) for k,v in p['bones'].items()}
    front=np.array(p['forward'])
    front[2]=0.
    front/=np.linalg.norm(front)
    left=np.cross([0,0,1],front)
    axis=np.array(p['grip_world'])[:3,0]
    shoulders=(b['L_Upperarm']+b['R_Upperarm'])*.5
    hips=b['Pelvis']
    top=b['Head']
    torso=top-hips
    centers={g['side']:np.array(g['center']) for g in p['grips']}
    hold=centers['LRL'[index]]
    side=min(p['toe_markers'],key=lambda s:p['toe_markers'][s][2])
    floor=p['floor_z_m'] if 'floor_z_m' in p else flat_ground(*hips)
    def yaw(j):
        v=b['L_'+j]-b['R_'+j]
        return degrees(atan2(-v@front,v@left))
    state=dict(frame=r['frame'],support_center=p['nearest_support'],foot=side,
        gap_mm=p['ground_gap_m']*1000,hip_cm=100*(hips[2]-floor),head_cm=100*(top[2]-floor),
        hip_world_cm=100*hips[2],head_world_cm=100*top[2],
        pelvis_deg=yaw('Thigh'),shoulders_deg=yaw('Upperarm'),
        lean_deg=degrees(atan2(torso@front,torso[2])),
        angle_deg=degrees(atan2(axis[2],np.linalg.norm(axis[:2]))),
        yaw_deg=degrees(atan2(axis@left,axis@front)),
        grip_cm=100*((hold-hips)@front),grip_from_chest_cm=100*((hold-shoulders)@front),
        grip_up_cm=100*(hold[2]-floor))
    if 'spear_tip' in p:
        state['tip_cm']=100*(p['spear_tip'][2]-floor)
    if index==0:
        state['rear_grip_cm']=100*((centers['R']-hips)@front)
    else:
        free=b['L_Hand' if index==1 else 'R_Hand']
        state['free_arm_cm']=100*((free-shoulders)@front)
    return state


def actors(samples,index,issues):
    times=np.array([r['frame'] for r in samples])
    contacts=list(contact_starts(samples))
    name='ABC'[index]
    if len(contacts)<9 or not np.all(np.diff(times)==.25) or times[0]>640 or times[-1]<718:
        raise RuntimeError('走行・時刻の欠測 '+name)
    if any(p['foot']==q['foot'] for p,q in zip(contacts,contacts[1:])):
        issues.append(name+' 左右の支持交代')
    keys=[k for k in samples[0] if k.endswith(('_cm','_deg'))]
    steps=[]
    cycles=[]
    for i,s in enumerate(contacts[:-1]):
        start=s['frame']
        if start<640:
            continue
        end=contacts[i+1]['frame']
        data=[r for r in samples if start<=r['frame']<end]
        pair=dict(foot=s['foot'],first=start,center=s['support_center'],next=end)
        for k in ('head_cm','hip_cm','head_world_cm','hip_world_cm','grip_up_cm','angle_deg','tip_cm'):
            if k not in s:
                continue
            low=min(data,key=lambda r:r[k])
            high=max(data,key=lambda r:r[k])
            pair[k]=dict(span=high[k]-low[k],trough=low['frame'],crest=high['frame'],lag=low['frame']-start)
        steps.append(pair)
        for k in ('head_cm','hip_cm'):
            if not 8<=pair[k]['span']<=12:
                issues.append([name,start,k,pair[k]['span']])
        if index==0:
            for k in ('grip_up_cm','angle_deg','tip_cm'):
                if k in pair and not 1<=pair[k]['lag']<=2:
                    issues.append([name,start,k,'lag',pair[k]['lag']])
        if i+2>=len(contacts):
            continue
        last=contacts[i+2]['frame']
        data=[r for r in samples if start<=r['frame']<=last]
        def series(k):
            return np.array([r[k] for r in data])
        spans={k:float(np.ptp(series(k))) for k in keys}
        rho=float(np.corrcoef(series('shoulders_deg'),series('pelvis_deg'))[0,1])
        cycles.append(dict(foot=s['foot'],first=start,last=last,spans=spans,counter_correlation=rho))
        lo,hi=((8,14),(10,15),(10,90))[index]
        if not lo<=spans['angle_deg']<=hi:
            issues.append([name,start,'angle_deg',spans['angle_deg']])
        if index==0 and not 12<=spans['grip_cm']<=20:
            issues.append([name,start,'grip_cm',spans['grip_cm']])
        if rho>=-.5 or min(spans['pelvis_deg'],spans['shoulders_deg'])<5 or spans['lean_deg']<1:
            issues.append([name,start,'胴体回旋と前傾',rho])
        if index>0 and (spans['yaw_deg']<3 or spans['free_arm_cm']<25):
            issues.append([name,start,'腕と槍の振り'])
    if len(cycles)<6:
        raise RuntimeError('歩行周期の欠測 '+name)
    return dict(name=name,steps=steps,cycles=cycles,
        cycle_spans={k:bounds([c['spans'][k] for c in cycles]) for k in keys},
        step_spans={k:bounds([s[k]['span'] for s in steps]) for k in ('head_cm','hip_cm')},
        counter=bounds([c['counter_correlation'] for c in cycles]),
        frames={int(s['frame']):s for s in samples if s['frame'] in (658,674,680,686,692,703,707,718)})


def animal(rows,issues):
    data=[r for r in rows if 640<=r['frame']<=718]
    times=np.asarray([r['frame'] for r in data])
    if not np.array_equal(times,np.arange(640,718.25,.25)):
        raise RuntimeError('マンモスの演技検査に欠測')
    def rot(name,axis):
        return np.unwrap([r['action']['rotations'][name][axis] for r in data],period=360)
    def points(name,key='xyz'):
        return np.asarray([r['action']['skin'][name][key] for r in data])
    rotations={name:{k:bounds(rot(name,k)) for k in item}
        for name,item in data[0]['action']['rotations'].items()}
    yaw=rot('Head_0','yaw')
    if not 15<=max(yaw)<=25 or not -25<=min(yaw)<=-15:
        issues.append('頭蓋の牽制角度')
    nod=rot('Head_0','pitch')
    strikes=[]
    for i in (1,3):
        gaps=np.array([r['legs'][i]['ground_m'] for r in data])
        for start in times[1:][(gaps[:-1]>0)&(gaps[1:]<=0)]:
            window=np.flatnonzero((times>=start)&(times<=start+5))
            j=window[np.argmin(nod[window])]
            lag=times[j]-start
            strikes.append(dict(leg=i,frame=start,nod_frame=times[j],lag=lag,pitch_deg=nod[j]))
            if not 2<=lag<=3:
                issues.append(['うなずき',start,lag])
    if len(strikes)!=8:
        issues.append('前脚の支持数')
    wave=[]
    up=(times>=667)&(times<696)
    back=(times>=696)&(times<714)
    for name in ('Head_3','Head_4','Head_5','bone_18'):
        q=rot(name,'local_pitch')
        wave.append(dict(name=name,peak=times[up][np.argmax(q[up])],return_min=times[back][np.argmin(q[back])],
                         span_deg=float(np.ptp(q))))
    for k in ('peak','return_min'):
        if not all(2<=b[k]-a[k]<=4 for a,b in zip(wave,wave[1:])):
            issues.append(['鼻の伝播',k])
    name='trunk'
    span=float(np.ptp(points(name)[:,2]))
    hit=sum(r['action']['intersections'] for r in data)
    tusks=np.linalg.norm(points('tip_L')-points('tip_R'),axis=1)
    visible=times>=665
    edge={k:np.min(np.minimum(p,[1280,720]-p),axis=0).tolist() for k in ('tip_L','tip_R','trunk')
          if (p:=points(k,'uv720')[visible]).size}
    if hit or span<1. or min(min(v) for v in edge.values())<0:
        issues.append('鼻と牙の干渉・画角・軌道')
    back=points('withers')-points('sacrum')
    pitch=np.degrees(np.arctan2(back[:,2],np.linalg.norm(back[:,:2],axis=1)))
    tail=points('tail')-points('sacrum')
    lateral=tail@np.asarray([-.986,.165,0])
    if np.ptp(lateral)<.1 or np.ptp(tail[:,2])<.1 or np.ptp(pitch)<4.:
        issues.append('尾、背の動き')
    return dict(rotations=rotations,intersections=hit,nods=sorted(strikes,key=lambda s:s['frame']),
                trunk_curve=wave,trunk_rise_m=span,edge_px_after_665=edge,tusks_span_change_mm=1000*float(np.ptp(tusks)),
                tail_lateral_m=bounds(lateral),tail_up_m=bounds(tail[:,2]),back_deg=bounds(pitch))


def analyze(folder):
    read=lambda name:json.loads((folder/(name+'.json')).read_text())
    trail=sorted([r for r in read('camera')['rows'] if 'hunters' in r]+read('subframes'),key=lambda r:r['frame'])
    issues=[]
    samples=[[actor_sample(r,i) for r in trail] for i in range(3)]
    people=[actors(seq,i,issues) for i,seq in enumerate(samples)]
    import wrist_check
    wrists=wrist_check.inspect(trail,issues)
    limbs=read('limbs')
    mammoth=animal(limbs,issues)
    column=read('column_check')
    if column['verdict']!='PASS' or column['body']['max_contact_slide_mm_frame_leg'][0]>=.044:
        issues.append(['足裏',column['body']['max_contact_slide_mm_frame_leg']])
    spans=[]
    for index in range(4):
        for loaded,series in groupby(limbs,lambda r:r['legs'][index]['support']):
            if loaded:
                group=list(series)
                xy=np.array([r['legs'][index]['joint_world'][3][:2] for r in group])
                spans.append((float(np.linalg.norm(np.ptp(xy,axis=0)))*1000,group[0]['frame'],index))
    if max(spans)[0]>=.044:
        issues.append(['末端支点の水平変位',max(spans)])
    from motion2 import project
    exits=[]
    for r in trail:
        if r['frame']<658:
            continue
        for p in r['hunters']:
            markers=[p['bones']['Head'],*[g['center'] for g in p['grips']]]
            if not project(r,markers):
                exits.append([r['frame'],p['name']])
    if exits:
        issues.append(['顔または握りの画角',exits[:3]])
    summary=dict(verdict='FAIL' if issues else 'PASS',errors=issues,mammoth=mammoth,hunters=people,wrists=wrists,
                 contact_mm_frame_leg=column['body']['max_contact_slide_mm_frame_leg'],exits_from_658=exits,
                 pivot_xy_range_mm_start_leg=max(spans),
                 units='角度は度、移動量はcm（マンモスはm）。頭と腰の上下は骨盤直下の地面基準と世界Zを併記。各歩は左右交互、周期は同足の着地間。')
    (folder/'acting.json').write_text(json.dumps(summary,indent=2,allow_nan=False,ensure_ascii=False))
    (folder/'acting_samples.json').write_text(json.dumps(samples,allow_nan=False))
    print('ACTING_GATE',summary['verdict'],issues[:12],flush=True)
    return not issues


if __name__=='__main__':
    sys.exit(not analyze(OUT/sys.argv[1]))
