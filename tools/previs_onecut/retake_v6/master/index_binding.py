import json
import numpy as np


def _points(x, name):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != 3:
        raise ValueError(f"{name}: 形状は (*, 3) が必要: {x.shape}")
    if not np.isfinite(x).all():
        raise ValueError(f"{name}: NaN/inf を含む")
    return x


def _indices(x, cols, limit, name):
    x = np.asarray(x)
    if x.ndim != 2 or x.shape[1] != cols:
        raise ValueError(f"{name}: 形状は (*, {cols}) が必要: {x.shape}")
    if not np.issubdtype(x.dtype, np.integer):
        raise TypeError(f"{name}: 整数型が必要: {x.dtype}")
    if x.size and x.min() < 0:
        raise IndexError(f"{name}: 負の索引 {x.min()}")
    if x.size and x.max() >= limit:
        raise IndexError(f"{name}: 範囲外の索引 {x.max()} (上限 {limit - 1})")
    return x.astype(np.int64)


def _longest(p, edges):
    if len(edges) == 0:
        return {"length": None, "edge": None}
    d = np.linalg.norm(p[edges[:, 0]] - p[edges[:, 1]], axis=1)
    k = int(d.argmax())
    return {"length": float(d[k]), "edge": k}


def inspect_binding(a, b, i, w, edges, tol=1e-4):
    """同じ索引 i を旧 a と新 b に適用して比較する。距離は入力の単位のまま。
    実際の変形でも値は増えるため、移動数と最大辺長の急増を併せて判断する。"""
    if not (np.isfinite(tol) and tol >= 0):
        raise ValueError("tol: 有限の非負値が必要")
    a, b, w = _points(a, "a"), _points(b, "b"), _points(w, "w")
    # i は両方のメッシュを参照するので、少ない方の点数を上限とする
    i = _indices(i, 3, min(len(a), len(b)), "i")
    if len(i) == 0 or i.shape != w.shape:
        raise ValueError(f"i と w は同形かつ1行以上が必要: {i.shape}, {w.shape}")
    err = np.abs(w.sum(axis=1) - 1.0)
    if err.max() > 1e-5:
        raise ValueError(f"w: 行 {int(err.argmax())} の和が1からずれている")
    edges = _indices(edges, 2, len(i), "edges")

    u = np.unique(i)
    dv = np.linalg.norm(b[u] - a[u], axis=1)
    pa = np.einsum("mk,mkd->md", w, a[i])
    pb = np.einsum("mk,mkd->md", w, b[i])
    dp = np.linalg.norm(pb - pa, axis=1)
    return {
        "tol": float(tol),
        "vertices": {
            "unique": int(len(u)), "moved": int((dv > tol).sum()),
            "max": float(dv.max()), "median": float(np.median(dv)),
        },
        "points": {
            "count": int(len(dp)), "moved": int((dp > tol).sum()),
            "max": float(dp.max()), "median": float(np.median(dp)),
        },
        "longest_edge": {"old": _longest(pa, edges), "new": _longest(pb, edges)},
    }


def _self_test():
    a = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [9, 9, 9]], float)
    i = np.array([[0, 1, 2], [1, 3, 2]])
    w = np.array([[0.2, 0.3, 0.5], [0.6, 0.6, -0.2]])
    e = np.array([[0, 1]])

    same = inspect_binding(a, a.copy(), i, w, e)
    assert same["vertices"] == {"unique": 4, "moved": 0, "max": 0.0, "median": 0.0}
    assert same["points"]["moved"] == 0 and same["points"]["max"] == 0.0
    assert same["longest_edge"]["old"] == same["longest_edge"]["new"]

    # 頂点 0 と 4 の入替: 形状は同じでも番号のすり替わりとして検知する
    swapped = inspect_binding(a, a[[4, 1, 2, 3, 0]], i, w, e)
    assert swapped["vertices"]["moved"] == 1 and swapped["points"]["moved"] == 1
    assert np.isclose(swapped["vertices"]["max"], np.sqrt(243))
    assert swapped["longest_edge"]["new"]["length"] > swapped["longest_edge"]["old"]["length"]
    json.dumps(swapped, allow_nan=False)

    # 点数が違っても、参照範囲が有効なら比較できる
    assert inspect_binding(a, a[:4], i, w, e)["vertices"]["moved"] == 0

    bad = a.copy()
    bad[0, 0] = np.nan
    for args in ((a, bad, i, w, e), (a, a, i - 1, w, e), (a, a[:3], i, w, e),
                 (a, a, i, w + 0.1, e), (a, a, i, w, e + 1)):
        try:
            inspect_binding(*args)
        except (ValueError, IndexError):
            continue
        raise AssertionError("不正な入力で例外が出なかった")


if __name__ == "__main__":
    _self_test()
    print("OK")
