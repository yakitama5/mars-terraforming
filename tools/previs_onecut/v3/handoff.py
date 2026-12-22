"""前カットの最終原画を0として世界座標の速度と光学値を引き継ぐ。"""
import json
import numpy as np
from boundary import step
from run import HERE, OUT
from validate import verify
from encode import digest


def read(index):
    scene=f'scene{index:02d}'
    d=json.loads((HERE/scene/'review.json').read_text())
    verify(d)
    if index>1 and d.get('boundary')!='PASS':
        raise ValueError('前シーンの接続審査が未完了')
    root=OUT/d['master']
    state=json.loads((root/'handoff.json').read_text())
    if (state!=d['handoff'] or state['mp4_sha256']!=d['render']['sha256']
            or digest(root.with_suffix('.mp4'))!=state['mp4_sha256']):
        raise ValueError('引き渡し後に承認素材が変化')
    count=d['render']['frames']
    if digest(root/f'{count:04}.png')!=state['end_png_sha256']:
        raise ValueError('最終原画のハッシュ不一致')
    if index==2:
        run=state['running_exit']
        if (state['last_exposure']['verdict']!='PASS' or len(run['markers'])!=85 or
                run['sample_times']!=[717.75,718.,718.25]):
            raise ValueError('追走の引き渡しに欠測')
    return state,terminal(state,count)


def terminal(state,count):
    # ガードフレームを収録する場合も最終原画の時刻を採用。
    previous,final=([p for p in state['samples'] if p['frame']==f] for f in (count-1,count))
    if len(previous)!=1 or len(final)!=1:
        raise ValueError('終端の2原画を確認できない')
    a,b=previous[0],final[0]
    if any(p['fps']!=30 or p['shutter_frames']!=.5 for p in (a,b)):
        raise ValueError('時刻または露光が異なる')
    measured=step(a,b,1/30)
    for k,ref,limit in [('velocity_world_m_s','velocity_m_s',.003),
                        ('angular_velocity_world_rad_s','spin_rad_s',.00018)]:
        err=np.linalg.norm(np.subtract(b[k],measured[ref]))
        if not np.isfinite(err) or err>limit:
            raise ValueError((k,err))
    return dict(b,rates=measured)


def predict(base,n):
    """経過コマ数nに対し、微小回転を失わず世界角変位を左から掛ける。"""
    t=n/30
    m=np.array(base['camera_world'],dtype=float)
    m[:3,3]+=np.asarray(base['velocity_world_m_s'])*t
    x,y,z=np.asarray(base['angular_velocity_world_rad_s'])*t
    s=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    a=np.linalg.norm([x,y,z])
    rot=np.eye(3)+np.sinc(a/np.pi)*s+.5*np.sinc(a/(2*np.pi))**2*(s@s)
    m[:3,:3]=rot@m[:3,:3]
    out=dict(frame=n,camera_world=m.tolist(),position_m=m[:3,3].tolist())
    for prop,key in [('focus_m','focus_m_s'),('exposure_ev','ev_s'),('lens_mm','lens_mm_s')]:
        out[prop]=base[prop]+base['rates'][key]*t
    for k in ['sensor_mm','shutter_frames','fstop','view_transform','look','fps']:
        out[k]=base[k]
    return out


def incoming(base,rows):
    """境界の端点とシャッター中の急停止を区別する。"""
    times=(0.,.75,1.,1.25,2.,3.)
    if [r['frame'] for r in rows]!=list(times):
        raise ValueError('露光時刻に欠測')
    reference=base['rates']
    errors=[]
    comparisons=[]
    if max(np.linalg.norm(reference[k]) for k in ['velocity_m_s','spin_rad_s'])<1.e-7:
        errors.append('終端速度がゼロ')
    for row in rows:
        n=row['frame']
        expected=predict(base,n)
        delta=step(expected,row,1.)
        for k,limit in (('velocity_m_s',.00025),('spin_rad_s',.000015),('lens_mm_s',.0001),
                        ('focus_m_s',.001),('ev_s',.0001)):
            value=float(np.linalg.norm(delta[k]))
            if not np.isfinite(value) or value>limit:
                errors.append((n,k,value))
        for k in ['fps','shutter_frames','sensor_mm','fstop','look','view_transform']:
            if row[k]!=base[k]:
                errors.append((n,k,row[k]))
    for a,b in zip(rows,rows[1:]):
        speed=step(a,b,(b['frame']-a['frame'])/30)
        comparisons.append(dict(start=a['frame'],end=b['frame'],**speed))
        for k,limit in [('velocity_m_s',.003),('spin_rad_s',.00018)]:
            err=float(np.linalg.norm(np.subtract(speed[k],reference[k])))
            if not np.isfinite(err) or err>limit:
                errors.append([b['frame'],k,err])
    return dict(verdict='FAIL' if errors else 'PASS',errors=errors,reference=reference,
                samples=rows,rates=comparisons)
