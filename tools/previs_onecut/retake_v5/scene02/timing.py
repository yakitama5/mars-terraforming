"""旧原板を連続評価する。加速・減速には正弦イーズを用いる。"""
import math

END = 724
STRIKE = 541
MARGIN = .003
TPS, DRAW, SWING, RELEASE = 606, 673, 710, 720  # 旧原板時計
REUSE = (370, 738)


def source(f):
    t = f - 560
    if t <= 0:
        return f
    if t >= 128:
        return f + 32
    def ramp(x):
        return .5 * (x - 20 / math.pi * math.sin(math.pi * x / 20))
    dt = ramp(t) if t < 20 else t - 10 if t <= 108 else 108 - ramp(128-t)
    return f + dt * 32/108


def reuse(f):
    return source(f) <= REUSE[0] or source(f) >= REUSE[1]


def output(old):
    return min(range(1, END+1), key=lambda f: abs(source(f)-old))


GATE = [451,432,468,541,542,545,606,648,673,710,717,720,729,738,756,
        *range(526,541),390,420,499,516,552,560,572,580,590,700,723,734]
