"""通し版の唯一の上映時計。Fは章内、aはV6発射の演技、pは物理計算。"""
from itertools import accumulate
from pathlib import Path
import json

SOURCE = Path(__file__).resolve().parent
BASE = SOURCE.parent
OLD = BASE / 'assets/v6_retake_assets'
OUT = BASE / 'assets/v7_retake_assets'
FRAMES = (360, 724, 300, 549, 347, 360, 560)
HEAD = tuple(accumulate((0, *FRAMES)))
N = HEAD[-1]
FPS, RATE = 30, 48_000
SAMPLES = RATE // FPS
DELAY = 45
OFFSET = 144 - DELAY
TRIM = 603 - FRAMES[4]
CALLS = (1951, 1971, 1990, 2011, 2030, 2053)
WORDS = ('five', 'four', 'three', 'two', 'one', 'ignition')
SMOKE = (305, 345, 352, 376)
EVENTS = dict(zip(WORDS, CALLS))
EVENTS.update(water=HEAD[4]+96, full=HEAD[4]+189, release=HEAD[4]+246,
              cover=HEAD[4]+SMOKE[1], moon=HEAD[5]+1, planting=HEAD[5]+94,
              cabin=HEAD[6]+1)


def sample(g):
    assert type(g) is int and 1 <= g <= N+1
    return (g-1)*SAMPLES


def camera(a):
    """物理コマ a + 144 で評価する軌道。両端の勾配は1、加速度0。"""
    f = a + DELAY
    u = min(1., max(0., (f-120.)/116.))
    # 等速の旋回から、最高速度を抑えた台形状の速度曲線で退避。
    r = .32
    v = min(u, 1.-u)
    area = (v-r/2 if v >= r else v**3/r**2 * (1-v/(2*r))) / (1-r)
    return f + OFFSET*(area if u < .5 else 1.-area)


def v6(g):
    """同じ演技を旧版で見る参照番号。編集点の前後で1コマの欠損も作らない。"""
    if g <= HEAD[4]:
        return g
    if g <= HEAD[5]:
        f = g-HEAD[4]
        return HEAD[4]+(max(1,round(f*75/120)) if f<120 else f-DELAY)
    return g+TRIM


def sequence():
    for s, n in enumerate(FRAMES, 1):
        for f in range(1, n+1):
            g = HEAD[s-1]+f
            yield dict(scene=s, F=f, G=g, PTS=(g-1)*512, sample=sample(g), v6=v6(g))


def verify():
    assert (N, HEAD[4], HEAD[5], HEAD[6], TRIM)==(3200,1933,2280,2640,256)
    assert EVENTS['ignition']==HEAD[4]+219-OFFSET and EVENTS['release']==HEAD[4]+345-OFFSET
    assert sample(N+1)==5120000 and sample(CALLS[0])==65*RATE
    assert v6(2281)==2537 and v6(2641)==2897 and v6(N)==3456
    assert camera(75)==120. and camera(191)==335.
    seq=[camera(j/8)for j in range(8,303*8)]
    assert all(.12499 <= b-a <= .282 for a,b in zip(seq,seq[1:]))
    return dict(segments=FRAMES,boundaries=HEAD,rate=RATE,fps=FPS,samples=sample(N+1),
                events=EVENTS,smoke=SMOKE,peak_camera_rate=max(b-a for a,b in zip(seq,seq[1:]))*8)


if __name__ == '__main__':
    data = verify()
    print(data)
    (OUT/'clock.json').write_text(json.dumps(dict(data, frames=list(sequence())), indent=2)+'\n')
