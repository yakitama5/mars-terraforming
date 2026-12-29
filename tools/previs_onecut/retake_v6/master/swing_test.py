"""投げ手の肘の切り返しを撮影時の位置で検算する。速度は標本間の平均値。"""
from timeline import *
from elbow_range import extension
import numpy as np

def audit(name):
    folder=OUT/'scene02'/name
    data=folder/'grip.json'
    records=read(data)
    seq=[r for r in records if 687.5<=r['frame']<=691]
    frames=np.array([r['frame']for r in seq])
    assert np.array_equal(frames,np.arange(687.5,691.125,.125))
    t=(frames-688)/30
    out=extension(t,*[[r[key]for r in seq]for key in ['shoulder','elbow','hand']])
    err=np.max(np.abs(np.array(out['angles_deg'])-[r['elbow_deg']for r in seq]))
    assert err<.05
    times=out['refold']['times_s']
    witness=[round(688+30*j,5)for j in times]
    v=max(r['hand_mps']for r in seq)
    release=next(r for r in seq if r['frame']==688)
    summary=dict(name=name,source=sha(data),model=sha(HERE/'elbow_range.py'),frames=frames.tolist(),
        refold_frames=witness,hand_ahead_mm=-release['lead_mm'],max_hand_mps=v,angle_error_deg=err,
        hand_speed_mps=[r['hand_mps']for r in seq],**out)
    dump(folder/'swing.json',summary)
    print(name,'refold',round(out['refold']['deg'],4),witness,
          'peak',round(out['max_speed']['deg_per_s'],1),'hand',round(v,2),'lead',round(summary['hand_ahead_mm'],2))

if __name__=='__main__':
    for n in sys.argv[1:]:audit(n)
