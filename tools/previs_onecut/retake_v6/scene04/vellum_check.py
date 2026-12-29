"""撮影なし。背景Blenderの書斎で面とUV、支持、動作記録の近接を測る。単位mm。"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import assemblycheck as check
import bmesh
import numpy as np
from desk_check import coords, faces
from frame04 import LOCATION, ROTATION
from vellum import mount
from bindings04 import bind

folder = check.OUT/'scene04'/'vellum01'
folder.mkdir(exist_ok=True)


def print_face(obj):
    mesh = obj.data
    face, = [p for p in mesh.polygons if p.material_index == 0]
    return [(tuple(mesh.vertices[mesh.loops[i].vertex_index].co),
             tuple(mesh.uv_layers.active.data[i].uv), obj.active_material.name)
            for i in face.loop_indices]


def measure(shot, obj):
    ev = obj.evaluated_get(shot.office.depsgraph)
    me = ev.to_mesh()
    xyz = (coords(me, ev.matrix_world)-np.array(LOCATION))@np.array(ROTATION.to_matrix())*1000
    tri = faces(me)
    bm = bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bm.free()
    ev.to_mesh_clear()
    return xyz, tri


def section(p, tri):
    z = p[:,2].max()
    flat = tri[(p[tri,2] == z).all(1)]
    a, b, c = p[flat].transpose(1,0,2)
    area = np.cross(b-a, c-a)[:,2]*.5
    assert np.all(area > 0)
    return float(area.sum())


def cross(a, b):
    return a[...,0]*b[...,1] - a[...,1]*b[...,0]


def outline(p):
    xy = p[p[:,2] == p[:,2].max(),:2]
    return xy[np.argsort(np.arctan2(*(xy-xy.mean(0)).T[::-1]))]


def clipped_area(poly, clip):
    for i, b in enumerate(clip):
        a = clip[i-1]
        d = cross(b-a, poly-a)
        out = []
        for j, q in enumerate(poly):
            if (d[j-1] < 0) != (d[j] < 0):
                out.append(q + (poly[j-1]-q)*d[j]/(d[j]-d[j-1]))
            if d[j] >= 0:
                out.append(q)
        poly = np.array(out)
        if len(poly) < 3:
            return 0.
    return float(cross(poly, np.roll(poly,-1,axis=0)).sum()/2)


def movement(solids):
    root = folder.parent/'motion08'
    rows = json.loads((root/'report.json').read_text())
    assert len(rows) == 1610 and not any(r['issues'] for r in rows)
    minima = {k:min(r['floor'][k][0] for r in rows if k in r['floor'])
              for k in ('paper/LHand','paper/RHand','paper/pencil','paper/ruler')}
    assert min(minima.values()) > .01
    # 人物は三角形単位、筆記具は物体全体。包囲箱だけで分離できれば交差しない。
    samples = {}
    for path in sorted(root.glob('0*.npz')):
        data = np.load(path)
        record = {}
        for key in ('xyz','band','rule','pen'):
            p = data[key].astype(float)*1000
            t = {'xyz':'tri', 'band':'band_tri'}.get(key)
            tris = p[data[t]] if t else p[None]
            lo, hi = tris.min(1), tris.max(1)
            gap = min(np.maximum(lo-q.max(0), q.min(0)-hi).max(1).min() for q in solids)
            assert gap > 0, (path, key, gap)
            record[key] = float(gap)
        samples[str(int(path.stem)/32)] = record
    assert len(samples) == 31
    return dict(floor_samples=len(rows), minimum_mm=minima, aabb_gap_mm=samples)


def test(shot, folder):
    bind(shot)
    desk, plan, orbit = [shot.sc.objects['WS_'+s] for s in ('Desk_Top','Blueprint_Sheet','Orbit_SketchSheet')]
    before = [print_face(obj) for obj in (plan,orbit)]
    mount(shot)
    assert before == [print_face(obj) for obj in (plan,orbit)]
    mesh = {}
    report = {}
    for obj in [desk, plan, orbit, *shot.vellum]:
        p, tri = measure(shot, obj)
        mesh[obj.name] = p
        mesh[obj.name+'_t'] = tri
        report[obj.name] = dict(low=p.min(0).tolist(), high=p.max(0).tolist(),
                                triangles=len(tri), top_mm2=section(p,tri))
    np.savez_compressed(folder/'solids.npz', **mesh)
    print('SOLIDS', report, flush=True)
    a, b, c, d = solids = [mesh[o.name] for o in (plan, orbit, *shot.vellum)]
    plate = mesh[desk.name]
    top = plate[plate[:,2] == plate[:,2].max(),:2]
    # 天板のベベルより内側。四辺から十分離れた内接矩形に収まる。
    for q in solids:
        assert (q[:,:2] > top.min(0)+12).all() and (q[:,:2] < top.max(0)-12).all()
    gaps = {k:[float(q[:,2].min()-top_z), float(a[:,2].min()-q[:,2].max())]
            for k,q in zip(('orbit','main','corner'),(b,c,d))
            for top_z in [plate[:,2].max()]}
    cut = clipped_area(outline(a), outline(b))
    areas = [report[o.name]['top_mm2'] for o in shot.vellum]
    delta = sum(areas)+cut-report[plan.name]['top_mm2']
    # 切り欠きの頂点は軌道図に対して辺上または外側、斜辺も含めて検査。
    hull = outline(b)
    errors = {}
    for label,q in zip(('main','corner'), (c,d)):
        poly = q[:len(q)//2,:2]
        starts = np.roll(hull,1,axis=0)
        edges = hull-starts
        distance = cross(edges,poly[:,None,:]-starts)/np.linalg.norm(edges,axis=1)
        errors[label] = float(np.maximum(distance, np.roll(distance,1,axis=0)).min(1).max())
    print('SEAT', gaps, cut, delta, errors, flush=True)
    assert np.abs(list(gaps.values())).max() == 0
    assert -18 < delta <= 0 and all(-.02 < v <= 0 for v in errors.values())
    others = json.loads((folder/'layout.json').read_text())['objects']
    separation = {}
    for name, obj in others.items():
        if name == 'paper':
            continue
        separation[name] = min(float(np.maximum(q.min(0)-1000*np.array(obj['high']),
                                       1000*np.array(obj['low'])-q.max(0)).max()) for q in solids)
    assert min(separation.values()) > 0
    result = dict(objects=report, top_face_uv_material_unchanged=True, desk_and_plan_gaps_mm=gaps,
                  overlap_mm2=cut, coverage_error_mm2=delta, notch_error_mm=errors,
                  static_separation_mm=separation, movement=movement(solids))
    (folder/'check.json').write_text(json.dumps(result,indent=2)+'\n')
    print('VERIFIED vellum', flush=True)
    raise SystemExit(0)


check.night = test
check.inspect(folder)
