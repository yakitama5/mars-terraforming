"""示指根元の下縁を横切る断面の接線方向を、実際の三角形から測定。"""
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import json
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
results={}
for source in [base/'press06',out]:
    data=np.load(source/'points.npz')
    p=data['points']
    tree=BVHTree.FromPolygons(p.tolist(),data['faces'].tolist(),all_triangles=True)
    rows=[]
    for r in (5,10,15,20,25):
        n=Vector((.76,-.65,0)).normalized()
        tang=Vector((.65,.76,0)).normalized()
        dist=[]
        for z in np.arange(30.,69.,1.):
            pt=tang*r+Vector((0,0,z))+n*90
            hit,_,_,h=tree.ray_cast(pt,-n)
            dist.append(90-h)
        angle=np.degrees(np.arctan(np.diff(dist)))
        turns=np.diff(angle)
        rows.append(dict(r=r,profile=dist,p95=float(np.percentile(abs(turns),95)),maximum=float(abs(turns).max())))
    print(source.name,[(r['r'],round(r['p95'],2),round(r['maximum'],2))for r in rows])
    results[source.name]=rows
(out/'contour.json').write_text(json.dumps(results))
