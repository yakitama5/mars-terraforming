"""出力、演技と視線の検証。光学系と同じ30fpsの露光位置で、動画の奇数枚には依存しない。"""
import json
import re
import sys
from math import asin,atan,atan2,sin,tan,sqrt
import numpy as np
from run import OUT
from release import read


def frames():
    return sorted(set(range(601))|{i/4 for i in range(336,933)}|
                  {i/8 for i in range(966,1229)}|{599.75,600.25,601.})


def bounds(row,atmosphere=False):
    # 表面と大気の投影接線を別々に得る。光軸外の火星を単純な真円とみなさない。
    f=row['lens']
    x,y=[(t-.5)*w/f for t,w in zip(row['planet_xy'],(36.,20.25))]
    rad=sin(atan(row['disk']*10.125/f))*(1.014 if atmosphere else 1.)
    h=rad*sqrt(1+x*x+y*y)
    def axis(p,w):
        a=atan(p)
        s=asin(h/sqrt(1+p*p))
        return [.5+f/w*tan(z) for z in (a-s,a+s)]
    return axis(x,36.)+axis(y,20.25)


def validate(q,camera):
    json.dumps((q,camera),allow_nan=False)
    errors=[]
    rows=q['rows']
    if (q['samples']!=len(frames()) or [r['frame'] for r in rows]!=frames()
            or [r['frame'] for r in camera]!=list(range(1,601))):
        raise ValueError('光路、時刻に欠測')
    entry=q['entry']
    rig=q['rigid']
    if (not entry['geometry'] or not entry['sky'] or entry['bones']['total']!=65
            or entry['bodies']['total']!=11 or entry['bones']['error']>.000002
            or entry['bodies']['error']>.00005 or entry['rays']['clear_rays']!=288
            or entry['rays']['seating_min_mm']<2.9 or entry['rays']['azimuths']!=96
            or entry['rays']['forward_x'][0]<.18 or entry['rays']['back_x'][1]>-.13):
        errors.append('接続物体・骨または殻の前後')
    if (rig['body_vertices']<26000 or any(rig['penetration'].values()) or
            set(rig['gloves'])!={'Left','Right'} or any(
                g['vertices']<1400 or g['overlap'] or not 0.<g['gap_mm']<.5 for g in rig['gloves'].values())
            or min(rig['screen_gap_mm'])<=0. or max(rig['screen_gap_mm'])>1.
            or len(rig['bores'])!=3 or max(rig['bores'])>.0002
            or set(rig['mount'])!={'aft_L','aft_R','fwd_L','fwd_R'}
            or any(len(x)!=2 or min(x)<=0 for x in rig['mount'].values())):
        errors.append('操縦姿勢またはパネル・主翼の取付')
    if ([i['frame'] for i in q['reflections']]!=[133,148,161,175,180,192]
            or any(i['tested']<200 or not i['panel'] or not i['rails'] for i in q['reflections'])
            or min(len(i['panel']) for i in q['reflections'][:3])<12):
        errors.append('操縦パネルと天井灯の反射経路')
    for p in rows:
        n=p['frame']
        if (not .9999<p['normal']<1.0001 or p['up']<.95 or p['shells']>.000075
                or p.get('head_deg_s',0.)>56. or n<=205 and p['front_cos']<.62
                or n<=249. and p['actuator_mm']>.2):
            errors.append(f'首と開口F{n}')
        if 109<=n<=243:
            if (p['hull_m']<.16 or p['silica_m']<.12 or p['obstruction'] or
                    not p['through_window'] or p['role']<=.13):
                errors.append(f'船窓の経路F{n}')
        if 90<=n<=183:
            if (not .53<p.get('center_hit_m',0.)<1.45 or abs(p['focus_offset_mm'])>44. or
                    max(abs(t-.5) for t in p['visor_xy'])>.029 or p['visor_span']>.69):
                errors.append(f'寄りまたは合焦F{n}')
        if 298<=n and (p['depth_reserve_m']<=0. or len(p['bells'])!=3):
            errors.append(f'火星のクリップまたは噴射口の数F{n}')
        if 341<=n<=580:
            if (min(min(u) for u in [*p['bells'],p['nose']])<=.008
                  or max(max(u) for u in [*p['bells'],p['nose']])>=.977
                  or p['nose'][0]<=p['tail'][0] or p['nose'][1]>=p['tail'][1]):
                errors.append(f'船体の向きかフレームアウトF{n}')
        if 499<=n<=573:
            if (not .914<p['disk']<.96 or max(abs(v-.5) for v in p['planet_xy'])>.03
                    or min(bounds(p,True))<=.003 or max(bounds(p,True))>=.997):
                errors.append(f'題字と火星の配置F{n}')
    poses=[p for p in rows if 1<=p['frame']<=600 and p['frame']%1==0]
    if not all(abs(p['lens']-c['lens_mm'])<.0001 and abs(p['exposure']-c['exposure_ev'])<1.e-5
               for p,c in zip(poses,camera,strict=True)):
        errors.append('別カメラでの測定')
    def extent(k,a=0,b=600):
        u=[(p[k],p['frame']) for p in rows if k in p and a<=p['frame']<=b]
        return min(u),max(u)
    pos=np.array([r['position_m'] for r in camera],float)
    v=np.diff(pos,axis=0)*30./14.5
    speed=np.linalg.norm(v,axis=1)
    dirs=v/np.maximum(speed[:,None],1.e-12)
    changes=np.degrees(np.arccos((dirs[1:]*dirs[:-1]).sum(axis=1).clip(-1,1)))
    f=int(changes.argmax())
    pan=max(c['pan_deg_s'] for c in camera)
    if speed.min()<=.065 or changes.max()>=9. or pan>20.:
        errors.append('急ブレーキまたは急旋回')
    head_deg=np.degrees([atan2(p['axis'][1],p['axis'][0]) for p in poses])
    yaw=float(head_deg[:106].max()-head_deg[:106].min())
    near=extent('center_hit_m')[0]
    span=extent('visor_span')[1]
    if not 122<=near[1]<=151 or not .54<span[0]<.69 or yaw<25.:
        errors.append('見回しと寄り')
    full=next((p['frame'] for p in poses if p['frame']>420 and min(bounds(p))>=0.
               and max(bounds(p))<=1.),None)
    if full is None or 498-full<21:
        errors.append('火星全景の尺が不足')
    result=dict(verdict='FAIL' if errors else 'PASS',errors=errors,samples=q['samples'],
                hull_m=extent('hull_m')[0],window_m=extent('silica_m')[0],
                closest_m=near,largest_visor=span,neck_mm=extent('actuator_mm',109,243)[1],
                gesture_deg=yaw,head_deg_s=extent('head_deg_s')[1],max_pan_deg_s=pan,
                speed_min_m_s=float(speed.min()),turn_deg=[float(changes[f]),f+2],
                first_full_planet=full,frames_before_title=498-full if full else 0,disk=extent('disk',499,573),
                reflection_rays=[len(r['panel']) for r in q['reflections']])
    return result


