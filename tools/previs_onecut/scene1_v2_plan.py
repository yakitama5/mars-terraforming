"""Scene 1 v2 の軌道計画（純 numpy。Blender 外でも検算できる）。

絵コンテ Frame 02〜04 の画面座標・距離から船/火星/カメラを逆算し、全 264 フレームの
  - カメラの向き（方向空間の slerp。位置空間ブレンドは使わない）
  - カメラ→船ベクトル（近接区間は船座標系、遠方は極座標。f95〜135 でブレンド）
  - 船の姿勢（機首=進行方向、ゆるいロール）
  - 焦点距離・ロール・DoF 合焦距離
を返す。座標はワールド Z-up、カメラは原点基準。長さは m。

Gate 1 レビュー反映:
  H1 追い越し軌道 / H2 距離は対数空間 / H3 F1・F2 で火星を画角外へ /
  H5 注視は方向 slerp / M8 焦点距離の変化はパン中に隠す / M9 並進は f40〜130 に集中
"""
from __future__ import annotations

import math

import numpy as np

FPS = 24
F_END = 264
SENSOR_W = 36.0
SENSOR_H = 20.25

SHIP_LEN_M = 36.0
MARS_DIST_M = 70_000.0
MARS_RADIUS_M = 17_400.0          # 見かけ直径 ≒ 28.8°

# 火星方向 / 船の初期進行方向（方位は +Y から右へ、仰角は上へ）
M_AZ, M_EL = 60.0, 30.0
D0_AZ, D0_EL = 16.0, 28.0
V1_AZ, V1_EL = -36.0, -3.0        # F1 の視線（火星から ≥ 54° 離す）

F_NEAR = 80      # 船尾がカメラ面を通過（最接近）
F_F3 = 158       # Frame 03
F_F4 = 210       # Frame 04（構図確定）
F_TITLE0, F_TITLE1 = 196, 222


def az_el(az: float, el: float) -> np.ndarray:
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def ease(a: float, b: float, x: float) -> float:
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * u * (u * (u * 6 - 15) + 10)


def slerp(a, b, t):
    a, b = unit(a), unit(b)
    d = float(np.clip(a @ b, -1, 1))
    th = math.acos(d)
    if th < 1e-6:
        return a
    return unit((math.sin((1 - t) * th) * a + math.sin(t * th) * b) / math.sin(th))


def cam_basis(aim, roll_deg: float = 0.0):
    """aim から (right, up, aim)。Z-up 基準、roll は視線まわり。"""
    a = unit(aim)
    r = unit(np.cross(a, [0, 0, 1.0]))
    u = np.cross(r, a)
    c, s = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
    return c * r + s * u, -s * r + c * u, a


def screen_xy(dirv, aim, focal, roll=0.0):
    """方向ベクトルの画面座標(0..1, 左上原点)。カメラ後方なら None。"""
    r, u, a = cam_basis(aim, roll)
    z = dirv @ a
    if z <= 1e-6:
        return None
    x = (dirv @ r) / z
    y = (dirv @ u) / z
    return (0.5 + x * focal / (2 * SENSOR_W / 2), 0.5 - y * focal / (2 * SENSOR_H / 2))


def dir_from_screen(aim, focal, sx, sy, roll=0.0):
    """画面座標(sx,sy)に見える方向ベクトル。"""
    r, u, a = cam_basis(aim, roll)
    tx = (sx - 0.5) * 2 * (SENSOR_W / 2) / focal
    ty = (0.5 - sy) * 2 * (SENSOR_H / 2) / focal
    return unit(a + tx * r + ty * u)


def aim_for_screen(target_dir, focal, sx, sy):
    """target_dir が画面(sx,sy)に来る視線を反復で求める（ロール 0）。"""
    aim = unit(target_dir)
    for _ in range(30):
        p = screen_xy(target_dir, aim, focal)
        if p is None:
            break
        ex, ey = (p[0] - sx), (p[1] - sy)
        if abs(ex) < 1e-6 and abs(ey) < 1e-6:
            break
        r, u, a = cam_basis(aim)
        dx = ex * (SENSOR_W / focal)       # tan 空間
        dy = -ey * (SENSOR_H / focal)
        aim = unit(a + dx * r + dy * u)
    return aim


# ------------------------------------------------------------------ 焦点距離
def focal(f: float) -> float:
    # F1〜F2: 28mm（近接を誇張）。パン最中(f95〜140)に 28→46。F4 へ向けて 46→35。
    w1 = ease(90, 150, f)
    w2 = ease(150, 200, f)
    return (28.0 + (46.0 - 28.0) * w1) + (35.0 - 46.0) * w2 + 1.5 * ease(205, 264, f)   # F4 のごく遅いプッシュ


