"""前腕と握りの方向差。手指の接触とは独立に、極端な手首の折れを検出する。"""
from math import atan2,degrees
import json
import sys
import numpy as np
from run import OUT


def deviation(elbow,wrist,center):
    a=np.subtract(wrist,elbow)
    b=np.subtract(center,wrist)
    if min(np.linalg.norm(a),np.linalg.norm(b))<1e-6:
        raise ValueError('手首の測定点が縮退')
    return degrees(atan2(float(np.linalg.norm(np.cross(a,b))),float(a@b)))


def inspect(trail,issues):
    rows={}
    if not np.array_equal([r['frame'] for r in trail],np.arange(617.75,718.5,.25)):
        raise ValueError('前腕検査の欠測')
    for row in trail:
        for i,p in enumerate(row['hunters']):
            for g in p['grips']:
                s=g['side']
                b=p['bones']
                angle=deviation(b[s+'_Forearm'],b[s+'_Hand'],g['center'])
                rows.setdefault('ABC'[i]+s,[]).append([angle,row['frame']])
    if set(rows)!={'AR','AL','BR','CL'} or any(len(b)!=403 for b in rows.values()):
        raise ValueError('握りの欠測')
    out={}
    for name,series in rows.items():
        peak=max(series)
        # 骨盤など他の関節の回転制限とは異なる。シルエット確認のための演出上の上限。
        if peak[0]>(30 if name=='CL' else 45) or not np.isfinite(series).all():
            issues.append(['手首の強い折れ',name,peak])
        out[name]=dict(min_deg_frame=min(series),max_deg_frame=peak,samples=len(series))
    return out


if __name__=='__main__':
    folder=OUT/sys.argv[1]
    rows=json.loads((folder/'camera.json').read_text())['rows']
    trail=sorted([r for r in rows if 'hunters' in r]+json.loads((folder/'subframes.json').read_text()),
                 key=lambda r:r['frame'])
    issues=[]
    result=inspect(trail,issues)
    print(result)
    (folder/'wrist.json').write_text(json.dumps(dict(wrists=result,errors=issues),indent=2,ensure_ascii=False))
    if issues:
        raise ValueError(issues)
