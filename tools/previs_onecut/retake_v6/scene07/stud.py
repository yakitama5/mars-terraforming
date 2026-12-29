import numpy as np

# ---- 寸法(すべて radius 単位)----
WASHER_R, WASHER_T = 1.0, 0.11   # 座金の外周半径と厚み
CHAMFER = 0.028                  # 面取り幅(座金外周と頭の肩で共通)
HEAD_R, HEAD_H = 0.73, 0.34      # 頭の半径と、取付面からの総高
CROWN_H = 0.07                   # 球面クラウンの膨らみ
BACK_Z = -0.07                   # 裏面(取付面より下に埋まる)
CROWN_SEG = 5                    # クラウンの半径方向の分割数

BODY, BEVEL, GROOVE = 0, 1, 2


def _profile():
    """母線の (r, z) 列と、隣り合う点を結ぶ帯ごとのゾーンを返す。

    裏面の外周から外側、上面、頭頂の順に進む。軸上の2点(極)は含めない。
    """
    a = HEAD_R - CHAMFER                      # クラウン外縁の半径
    z_edge = HEAD_H - CROWN_H                 # クラウン外縁の高さ
    R = (a * a + CROWN_H ** 2) / (2 * CROWN_H)  # クラウンの球半径

    # (r, z, 直前の点からこの点までの帯のゾーン)
    pts = [
        (WASHER_R, BACK_Z, BODY),                       # 始点(ゾーンは未使用)
        (WASHER_R, WASHER_T - CHAMFER, BODY),           # 座金の側面
        (WASHER_R - CHAMFER, WASHER_T, BEVEL),          # 座金の面取り
        (0.800, WASHER_T, BODY),                        # 座金の上面
        (0.785, 0.088, GROOVE),                         # 溝の外壁
        (0.765, 0.080, GROOVE),
        (0.745, 0.080, GROOVE),                         # 溝の底
        (HEAD_R, 0.088, GROOVE),
        (HEAD_R, WASHER_T, GROOVE),                     # 溝の内壁
        (HEAD_R, z_edge - CHAMFER, BODY),               # 頭の側面
        (a, z_edge, BEVEL),                             # 頭の肩の面取り
    ]
    # 球面クラウン(頂点の極は stud 側で追加)
    for k in range(CROWN_SEG - 1, 0, -1):
        r = a * k / CROWN_SEG
        pts.append((r, HEAD_H - (R - np.sqrt(R * R - r * r)), BODY))

    rz = np.array([p[:2] for p in pts], dtype=np.float64)
    band_zone = np.array([p[2] for p in pts[1:]], dtype=np.int64)
    return rz, band_zone


def stud(centre, axis, radius, n=32):
    """座金付き低頭リベットを単一の閉じた回転体として生成する。

    centre : 取付面(z=0)の中心
    axis   : 外向き法線(正規化は不要)
    radius : 座金の外周半径
    n      : 周方向の分割数(3以上)
    戻り値 : verts float64[N,3], faces int[M,3](外向き), zones int[M]
    """
    centre = np.asarray(centre, dtype=np.float64)
    w = np.asarray(axis, dtype=np.float64)
    if centre.shape != (3,) or w.shape != (3,):
        raise ValueError("centre と axis は長さ3のベクトルにしてください")
    if not (np.isfinite(centre).all() and np.isfinite(w).all()):
        raise ValueError("centre と axis は有限値にしてください")
    length = np.linalg.norm(w)
    if length == 0:
        raise ValueError("axis がゼロベクトルです")
    if not (np.isfinite(radius) and radius > 0):
        raise ValueError("radius は正の有限値にしてください")
    if int(n) != n or n < 3:
        raise ValueError("n は3以上の整数にしてください")
    n = int(n)
    w = w / length

    # 右手系の正規直交基底 (u, v, w)。軸と最も平行でない座標軸から作る
    helper = np.zeros(3)
    helper[np.argmin(np.abs(w))] = 1.0
    u = np.cross(helper, w)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)

    rz, band_zone = _profile()
    m = len(rz)

    # ---- 頂点:全リング、裏面の極、頭頂の極の順 ----
    t = 2 * np.pi * np.arange(n) / n
    r, z = rz[:, 0:1], rz[:, 1:2]
    local = np.stack([r * np.cos(t), r * np.sin(t),
                      np.broadcast_to(z, (m, n))], axis=-1).reshape(-1, 3)
    local = np.vstack([local, [0.0, 0.0, BACK_Z], [0.0, 0.0, HEAD_H]])
    verts = centre + radius * (local @ np.stack([u, v, w]))
    bottom, top = m * n, m * n + 1

    # ---- 面:法線が外を向く巻き順 ----
    j = np.arange(n)
    k = (j + 1) % n          # 継ぎ目は頂点を共有して閉じる
    faces, zones = [], []

    # 裏面のふた
    faces.append(np.stack([np.full(n, bottom), k, j], axis=1))
    zones.append(np.full(n, BODY))

    # 側面の帯(四角形を三角形2枚に分割)
    for i, zone in enumerate(band_zone):
        lo, hi = i * n, (i + 1) * n
        faces.append(np.stack([lo + j, lo + k, hi + k], axis=1))
        faces.append(np.stack([lo + j, hi + k, hi + j], axis=1))
        zones.append(np.full(2 * n, zone))

    # クラウン頂部
    last = (m - 1) * n
    faces.append(np.stack([last + j, last + k, np.full(n, top)], axis=1))
    zones.append(np.full(n, BODY))

    return (verts,
            np.concatenate(faces).astype(np.int64),
            np.concatenate(zones).astype(np.int64))


