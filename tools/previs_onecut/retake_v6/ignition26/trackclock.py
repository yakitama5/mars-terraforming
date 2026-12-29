"""上映フレーム a と旧カメラ時間 b を相互変換する同期時計。"""

START, END = 120, 221      # 変速する上映フレームの範囲
SHIFT = 144                # 変速後に b が a より進む量
PEAK_LIMIT = 3.09          # 速度の上限
IDEAL_RATIO = 0.30         # 加速・減速それぞれの理想の割合

SPAN = END - START
# 上限を守れる範囲で、理想に最も近い割合を選ぶ
RATIO = min(IDEAL_RATIO, 1 - SHIFT / SPAN / (PEAK_LIMIT - 1))
RAMP = SPAN * RATIO                # 片側の変速フレーム数
BOOST = SHIFT / (SPAN - RAMP)      # 定速部で速度1に上乗せする量
A_SUM = START + END                # a の対称点の2倍
B_SUM = A_SUM + SHIFT              # b の対称点の2倍


def track(a):
    """上映フレーム a を旧カメラ時間 b に変換する。"""
    if a <= START:
        return float(a)
    if a >= END:
        return float(a + SHIFT)
    if 2 * a > A_SUM:              # 後半は前半の点対称
        return B_SUM - track(A_SUM - a)
    x = a - START
    if x >= RAMP:
        return a + BOOST * (x - RAMP / 2)
    u = x / RAMP                   # smoothstep の解析積分
    return a + BOOST * RAMP * u**3 * (1 - u / 2)


def speed(a):
    """track の微分 db/da を返す。"""
    if a <= START or a >= END:
        return 1.0
    u = min(1.0, (a - START) / RAMP, (END - a) / RAMP)
    return 1 + BOOST * u * u * (3 - 2 * u)


def reel(b):
    """旧カメラ時間 b を上映フレーム a に戻す。"""
    if b <= START:
        return float(b)
    if b >= END + SHIFT:
        return float(b - SHIFT)
    if 2 * b > B_SUM:
        return A_SUM - reel(B_SUM - b)
    knee = START + RAMP
    if b >= track(knee):
        return START + (b - START + BOOST * RAMP / 2) / (1 + BOOST)
    # 加速部は凸で単調増加なので、右端からのニュートン法は単調に収束する
    a = knee
    while True:
        following = a - (track(a) - b) / speed(a)
        if following >= a:
            return a
        a = following


def test():
    """1/8 フレーム刻みで仕様を検証する。"""
    steps, margin, eps = 8, 10, 1e-9

    assert track(START) == START and track(END) == END + SHIFT
    assert reel(START) == START and reel(END + SHIFT) == END
    assert speed(START) == speed(END) == 1
    assert 0 < RATIO <= IDEAL_RATIO

    frames = [n / steps for n in range((START - margin) * steps,
                                       (END + margin) * steps + 1)]
    times = [track(a) for a in frames]
    assert all(p < q for p, q in zip(times, times[1:]))
    assert max(map(speed, frames)) <= PEAK_LIMIT

    for a, b in zip(frames, times):
        assert isinstance(b, float) and isinstance(reel(b), float)
        assert abs(reel(b) - a) <= eps
        assert abs(track(reel(b)) - b) <= eps
        assert abs(speed(a) - speed(A_SUM - a)) <= eps
        if a <= START:
            assert b == a
        elif a >= END:
            assert b == a + SHIFT


if __name__ == "__main__":
    test()
    print("OK")
