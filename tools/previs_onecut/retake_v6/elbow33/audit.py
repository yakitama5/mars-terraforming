"""評価用キャッシュのみ。肘の微小な食い込み・遮蔽と投球動作の接触を調べる。"""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'inside23'))
from base import (BASE, out, b, s, w, sc, c, contact_check, millimeters, get_xyz,
                  frame, grip, Vector, BVHTree, np)

dest = BASE.parent / 'elbow33' / 'coordinate'
dest.mkdir(exist_ok=True)
stage = runpy.run_path(str(here / 'plate.py'))
cuff = stage['inside']['extension_cuff_fix']
# キャッシュ作成時に袖口の処理まで済んでいる。以降は撮影と共通の入口。
cuff.settle = lambda body: {}
stage['prepare'](dest)
frame(639)
graph = c.bpy.context.evaluated_depsgraph_get()
rest = millimeters(grip.xyz(b.evaluated_get(graph), s), s['holds']['R'])
print(cuff.settle(b), flush=True)
patch = b.modifiers['Folding | cubital fossa'].node_group.nodes['Elbow clearance']
faces = grip.faces(b)
ids = np.array([2056, 2058, 2059, 4727, 2057, 4733, 4728])
incident = faces[(faces == 2058).any(1)]
assert np.isin(incident, ids).all()
camera = c.read(BASE / 'masterV6_01/frames/0591.json')['camera']
pv = np.array(camera['projection']) @ np.linalg.inv(camera['camera_world'])


def project(q):
    h = q / 1000 @ pv[:, :3].T + pv[:, 3]
    return h[:, :2] / h[:, 3:] * [640, -360] + [640, 360]


def depth(a, b):
    # 三角面を分離できる最小の平行移動量。負値は分離軸に沿った隙間。
    u = np.roll(a, 1, axis=0) - a
    v = np.roll(b, 1, axis=0) - b
    axes = np.vstack((np.cross(u[0], u[1]), np.cross(v[0], v[1]),
                      np.cross(u[:, None, :], v).reshape(-1, 3)))
    axes /= np.linalg.norm(axes, axis=1)[:, None]
    axes = np.vstack((axes, -axes))
    return float(((a @ axes.T).max(0) - (b @ axes.T).min(0)).min())


def visibility(mesh):
    # 右腕を含む第2走者だけ。光線と各面重心の間の遮蔽物までの差。
    q = mesh[ids]
    tree = contact_check.tree(mesh - q[0], faces)
    light = sc.objects['Actors • sunlight along the coat and shoulder']
    result = []
    for tri in (q[:3], q[[3, 4, 5]], q[[4, 3, 6]]):
        center = tri.mean(0)
        eye = np.array(camera['position_m']) * 1000 - center
        key = np.array(light.matrix_world.to_3x3().col[2])
        gap = []
        for d in (eye, key):
            d = d / np.linalg.norm(d)
            hit = tree.ray_cast(Vector(center - q[0] + 500*d), Vector(-d), 501)
            gap.append(500 - hit[3])
        result.append(dict(pixels=project(tri).tolist(), eye_mm=gap[0], key_mm=gap[1]))
    return result


def measure(n):
    frame(n)
    ev = b.evaluated_get(graph)
    mat = np.array(ev.matrix_world, dtype=float)
    points = get_xyz(ev.data.vertices)
    q = (points[ids] @ mat[:3, :3].T + mat[:3, 3]) * 1000
    triangles = points[incident].astype(float)
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    d = [depth(q[:3], q[ix]) for ix in ([3, 4, 5], [4, 3, 6])]
    if n == 591:
        mesh = (points @ mat[:3, :3].T + mat[:3, 3]) * 1000
        c.write(dest / ('old.json' if patch.mute else 'new.json'), visibility(mesh))
    import hashlib
    fingerprint = hashlib.sha256(points[:2058].tobytes() + points[2059:].tobytes()).digest()
    return q, normals, d, fingerprint


times = np.r_[577., 579., np.arange(590., 592.001, 1/128), 639., 675., 688., 697., 706., 721.]
patch.mute = True
before = {t: measure(t) for t in times}
patch.mute = False
comparisons = []
for t in times:
    q, normals, d, code = measure(t)
    old, prior, prev, known = before[t]
    assert code == known, t
    assert np.all((normals * prior).sum(1) > 0)
    dist = float(np.linalg.norm(q[1] - old[1]))
    if not 590.25 < t < 591.5:
        assert dist == 0., (t, dist)
    comparisons.append(dict(f=float(t), before=prev, after=d, change_mm=dist,
                            projection_px=float(np.linalg.norm(project(q)[1] - project(old)[1]))))
