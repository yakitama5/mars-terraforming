"""exchange11 の座金と外板の交線、暗部から太陽への遮蔽を CPU で検査する。

python3 -B seat_section.py。長さは機体ローカルの mm。正の z は鋲の外向き。
chartPort06 の撮影前の点に撮影時の切削を再適用し、鋲中心誤差を記録する。
"""
import ast
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / 'assets/v6_retake_assets'
TAKE = ROOT / 'scene07/exchange11'
INPUT = ROOT / 'master_tests/washer/exchange11'
OUT = INPUT.parent / 'sections'
sys.path.insert(0, str(TAKE / 'source'))
from fasteners import machinist, rails, unit
from outer07 import replace


def geometry():
    tree = ast.parse((TAKE / 'source/laminate07.py').read_text())
    marks = np.array(ast.literal_eval(next(a.value.args[0] for a in tree.body
                     if isinstance(a, ast.Assign) and a.targets[0].id == 'STUDS')))
    with np.load(ROOT / 'scene07/chartPort06/tripo_node_01a28cea.npz') as data:
        p, _, heads, parts = machinist(data['xyz'].astype(float), marks)
        tri = data['tri']
    p, _, extra, mounts = replace(p, marks)
    recorded = json.loads((TAKE / 'aurora.json').read_text())['rail']['press']['components']
    errors = {a['i']: np.linalg.norm(np.subtract(a['centre'], b['centre'])) * 1000
              for a, b in zip(parts + mounts, recorded, strict=True) if a['i'] == b['i']}
    assert len(errors) == 15 and max(errors.values()) < .005
    studs = {a['i']: (np.array(a['centre']), np.array(a['n']), v, f)
             for a, (v, f, _) in zip(parts + mounts, heads + extra, strict=True)}
    return p, tri, studs, rails(marks), errors


def frame(up, n):
    x = unit(np.cross(up, n))
    return np.array([x, np.cross(n, x), n])


