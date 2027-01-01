"""接眼の光路と、月面を一度かすめてから既存の引きへ移る撮影軌道。"""
from math import exp, log, radians, sin, cos, hypot
from clock9 import ease, smooth, blend

R = 1737.
# 地球から見える側。経度、緯度、ロール（度）と球面投影。窓辺の傾きは別に加える。
EARTH = (4.,2.65,3.45,0.,1.)
# 飛び越す高地の近傍だけは常に同じ原板。距離はkm。
NEAR = (118.,-117.,1729.)
FIXED = 558.
OCCULT = (2330,2334)
FIRST, LAST = 2256, 2370
# 革張り外筒の端と対物レンズの座標。単位m。
EXIT = .876
APERTURE = .0275
ROLL = -23.


def curve(g, knots):
    """両端の微分を指定した区分的な Hermite 曲線。速度は1コマ当たり。"""
    if g <= knots[0][0]:
        return knots[0][1]
    for (a,x,u),(b,y,v) in zip(knots,knots[1:]):
        if g <= b:
            f = (g-a)/(b-a)
            return blend(x,y,f*f*(3.-2.*f)) + (b-a)*f*(1.-f)*((1.-f)*u-f*v)
    return knots[-1][1]


def along(g):
    """実時間のまま鏡筒の前半を早め、対物で月を見渡す。単位は撮影軌道のコマ。"""
    # 対物と月を別々に動かすと像が縁を追い越す。空間の進みだけを共有し、
    # 位相、斜光、後半の地形への照準、音の時刻は動かさない。
    return g+5.53*smooth(2268.,2294.25,g)*smooth(2307.,2294.25,g)


def route(g, old):
    """斜視の飛行中は地形と光源を固定した座標系でカメラだけを周回。単位km。"""
    x, y, radius, angle, power = old(g-2011)
    # 接眼部の暗い瞳から見え始め、対物の縁が視野の外に抜けた後に地表へ傾く。
    r = exp(curve(along(g), (
        (2255,log(5.),.0), (2281,log(23.),.055), (2295,log(77.),.101),
        (2303,log(209.),.138), (2313,log(1560.),.263), (2322,log(13210.),.147),
        (2328,log(21042.),.022), (2332,log(21830.),.0), (2339,log(15740.),-.106),
        (2354,log(1820.),-.158), (2363,log(714.),-.038), (2370,log(570.),-.029))))
    retreat = ease(2354.,2368.,g)
    r = exp(blend(log(r),log(radius),retreat))
    lift = smooth(2309.,2330.,g)
    leave = smooth(2334.,2359.,g)
    tilt = radians((64.5+4.16*smooth(2320.,2330.,g)*smooth(2344.,2334.,g))*lift*(1.-leave))
    # 日向の壁に沿って横切り、往路とは別の方位から引く。退場時は北を戻す。
    yaw = radians(15.9*smooth(2321.,2345.,g)*smooth(2367.,2346.,g))
    # 飛行中の注視点はクレーターの上。姿勢を戻してから月心まで送り直す。
    travel = smooth(2313.,2356.,g)
    away = ease(2345.,2365.,g)
    # 対物レンズの縁が退くまでは円心を一致させ、そこから衝突孔へ軸を移す。
    steer = ease(2302.,2317.,g)*(1.-away)
    aim_x = (87.+43.*travel)*steer
    # 俯角の浅い瞬間だけ、手前の孔に視線を寄せてから引く。
    near = smooth(2321.,2333.,g)*smooth(2349.,2336.,g)
    aim_y = (-75.+66.*travel-4.7*near)*steer
    aim_z = 1733.5*(1.-ease(2355.,2367.,g))
    cx = blend(640.,x,away)
    cy = blend(360.+19.*lift*(1.-leave),y,away)
    # 焦点距離と画角から被写体距離を解く。直上に戻ると同時に遠方視点に移る。
    focal = exp(curve(along(g), (
        (2256,log(45.),0.),(2297,log(71.),.034),(2308,log(90.),-.017),
        (2326,log(28.),-.007),(2336,log(28.),.007),(2355,log(83.),.106),
        (2365,log(4200.),.264),(2372,log(9450.),.0))))
    d = 1280.*R/r*focal/36.
    loc = (aim_x+d*sin(tilt)*sin(yaw),aim_y-d*sin(tilt)*cos(yaw),aim_z+d*cos(tilt))
    # 満月が対物の大半を占めるまで光源を固定。月縁の暗部を増やさずに斜光へ入る。
    # 月の海を横切り、カメラが倒れる間に長い時間を縮めて夕方の斜光へ。
    light = curve(g, ((2256,83.5,0.),(2306,83.5,0.),(2308,79.35,-4.15),
                      (2322,21.25,-4.15),(2326,12.67,-.202),(2328,12.39,-.148),(2332,12.174,.0),(2338,12.231,.0)))
    energy = 4.83/(.382+.618*sin(radians(light)))
    if g >= 2338:
        blend_out = smooth(2338.,2365.,g)
        light, energy = blend(light,angle,blend_out),blend(energy,power,blend_out)
    return dict(location=loc,pitch=tilt,yaw=yaw,roll=radians(ROLL*(1.-lift)-5.5*lift*(1.-leave)),focal=focal,
                shift=((640.-cx)/1280.,(cy-360.)/1280.), disk=(cx,cy,r), sun=light,
                power=energy, center=(aim_x,aim_y,aim_z), distance=d)


def transit(g):
    # 鏡筒内で前進が速すぎないよう、接眼を通ってから加速する。
    g = along(g)
    z = curve(g, ((2246,-.203,.009),(2256,-.102,.0085),(2268,-.028,.004),
                  (2279,.011,.005),(2289,.133,.026),(2299,.472,.033),
                  (2305,.649,.029),(2314,.932,.032)))
    focal = curve(g, ((2246,54.,0.),(2268,32.,0.),(2279,35.,.95),
                      (2292,57.,2.1),(2306,88.,1.4),(2315,96.,0.)))
    return z, focal
