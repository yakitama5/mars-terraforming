"""描画せずに、三系統の実際の風の時計、根と投影を比べる。"""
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
sys.path[:0] = [str(P), str(P/'retake_v6'), str(Path(__file__).resolve().parent)]
import grazing as g


def test(source, chapter, start):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(OLD/source)) as (src, dst):
        dst.collections = list(g.RECEIVERS)
        dst.objects = [g.FLOOR]+[n for n in src.objects if n.endswith(('field layer 0', 'field layer 1'))]
    for obj in dst.objects:
        while obj:
            if obj.name not in scene.objects:
                scene.collection.objects.link(obj)
            obj = obj.parent
    scene.frame_set(start)
    layers = [o.name for o in scene.objects if o.type == 'MESH' and 'tuft_size' in o.data.attributes]
    before = {name: set(bpy.data.collections[name].objects.keys()) for name in g.RECEIVERS}
    report = g.install(scene, chapter)
    for name in g.RECEIVERS:
        assert set(bpy.data.collections[name].objects.keys()) == before[name] | set(report['counts'])
    assert layers == [o.name for o in scene.objects if o.type == 'MESH' and 'tuft_size' in o.data.attributes]
    import craft
    objects = [scene.objects[n] for n in report['counts']]
    rows = []
    for time in (739., 748.25, 752.75, 753., 756., 757., 780., 839., 859.):
        scene.frame_set(int(time), subframe=time%1)
        assert scene.frame_current_final == time
        winds = []
        for obj in objects:
            group = obj.modifiers[0].node_group
            field = next(n.node_tree for n in group.nodes if n.type == 'GROUP')
            assert obj.visible_shadow and not obj.hide_render
            assert np.allclose(np.asarray(obj.matrix_world), np.eye(4))
            clocks = [fc for fc in craft.curves(field) if 'Value' in fc.data_path or 'Continued wind' in fc.data_path]
            winds.append(sum(fc.evaluate(scene.frame_current_final) for fc in clocks))
        assert np.ptp(winds) == 0.
        rows.append(winds[0])
    report['wind'] = rows
    assert rows[0] != rows[1]
    if chapter == 3:
        assert rows[-1] > rows[-2] > rows[-3]
    scene.frame_set(739)
    graph = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(scene.objects[g.FLOOR], graph)
    transforms = {obj.name: [] for obj in objects}
    for dup in graph.object_instances:
        if dup.is_instance and dup.parent and dup.parent.name in transforms:
            transforms[dup.parent.name].append(np.array(dup.matrix_world))
    assert {k: len(v) for k, v in transforms.items()} == report['counts']
    matrices = np.concatenate(list(transforms.values()))
    base = matrices[:, :3, 3]
    top = base+matrices[:, :3, 2]*.5
    depth = [tree.ray_cast((x, y, 15.), (0., 0., -1.))[0].z-z for x,y,z in base]
    report['burial_mm'] = [float(min(depth)*1000), float(max(depth)*1000)]
    assert min(depth) > .0089 and max(depth) < .0091
    print(chapter, start, report, flush=True)
    return report, base, top, matrices


data = []
for src, ch, start in [('scene02/motion01/stage.blend', 2, 707+32),
                       ('scene02/motion01/stage.blend', 2, 739),
                       ('scene03/motion01/land.blend', 3, 756+1)]:
    report, base, top, matrices = test(src, ch, start)
    if data:
        assert report['positions'] == data[0]['positions']
        assert report['wind'][:5] == data[0]['wind'][:5]
        assert np.array_equal(first, matrices)
    else:
        first = matrices
    data.append(report)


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


rows = []
for folders, offset, begin, end in [
        ([V/'scene02/sward37B', V/'scene02/sward37A', V/'scene02/masterV6_01'], 360, 557, 721),
        ([V/'heritage38/orchard38B/S2', OLD/'scene02/final01'], 328, 739, 756),
        ([V/'heritage38/orchard38B/S3', OLD/'scene03/final01'], 1084, 1, 103)]:
    for frame in range(begin, end+1):
        file = next(f for d in folders if (f := d/f'frames/{frame:04}.json').exists())
        row = inspect(frame+offset, file, base, top, report['far'])
        rows.append(row)
        if 'hill_roi' in row:
            print(row)
nearest = min((r['nearest_m'], r['g']) for r in rows if 'nearest_m' in r)
print('nearest', nearest)
assert len(rows) == 286 and nearest[0] > 9.
out = V/'grass55'
out.mkdir(exist_ok=True)
(out/'check.json').write_text(json.dumps(dict(setups=data, views=rows), indent=2, default=float))
