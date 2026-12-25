"""原画・露光前後の骨と接地、画面内の動線を集計する。Blender付属Python用。"""
from pathlib import Path
import sys
import json

import numpy as np
from column_math import DUTY

from run import HERE,OUT
sys.path.insert(0,str(HERE.parent))
from v4.s02_timing import motion_frame


def project(row,points):
    view=np.linalg.inv(row['camera_world'])
    uvw=np.asarray(points)@view[:3,:3].T+view[:3,3]
    half=row['lens_mm']/row['sensor_mm']
    uv=.5+uvw[:,:2]/uvw[:,2:]*[-half,half*16/9]
    return bool(np.all((uvw[:,2]<0)&((uv>=0)&(uv<=1)).all(axis=1)))


def range_mm(xyz):
    return float(np.linalg.norm(np.ptp(xyz[:,:2],axis=0))*1000)


def hooftrack(rows):
    # v4.s02_mammoth_motion.gait_phase と同じ時刻。原画列にある脚ボーンと照合する。
    m=np.asarray([motion_frame(r['source_frame']) for r in rows])
    u=np.clip((m-331)/9,0,1)
    phase=m+.24*(9*(u**3-.5*u**4)+np.maximum(0,m-340))
    result={}
    count=np.zeros(len(phase),int)
    for i,key in enumerate(['1_Left','0_Left','1_Right','0_Right']):
        name='tripo::'+key+'_Limb_2'
        feet=np.array([r['animal'][name] for r in rows])
        t=(phase-322-(i-3)*7.5)/30
        count+=(t%1<=DUTY[i])
        batches=[]
        for cycle in range(int(np.floor(t.min())),int(np.ceil(t.max()))):
            central=(t>cycle+.04)&(t<cycle+DUTY[i]-.04)
            whole=(t>=cycle)&(t<=cycle+DUTY[i])
            if not np.any(central):
                continue
            ix=np.flatnonzero(whole)
            batches.append(dict(start=rows[ix[0]]['frame'],end=rows[ix[-1]]['frame'],
                full_xy_mm=range_mm(feet[whole]),core_xy_mm=range_mm(feet[central]),
                core_z_mm=float(1000*np.ptp(feet[central,2]))))
        result[name]=batches
    return dict(legs=result,phase_min=int(count.min()),phase_max=int(count.max()),
                max_core_mm=max(b['core_xy_mm'] for group in result.values() for b in group),
                max_full_mm=max(b['full_xy_mm'] for group in result.values() for b in group))


def analyze(folder):
    d=json.loads((folder/'camera.json').read_text())
    rows=d['rows']
    trail=sorted([r for r in rows if 'hunters' in r]+json.loads((folder/'subframes.json').read_text()),key=lambda r:r['frame'])
    hunters=[]
    for j in range(3):
        people=[r['hunters'][j] for r in trail]
        soles=[]
        for p,r in zip(people,trail):
            f=p['nearest_support']
            if f!=r['frame']:
                continue
            side=min(p['toe_markers'],key=lambda s:p['toe_markers'][s][2])
            fixed=np.array([a['toe_markers'][side] for a,b in zip(people,trail) if abs(b['frame']-f)<=1])
            soles.append(dict(frame=f,side=side,xy_mm=range_mm(fixed)))
        torso=np.array([p['bones']['Pelvis'] for p in people])
        exits=[r['frame'] for p,r in zip(people,trail) if r['frame']>=665 and not project(r,list(p['bones'].values()))]
        prop_exits=[r['frame'] for p,r in zip(people,trail) if r['frame']>=665 and 'spear_tip' in p and
                    not project(r,[p['spear_tip'],p['spear_butt']])]
        hunters.append(dict(name=p['name'],stance=soles,peak_slide_mm=max(a['xy_mm'] for a in soles),
            pads_max_mm=np.max([p['pads_index_to_pinky_mm'] for p in people],axis=0).tolist(),
            gait_steps_s=float(30/np.mean(np.diff([a['frame'] for a in soles]))),
            pelvis_z_range_m=float(np.ptp(torso[:,2])),mean_xy_speed_m_s=float(120*np.linalg.norm(np.diff(torso[:,:2],axis=0),axis=1).mean()),
            projected_exits_after_665=exits,prop_exits_after_665=prop_exits))
    coat=[r['coat'] for r in rows if r['frame']>=550]
    report=dict(source=folder.name,shutters=sorted(set(r['shutter_frames'] for r in rows)),
                peak_pan=max((r['pan_deg_s'],r['frame']) for r in rows if 'pan_deg_s' in r),
                peak_ground_pan=max((r['pan_deg_s'],r['frame']) for r in rows if r['frame']>=350),
                inertia_ranges={k:[min(r[k] for r in coat),max(r[k] for r in coat)] for k in coat[0] if k.startswith('Inertial')},
                measurements={k:d[k] for k in ('grip_tests','shaft_tests','wrist_mm','wrist_angle_deg','axial_mm','min_samples','hits','min_staff_ground_m','min_sole_ground_m','max_grip_gap_mm')},
                hunters=hunters,mammoth=hooftrack([r for r in rows if r['frame']>=553]))
    (folder/'contacts.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(report['measurements'],report['peak_ground_pan'],report['mammoth']['max_core_mm'],report['mammoth']['max_full_mm'])
    print([(h['name'],h['gait_steps_s'],h['peak_slide_mm'],len(h['projected_exits_after_665'])) for h in hunters])


if __name__=='__main__':
    analyze(OUT/sys.argv[1])
