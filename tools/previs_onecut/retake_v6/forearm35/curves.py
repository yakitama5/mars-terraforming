"""腕単体の左右輪郭。全三角形の辺と各走査線の交点を使う。"""
from pathlib import Path
import sys
import json
import numpy as np

base = Path(__file__).resolve().parents[2]/'assets/v6_retake_assets'
path = base/'scene02/inside23qa'
rest = np.load(path/'rest.npz')
f = rest['f']
faces = f[np.isin(rest['g'],[56,60])[f].all(1)]
ids = np.unique(faces)
edges = np.vstack([faces[:,[i,i-1]] for i in range(3)])
edges = np.unique(np.sort(edges,axis=1),axis=0)


def matrix(k):
    c = json.loads((path.parent/f'masterV6_01/frames/{k:04}.json').read_text())['camera']
    root = np.load(path/f'{k}.npz')['root']
    return np.array(c['projection']) @ np.linalg.inv(c['camera_world']) @ root @ np.diag([.001,.001,.001,1])


def project(q, pv):
    a = q@pv[:,:3].T + pv[:,3]
    return a[:,:2]/a[:,3:] * [640,-360] + [640,360]


def curve(xy, y, edges=edges):
    (x0,y0),(x1,y1)=xy[edges].transpose(1,2,0)
    ok = (np.maximum(y0,y1)>=y.min()) & (np.minimum(y0,y1)<=y.max()) & (y0!=y1)
    x0,y0,x1,y1 = (a[ok] for a in (x0,y0,x1,y1))
    u=(y[:,None]-y0)/(y1-y0)
    x=x0+(x1-x0)*u
    x[(u<0)|(u>1)] = np.nan
    return np.c_[np.nanmin(x,axis=1),np.nanmax(x,axis=1)]


def angle(x, step):
    return float(abs(np.diff(np.degrees(np.arctan(np.diff(x)/step)))[0]))


def sample(folder, k, mid, step):
    y = np.array([mid-step, mid, mid+step])
    v = np.load(folder/f'view{k}.npz')
    x0, y0 = v['low']
    p = np.array([x0 + np.flatnonzero(v['hits'][j-y0]>=0)[0] for j in y])
    q = np.load(folder/f'{k}.npz')['q']
    bounds = curve(project(q, matrix(k)), y+.5)
    return dict(y=y.tolist(), left=p.tolist(), angle_deg=angle(p,step),
                exact_x=bounds[:,0].tolist(), exact_angle_deg=angle(bounds[:,0],step),
                exact_right=bounds[:,1].tolist(), right_angle_deg=angle(bounds[:,1],step))


def compare(folder):
    rows = []
    for k,mid,step in ((655,175,20),(685,384,12)):
        before = sample(path/'final',k,mid,step)
        after = sample(folder,k,mid,step)
        assert after['angle_deg'] < before['angle_deg']
        rows.append(dict(frame=k,before=before,after=after))
    (folder/'curve.json').write_text(json.dumps(rows,indent=2))
    print(rows)


def normals(q):
    a,b,c = q[faces].transpose(1,0,2)
    return np.cross(b-a,c-a)


def inspect_faces(folder):
    rows = []
    for source in sorted((path/'final').glob('[0-9]*.npz'), key=lambda f:float(f.stem)):
        if not (folder/source.name).exists():
            continue
        a = np.load(source)['q']
        b = np.load(folder/source.name)['q']
        n, m = normals(a), normals(b)
        length = lambda x: np.linalg.norm(x,axis=1)
        active = length(n-m)>1e-3
        ratio = length(m[active])/length(n[active])
        anti = int(((n[active]*m[active]).sum(1)<0).sum())
        rows.append(dict(frame=float(source.stem), changed_faces=int(active.sum()), opposed=anti,
                         area_factor=[float(ratio.min()),float(ratio.max())],
                         delta_mm=float(length(a-b).max())))
    (folder/'faces.json').write_text(json.dumps(rows,indent=2))
    print('opposed',sum(row['opposed'] for row in rows))


def occlusion(folder):
    rows = []
    for source in sorted((path/'final').glob('view*.npz')):
        def visible(f):
            data = np.load(f)
            h = data['hits']
            return {key:set(map(tuple,np.argwhere((h>=0)&data[key][h])[:,::-1]+data['low']))
                    for key in ('nail','terminal','thumb')}
        old = visible(source)
        new = visible(folder/source.name)
        rows.append(dict(frame=int(source.stem[4:]),
                         changed_pixels={key:len(old[key]^new[key]) for key in old}))
    (folder/'occlusion.json').write_text(json.dumps(rows,indent=2))
    print(rows)


if __name__=='__main__':
    output = base/'forearm35'/sys.argv[1]
    compare(output)
    inspect_faces(output)
    occlusion(output)
