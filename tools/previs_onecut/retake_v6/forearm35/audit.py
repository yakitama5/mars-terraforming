"""評価用キャッシュで逆手・肘・前腕を取り付け、接触と遮蔽を調べる。"""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'inside23'))
from base import (BASE, out, b, s, w, c, contact_check, millimeters,
                  frame, grip, Vector, BVHTree, np)

dest = Path(sys.argv[sys.argv.index('--')+1])
stage = runpy.run_path(str(here / 'plate.py'))
cuff = stage['inside']['extension_cuff_fix']
cuff.settle = lambda body: {}
stage['prepare'](dest)
frame(639)
graph = c.bpy.context.evaluated_depsgraph_get()
rest = millimeters(grip.xyz(b.evaluated_get(graph), s), s['holds']['R'])
print(cuff.settle(b), flush=True)
faces = grip.faces(b)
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
    pairs = [(i,j) for i,j in hand.overlap(hand)
             if i < j and not (arm[i, :, None] == arm[j, None, :]).any()]
    self_hits = len(pairs)
    if pairs:
        print('intersections', n, rest[arm[np.asarray(pairs)]].mean(2).round(2).tolist()[:3],flush=True)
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


from visibility import measure
from curves import compare, inspect_faces

# 旧版と同じ視線でカメラ側に現れる指先を調べる。
baseline = c.read(out/'final/view.json')
surface = np.load(out/'rest.npz')
saved_wood = np.load(out/'wood.npz')
original_shaft = contact_check.tree(saved_wood['pts'],saved_wood['faces'])
views = []
for row in baseline:
    n = row['frame']
    camera = c.read(BASE/f'masterV6_01/frames/{n:04}.json')['camera']
    frame(n)
    q = millimeters(grip.xyz(b.evaluated_get(graph), s), s['holds']['R'])
    root = np.load(out/f'{n}.npz')['root']
    result = measure(n, camera, q, root, original_shaft, arm, used, surface, dest)
    print(result, flush=True)
    views.append(result)
    np.savez(dest/f'{n}.npz', q=q)
c.write(dest/'view.json', views)

for n in (688.125,688.5,689,690):
    frame(n)
    q = millimeters(grip.xyz(b.evaluated_get(graph), s), s['holds']['R'])
    np.savez(dest/f'{n}.npz', q=q)
compare(dest)
inspect_faces(dest)
assert all(r['opposed']==0 for r in c.read(dest/'faces.json'))
old = c.read(BASE.parent/'elbow33/contacts.json')
if sys.argv[-1] != 'full':
    old = [row for row in old if row['f'] in (579,591,639,655,675,676,685,687,688,689,690,694,706)]
# 離手時の一瞬の食い込みを先に調べてから、時刻順で全標本を記録する。
for n in (687.875,688.,688.0625,688.125,688.5,689.,690.,691.625,692.,696.,698.,701.):
    test = collisions(n)
    print('release', test, flush=True)
    assert not any(test[k] for k in ('self_hits','border','shaft'))
checks = []
for i, row in enumerate(old):
    check = collisions(row['f'])
    checks.append(check)
    if i % 25 == 0 or any(check[k] for k in ('self_hits','border','shaft')):
        print(i, len(old), check, flush=True)
c.write(dest/'contacts.json', checks)
loss = [next(row['f'] for row in checks if row['f'] >= 688 and row['areas'][i] == 0)
        for i in range(3)]
returns = [sum(row['areas'][i] > 0 for row in checks if row['f'] > t) for i, t in enumerate(loss)]
hits = {k: sum(row[k] for row in checks) for k in ('self_hits', 'border', 'shaft')}
changes = [n['f'] for n,o in zip(checks,old) if n['areas']!=o['areas']]
visible_changes = [new['frame'] for new,prior in zip(views,baseline)
                   if any(new[k]!=prior[k] for k in ('nail','terminal','thumb'))]
summary = dict(samples=len(checks), hits=hits, loss=loss, returns=returns,
               areas=next(row['areas'] for row in checks if row['f']==688),
               contact_changes=changes, visibility_changes=visible_changes)
print(summary, flush=True)
c.write(dest/'summary.json', summary)
assert not any(hits.values()) and not any(returns) and not visible_changes
if sys.argv[-1]=='full':
    assert len(checks)==846 and loss==[688.03515625,688.015625,688.00390625] and not changes
