"""実メッシュに対して5節の屈曲方位を探索。各候補の主穂の投影位置を保存する。"""
import sys,json,math
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from flex import SCALE,profile,delta
import numpy as np
from mathutils.bvhtree import BVHTree


def tree(p,faces):
    return BVHTree.FromPolygons(p.tolist(),faces,all_triangles=True)


def ease(x):
    t=max(0,min(1,x))
    return t**3*(10+t*(6*t-15))


def fit(dst,azimuth):
    stem=np.load(dst/'stem.npz')
    p=stem['xyz']*SCALE
    faces=stem['faces'].tolist()
    root=stem['root']
    axis_id=47*6
    # 圧力は地表4層と同じ時計。Bézierではなく補間後も接地側へ戻らない片方向。
    amount=0.
    deflect={0.:np.zeros_like(p)}
    rows=[]
    for tick in range(536*8,543*8+1):
        t=tick/8
        f=np.load(dst/f'{tick}.npz')
        surface=tree(f['xyz'],f['faces'].tolist()) if len(f['xyz']) else None
        wind=np.zeros_like(p)
        wind[:,:2]=(p[:,2:]/(.62*SCALE[2]))**2*f['wind']*SCALE[:2]*(1-ease(t-541))
        def mesh(u):
            if u not in deflect:deflect[u]=delta(p,azimuth,u)
            return p+wind+deflect[u]
        def hits(u):
            if surface is None or p[:,2].max()<f['xyz'][:,2].min():return 0
            return len(surface.overlap(tree(mesh(u),faces)))
        prev=amount
        before=hits(amount)
        count=before
        while count and amount<90.:
            amount=min(90.,amount+2.)
            count=hits(amount)
        pressure=.55*ease(2*(t-541))+.45*ease(2*(t-541.5))
        actual=amount+(90.-amount)*pressure
        if actual!=amount:count=hits(actual)
        pts=mesh(actual)
        tip=pts[axis_id:axis_id+6].mean(0)
        rows.append(dict(frame=t,before=before,contact_increment_deg=amount-prev,
            branch_deg=amount,pressure=pressure,bend_deg=actual,hits=count,curve=profile(actual).tolist(),
            axis=tip.tolist(),max_z=pts[:,2].max(),min_z_head=pts[axis_id+6:,2].min()))
        if t%1==0:
            cam=dst.parent/f'oat05/frames/{int(t):04}.json'
            m=np.array(json.loads(cam.read_text())['camera']['camera_world'])
            q=(root+pts-m[:3,3])@m[:3,:3]
            pix=np.array([427.,240.])+q[:,:2]/(-q[:,2:])*24.6*854/36*np.array([1,-1])
            rows[-1].update(pixel=pix[axis_id:axis_id+6].mean(0).tolist(),
                            bounds=np.percentile(pix[axis_id+6:],[.3,99.7],axis=0).tolist())
    return rows


if __name__=='__main__':
    dst=HERE.parents[1]/'assets/v6_retake_assets/scene02/branch01'
    for az in [42,39,45,48,51,54]:
        rows=fit(dst,az)
        (dst/f'flex{az}.json').write_text(json.dumps(rows,indent=2))
        print(az,[[q['frame'],q['bend_deg'],list(map(round,q['pixel']))] for q in rows if q['frame']%1==0],sum(r['hits']for r in rows),flush=True)
