"""cast05の画角から、右腕の自己交差のどこまでが見えるか。"""
import json,sys,numpy as np
from pathlib import Path
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
rows=json.loads((out/'series.json').read_text())
geo=np.load(out/'mesh.npz')
rest=geo['rest']*1000
data=[]
for row in rows:
    for pair in row.get('sight',[]):
        depth=np.array(pair['depth'],float)
        uv=np.array(pair['screen'])
        exposed=np.nanmax(depth,axis=1)<.01
        in_frame=((uv>=0)&(uv<[854,480])).all(1).any()
        v=pair['v']
        kind=pair['kind']
        if kind=='other' and geo['skin'][v].max()>.1:kind='blend'
        data.append(dict(frame=row['frame'],kind=kind,depth=float(np.nanmax(depth,axis=1).min()),
            visible=bool(exposed.any() and in_frame),px=float(np.linalg.norm(uv[0]-uv[-1])),
            mm=pair['mm'],uv=uv.mean(0).tolist(),v=v,rest=rest[v].mean(0).tolist()))
(out/'depth.json').write_text(json.dumps(data))
report=[]
for start,end in [(624,655),(655.5,684.5),(685,690.99),(691,700.99),(701,705.25),(705.5,725)]:
    group=[r for r in rows if start<=r['frame']<=end]
    if not group:continue
    hits=[r for r in data if start<=r['frame']<=end]
    total=sum(r['total']for r in group)
    print(start,len(group),'arm',sum(len(r['arm_only']) for r in group),'all',total,'measured',len(hits))
    agg=dict(start=start,end=end,samples=len(group),total=total,measured=len(hits))
    for k in ['skin','blend','pelt','other']:
        q=[r for r in hits if r['kind']==k]
        if not q:continue
        vis=[r for r in q if r['visible']]
        agg[k]=dict(count=len(q),visible=len(vis),max_px=max(r['px']for r in q),max_mm=max(r['mm']for r in q),min_depth=min(r['depth']for r in q),visible_max_px=max((r['px']for r in vis),default=0))
        print(k,len(q),len(vis),np.round(list(agg[k].values())[2:],4))
    report.append(agg)
(out/'summary.json').write_text(json.dumps(report,indent=2))