# ------------------------------------------------------------------ 船の姿勢・向き
MARS_DIR = az_el(M_AZ, M_EL)
D0 = az_el(D0_AZ, D0_EL)


def camera_position(f):
    t = ease(30, 150, f)
    v = 1 - t
    right = unit(np.cross(D0, [0, 0, 1]))
    x, y, z = (3*v*v*t*np.array([0.6, 1, 1.2]) +
               3*v*t*t*np.array([2.4, 5, 1.6]) + t**3*np.array([1.2, 9, 0.5]))
    return x*right + y*D0 + z*np.cross(right, D0)


def relative(f):
    return ship_rel(f) - camera_position(f)


def heading(f: float) -> np.ndarray:
    """進行方向。遠方で火星へゆるく曲げる（見えない距離で）。"""
    turn = slerp(D0, az_el(78, 44), ease(95, 165, f))
    return slerp(turn, MARS_DIR, ease(165, 218, f))


def ship_basis(f: float):
    fwd = heading(f)
    r = unit(np.cross(fwd, [0, 0, 1.0]))
    u = np.cross(r, fwd)
    roll = math.radians(4.0 - 9.0 * ease(10, 170, f) + 1.2 * math.sin(f / 31.0))
    r2 = math.cos(roll) * r + math.sin(roll) * u
    u2 = -math.sin(roll) * r + math.cos(roll) * u
    return r2, fwd, u2      # 船ローカル x,y,z


# ------------------------------------------------------------------ カメラ→船
def ship_frame_cam_offset(f: float):
    """近接区間: 船座標系でのカメラ位置 (x右舷, y船首方向, z上)。"""
    d = 80.0 - f
    y = -16.0 + d + 0.0016 * d * d if f <= F_NEAR else -16.0 - 20.0 * (math.exp(0.05 * (f - F_NEAR)) - 1.0)
    x = 9.5 + 2.2 * ease(40, 130, f) + 0.7 * math.sin(2 * math.pi * f / 190.0)
    z = 5.0 + 2.5 * ease(50, 130, f) + 0.5 * math.sin(2 * math.pi * f / 150.0 + 1.0)
    return np.array([x, y, z])


def near_rel(f: float) -> np.ndarray:
    r, fw, u = ship_basis(f)
    x, y, z = ship_frame_cam_offset(f)
    return -(x * r + y * fw + z * u)


def _far_anchor_dirs():
    """F3/F4 アンカー（視線＝火星位置から逆算）と船方向。"""
    v3 = aim_for_screen(MARS_DIR, 46.0, 0.77, 0.30)
    d3 = dir_from_screen(v3, 46.0, 0.39, 0.41)
    v4 = aim_for_screen(MARS_DIR, 35.0, 0.50, 0.50)
    d4 = dir_from_screen(v4, 35.0, 0.40, 0.62)
    return v3, d3, v4, d4


V3, S3, V4, S4 = _far_anchor_dirs()


def far_dist(f: float) -> float:
    d = 20.0 * math.exp(0.05 * (f - F_NEAR) - 0.26 * ease(120, 159, f))
    # 対数距離の速度を20fで減速し、接線を連続に保つ。
    start = F_F4 - 20
    t = min(20, max(0, f - start))
    return d * math.exp(-0.0485 * (t*t / 40 + max(0, f - F_F4)))


def far_dir(f: float) -> np.ndarray:
    n = near_rel(max(f, 110))
    d110 = unit(n)
    if f <= F_F3:
        return slerp(d110, S3, ease(110, F_F3, f))
    return slerp(S3, S4, ease(F_F3, F_F4, f))


def ship_rel(f: float) -> np.ndarray:
    """カメラ→船中心ベクトル（ワールド）。"""
    n = near_rel(f)
    if f <= 95:
        return n
    far = far_dir(f) * far_dist(f)
    w = ease(95, 135, f)
    return (1 - w) * n + w * far


# ------------------------------------------------------------------ カメラ視線
def aim_track(f: float) -> np.ndarray:
    """船を追う視線。船の画面位置を f80 付近で左下に置く。"""
    rel = 0.86 * relative(f) + 0.14 * (ship_rel(f - 4) - camera_position(f))
    sx = 0.45 + 0.01 * ease(80, 135, f)
    sy = 0.41 + 0.05 * ease(80, 135, f)
    return aim_for_screen(unit(rel), focal(f), sx, sy)


