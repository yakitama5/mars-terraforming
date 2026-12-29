"""右腕の既存形状と補正後の両方で近傍の皮膚による遮蔽を検査する。"""
import sys
from pathlib import Path
import json,numpy as np
from mathutils import Quaternion,Vector
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
camera={r['frame']:r for r in json.loads((base/'cast05/trajectory.json').read_text())['rows']}
def identity(x):return np.ascontiguousarray(x).view('V12').ravel()
mesh=np.load(out/'mesh.npz')
indices=mesh['indices']
rest=mesh['rest'][indices]
faces=mesh['all_faces']
poly=np.searchsorted(indices,faces[np.isin(faces,indices).all(1)]).tolist()
rows=[]
for src in (base/'crook01',base/'crook05'):
    old=np.load(src/'mesh.npz')
    k,first=np.unique(identity(old['rest'][old['indices']]),return_index=True)
    order=first[np.searchsorted(k,identity(rest))]
    for fn in sorted(src.glob('0*.npz')):
        if not (out/fn.name).exists():continue
        t=int(fn.stem)/8
        r=camera[t]
        x=np.load(fn)
        y=np.load(out/fn.name)
        a=x['pts'][order]
        b=y['pts']
        mat=x['matrix']
        inv=np.linalg.inv(mat)
        eye=(inv[:3,:3]@r['position']+inv[:3,3])*1000.
        def project(pts):
            xyz=(pts@np.transpose(mat[:3,:3]))*.001+mat[:3,3]
            val=(xyz-r['position'])@np.array(Quaternion(r['quaternion']).to_matrix())
            return val[:,:2]/-val[:,2:]*(854*r['lens']/36)*[1,-1]+[427.,240.]
        screen=project(a)
        diff=np.linalg.norm(screen-project(b),axis=1)
        # 同じ頂点を通るレイの丸めを避け、カメラ側に厚みがある場合だけ隠れているとみなす。
        def visible(p,j):
            q=Vector(p[j])
            d=Vector(p[j]-eye).normalized()
            return tree.ray_cast(q-1600*d,d,1599.97)[0] is None
        trees=[BVHTree.FromPolygons(p.tolist(),poly,all_triangles=True)for p in [a,b]]
        record=dict(frame=t)
        for name,sel in [('elbow',(abs(rest[:,0])<.045)&(rest[:,2]<.706)),('cloth',rest[:,0]<-.045),('chest',rest[:,0]>.045)]:
            changed=np.flatnonzero(sel&(diff>.01))
            for j in changed[diff[changed].argsort()[::-1]]:
                for tree,p in zip(trees,[a,b]):
                    if visible(p,j):
                        record[name]=dict(delta=float(diff[j]),screen=screen[j].tolist(),rest=(1000*rest[j]).tolist())
                        break
                if name in record:break
        rows.append(record)
(out/'visible.json').write_text(json.dumps(rows))
for name in ('elbow','cloth','chest'):
    candidates=[r for r in rows if name in r]
    if candidates:
        r=max(candidates,key=lambda x:x[name]['delta'])
        print(name,len(candidates),r['frame'],r[name])
