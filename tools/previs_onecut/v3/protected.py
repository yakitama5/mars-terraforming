"""Scene 2の追加演技が承認済みの画角・露出・接地・把持に及ぼす差を旧テイクと比較。"""
import sys
import json
from pathlib import Path

import numpy as np
from run import OUT


def compare(old,new):
    def both(name):
        return [json.loads((p/(name+'.json')).read_text()) for p in (old,new)]
    a,b=both('settings')
    same=[k for k in a['scripts'] if a['scripts'][k]==b['scripts'].get(k)]
    if not set(('fields.py','look.py','groom.py','grip.py','grip_skin.py','column_math.py')).issubset(same):
        raise ValueError('保護対象のスクリプトが変化')
    for k in ('source','sky','fps','shutter'):
        if a[k]!=b[k]:
            raise ValueError(k)
    movies=both('camera')
    rows=[v['rows'] for v in movies]
    frames=list(zip(*rows,strict=True))
    if not len(frames)==718:
        raise ValueError(len(frames))
    locked=('frame','source_frame','camera_world','position_m','lens_mm','focus_m','exposure_ev',
            'shutter_frames','fstop','view_transform','look')
    changes={key:[n for n,(p,q) in enumerate(frames,1) if p[key]!=q[key]] for key in locked}
    for k,f in changes.items():
        if f and (k not in ('camera_world','position_m','lens_mm') or min(f)<640 or max(f)>710):
            raise ValueError((k,f[:3]))
    a,b=both('end_state')
    for k in ('sun','world_values','world_colors','field_clock','field_rate','sky_gain','sky_rotation'):
        if a[k]!=b[k]:
            raise ValueError(k)
    src,dst=a['cloud_transforms'],b['cloud_transforms']
    if src.keys()!=dst.keys():
        raise ValueError('粉塵の発生時刻が変化')
    def mm(k):
        return float(1000*np.linalg.norm(np.subtract(src[k],dst[k])[:3,3]))
    dust=max((mm(k),k) for k in src)
    if dust[0]>.15:
        raise ValueError(dust)
    fingers=[]
    supports=[]
    for p,q in frames:
        if not p.get('hunters'):
            continue
        for u,v in zip(p['hunters'],q['hunters'],strict=True):
            if u['nearest_support']!=v['nearest_support']:
                raise ValueError('走者の着地時刻が変化')
            if abs(u['nearest_support']-p['frame'])<1.05:
                side=min(u['toe_markers'],key=lambda s:u['toe_markers'][s][2])
                delta=np.subtract(u['toe_markers'][side],v['toe_markers'][side])
                supports.append((float(1000*np.linalg.norm(delta[:2])),v['name'],p['frame']))
            for l,r in zip(u['grips'],v['grips'],strict=True):
                if any(l[k]!=r[k] for k in ('side','offset','roll')):
                    raise ValueError('握り位置の変化')
                fingers.append(float(max(abs(np.subtract(r['pads_mm'],l['pads_mm'])))))
    if max(supports)[0]>.1 or max(fingers)>.05:
        raise ValueError((max(supports),max(fingers)))
    report=dict(source=old.name,destination=new.name,changed_frames=changes,unchanged_script_hashes=same,
                clouds_at_exit=len(src),cloud_displacement_mm=dust,runner_anchor_delta_mm=max(supports),
                max_grip_pad_delta_mm=max(fingers),grips=len(fingers))
    # 480p試写で既に撮影済みだった部分についても、全PNGを突合する。
    if both('settings')[0]['mode']==both('settings')[1]['mode']:
        pairs=[]
        for original in sorted(old.glob('0???.png')):
            target=new/original.name
            if target.exists() and int(target.stem)<443:
                from encode import digest
                pairs.append((int(target.stem),digest(original)==digest(target)))
        report.update(early_comparisons=len(pairs),different_png=[f for f,ok in pairs if not ok])
    (new/'protected.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print({k:v for k,v in report.items() if k not in ('changed_frames','unchanged_script_hashes','different_png')})


if __name__=='__main__':
    compare(OUT/'s02p03',OUT/sys.argv[1])
