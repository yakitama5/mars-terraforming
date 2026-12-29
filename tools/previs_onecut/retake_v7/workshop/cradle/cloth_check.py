"""補正前後の同一姿勢で左肘の変形、袖以外の不変、紙面と接する面を照合。"""
import json
import numpy as np
from run import ASSETS, STORE, PROOF


def read(path):
    return json.loads(path.read_text())


def audit(uncorrected=STORE/'proof', corrected=PROOF):
    with np.load(uncorrected/'profile.npz') as a, np.load(corrected/'profile.npz') as b:
        for key in ('tags', 'triangles', 'records'):
            assert np.array_equal(a[key], b[key])
        mask = np.isin(a['tags'], ('L_Upperarm', 'L_Forearm'))
        faces = a['triangles']
        tri = faces[mask[faces].any(1)]
        records = a['records']
        start, end = a['xyz'], b['xyz']
    assert np.array_equal(start[:, ~mask], end[:, ~mask])
    rows = []
    for (f, _), pre, post in zip(records, start, end, strict=True):
        n = int(f)
        changed = (pre != post).any(1)
        if not changed.any():
            continue
        active = tri[changed[tri].any(1)]
        def normals(vertices):
            p, q, r = np.moveaxis(vertices[active].astype(float), 1, 0)
            return np.cross(q-p, r-p)
        x, y = normals(pre), normals(post)
        ratios = np.linalg.norm(y, axis=1)/np.linalg.norm(x, axis=1).clip(1.e-10)
        flips = int(((x*y).sum(1) <= 0.).sum())
        camera = read(ASSETS/f'v6_retake_assets/scene04/still86B/frames/{n:04}.json')['camera']
        rotation = np.array(camera['camera_world'])[:3, :3]
        delta = (post[changed]-pre[changed])@rotation.T
        rows.append(dict(frame=n, count=int(changed.sum()), flipped=flips,
                         minimum_area_ratio=float(ratios.min()),
                         lateral_max_mm=float(np.linalg.norm(delta[:, :2], axis=1).max()),
                         lift_mm=float(delta[:, 2].max()), least_mm=float(delta[:, 2].min())))
    report = dict(frames=len(records), adjusted=len(rows),
                  flips=sum(r['flipped'] for r in rows), changed=max(r['count'] for r in rows),
                  lateral_max_mm=max(r['lateral_max_mm'] for r in rows),
                  lift_max_mm=max(r['lift_mm'] for r in rows), least_mm=min(r['least_mm'] for r in rows),
                  minimum_area_ratio=min(r['minimum_area_ratio'] for r in rows))
    (corrected/'cloth.json').write_text(json.dumps(dict(report=report, frames=rows),
                                                   indent=2, allow_nan=False)+'\n')
    print('CLOTH', report)
    return report


if __name__ == '__main__':
    summary = audit()
    assert summary['flips'] == 0
    assert summary['lateral_max_mm'] < .02 and summary['least_mm'] > -.02
