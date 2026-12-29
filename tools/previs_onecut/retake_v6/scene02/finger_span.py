"""F655の手首の左輪郭と手根座標を旧右手・新右手で照合。"""
from pathlib import Path
import numpy as np,json,sys
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
src=base/'press06'
cam=json.loads((base/'grip06/frames/0655.json').read_text())['camera']
matrix=cam['projection']@np.linalg.inv(cam['camera_world'])
hand=np.load(src/'wrist-after.npz')['Hand655']
def profile(directory):
    d=np.load(directory/'points.npz')
    v=d['points']
    p=(v*.001-[.18,0,0])@hand[:3,:3].T+hand[:3,3]
    clip=p@matrix[:,:3].T+matrix[:,3]
    uv=clip[:,:2]/clip[:,3:]*[427,-240]+[427,240]
    # z=83mmより手首側には平滑化がなく、旧リグの手首軸とそのまま重なる。
    tri=d['faces']
    inside=(v[:,2]<84)&(abs(v[:,0])<80)&(abs(v[:,1])<71)
    t=uv[tri[inside[tri].all(1)]]
    a,b=t.reshape(-1,2),np.roll(t,1,axis=1).reshape(-1,2)
    rows=[]
    for y in range(58,107):
        sel=(a[:,1]<y)!=(b[:,1]<y)
        if sel.any():
            i,j=a[sel],b[sel]
            x=i[:,0]+(j[:,0]-i[:,0])*(y-i[:,1])/(j[:,1]-i[:,1])
            rows.append([y,x.min(),x.max()])
    return np.array(rows)
a,b=profile(src),profile(out)
print(a.shape,b.shape)
if a.shape==b.shape:
    diff=abs(a-b)
    print(diff.max(0))
    (out/'span.json').write_text(json.dumps(dict(before=a.tolist(),after=b.tolist(),max_px=diff.max(0).tolist())))