c.write(dest / 'local.json', comparisons)
print('localized', len(comparisons), flush=True)
assert max(max(row['after']) for row in comparisons) < 0

# inside23/measure.py と border.py と同じ前腕・掌・示指・母指の定義。
active = np.isin(np.load(out / 'rest.npz')['g'], [56, 60])
mask = active[faces].all(1)
arm, other = faces[mask], faces[~mask]
used, remap = np.unique(arm, return_inverse=True)
triangles = remap.reshape(-1, 3).tolist()
u, v, z = rest[arm].mean(1).T
thumb = (abs(u-47) < 10) & (z > 3) & (v > 6) & (np.hypot(v, z) < 16)
regions = [(abs(u-48) < 12) & (v > -12) & (z < -.8), thumb, (z >= 3) & ~thumb]
# measure.py と同じ F640 で柄を固定。0.5mmの判定境界で座標変換の丸めが響く。
frame(640)
wood = millimeters(grip.xyz(w, s), s['holds']['R'])
shaft = contact_check.tree(wood, grip.faces(w))


def collisions(n):
    frame(n)
    q = millimeters(grip.xyz(b.evaluated_get(graph), s), s['holds']['R'])
    hand = BVHTree.FromPolygons(q[used].tolist(), triangles, all_triangles=True)
    self_hits = sum(i < j and not (arm[i, :, None] == arm[j, None, :]).any()
                    for i, j in hand.overlap(hand))
    low, high = q[used].min(0), q[used].max(0)
    tri = q[other]
    nearby = other[((tri.min(1) <= high) & (tri.max(1) >= low)).all(1)]
    across = hand.overlap(contact_check.tree(q, nearby)) if len(nearby) else []
    border = sum(not (arm[i, :, None] == nearby[j, None, :]).any() for i, j in across)
    centers = q[arm].mean(1)
    near = np.hypot(centers[:, 1], centers[:, 2]) < 15
    dist = np.array([shaft.find_nearest(Vector(x))[3] for x in centers[near]])
    areas = []
    for region in regions:
        p = q[arm[near][region[near] & (dist < .5)]]
        areas.append(float(.5*np.linalg.norm(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), axis=1).sum()))
    return dict(f=float(n), self_hits=self_hits, border=border, shaft=len(hand.overlap(shaft)), areas=areas)


samples = np.unique(np.r_[times, np.arange(577., 722.), np.arange(673., 679., .125),
                          np.arange(685.75, 690.03126, 1/64),
                          np.arange(687.95703125, 688.06251, 1/256),
                          np.arange(690., 706.252, .125)])
checks = []
for i, n in enumerate(samples):
    row = collisions(n)
    checks.append(row)
    if i % 50 == 0 or any(row[k] for k in ('self_hits', 'border', 'shaft')):
        print(i, len(samples), row, flush=True)
c.write(dest / 'contacts.json', checks)
loss = [next(row['f'] for row in checks if row['f'] >= 688 and row['areas'][i] == 0)
        for i in range(3)]
returns = [sum(row['areas'][i] > 0 for row in checks if row['f'] > t) for i, t in enumerate(loss)]
hits = {k: sum(row[k] for row in checks) for k in ('self_hits', 'border', 'shaft')}
local_hits = [row['f'] for row in comparisons if max(row['before']) > 0]
summary = dict(samples=len(samples), hits=hits, loss=loss, returns=returns,
               areas=next(row['areas'] for row in checks if row['f'] == 688),
               local_samples=len(times), old_first_last=[min(local_hits), max(local_hits)],
               old_peak_mm=max(max(row['before']) for row in comparisons),
               new_clearance_mm=-max(max(row['after']) for row in comparisons),
               change_mm=max(row['change_mm'] for row in comparisons),
               projection_px=max(row['projection_px'] for row in comparisons))
print(summary, flush=True)
c.write(dest / 'summary.json', summary)
assert not any(hits.values()) and not any(returns)
assert loss == [688.03515625, 688.015625, 688.00390625]
