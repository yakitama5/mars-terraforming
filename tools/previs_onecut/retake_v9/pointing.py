"""01の遮蔽と03の照準。撮影時の一点と、その前後の連続区間を別々に判定する。"""
import math

from clock9 import check


def crossing(cover):
    """先に横切る索と後から入る帆の間で月面が開く。範囲の両端だけを結ばない。"""
    keys = sorted(cover)
    check(keys and keys == list(range(keys[0],keys[-1]+1)), "月面の遮蔽率に欠番")
    runs = []
    for g in keys:
        check(0 <= cover[g] <= 1, f"月面の遮蔽率 G{g}")
        if cover[g] <= .001:
            continue
        if not runs or g != runs[-1][1]+1:
            runs.append([g,g])
        else:
            runs[-1][1] = g
    check(len(runs)==2 and runs[-1][1]==keys[-1], "索から帆へ移る間の遮蔽を確認")
    rope, cloth = runs
    check(max(cover[g] for g in range(rope[0],rope[1]+1)) < .45, "索の太さ")
    check(any(v > .999 for v in cover.values()), "帆が月面を覆い切らない")
    full = min(g for g,v in cover.items() if v > .999)
    check(cloth[0] <= full <= 1290, "帆の時刻")
    check(all(v>.998 for g,v in cover.items() if g>=full), "帆の向こうの円盤が再び露出")
    return dict(rope=rope, cloth_start=cloth[0], full=full,
                coverage={g:round(cover[g],5) for g in keys}, minimum=.001, covered=.999)


def verify(cards):
    check(len(cards) == 120, "測角器の全120コマ")
    near, exact = [], []
    for g, camera in enumerate(cards, 1501):
        a, b, pole = (camera[k] for k in ("near", "far", "pole"))
        dx, dy = b[0]-a[0], b[1]-a[1]
        check(math.hypot(dx,dy)>0, g)
        offset = ((pole[0]-a[0])*dy - (pole[1]-a[1])*dx)/math.hypot(dx,dy)
        aperture, objective = camera["aperture"]
        x,y,z = (m-n for m,n in zip(objective,aperture))
        i,j,k = camera["target"]
        check(math.hypot(x,y,z)>0 and math.hypot(i,j,k)>0,g)
        cross = math.hypot(y*k-z*j,z*i-x*k,x*j-y*i)
        angle = math.degrees(math.atan2(cross, x*i+y*j+z*k))
        check(abs(offset-camera["error_px"])<1.e-6 and abs(angle-camera["error_degrees"])<1.e-5,
              f"二孔の記録と再計算 G{g}")
        if abs(offset)<.2 and angle<.01:
            near.append(g)
        # altitude.py の TURN における光線検査と同じ許容差。丸める前の値で判定する。
        if abs(offset)<.025 and angle<.001:
            exact.append(g)
    check(exact == [1566], f"二孔の向き {exact}")
    check(near == [1565,1566,1567], f"照準を支える時間 {near}")
    return dict(aligned=exact, approach=near, limit_px_degrees=[.025,.001], near_limit_px_degrees=[.2,.01])
