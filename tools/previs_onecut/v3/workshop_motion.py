"""室内原画と発射場で縮尺が変わる間の、カメラからの実際の見え方を追う。"""
import json
import math
import sys
import numpy as np
from release import read,workshop_checks
from encode import OUT,digest


def visual(r,p):
    """世界位置を横1280の画面位置へ。カメラのシフトは既に姿勢に含まれる。"""
    m=np.asarray(r['camera_world'])
    d=m[:3,:3].T@(p-m[:3,3])
    if d[2]>=0:
        raise ValueError(r['frame'])
    k=-1280.*r['lens_mm']/r['sensor_mm']/d[2]
    return np.array([640.+k*d[0],360.-k*d[1]])


def rotation(q):
    w,x,y,z=q
    return np.array([[1-2*y*y-2*z*z,2*x*y-2*w*z,2*x*z+2*w*y],
                     [2*x*y+2*w*z,1-2*x*x-2*z*z,2*y*z-2*w*x],
                     [2*x*z-2*w*y,2*y*z+2*w*x,1-2*x*x-2*y*y]])


def framing(rows):
    """光帯が灯具に隠れた稿と、海中に小道具が透けた稿を再開対象から外す。"""
    gaps=[]
    desk=[]
    focus=None
    for item in rows:
        n=item['frame']
        visible=item['hidden']
        if 105<=n<=170:
            m=visible['framing']
            delta=(m['moon'][0]-m['shade_right'])*1280
            if not np.isfinite(delta) or abs(delta-m['gap_px'])>.01 or delta<=0:
                raise ValueError(('シェードと反射光が重なる',n))
            gaps.append([round(delta,3),n])
            if n==115:
                focus=m
        if 511<=n<634:
            if tuple(visible['room'])!=(True,False,False,False):
                raise ValueError(('組立中の室内物',n))
            desk.append(n)
    if not gaps or not desk or not focus:
        raise ValueError('室内と組立の撮影照合が必要')
    return dict(gap_px_frame=min(gaps),moon_at115=focus['moon'],removed_props=len(desk))


def offshore(rows,mode):
    all_frames=[r for r in rows if r['frame']>=620]
    required=set(range(621,649,2) if mode=='preview' else range(620,649))
    if not required.issubset({r['frame'] for r in all_frames}):
        raise ValueError('水平線の検査に欠測')
    error=[]
    for row in all_frames:
        n=row['frame']
        h=row['hidden']['channel']['horizon']
        theory=np.array(h['theory_y_px'])
        edge=np.array(h['measured_y_px'])
        peak=float(np.max(abs(theory-edge)))
        if (edge.shape!=(33,) or theory.shape!=(33,) or not np.isfinite(peak) or peak>.3
                or abs(peak-h['error_px'])>.00011 or h['columns']!=33):
            raise ValueError(('水平線と遠海の投影誤差',n))
        error.append([peak,n])
    return dict(frames=len(error),columns=33,max_error_px_frame=max(error))


def evaluate(folder):
    arm=read(folder/'tools.json')['contacts']
    water=read(folder/'water_entry.json')
    joints=read(folder/'joints.json')
    workshop_checks(arm,water,joints)
    end=read(folder/'end_state.json')
    cape=end['cape']
    pivot=np.asarray(cape['origin'])
    orientation=rotation(cape['orientation'])
    camera=read(folder/'camera.json')['rows']
    config=read(folder/'settings.json')
    frames=sorted(folder.glob('[0-9][0-9][0-9][0-9].json'))
    info=[read(f) for f in frames]
    if config['mode']!='keys':
        stride=2 if config['mode']=='preview' else 1
        if [row['frame'] for row in info]!=list(range(1,len(camera)+1,stride)):
            raise ValueError('撮影の欠測')
    rows=[]
    checks=[]
    for item in info:
        n=item['frame']
        if n<511:
            continue
        manifest=item['hidden']['launch']
        pose=camera[n-1]
        a=math.radians(manifest['degrees'])
        forward=orientation@np.array([0.,math.cos(a),math.sin(a)])
        base=pivot+np.array([0.,0.,.154*(1.-a/(math.pi*.5))*manifest['scale']])
        lower=visual(pose,base)
        upper=visual(pose,base+forward*110.54*manifest['scale'])
        row=dict(frame=n,angle=manifest['degrees'],base=lower.round(4).tolist(),
                 tip=upper.round(4).tolist(),length=float(np.linalg.norm(lower-upper)))
        if n>=666:
            v=manifest['verified']
            if (v['frame']!=n or v['driven_offset_mm']>.01 or v['gap_mm']>.1 or
                    (n>=683 and v['sockets']['tested']!=len(cape['moored_local']))):
                raise ValueError(('実機接続違反',n,v))
            checks.append(v)
        rows.append(row)
    if not checks:
        raise ValueError('結合後の撮影照合が必要')
    if config['mode']=='keys':
        spans=None
    else:
        x=np.array([[*r['tip'],*r['base']] for r in rows])
        vel=np.diff(x,axis=0)/stride
        acc=np.linalg.norm(np.diff(vel,axis=0),axis=1)
        spans=dict(peak_px_frame=float(np.linalg.norm(vel,axis=1).max()),
                   peak_change_px_frame2=float(acc.max()),peak_change_frame=rows[int(acc.argmax())+1]['frame'])
    if min(r['tip'][1] for r in rows)<0 or max(r['base'][1] for r in rows)>=720:
        raise ValueError('機体のフレームアウト')
    data=dict(source=config['mode'],input_hash=digest(folder/'settings.json'),camera_motion=spans,
              room=framing(info),
              min_tip_margin=float(min(r['tip'][1] for r in rows)),
              min_bottom_margin=float(720.-max(r['base'][1] for r in rows)),
              assembly_checked=len(checks),first=checks[0],last=checks[-1],
              max_origin_mm=max(v['driven_offset_mm'] for v in checks),
              max_join_mm=max(v['gap_mm'] for v in checks),paper_registration_px=joints['projection_px'])
    if 'ocean_edge.py' in config['scripts']:
        data['horizon']=offshore(info,config['mode'])
    print(data)
    (folder/'projection.json').write_text(json.dumps(dict(**data,sequence=rows),ensure_ascii=False,indent=2))
    return data


if __name__=='__main__':
    evaluate(OUT/sys.argv[1])
