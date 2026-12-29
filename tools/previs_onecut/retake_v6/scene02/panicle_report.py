"""全22,197辺と指定断面、カメラ揺れを引いた軸先投影を検査。"""
from board import read,DEST
import numpy as np,json
from bedding import EARTH,SCALE,BASE,support
from lodgings import relax


def run(name='oat09'):
    target=DEST/name
    out=DEST/'branch04' if name=='oat09' else target/'qa'
    out.mkdir(exist_ok=True)
    r=read(BASE/'branch02/root-3694-121.json')
    xyz=np.load(EARTH/'stem.npz')['xyz']*SCALE
    root=np.asarray(r['root'])
    az=r['azimuth']
    rest=support(xyz,root,az)
    ref={q['frame']:q for q in r['rows']}
    data=read(BASE/'branch04/measured.json')['rows']
    initial=read(BASE/'branch03/measured.json')['rows']
    early={x['frame']:x for x in initial}
    fixed=read(target/'frames/0543.json')['camera']
    def project(p,cam):
        m=np.asarray(cam['camera_world'])
        q=(p-m[:3,3])@m[:3,:3]
        return (q[:,:2]/-q[:,2:]*cam['lens_mm']*854/36*np.array([1,-1])+[427,240]).tolist()
    profiles=[]
    import bedding
    for m in data:
        t=m['frame']
        if t<542:continue
        args=xyz,root,az,ref[min(t,543)]['curve'],t,rest
        p=relax(*args)+root
        old=bedding.relax(*args)+root
        center=p[282:288].mean(0,keepdims=True)
        prior=old[282:288].mean(0,keepdims=True)
        profiles.append(dict(frame=t,anchor=project(center,fixed)[0],previous=project(prior,fixed)[0],
            tip_mm=m['tip_mm'],tip_before_mm=early.get(t,{}).get('tip_mm'),
            width_before_mm=float(np.linalg.norm(old[7754]-old[7758])*1000),width_mm=m['section_mm'],
            new_bounds=m['ear'],support_mm=m['supports_mm'],clearance_mm=m['ear_mm'],touching=m['contact_count']))
    summary=dict(rows=profiles,section=[7754,7758],n=len(data),hits=sum(m[k]for m in data for k in ('body_hits','grass_hits','hoof_hits')),
        peak=max((p for p in profiles if p['frame']>=543),key=lambda p:p['tip_mm'])['frame'],
        after=[min(p['width_mm']for p in profiles if p['frame']>=543),max(p['width_mm']for p in profiles if p['frame']>=543)])
    print(summary['hits'],summary['peak'],summary['after'])
    print([(r['frame'],round(r['anchor'][1],2))for r in profiles if r['frame']in (543,544,545)])
    assert not summary['hits'] and abs(544-summary['peak'])<=.25 and np.ptp(summary['after'])<.02
    (out/'kernels.json').write_text(json.dumps(summary,indent=1))


if __name__=='__main__':run()
