"""同じ体表を撮影カメラへ投影し、変更点と右腕の左右輪郭を測る。"""
import numpy as np,json,sys
from pathlib import Path
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
camera={r['frame']:r for r in json.loads((base/'cast05/trajectory.json').read_text())['rows']}
def screen(r,m,v):
    xyz=(v@np.transpose(m[:3,:3]))*.001+m[:3,3]
    w,x,y,z=r['quaternion']
    rot=np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
    rel=(xyz-r['position'])@rot
    return rel[...,:2]/-rel[...,2:]*(854*r['lens']/36)*[1,-1]+[427.,240.]
def geometry(folder):
    g=np.load(folder/'mesh.npz')
    return g,g['rest'][g['indices']]
def identity(points):
    return np.ascontiguousarray(points).view('V12').ravel()
g,v=geometry(out)
skin=g['skin'][g['indices']]>.9
rows=[]
# 新旧の腕と衣装を含む輪郭の比較。右手などが重なる場合は可視輪郭より広い上限。
right=np.isin(g['indices'],g['faces'])
angle=np.arange(0,2*np.pi,np.pi/90.)
axes=np.c_[np.cos(angle),np.sin(angle)].T
def span(uv,sel):
    # 全角度の支持線を決める外側の頂点を分割して評価する。
    return np.einsum('ij,jk->ik',uv[sel],axes).max(0)

for tag in ['crook01','crook05']:
    src=base/tag
    old,p=geometry(src)
    key,first=np.unique(identity(p),return_index=True)
    dest,inv=np.unique(identity(v),return_inverse=True)
    assert np.array_equal(key,dest)
    order=first[inv.ravel()]
    for fn in sorted(src.glob('0*.npz')):
        if not (out/fn.name).exists():continue
        t=int(fn.stem)/8
        a,b=np.load(fn),np.load(out/fn.name)
        before,after=a['pts'][order],b['pts']
        uv=screen(camera[t],a['matrix'],before)
        xy=screen(camera[t],b['matrix'],after)
        diff=np.linalg.norm(uv-xy,axis=1)
        mm=np.linalg.norm(before-after,axis=1)
        # 皮膚の輪郭は全身の内側に隠れる場合も含め、右腕の支持線の移動で比較する。
        outer=np.abs(span(uv,skin)-span(xy,skin))
        hull=np.abs(span(uv,right)-span(xy,right))
        rows.append(dict(frame=t,skin_px=float(diff[skin].max()),support_px=float(outer.max()),coat_px=float(hull.max()),all_px=float(diff.max()),
                         skin_mm=float(mm[skin].max()),any_mm=float(mm.max()),changed=int((mm>.002).sum())))
(out/'projection.json').write_text(json.dumps(rows))
for lo,hi in [(624,690.99),(691,705.25),(705.5,725)]:
    a=[r for r in rows if lo<=r['frame']<=hi]
    if a:print(lo,len(a),{k:round(max(r[k]for r in a),5)for k in rows[0]})