# ======================== テスト ========================

def _check_profile():
    """母線が軸に触れず、自己交差しないことを確認する。

    単純な母線を軸まわりに回すので、これが立体の自己交差なしの根拠になる。
    """
    rz, _ = _profile()
    assert (rz[:, 0] > 0).all()
    p = np.vstack([[0.0, BACK_Z], rz, [0.0, HEAD_H]])

    def orient(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    for i in range(len(p) - 1):
        for q in range(i + 2, len(p) - 1):   # 隣接する線分は除く
            a, b, c, d = p[i], p[i+1], p[q], p[q+1]
            hit = (orient(a, b, c) * orient(a, b, d) <= 0 and
                   orient(c, d, a) * orient(c, d, b) <= 0)
            assert not hit, f"母線の線分 {i} と {q} が交差"


def _check_mesh(centre, axis, radius, n):
    verts, faces, zones = stud(centre, axis, radius, n)

    # 型、形状、添字
    assert verts.dtype == np.float64 and verts.shape[1] == 3
    assert np.issubdtype(faces.dtype, np.integer) and faces.shape[1] == 3
    assert np.issubdtype(zones.dtype, np.integer)
    assert zones.shape == (len(faces),)
    assert set(zones.tolist()) == {BODY, BEVEL, GROOVE}
    assert np.array_equal(np.unique(faces), np.arange(len(verts)))

    # 有向辺はそれぞれ一回だけ現れ、逆向きの辺も必ず一回ある
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges = set(map(tuple, e.tolist()))
    assert len(edges) == len(e), "同じ向きの辺が重複"
    assert all((b, a) in edges for a, b in edges), "開いた辺がある"

    # 連結成分が一つ
    label = np.arange(len(verts))
    while True:
        new = label.copy()
        np.minimum.at(new, e[:, 0], label[e[:, 1]])
        if np.array_equal(new, label):
            break
        label = new
    assert (label == 0).all(), "複数の部品に分かれている"

    # オイラー標数 2(球と同相、貫通穴なし)
    assert len(verts) - len(e) // 2 + len(faces) == 2

    # 以降は中心基準、radius 単位で調べる
    c = np.asarray(centre, dtype=float)
    w = np.asarray(axis, dtype=float)
    w = w / np.linalg.norm(w)
    p = (verts - c) / radius
    tri = p[faces]

    # ゼロ面積なし
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    assert (0.5 * np.linalg.norm(normal, axis=1) > 1e-8).all()

    # 符号付き体積が正で、正n角形断面の理論値と一致
    vol = np.einsum("ij,ij->i", tri[:, 0],
                    np.cross(tri[:, 1], tri[:, 2])).sum() / 6
    assert vol > 0
    rz, _ = _profile()
    q = np.vstack([[0.0, BACK_Z], rz, [0.0, HEAD_H]])
    r0, r1, dz = q[:-1, 0], q[1:, 0], np.diff(q[:, 1])
    expected = (0.5 * n * np.sin(2 * np.pi / n)
                * (dz * (r0*r0 + r0*r1 + r1*r1)).sum() / 3)
    assert np.isclose(vol, expected, rtol=1e-8)

    # 寸法
    h = p @ w
    rad = np.linalg.norm(p - h[:, None] * w, axis=1)
    assert np.isclose(h.min(), BACK_Z) and np.isclose(h.max(), HEAD_H)
    assert np.isclose(rad.max(), WASHER_R)
    assert np.isclose(rad[h > WASHER_T + 1e-6].max(), HEAD_R)

    # 面取りの法線は軸方向にも半径方向にも外を向く
    mid = tri.mean(axis=1)
    radial = mid - (mid @ w)[:, None] * w
    bevel = zones == BEVEL
    assert (normal[bevel] @ w > 0).all()
    assert (np.einsum("ij,ij->i", normal, radial)[bevel] > 0).all()

    # 溝は座金の上面より上に出ない
    assert h[faces[zones == GROOVE]].max() <= WASHER_T + 1e-8


def test_stud():
    _check_profile()
    cases = [
        ((0, 0, 0), (0, 0, 1), 1.0, 32),
        ((0, 0, 0), (0, 0, -1), 1.0, 32),
        ((1, -2, 3), (1, 0, 0), 0.05, 24),
        ((-4, 5, 0.5), (0, -3, 0), 2.5, 7),
        ((0.3, 0.2, -0.1), (1, 2, -3), 0.012, 64),
        ((0, 0, 0), (1e-9, 0, 1), 1.0, 3),
    ]
    for case in cases:
        _check_mesh(*case)

    # 不正な入力は拒否する
    for bad in [((0, 0, 0), (0, 0, 0), 1.0, 32),
                ((0, 0, 0), (0, 0, 1), 0.0, 32),
                ((0, 0, 0), (0, 0, 1), 1.0, 2)]:
        try:
            stud(*bad)
        except ValueError:
            continue
        raise AssertionError(f"不正な入力が通った: {bad}")


if __name__ == "__main__":
    test_stud()
    print("全テスト合格")
