"""5スレッドと自動の袖口で、同じ頂点・面・行列を持つことを比較する。"""
import json
import numpy as np
from run import STORE, PROOF, SHOTS, sha

DATA = STORE/'research'


def read(file):
    return json.loads(file.read_text())


def ordered_faces(tri):
    # 面の先頭だけを回転。裏返りは許さない。
    start = np.argmin(tri, axis=1)
    indices = (start[:, None]+np.arange(3)) % 3
    values = np.take_along_axis(tri, indices, axis=1)
    return values[np.lexsort(values.T)]


def main():
    fixed = read(DATA/'counts5.json')
    auto = read(DATA/'countsAuto.json')
    assert all(r['native'] for r in fixed)
    assert all(r['capture'] for r in auto)
    permutations, summary = {}, []
    with np.load(DATA/'counts5.npz') as x, np.load(DATA/'countsAuto.npz') as y:
        for engine in ('BLENDER_WORKBENCH', 'CYCLES'):
            for f in SHOTS:
                for side in ('band', 'linen'):
                    key = f'{engine}_{f}_{side}_'
                    assert np.array_equal(x[key+'matrix'], y[key+'matrix'])
                    a, b = x[key+'xyz'], y[key+'xyz']
                    assert len(np.unique(a, axis=0)) == len(a)
                    i, j = np.lexsort(a.T), np.lexsort(b.T)
                    assert np.array_equal(a[i], b[j])
                    to_fixed = np.empty_like(i)
                    to_fixed[i] = j
                    assert np.array_equal(a, b[to_fixed])
                    if side in permutations:
                        assert np.array_equal(permutations[side], to_fixed)
                    else:
                        permutations[side] = to_fixed
                    tf = ordered_faces(x[key+'triangles'])
                    ta = ordered_faces(np.argsort(to_fixed)[y[key+'triangles']])
                    assert np.array_equal(tf, ta)
                    summary.append(dict(engine=engine, frame=f, key=side,
                                        vertices=len(a), triangles=len(tf),
                                        reordered=int(np.count_nonzero(i != j)),
                                        max_error_mm=0., oriented_triangles_equal=True))
    np.savez_compressed(PROOF/'order.npz', **permutations)
    results = dict(samples=len(summary), frames=list(SHOTS), rows=summary,
                   checks={str(p.relative_to(STORE)): sha(p) for p in
                           (PROOF/'order.npz', DATA/'counts5.npz', DATA/'countsAuto.npz',
                            DATA/'counts5.json', DATA/'countsAuto.json')})
    (PROOF/'order.json').write_text(json.dumps(results, indent=2)+'\n')
    print('VERIFIED', len(summary), summary[:2])


if __name__ == '__main__':
    main()