def light_history(lines):
    """月面と機内の両レイヤーを別々に記録。3灯が消えたフレームを見逃さない。"""
    result={}
    sent=[]
    sampled=[]
    for line in lines:
        if m:=re.search(r'Number of lights sent to the device: (\d+)',line):
            sent.append(int(m[1]))
        if m:=re.search(r'Use light tree with (\d+) emitters?',line):
            sampled.append(int(m[1]))
        if line.startswith('FRAME_DONE'):
            m=re.search(r"'frame': (\d+), 'sha256': '([a-f0-9]{64})'",line)
            if not m:
                raise ValueError('撮影時刻なし')
            n=int(m[1])
            expected=[1] if n<156 else []
            if n>109:
                expected.append(11 if n<=175 else 12 if n<=193 else 14)
            if sent!=expected or sampled!=sent:
                raise ValueError(('光源の切り替わり',n,expected,sent,sampled))
            result[n]=(sent,m[2])
            sent=[]
            sampled=[]
    return result


def illuminate(folder):
    with folder.with_suffix('.log').open() as fp:
        history=light_history(fp)
    images=sorted(folder.glob('[0-9][0-9][0-9][0-9].png'))
    sections={}
    for p in images:
        rec=read(p.with_suffix('.json'))
        n=int(p.stem)
        lamps,sha=history[n]
        vessel=rec['hidden']['space']
        if n>109:
            jets=vessel['jets']
            if (jets['lights']!=3 or jets['lit']!=(n>=243) or
                    (n<=238 and vessel['excluded']<30)):
                raise ValueError(('背景装置、火口または光源の誤除外',n))
        if sha!=rec['sha256']:
            raise ValueError(('照明と画像の対応',n))
        key='+'.join(map(str,lamps))
        sections[key]=sections.get(key,0)+1
    return sections


def measure(folder):
    data=read(folder/'optical_path.json')
    camera=read(folder/'camera.json')['rows']
    r=validate(data,camera)
    if read(folder/'settings.json')['mode']!='inspect':
        r['light_tree']=illuminate(folder)
    if (folder/'motion_metrics.json').is_file():
        video=read(folder/'motion_metrics.json')
        rows=video['luma']
        if (video['frames']!=20*video['fps'] or video['unique']!=video['frames']
                or not video['pts_contiguous'] or video['max_white']>.012):
            raise ValueError('白飛び、重複または時間の誤り')
        diffs=[(abs(x['mean']-y['mean']),int(y['source'])) for x,y in zip(rows,rows[1:])]
        r['changes']={k:max((j,n) for j,n in diffs if lo<=n<=hi) for k,lo,hi in [
            ('reflection',107,163),('wing',280,301),('title',495,551)]}
        r['end']=rows[-1]
        if video['fps']==30 and (rows[-1]['black']<.999 or rows[-1]['mean']>.25):
            raise ValueError('最終暗転の確認')
    (folder/'trajectory.json').write_text(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False))
    print(r)
    if r['errors']:
        raise ValueError(r['errors'][:4])
    return r


if __name__=='__main__':
    measure(OUT/sys.argv[1])
