"""同じカメラで3次元の植え替え前後を比較する。現像と暗線補間はかけない。"""
from timeline import *
from clear_sky import recover
import numpy as np


def prove(name):
    root=OUT/'scene02'
    out=root/name
    control=root/'sky_line/smoke/transplant.json'
    check=read(control)
    assert len(set(check['ids']))==len(check['gap'])==174
    limits=np.array([min(check['gap']),max(check['gap'])])*1000
    assert -16<limits[0]<limits[1]<-12
    # 非表示で採取した旧検査は、時刻に依存しない根の座標だけを使う。
    visible=root/'sky_line/visibility.json'
    rows=read(visible)
    assert rows and all(r['error']==0 and r['1']['others']==r['541']['others'] for r in rows)
    assert all(r['pressure']==0 for r in rows if r['t']<=541)
    validated=root/'sky_line/smoke/evaluated.json'
    plants=read(validated)
    assert len(plants)==506 and not any(r['ear'] or r['wire'] for r in plants)
    assert not any(r['pressure'] for r in plants if r['frame']<=541)
    results=[]
    for f in [371,372,421,451,498,536,541,542,543,544,545,600]:
        a,b=[folder/f'frames/{f:04}.png' for folder in (root/('lens12' if f==600 else 'lens03'),out)]
        x,y=[read(p.with_suffix('.json'))for p in (a,b)]
        assert [sha(a),sha(b)]==[x['sha256'],y['sha256']]
        assert x['actual_frame']==y['actual_frame']
        error={k:np.abs(np.subtract(x['camera'][k],y['camera'][k])).max() for k in
               ('camera_world','shift','focus_m','lens_mm','exposure_ev','shutter_frames')}
        assert max(error.values())<.00005,(f,error)
        before,after=get(a),get(b)
        prior_boxes,new_boxes=recover(before,f)[1],recover(after,f)[1]
        if f in (371,372,600):assert prior_boxes and not new_boxes,(f,new_boxes)
        diff=cv2.absdiff(before,after)
        results.append(dict(f=f,before=a,after=b,old=x['sha256'],new=y['sha256'],camera=error,
            prior_boxes=prior_boxes,new_boxes=new_boxes,mae=diff.mean(),
            changed=int(np.sum(np.max(diff,axis=2)>6))))
    steps=read(out/'steps.json')
    assert steps['samples']==1237 and steps['vertical_error_mm']<.002
    contact=next(r for r in rows if r['t']==541)
    dump(out/'planting.json',dict(test=sha(Path(__file__)),geometry=sha(control),
        leaf_count=len(check['ids']),root_mm=limits.tolist(),visibility=sha(visible),
        contact=contact['541'],tested_times=[r['t'] for r in rows],
        wind_samples=len(plants),active_vertices=sha(validated),
        vertical=steps,results=results))
    print('PLANTED',name,len(results),limits,[r['f'] for r in results if r['new_boxes']])


if __name__=='__main__':prove(sys.argv[1])