V1 = az_el(V1_AZ, V1_EL)


def cam_aim(f: float) -> np.ndarray:
    # 星野のみの間も、ごくゆるい漂流（0.4°程度）
    drift = az_el(V1_AZ + 0.6 * math.sin(f / 37.0), V1_EL + 0.4 * math.sin(f / 53.0 + 1.0))
    # 通過中(f45〜75)は船中心を追わず、あらかじめ決めた滑らかな回頭で船を画面内に滑り込ませる
    pre = slerp(drift, aim_track(88), ease(25, 88, f))
    a = slerp(pre, aim_track(f), ease(84, 104, f))
    a = slerp(a, V3, ease(100, F_F3 + 2, f))
    a = slerp(a, V4, ease(F_F3, 200, f))
    return a


def cam_roll(f: float) -> float:
    """度。f190 で 0 に収束。無重力の漂い + 横加速度バンク。"""
    base = 1.6 * math.sin(2 * math.pi * f / 210.0 + 0.4) + 1.0 * math.sin(2 * math.pi * f / 97.0)
    bank = -2.2 * math.sin(math.pi * ease(50, 125, f))
    return (base + bank - 1.8 * ease(14, 174, f)) * (1.0 - ease(150, 200, f))


def dof_focus(f: float) -> float:
    d = float(np.linalg.norm(relative(f)))
    return min(d, 400.0) if f < 150 else 400.0 + 20000.0 * ease(150, 200, f)


def dof_fstop(f: float) -> float:
    # 近接(f50〜110)だけ浅く、以降はパンフォーカス寄りへ連続的に絞る
    return 5.6 + 26.0 * ease(105, 175, f)


def title_alpha(f: float) -> float:
    return ease(F_TITLE0, F_TITLE1, f)


def fade_in(f: float) -> float:
    return ease(1, 18, f)


# ------------------------------------------------------------------ 検算
def angular_speed_deg_per_s():
    prev = cam_aim(1)
    out = []
    for f in range(2, F_END + 1):
        a = cam_aim(f)
        out.append(math.degrees(math.acos(float(np.clip(prev @ a, -1, 1)))) * FPS)
        prev = a
    return np.array(out)


def audit(verbose: bool = True) -> dict:
    res = {}
    ang = []
    min_mars_sep = 1e9
    for f in range(1, F_END + 1):
        aim = cam_aim(f)
        fl = focal(f)
        hdiag = math.degrees(math.atan(math.hypot(SENSOR_W / 2 / fl, SENSOR_H / 2 / fl)))
        sep = math.degrees(math.acos(float(np.clip(aim @ MARS_DIR, -1, 1))))
        ang_r = math.degrees(math.asin(MARS_RADIUS_M / MARS_DIST_M))
        if f <= 100:
            min_mars_sep = min(min_mars_sep, sep - ang_r * 1.03 - hdiag)
    res["mars_margin_deg_f1_100(>0 OK)"] = round(min_mars_sep, 2)
    w = angular_speed_deg_per_s()
    res["cam_ang_speed_peak_deg_s"] = round(float(w.max()), 2)
    jerk = np.abs(np.diff(w)).max() * FPS
    res["cam_ang_jerk_peak_deg_s3"] = round(float(jerk), 1)
    # F3 / F4 の画面座標
    for name, f in (("F3", F_F3), ("F4", F_F4)):
        aim, fl = cam_aim(f), focal(f)
        mars = screen_xy(MARS_DIR, aim, fl, cam_roll(f))
        ship = screen_xy(unit(relative(f)), aim, fl, cam_roll(f))
        res[name] = {"mars_xy": tuple(round(v, 3) for v in mars), "ship_xy": tuple(round(v, 3) for v in ship),
                     "ship_dist_m": round(float(np.linalg.norm(relative(f))), 1), "focal": round(fl, 1)}
    f2 = F_NEAR
    aim, fl = cam_aim(f2), focal(f2)
    res["F2"] = {"ship_xy": tuple(round(v, 3) for v in screen_xy(unit(relative(f2)), aim, fl, cam_roll(f2))),
                 "dist_m": round(float(np.linalg.norm(relative(f2))), 1)}
    res["start_dir_to_mars_deg"] = round(math.degrees(math.acos(float(cam_aim(1) @ MARS_DIR))), 1)
    if verbose:
        for k, v in res.items():
            print(f"[plan] {k}: {v}")
    return res


if __name__ == "__main__":
    audit()
