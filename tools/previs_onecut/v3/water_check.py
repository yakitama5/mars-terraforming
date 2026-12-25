"""Blenderで実際に評価したメッシュの露光内変位と再開時の形状、輪郭の水密性を検査。"""
from pathlib import Path
import sys,json
import bpy
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from ocean import Water
from swell import seconds
from run import OUT
from render import digest


def check(sc):
    w=Water(sc)
    if w.mesh.validate(verbose=False):
        raise ValueError('不正な海面メッシュ')
    edges=np.empty(len(w.mesh.loops),'i')
    w.mesh.loops.foreach_get('edge_index',edges)
    counts=np.bincount(edges,minlength=len(w.mesh.edges))
    if (counts!=2).any():
        raise ValueError('水塊が閉じていない')
    def evaluate(f):
        sc.frame_set(int(f),subframe=f%1.)
        graph=bpy.context.evaluated_depsgraph_get()
        obj=w.obj.evaluated_get(graph)
        xyz=np.empty((len(obj.data.vertices),3),'f')
        obj.data.vertices.foreach_get('co',xyz.ravel())
        if not np.isfinite(xyz).all():
            raise ValueError('頂点の欠測')
        return xyz[:w.limit].reshape(w.wave.rest.shape)
    samples=[]
    prior=None
    for n in (420,326,419,420,421,451):
        f=n+718 if n<=420 else n-420
        w.update(n,f,True)
        p,v,foam,jac=w.wave.solve(seconds(n))
        center=evaluate(f)
        open_=evaluate(f-.25)
        close=evaluate(f+.25)
        near=w.wave.y<130.
        error=float(np.max(np.abs(center-p)))
        rate=float(np.quantile(np.abs(((close-open_)*60.-v)[near]),.999))
        if n==420:
            if prior is not None and not np.array_equal(prior,center):
                raise ValueError('再開後に変形が変化')
            prior=center
        if error>.00012 or rate>.006:
            raise ValueError(('評価後の位相・変形速度',n,error,rate))
        samples.append(dict(frame=n,error_m=error,speed_error_p999_m_s=rate,
                            minimum_jacobian=float(jac.min()),visible_profile=w.wave.profile(seconds(n))))
    return dict(vertices=len(w.mesh.vertices),faces=len(w.mesh.polygons),
            edges=len(counts),open_or_nonmanifold_edges=int(np.count_nonzero(counts!=2)),
            samples=samples,scripts={x:digest(HERE/x) for x in ('ocean.py','swell.py','materials.py')},
            verdict='PASS')


if __name__=='__main__':
    result=check(bpy.context.scene)
    (OUT/'water_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('OCEAN',result['verdict'],result['vertices'],max(s['speed_error_p999_m_s'] for s in result['samples']))
