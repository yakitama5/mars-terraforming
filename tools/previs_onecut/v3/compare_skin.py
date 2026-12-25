"""別のBlenderプロセスで復元した表面の動きと、撮影時の支持時刻を合わせる。"""
import json
import sys
import numpy as np
from run import OUT


def enforce(name,i,report):
    minimum,maximum=((8.,14.),(10.,15.),(10.,90.))[i]
    limits=dict(head_cm=(8,12),hip_cm=(8,12),pitch_deg=(minimum,maximum),
                pelvis_deg=(5,90),shoulder_deg=(5,90),grip_cm=(12,20) if i==0 else (1,150))
    for key,(lo,hi) in limits.items():
        small,large=report[key]
        if not lo<=small<=large<=hi:
            raise ValueError((name,key,small,large))
    if not report['counter'][1]<-.5:
        raise ValueError((name,'骨盤と胸郭の逆回転',report['counter']))


def check(take,probe):
    audit=json.loads((probe/'skin_check.json').read_text())
    acting=json.loads((take/'acting.json').read_text())
    if 'wrists' in acting:
        detail=audit['summary']['left_wrist']
        if (detail['samples']!=805 or any(detail['intersections'].values())
                or detail['angles_deg'][1]>30):
            raise ValueError('手首接合部が未検証または不合格')
        # 原画と1/8f再計測が同じ軌道か、両方に属する1/4fの403点すべてを照合する。
        from wrist_check import deviation
        rows=json.loads((take/'camera.json').read_text())['rows']
        track=[r for r in rows if r.get('hunters')]+json.loads((take/'subframes.json').read_text())
        values={r['frame']:r['angle_deg'] for r in json.loads((probe/'wrist_surface.json').read_text())['rows']}
        if len(values)!=805 or len(track)!=403:
            raise ValueError('撮影時と検証時の手首に欠測')
        for row in track:
            h=row['hunters'][2]
            b=h['bones']
            deg=deviation(b['L_Forearm'],b['L_Hand'],h['grips'][0]['center'])
            if abs(deg-values[row['frame']])>.01:
                raise ValueError(('手首が別テイク',row['frame']))
    if (acting['verdict']!='PASS' or audit['summary']['hits'] or
            audit['summary']['ivory_max_mm']>.1 or len(acting['hunters'])!=3):
        raise ValueError('骨・接地・表面の検査結果を確認')
    times=np.asarray([r['frame'] for r in audit['rows']])
    if not np.array_equal(times,np.arange(639.75,718.375,.125)):
        raise ValueError('表面に欠測')
    summary=[]
    for i,h in enumerate(acting['hunters']):
        samples=[s['hunters'][i] for s in audit['rows']]
        def span(item,key):
            seq=[s[key] if key!='grip_cm' else s[key]['LRL'[i]]
                 for t,s in zip(times,samples,strict=True) if item['first']<=t<item.get('next',item.get('last'))]
            return float(np.ptp(seq))
        report={}
        for k in ('hip_cm','head_cm','pitch_deg','grip_cm','pelvis_deg','shoulder_deg'):
            window=h['steps'] if k in ('hip_cm','head_cm') else h['cycles']
            vals=[span(x,k) for x in window]
            report[k]=[min(vals),max(vals)]
        rho=[]
        for stride in h['cycles']:
            band=[s for t,s in zip(times,samples,strict=True) if stride['first']<=t<stride['last']]
            pair=np.array([[s['shoulder_deg'],s['pelvis_deg']] for s in band])
            rho.append(float(np.corrcoef(pair.T)[0,1]))
        if not np.isfinite(rho).all():
            raise ValueError('回旋を復元できない')
        report['counter']=[min(rho),max(rho)]
        enforce(h['name'],i,report)
        print(h['name'],report)
        summary.append(report)
    (take/'skin_motion.json').write_text(json.dumps(dict(probe=probe.name,verdict='PASS',method=
        '皮膚の頂点群から骨盤・胸郭・頭の位置と向きを剛体近似で復元。槍は木部の両断面で測定。',
        global_stats=audit['summary'],stride_stats=summary),indent=2,ensure_ascii=False))


if __name__=='__main__':
    check(OUT/sys.argv[1],OUT/sys.argv[2])
