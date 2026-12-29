"""実行列に基づく海面、定規、筆記、段と塔腕の投影・速度。"""
from gesture04 import *
from pathlib import Path
def launch(take):
    guard=read(take/'launch_guard.json')
    stage=read(take/'stage.json')
    rows=guard['rows']
    f=np.array([r['frame']for r in rows])
    assert len(f)==257 and f[128]==636 and np.all(np.diff(f)==.125)
    survey={v['frame']:v for v in read(CACHE/'survey01/trace.json')['rows']}
    arrays=lambda k:np.asarray([r[k]for r in rows])
    speed=lambda v:np.gradient(v,axis=0)*240.
    cam=arrays('camera_world')
    for v,r in zip(cam,rows):
        assert np.array_equal(v,survey[r['frame']]['camera_world'])
    world=cam[:,:3,3]
    pad=arrays('pad_to_world')
    pos=np.linalg.solve(pad,cam)[:,:3,3]
    markers=[survey[t]['targets']for t in f]
    sections={k:np.array([r['parts'][k]['local'][0][3]for r in rows])for k in rows[0]['parts']if k.startswith('Section')}
    swing={k:np.array([math.degrees(math.atan2(r['parts'][k]['local'][1][0],r['parts'][k]['local'][0][0]))for r in rows])for k in rows[0]['parts']if k.startswith('Swing arm ')}
    def chart(v):return dict(zip('XYZ'[:v.shape[1]],v.T))
    def center(v):
        return dict(value=v[128].tolist(),centered=speed(v)[128].tolist(),before=((v[128]-v[127])*240).tolist(),
                    after=((v[129]-v[128])*240).tolist())
    select=lambda data,k:{label:v for label,v in data.items()if label.startswith(k)}
    current=lambda k:np.array([p[k]for p in markers])
    combined=[('metre',chart(pos)),('m/s',chart(speed(pos))),('m/s',chart(speed(world))),
              ('scale',dict(ratio=arrays('scale'))),('1/s',dict(ratio=speed(arrays('scale'))))]
    for key in ('joint','foot','top'):
        q=current(key)
        combined.extend([('px',{key+'_x':q[:,0],key+'_y':q[:,1]}),('px/s',chart(speed(q)))])
    for k in (1,2,3):
        v=select(sections,'Section '+str(k))
        combined.extend([('m',v),('m/s',{label:speed(x)for label,x in v.items()})])
    combined.extend([('deg',swing),('deg/s',{label:speed(x)for label,x in swing.items()})])
    plot(take/'qa/assembly.png','K636 後も同じ軸で姿勢を追跡　塔腕と殻は親座標、機体先端・基部・継ぎ目は撮影画面',f,combined,[629,630,632,636,639,642,645,649])
    horizons=[stage[str(i)]['channel']['horizon']for i in range(620,649)]
    assert all(r['columns']>=33 for r in horizons)
    hh=np.array([r['measured_y_px']for r in horizons])
    de=np.array([r['error_px']for r in horizons])
    plot(take/'qa/horizon.png','水平線の33列を実測　うち左右中央の軌跡と全列の最大誤差',np.arange(620,649),[
        ('px',dict(left=hh[:,0],middle=hh[:,16],right=hh[:,-1])),
        ('px/s',dict(left=np.gradient(hh[:,0])*30,middle=np.gradient(hh[:,16])*30,right=np.gradient(hh[:,-1])*30)),
        ('px',dict(error=de))],[630,636,639,645])
    report=dict(panel={k:center(v)for k,v in sections.items()},arms={k:center(v)for k,v in swing.items()},
        assembly=stage['636']['launch'],local=center(pos),world=center(world),scale=center(arrays('scale')),
        scale_tangent=guard['scale']['0']['left'],horizon_peak_px=float(de.max()),horizon_min_cols=hh.shape[1],
        pad_recovery_max_m=float(norm(pos-arrays('pad_position')).max()),point={k:center(current(k))for k in ('joint','foot','top')},
        projected_motion_m_s=span(norm(speed(pos)),f),paper=stage['511']['model']['keypoints'])
    dump(take/'qa/phase.json',report)
    print('ASSEMBLY',report['local'],report['horizon_peak_px'])
def writing(take):
    src=read(HAND/'tip.json')['rows']
    prev=HAND/'before_tilt/tip.json'
    before={v['frame']:v for v in read(prev)['rows']}if prev.exists()else {}
    f=np.array([v['frame']for v in src])
    mask=(270<=f)&(f<=307.5)
    vis=np.array([r['parts'][0]['visible']for r in src])
    graphite=np.array([r['parts'][1]['visible']for r in src])
    block=np.array([r['occlusion_mm']for r in src])
    assert not np.count_nonzero(block[:,[0,2]]) and min(vis)>0 and min(graphite)>0
    proj=np.array([r['projection']for r in src])
    speed=np.gradient(proj,axis=0)*240
    shift=proj[mask][-1]-proj[mask][0]
    q=(267<=f)&(f<=314)
    groups=dict(minimum=float(min(vis)),minimum_base=float(min(graphite)),ruler_max_mm=float(max(block[:,2])),body_max_mm=float(max(block[:,0])),
                count=len(f),stroke_delta=shift.tolist(),stroke_distance_px=float(norm(shift)),v=span(norm(speed[mask]),f[mask]))
    if before:
        groups['legacy_rule_occluded']=[t for t,r in before.items()if r['occlusion_mm'][2]>0]
        legacy=np.array([before[t]['parts'][0]['visible']for t in f[q]])
        plot(take/'qa/lead_sight.png','本編カメラから見える芯先の頂点数と座標　定規の縁をよける調整前後',f[q],[
            ('vertices',dict(initial=legacy,after=vis[q])),('vertices',dict(graphite=graphite[q])),
            ('px',dict(x=proj[q,0],y=proj[q,1])),('px/s',dict(x=speed[q,0],y=speed[q,1]))],[269,270,275,302.5,307.5,312.5])
    dump(take/'qa/lead_sight.json',groups)
    print('LEAD',groups['stroke_delta'],groups['stroke_distance_px'])
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    (take/'qa').mkdir(exist_ok=True)
    launch(take)
    writing(take)
