"""追走の最終露光を、Scene 3冒頭の再構成と独立検査に使う。"""
import json
import numpy as np


def markers(shot, limbs):
    if shot['frame']!=limbs['frame'] or limbs['action']['intersections']:
        raise ValueError(shot['frame'])
    points={'mammoth.'+key:value['xyz'] for key,value in limbs['action']['skin'].items()}
    for name,leg in zip(('LH','LF','RH','RF'),limbs['legs'],strict=True):
        points['mammoth.'+name+'.sole']=leg['center']
        for i,loc in enumerate(leg['joint_world']):
            points[f'mammoth.{name}.joint_{i}']=loc
    for hunter in shot['hunters']:
        actor=hunter['name']+'.'
        points.update({actor+k:v for k,v in hunter['bones'].items()})
        for k in ('spear_butt','spear_tip'):
            points[actor+k]=hunter[k]
        for grip in hunter['grips']:
            points[actor+'grip_'+grip['side']]=grip['center']
    return points


def measure(a,b,c,dt):
    if a.keys()!=b.keys() or b.keys()!=c.keys() or not a or dt<=0:
        raise ValueError('時刻間で追跡点が一致しない')
    result={}
    for k in a:
        x=np.array((a[k],b[k],c[k]),dtype=float)
        if x.shape!=(3,3) or not np.isfinite(x).all():
            raise ValueError(k)
        result[k]=dict(position_m=x[1].tolist(),velocity_m_s=((x[2]-x[0])/(2*dt)).tolist(),
                       open_m=x[0].tolist(),close_m=x[2].tolist())
    return result


def extract(folder):
    def read(stem):
        return json.loads((folder/(stem+'.json')).read_text())
    actors=read('camera')['rows']
    if actors[-1]['frame']!=718 or actors[-1]['shutter_frames']!=.5 or len(actors)!=718:
        raise ValueError('走行の終端が異なる')
    poses={v['frame']:v for v in actors[-2:]+read('subframes')[-3:]}
    limbs={r['frame']:r for r in read('limbs')[-6:]}
    times=(717.75,718.,718.25)
    data=[markers(poses[t],limbs[t]) for t in times]
    points=measure(*data,dt=.25/30)
    previous=markers(poses[717],limbs[717])
    for name,values in points.items():
        values['frame_velocity_m_s']=(30*np.subtract(values['position_m'],previous[name])).tolist()
    if len([p for p in points if '.grip_' in p])!=4:
        raise ValueError('槍の握り位置に欠測')
    return dict(sample_times=list(times),markers=points,
        method='ワールド座標。velocityは1/4コマ前後の中心差分、frame_velocityはF0717からF0718の速度。足底は変形後の支持面中心。槍と4か所の握りは撮影時の評価位置。',
        steps=[dict(phase=leg['phase'],support=leg['support']) for leg in limbs[718]['legs']],
        action_deg=limbs[718]['action']['rotations'])
