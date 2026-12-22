"""予定の着地フレームを使わず、変形後の足裏と土の実交差から滑りと荷重を再測定する。"""
import json
import sys
from itertools import groupby
import numpy as np
from run import OUT


def events(rows,i):
    # 4分の1コマ単位の接地を抽出。接地の開始と終了を横断する端部は区別する。
    for on,group in groupby(rows,lambda r:r['legs'][i]['ground_m']<=0):
        points=list(group)
        if not on:
            continue
        legs=[p['legs'][i] for p in points]
        center=np.array([p['center'] for p in legs])
        height=np.array([p['joint_world'][0][2] for p in legs])
        yield dict(leg=i,first=points[0]['frame'],last=points[-1]['frame'],
                   samples=len(legs),center_range_mm=float(np.linalg.norm(np.ptp(center[:,:2],axis=0))*1000),
                   support_dip_mm=float(1000*(height[0]-height.min())),
                   tilt_deg=max(p['tilt_deg'] for p in legs),
                   max_penetration_mm=-1000*min(p['ground_m'] for p in legs))


def measure(folder):
    samples=json.loads((folder/'limbs.json').read_text())
    data=[r for r in samples if r['frame']>=540]
    times=np.array([r['frame'] for r in data])
    if not np.all(np.diff(times)==.25):
        raise ValueError('接地検査の欠測')
    tracks=sorted([event for i in range(4) for event in events(data,i)],key=lambda r:r['first'])
    complete=[r for r in tracks if r['first']>times[0] and r['last']<times[-1]]
    ordered=all((b['leg']-a['leg'])%4==1 for a,b in zip(complete,complete[1:]))
    count=np.array([sum(c['ground_m']<=0 for c in r['legs']) for r in data])
    worst=max(tracks,key=lambda row:row['center_range_mm'])
    summary=dict(order_correct=ordered,complete_supports=len(complete),
                 contact_count=[int(count.min()),int(count.max())],
                 worst_slide=worst,max_tilt_deg=max(r['tilt_deg'] for r in tracks),
                 min_dip_mm=min(r['support_dip_mm'] for r in complete))
    passed=ordered and count.min()>=1 and worst['center_range_mm']<.044 and summary['max_tilt_deg']<=.28
    summary['verdict']='PASS' if passed else 'FAIL'
    (folder/'soil_contacts.json').write_text(json.dumps(dict(summary=summary,events=tracks),indent=2))
    print(summary)
    return passed


if __name__=='__main__':
    if not measure(OUT/sys.argv[1]):
        sys.exit(1)
