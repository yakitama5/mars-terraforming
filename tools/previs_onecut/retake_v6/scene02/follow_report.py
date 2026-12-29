"""離手をまたぐ肘の伸縮と支持・遊脚中の左足の軌跡を比較する。"""
from board import DEST,read
import numpy as np,sys,json


def report(take):
    out=DEST/take
    p=read(out/'follow.json')
    t=np.array(p['times'])-32
    trip={}
    for k in ['before','after']:
        path=1000*np.array(p[k])
        dy=np.diff(path[:,1])
        jig=np.linalg.norm(np.diff(path,2,axis=0),axis=1)
        lens=np.linalg.norm(np.diff(path,axis=0),axis=1)
        trip[k]=dict(y_step_mm=[float(dy[np.where(t==f)[0][0]]) for f in (690.5,690.625)],
                     max_second_mm=float(jig.max()),max_second_at=float(t[1:-1][jig.argmax()]),
                     max_step_mm=float(lens.max()),max_step_at=float(t[lens.argmax()]))
    if not (out/'grip.json').exists():
        print(trip)
        return
    a,b=[read(DEST/n/'grip.json')for n in ('cast02',take)]
    assert len(a)==len(b)==160
    data={}
    for key,seq in zip(('cast02',take),(a,b)):
        rows={r['frame']:r for r in seq}
        span=[r for r in seq if 687.5<=r['frame']<=689.875]
        forward=1000*np.array([r['elbow_local'][1]for r in span])
        flex=np.array([r['elbow_deg']for r in span if r['frame']>=688])
        sign=np.sign(np.diff(flex))
        series=np.array([r['elbow'] for r in span])*1000
        velocity=[r['grip_mps'] for r in seq if 684.25<=r['frame']<=688]
        left=np.array([r['foot']['L']for r in seq if 684.375<=r['frame']<=688])
        data[key]=dict(advance_before_max_mm=float(np.diff(forward[:forward.argmax()+1]).min()),
            forward_peak_frame=span[forward.argmax()]['frame'],stretch_peak_deg=float(flex.max()),
            stretch_peak_at=688+flex.argmax().item()/8,change_count=int((np.diff(sign)!=0).sum()),
            elbow_step_mm=float(np.linalg.norm(np.diff(series,axis=0),axis=1).min()),
            contact_count=sum(r['hits']for r in seq),thumb_overlap=sum(r['opposed']['tip_hits'] for r in seq),
            min_speed_increase=float(np.diff(velocity).min()),support_mm=float(1000*np.linalg.norm(left-left[0],axis=1).max()),
            forward_mm=[float(1000*rows[t]['elbow_local'][1]) for t in (687.875,688,688.125)],
            flex_deg=[rows[t]['elbow_deg'] for t in (688.375,688.875,689.375,689.875)])
    shift=max(1000*np.linalg.norm(np.subtract(q['grip'],r['grip']))for q,r in zip(a,b))
    print(json.dumps(dict(foot=trip,arm=data,shaft_shift_mm=shift),indent=1))
    (out/'qa').mkdir(exist_ok=True)
    (out/'qa/follow.json').write_text(json.dumps(dict(foot=trip,arm=data,shaft_shift_mm=shift),indent=2))


if __name__=='__main__':report(sys.argv[1])
