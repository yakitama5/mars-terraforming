"""撮影素材から地形だけを取り出し、区画の縁の位置、接地、風の位相を照合する。"""
import bpy
import json
import sys
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
P = Path(__file__).resolve().parents[2]
V = P/'assets/v6_retake_assets'
OLD = P/'assets/v4_retake_assets'
S = bpy.context.scene
sys.path[:0] = [str(P/'retake_v6'), str(P/'v3'), str(Path(__file__).resolve().parent)]
import thicket


def points(data):
    p = np.empty((len(data), 3), 'f')
    data.foreach_get('co', p.ravel())
    return p.reshape(-1, 3, 2, 3)


def test(source, chapter, revised):
    with bpy.data.libraries.load(str(OLD/source)) as (src, dst):
        dst.objects = [thicket.FLOOR, 'Steppe 0']
    for obj in dst.objects:
        while obj:
            if obj.name not in S.objects:
                S.collection.objects.link(obj)
            obj = obj.parent
    if revised:
        S.objects['Steppe 0'].data.attributes.new('Blade fold and depth', 'FLOAT_VECTOR', 'POINT')
    S.frame_set(721 if revised else 756)
    report = thicket.install(S, chapter)
    floor = S.objects[thicket.FLOOR]
    field = S.objects[thicket.NAME]
    assert np.allclose(np.asarray(floor.matrix_world), np.eye(4))
    assert field.visible_shadow and not field.hide_render
    assert report['phase_offset'] == 32*revised
    assert not field.data.validate(verbose=True)
    v = points(field.data.vertices)
    blocks = field.data.shape_keys.key_blocks
    for shape in blocks:
        assert np.array_equal(points(shape.data)[:, 0], v[:, 0])
    keys = []
    for t in (739, 748.25, 752.75, 753., 756., 757., 780., 839., 859.):
        S.frame_set(int(t)-report['phase_offset'], subframe=t%1)
        keys.append([a.value for a in list(blocks)[1:]])
        assert np.allclose(np.asarray(field.matrix_world), np.eye(4))
    assert np.ptp(keys, axis=0).min() > .6
    if chapter == 3:
        tree = BVHTree.FromObject(floor, bpy.context.evaluated_depsgraph_get())
        depth = []
        slopes = []
        for x, y, z in v[:, 0].reshape(-1, 3):
            hit, normal, _, _ = tree.ray_cast((x, y, 14.), (0., 0., -1.))
            slopes.append(normal.z)
            depth.append(hit.z-z)
        report['slope_deg_p50_p95_max'] = np.percentile(np.degrees(np.arccos(np.clip(slopes, -1., 1.))), [50, 95, 100]).tolist()
        report['burial_mm'] = [float(min(depth)*1000), float(max(depth)*1000)]
        assert min(depth) > .0119 and max(depth) < .0121
    base = v[:, 0].mean(1).reshape(-1, report['bundles'], 3).mean(1)
    top = v[:, 2].mean(1).reshape(-1, report['bundles'], 3).mean(1)
    x = base[:, 0]*thicket.C-base[:, 1]*thicket.S
    y = base[:, 0]*thicket.S+base[:, 1]*thicket.C
    lateral = x*np.cos(np.radians(29))+y*np.sin(np.radians(29))
    report['lateral_m_min'] = float(np.min(abs(lateral)))
    for obj in list(S.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    return report, keys, base, top


def project(cam, p):
    m = np.asarray(cam['projection']) @ np.linalg.inv(cam['camera_world'])
    q = p @ m[:, :3].T+m[:, 3]
    pix = q[:, :2]/q[:, 3:]*[640., -360.]+[640., 360.]
    inside = (q[:, 3] > 0) & ((pix >= 0) & (pix < [1280, 720])).all(1)
    return pix, inside


def inspect(g, file, base, top, n):
    cam = json.loads(file.read_text())['camera']
    a, visible = project(cam, base)
    b, _ = project(cam, top)
    x, y = a.T
    distance = np.linalg.norm(base-cam['position_m'], axis=1)
    row = dict(g=g, file=str(file.relative_to(P)), far=int(visible[:n].sum()),
               flank=int(visible[n:].sum()))
    if visible.any():
        row['nearest_m'] = round(float(distance[visible].min()), 2)
    if g in (1076, 1081, 1084, 1085, 1098):
        for name, roi in [('hill', (450, 105, 930, 210)), ('tree', (0, 70, 400, 180)),
                          ('flank', (90, 530, 395, 720))]:
            l, t, r, u = roi
            use = visible & (x >= l) & (x < r) & (y >= t) & (y < u)
            if name == 'flank':
                use &= abs(y-(715-(x-90)*185/305)) < 45
            count = int(use.sum())
            if not count:
                continue
            height = np.linalg.norm((b-a)[use], axis=1)
            row[name+'_roi'] = [count, round(float(np.median(height)), 2)]
            if name == 'hill' or name == 'flank' and g == 1098:
                assert count > 100 and np.median(height) >= 1
        assert 'hill_roi' in row and 'tree_roi' in row
        if g == 1098:
            assert 'flank_roi' in row
    return row


data = []
for src, ch, revised in [('scene02/motion01/stage.blend', 2, True),
                         ('scene02/motion01/stage.blend', 2, False),
                         ('scene03/motion01/land.blend', 3, False)]:
    report, wind, base, top = test(src, ch, revised)
    if data:
        assert report['positions'] == data[0]['positions']
        assert np.allclose(wind, data[0]['wind'], rtol=0., atol=1.e-6)
    data.append(dict(report, wind=wind))
    print(ch, revised, report)

rows = []
for folder, offset, end in [(V/'scene02/sward37A/frames', 360, 721),
                            (V/'heritage38/orchard38A/S2/frames', 328, 756),
                            (OLD/'scene03/final01/frames', 1084, 103)]:
    for f in sorted(folder.glob('*.json')):
        if f.stem.isdigit() and int(f.stem) <= end:
            row = inspect(int(f.stem)+offset, f, base, top, report['far'])
            rows.append(row)
            if 'hill_roi' in row or row['g'] in (980, 1068, 1120, 1187):
                print(row)
print('nearest', min((r['nearest_m'], r['g']) for r in rows if 'nearest_m' in r))
out = V/'hummocks48'
out.mkdir(exist_ok=True)
(out/'check.json').write_text(json.dumps(dict(setups=data, views=rows), indent=2))
