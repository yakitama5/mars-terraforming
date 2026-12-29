"""非隣接面の交差線の端点とスクリーン上の長さ。頂点の並びだけでUV境界を決めない。"""
from pathlib import Path
import numpy as np
import sys,json
out=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'/sys.argv[-1]

def intersect(a,b):
    hits=[]
    for j in range(3):
        origin=a[j]
        ray=a[j-1]-origin
        basis=np.column_stack((b[1]-b[0],b[2]-b[0],-ray))
        if abs(np.linalg.det(basis))<1e-10:continue
        u,v,t=np.linalg.solve(basis,origin-b[0])
        if min(u,v,t)>=-1e-7 and u+v<=1+1e-7 and t<=1+1e-7:
            hits.append((j,t))
    return hits

def report(data):
    rows=[]
    for sample in data:
        for item in sample['pairs']:
            a,b=np.array(item['pts']).reshape(2,3,3)
            u,v=np.array(item['xy']).reshape(2,3,2)
            pairs=[]
            for first,second,uv in ((a,b,u),(b,a,v)):
                for j,t in intersect(first,second):
                    pairs.append(np.r_[first[j]*(1-t)+first[j-1]*t,uv[j]*(1-t)+uv[j-1]*t])
            rest=np.array(item['rest']).reshape(2,3,3)
            nearest=np.linalg.norm(rest[0][:,None]-rest[1],axis=2).min()
            if pairs:
                delta=np.subtract(pairs[0],pairs[-1])
                row=dict(frame=sample['frame'],vertices=item['v'],rest_gap_mm=float(nearest),ends=np.asarray(pairs).tolist(),
                         length_mm=float(np.linalg.norm(delta[:3])),span_px=float(np.linalg.norm(delta[3:])))
                rows.append(row)
    return rows
r=json.loads((out/'series.json').read_text())
results=report(r)
(out/'segments.json').write_text(json.dumps(results))
print(sum(bool(i['world'])for i in r),sum(bool(i['local'])for i in r),len(results))
if results:
    for name in ('rest_gap_mm','length_mm','span_px'):
        print(name,np.percentile([i[name]for i in results],[0,50,100]))
    print('vertices',set(tuple(i['vertices'])for i in results))
