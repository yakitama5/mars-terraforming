"""3Dの振幅に加え、本編カメラでどれほど槍が動いて見えるかを撮影レート別に調べる。"""
import json
from math import degrees, atan2
import sys

import numpy as np

from exposure_track import markers
from run import OUT


def measure(rows, actor, index, fps):
    # フレーミングとパースを含める。胴体に対する握りの投影と、画面水平に対するシャフトの傾き。
    samples=[]
    for row in rows:
        f=row['frame']
        if f<658 or f>718 or (f-1)%(30/fps):
            continue
        p=markers(row,index)
        shaft=p['tip']-p['butt']
        h=p['grip_'+'LRL'[index]]-p['pelvis']
        samples.append(dict(frame=f,degree=degrees(atan2(-shaft[1],abs(shaft[0]))),
            hand_x_px=float(h[0]),hand_y_px=float(h[1]),tip_y_px=float((p['tip']-p['pelvis'])[1]),
            head_y_px=float((p['head']-p['pelvis'])[1]),shaft_px=float(np.linalg.norm(shaft))))
    if len(samples)!={15:30,30:61}[fps]:
        raise ValueError((actor['name'],fps,len(samples)))
    cycles=[]
    for c in actor['cycles']:
        if c['first']<658:
            continue
        group=[s for s in samples if c['first']<=s['frame']<c['last']]
        if len(group)<4:
            raise ValueError(c)
        spans={k:float(np.ptp([r[k] for r in group])) for k in samples[0] if k!='frame'}
        cycles.append(dict(first=c['first'],last=c['last'],foot=c['foot'],count=len(group),spans=spans))
    if not cycles:
        raise ValueError('追走全景で周期を確認できない')
    bounds={key:[min(v),max(v)] for key in cycles[0]['spans']
            if (v:=[g['spans'][key] for g in cycles])}
    return dict(actor=actor['name'],fps=fps,range_by_cycle=bounds,cycles=cycles,samples=samples)


def report(folder):
    data=json.loads((folder/'camera.json').read_text())['rows']
    acting=json.loads((folder/'acting.json').read_text())
    if acting['verdict']!='PASS':
        raise ValueError('姿勢検査が未合格')
    stats=[measure(data,actor,i,fps) for fps in (30,15) for i,actor in enumerate(acting['hunters'])]
    for r in stats:
        print(r['actor'],r['fps'],{k:[round(x,1) for x in span]
            for k,span in r['range_by_cycle'].items() if k in ('degree','hand_x_px','tip_y_px')})
    out=dict(method='F0658〜0718の撮影カメラに投影。1280×720換算。仰角は画面水平から、槍先と手は骨盤に対する相対量。すべて投影位置から求めた値で、ボケと遮蔽は原画で別に確認。3Dの角度制限の合否はacting.jsonを参照。',
             results=stats)
    (folder/'screen_acting.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))


if __name__=='__main__':
    report(OUT/sys.argv[1])
