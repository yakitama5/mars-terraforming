"""Claude Code Opus 5.6 分担。断面を材料別に回転し閉じた部品にする。"""
import math
from collections import Counter


def volume(verts, faces):
    ox, oy, oz = verts[0]
    p = [(x - ox, y - oy, z - oz) for x, y, z in verts]
    terms = []
    for f in faces:
        ax, ay, az = p[f[0]]
        for i, j in zip(f[1:], f[2:]):
            (bx, by, bz), (cx, cy, cz) = p[i], p[j]
            terms.append(ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz)
                         + az * (bx * cy - by * cx))
    return math.fsum(terms) / 6


def check_mesh(verts, faces):
    edges = Counter(e for f in faces for e in zip(f, f[1:] + f[:1]))
    if any(n != 1 or a == b or (b, a) not in edges for (a, b), n in edges.items()):
        raise ValueError("閉多様体ではありません")
    if {i for f in faces for i in f} != set(range(len(verts))):
        raise ValueError("未使用または範囲外の頂点があります")
    if not volume(verts, faces) > 0:
        raise ValueError("体積が正ではありません")


def lathe(profile, segments=96):
    pts = [tuple(p) for p in profile]
    if type(segments) is not int or segments < 3:
        raise ValueError("segments は3以上の整数が必要です")
    if len(pts) < 3 or any(len(p) != 3 for p in pts):
        raise ValueError("(r, z, tag) が3点以上必要です")
    for r, z, tag in pts:
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in (r, z)):
            raise ValueError("r, z は有限の実数が必要です")
        if type(tag) is not int:
            raise ValueError("tag は整数が必要です")
    if pts[0][0] != 0 or pts[-1][0] != 0 or any(p[0] <= 0 for p in pts[1:-1]):
        raise ValueError("半径は両端のみ0、途中は正が必要です")
    if len({p[:2] for p in pts}) != len(pts):
        raise ValueError("同一点があります")

    n = segments
    circle = [(math.cos(math.tau * j / n), math.sin(math.tau * j / n)) for j in range(n)]
    verts, rings = [], []
    for r, z, _ in pts:
        start = len(verts)
        if r == 0:
            verts.append((0.0, 0.0, float(z)))
            rings.append([start] * n)
        else:
            verts.extend((r * c, r * s, float(z)) for c, s in circle)
            rings.append(list(range(start, start + n)))
    faces, materials = [], []
    for a, b, (_, _, tag) in zip(rings, rings[1:], pts):
        for j in range(n):
            k = (j + 1) % n
            quad = (a[j], a[k], b[k], b[j])
            faces.append(tuple(dict.fromkeys(quad)))  # 極では三角形に縮退
            materials.append(tag)
    check_mesh(verts, faces)
    return verts, faces, materials


def self_test():
    cylinder = [(0, 0, 1), (1, 0, 2), (1, 1, 3), (0, 1, 0)]
    cup = [(0, 0, 5), (1, 0, 6), (1.5, 1, 7), (1.2, 1, 8), (1, 0.3, 9), (0, 0.3, 0)]
    for prof in (cylinder, cup):
        for n in (3, 4, 17, 96):
            verts, faces, mats = lathe(prof, n)
            area = n / 2 * math.sin(math.tau / n)
            expected = area if prof is cylinder else area / 3 * sum(
                (q[1] - p[1]) * (p[0] ** 2 + p[0] * q[0] + q[0] ** 2)
                for p, q in zip(prof, prof[1:]))
            assert math.isclose(volume(verts, faces), expected, rel_tol=1e-12)
            assert len(verts) == 2 + n * (len(prof) - 2)
            assert mats == [p[2] for p in prof[:-1] for _ in range(n)]
            sizes = [3] * n + [4] * (n * (len(prof) - 3)) + [3] * n
            assert [len(f) for f in faces] == sizes
    bad = [
        ([], 96), (cylinder[:2], 96), (cylinder, 2), (cylinder[::-1], 96),
        ([(0.1, 0, 1)] + cylinder[1:], 96), (cylinder[:-1] + [(1, 2, 0)], 96),
        ([(0, 0, 1), (-1, 0, 1), (0, 1, 0)], 96),
        ([(0, 0, 1), (1, 0, 1), (0, 0.5, 1), (0, 1, 0)], 96),
        ([(0, 0, 1), (1, 0, 1), (1, 0, 2), (0, 1, 0)], 96),
        ([(0, 0, 1), (math.nan, 0, 1), (0, 1, 0)], 96),
        ([(0, 0, 1.5), (1, 0, 1), (0, 1, 0)], 96),
    ]
    for prof, n in bad:
        try:
            lathe(prof, n)
        except ValueError:
            continue
        raise AssertionError(f"ValueError が出ません: {prof}, {n}")


if __name__ == "__main__":
    self_test()
    print("OK")