def cross2(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def area(poly):
    return .5 * cross2(poly, np.roll(poly, -1, axis=0)).sum()


def clipped(poly, margins):
    distance = margins(poly)
    # 半平面で三角形を切る。交点の高さも辺上で線形に求める。
    for k in range(distance.shape[1]):
        d = distance[:, k]
        if d.max() < 0:
            return None
        if d.min() >= 0:
            continue
        temp = []
        for i in range(len(poly)):
            if (d[i] >= 0) != (d[i-1] >= 0):
                temp.append(poly[i-1] + (poly[i] - poly[i-1]) * d[i-1] / (d[i-1] - d[i]))
            if d[i] >= 0:
                temp.append(poly[i])
        poly = np.array(temp)
        distance = margins(poly)
    return poly


def contact(index, p, tri, studs, up):
    c, n, v, _ = studs[index]
    basis = frame(up, n)
    t = ((p - c) @ basis.T * 1000)[tri]
    a, b, d = t.transpose(1, 0, 2)
    normals = unit(np.cross(b - a, d - a))
    stud = (v - c) @ basis.T * 1000
    rim = stud[:36]
    side = np.roll(rim, -1, axis=0) - rim
    def margins(q):
        return cross2(side, q[:, None] - rim)

    faces = np.flatnonzero((t.min(1) < [27, 27, 10]).all(1) &
                           (t.max(1) > [-27, -27, -10]).all(1))
    coverage, footprint, boundary, folded = 0., [], [], []
    perimeter = np.zeros(len(rim))
    for i in faces:
        poly = clipped(t[i], margins)
        if poly is None or abs(area(poly)) < 1e-10:
            continue
        # #22 の旧頭の壁が裏を向く箇所も符号付き面積に含める。縁には達しない。
        distances = margins(poly)
        if normals[i, 2] < 0:
            assert distances.min() > 0
            folded.append(int(i))
        coverage += area(poly)
        footprint.extend(poly)
        for k in np.flatnonzero((distances < 1e-8).sum(0) == 2):
            start, end = poly[distances[:, k] < 1e-8]
            perimeter[k] += np.linalg.norm((end-start)[:2])
        for pt in poly[distances.min(1) < 1e-8]:
            boundary.append([np.degrees(np.arctan2(pt[1], pt[0])), i, *pt, *normals[i]])
    assert abs(coverage - area(rim)) < 1e-6
    assert np.allclose(perimeter, np.linalg.norm(side[:, :2], axis=1), atol=1e-7, rtol=0)
    np.savetxt(OUT / f'rim-{index}.csv', sorted(boundary), delimiter=',', fmt='%.7f',
               header='degrees,face,x,y,z,nx,ny,nz', comments='')
    z = np.asarray(footprint)[:, 2]
    h = np.asarray(boundary)[:, 4]
    # 頭と座金の表面全域で最も低いのは溝底。そこより低い外板は表へ出ない。
    floor = stud[36:-2, 2].min()
    result = dict(area_mm2=coverage, rim_mm=perimeter.sum(), buried_backfaces=folded,
                  z_mm=[z.min(), z.max()], rim_z_mm=[h.min(), h.max()],
                  overlap_mm=[h.min()-rim[0, 2], h.max()-rim[0, 2]],
                  minimum_back_overlap_mm=z.min()-rim[0, 2], top_clearance_bound_mm=floor-z.max())
    return result, basis, t, normals


def section(path, surface, head, pt):
    # 鋲中心と暗点を通る縦断面。r は中心から暗点方向への距離、z は座面からの高さ。
    axis = unit(pt[:2])
    lines = []
    for kind, mesh in enumerate((surface, head)):
        d = cross2(axis, mesh)
        keep = ((d.max(1) >= 0) & (d.min(1) < 0) &
                (mesh[:,:,2].min(1) < 10) & (mesh[:,:,2].max(1) > -10))
        for i in np.flatnonzero(keep):
            q, h = mesh[i], d[i]
            j = np.flatnonzero((h >= 0) != (np.roll(h, 1) >= 0))
            cut = q[j] + (q[j-1]-q[j]) * (h[j]/(h[j]-h[j-1]))[:,None]
            (r0,z0),(r1,z1) = sorted(zip(cut[:,:2] @ axis, cut[:,2]))
            if r1 > 0 and r0 < 55 and np.hypot(r1-r0,z1-z0) > 1e-8:
                lines.append([kind,r0,z0,r1,z1,i])
    np.savetxt(path, sorted(lines), fmt='%.7f', delimiter=',', comments='',
               header='is_stud,r0_mm,z0_mm,r1_mm,z1_mm,face')


def hits(t, origin, direction):
    # 光線を z 軸に置き、投影が原点を含む面だけを両面から検査。
    axis = frame([0., 1., 0.], direction)
    q = (t - origin) @ axis.T
    keep = ((q[:, :, :2].min(1) <= 0).all(1) & (q[:, :, :2].max(1) >= 0).all(1)
            & (q[:, :, 2].max(1) > .001))
    a, b, c = q[keep].transpose(1, 0, 2)
    w = np.column_stack([cross2(b, c), cross2(c, a), cross2(a, b)])
    valid = abs(w.sum(1)) > 1e-12
    w = w[valid] / w[valid].sum(1)[:, None]
    depth = (w * q[keep][valid, :, 2]).sum(1)
    return np.flatnonzero(keep)[valid][(w.min(1) >= -1e-9) & (depth > .001)].tolist()


def fill_check(studs, center, basis, pt, matrix):
    # v3/orbital_ship.py の機体固定の面光源を外接球で覆う。暗点を通る平面で
    # 鋲の全頂点と球が分離できれば、その鋲は光源のどの部分にも影を落とせない。
    scale = np.linalg.norm(matrix[:3, 0]) / 14.5
    assert abs(scale - .9333) < .001
    lamps = [('Ferric sky', (58.,165.,34.),128.,65.), ('Antisolar',(77.,-115.,34.),97.,26.)]
    phi = np.linspace(-np.pi, np.pi, 181)
    uv = np.column_stack([np.sin(phi), np.cos(phi)])
    result = {}
    for name, loc, width, height in lamps:
        source = (np.array(loc)/scale - center) @ basis.T * 1000 - pt
        radius = np.hypot(width,height) * 500 / scale
        checks = {}
        for i, (_, _, v, _) in studs.items():
            d = (v-center) @ basis.T * 1000 - pt
            front = d[d[:,2] > 0]
            if not len(front):
                continue
            slope = ((uv @ front[:,:2].T - .01) / front[:,2]).min(1)
            axes = unit(np.column_stack([uv, -slope]))
            axes = axes[(axes @ d.T).min(1) > 0]
            checks[i] = bool(len(axes) and (axes @ source).min() < -radius)
        result[name] = checks
    return result


def profile(trace, x, y, rail, center, basis, t, sun, eye):
    # brush07.surface の頂点属性を重心補間した値。ノイズ、バンプ、旧法線との
    # 混合前なので、ここでの角度は実際の最終シェーディング法線の角度ではない。
    base, mid = rail
    origin = (center-mid) @ base.T * 1000
    half = unit(eye+sun) @ basis @ base.T
    result = []
    def smooth(a):
        a = np.clip(a, 0., 1.)
        return a*a*(3.-2.*a)
    for row in trace[(trace[:,1] == y) & (abs(trace[:,0] - x) <= 4)]:
        point = row[4:7]
        face = int(row[3])
        u,v,_ = ((t[face] @ basis) @ base.T + origin).T
        weights = np.linalg.solve([u, v, np.ones(3)], [*point[:2], 1.])
        edge = np.clip((u - np.where(u > 0., 44.-.003*v, -39.))/41., -1., 1.)
        dx = -.047 + .149*edge + .106*edge**3
        dy = .004 + .016*np.sin(v*.05 + u*.033)
        rib = unit(weights @ unit(np.c_[dx, dy, np.ones(3)]))
        swage = smooth((1.-np.linalg.norm((point-origin+[16,28,1])/[27,32,12]))/.49)
        spot = smooth((1.-np.linalg.norm((point-origin+[4,34,.5])/[21,22,11]))/.78)
        angle = np.degrees(np.arccos(np.clip(half @ rib, -1., 1.)))
        result.append([*row[:4],swage,spot,*rib,angle])
    return result


def survey(studs, rail, basis, t, normals):
    center = studs[5][0]
    base, mid = rail
    heads = {i: ((v - center) @ basis.T * 1000)[f] for i, (_, _, v, f) in studs.items()}
    result, profiles = {}, []
    for f, x, y in [(179,816,480), (181,822,471), (184,835,459), (190,872,429), (197,914,396)]:
        state = json.loads((TAKE / f'frames/{f:04}.json').read_text())['state']
        matrix = np.array(state['view']['actual']['AURORA_ROOT']['matrix'])
        inv = np.linalg.inv(matrix)
        sun = unit(inv[:3,:3] @ state['sun']['axis']) @ basis.T
        trace = np.loadtxt(INPUT / f'trace-{f}.csv', delimiter=',', skiprows=1)
        cam = state['view']['camera']['camera_world']
        eye = unit((inv @ cam)[:3,3]-center) @ basis.T
        profiles.extend([[f,*line] for line in profile(trace,x,y,rail,center,basis,t,sun,eye)])
        row, = trace[(trace[:,0] == x) & (trace[:,1] == y)]
        face = int(row[3])
        pt = (row[4:7] @ base + (mid-center)*1000) @ basis.T
        pt[2] -= ((pt-t[face,0]) @ normals[face]) / normals[face,2]
        section(OUT / f'section-{f}.csv', t, heads[5], pt)
        # 太陽円盤全体に対し、各頂点から受光高さまでの最大投影半径を上から押さえる。
        slope = np.tan(np.arccos(sun[2]) + .5 * state['sun']['angle'])
        hv = heads[5].reshape(-1, 3)
        reach = (np.linalg.norm(hv[:,:2], axis=1) + slope * np.maximum(0., hv[:,2]-pt[2])).max()
        edge = t[113233, 2] - t[113233, 1]
        result[f] = dict(pixel=[x,y], face=face, xyz_mm=pt.tolist(), sun=sun.tolist(),
            edge_distance_mm=abs(cross2(edge,pt-t[113233,1]))/np.linalg.norm(edge[:2]),
            radius_mm=np.linalg.norm(pt[:2]), shadow_radius_bound_mm=reach,
            separated_from_fill=fill_check(studs, center, basis, pt, matrix),
            hull_hits=hits(t, pt, sun), stud_hits=[i for i,h in heads.items() if hits(h,pt,sun)])
    np.savetxt(OUT / 'profile.csv', profiles, fmt='%.6f', delimiter=',', comments='',
               header='frame,x,y,Y,face,swage,spot,rib_u,rib_v,rib_z,half_angle_deg')
    return result


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    p, tri, studs, rail, errors = geometry()
    report = dict(center_error_mm=errors, contact={})
    for i in (22, 5):
        report['contact'][i], basis, t, normals = contact(i, p, tri, studs, rail[0][1])
    report['section'] = survey(studs, rail, basis, t, normals)
    report['faces'] = {i: dict(vertices_mm=t[i].tolist(), normal=normals[i].tolist(),
                       degrees_to_113236=np.degrees(np.arccos(np.clip(normals[i] @ normals[113236], -1, 1))))
                       for i in (113233, 113236, 113238)}
    (OUT / 'contact.json').write_text(json.dumps(report, indent=2) + '\n')
