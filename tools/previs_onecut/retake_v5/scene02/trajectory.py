"""実キーを1/8コマ刻みで測る。終端だけはベジェの左右の実微分を直接照合。"""
from pathlib import Path
import json
import numpy as np
import camera_c1
from timing import source, END


def inspect(sc, handoff, terminal):
    controls=camera_c1.controls(sc.camera)
    expected=handoff['handles']['post']
    result=camera_c1.measured({name:controls[name] for name in expected['channels']},756,.125,30,terminal)
    # 直線区間側の未使用ハンドル型は復元時にFREEになる。実際の左右微分と
    # 露光中の全257時刻の評価値を、旧本番の原記録と直接比較する。
    assert result['rates']==expected['rates'] and not any(result['delta'].values())
    cache=Path(__file__).resolve().parents[2]/'assets/v4_retake_assets/scene02/final02/qa/handles.json'
    prior=json.loads(cache.read_text())
    for name,values in prior['output'].items():
        current=[float(controls[name].evaluate(t)) for t in prior['frames']]
        assert current==values,name
    rows=[]
    for i in range(370*8,(END+1)*8+1):
        n=i/8
        f=source(n)
        def series(name,k):
            return [controls[f'{name}[{j}]'].evaluate(f) for j in range(k)]
        p=series('location',3)
        q=series('rotation_quaternion',4)
        lens=series('lens',1)[0]
        rows.append(dict(frame=n,source=f,position=p,quaternion=q,lens=lens,
                         focus=series('dof.focus_distance',1)[0],stop=series('dof.aperture_fstop',1)[0]))
    for a,b in zip(rows,rows[1:]):
        a['speed']=float(240*np.linalg.norm(np.subtract(b['position'],a['position'])))
        a['angular_speed_deg_s']=float(240*np.degrees(4*np.arcsin(.5*np.linalg.norm(np.subtract(b['quaternion'],a['quaternion'])))))
    tripod=[r for r in rows if 535.75<=r['frame']<=545.25]
    assert all(not a['speed'] and not a['angular_speed_deg_s'] for a in tripod[:-1])
    return dict(terminal=result,tripod_samples=len(tripod),rows=rows)
