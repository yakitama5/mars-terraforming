"""上映、発射の撮影、旧版比較、48 kHz の音声の起点。G と F は 1 始まり。"""
from itertools import accumulate
from pathlib import Path
import json

SOURCE = Path(__file__).resolve().parent
BASE = SOURCE.parent
OUT = BASE / 'assets/v8_retake_assets'
V7 = BASE / 'assets/v7_retake_assets'
OLD = V7 / 'prints/RunA'
V6 = BASE / 'assets/v6_retake_assets'
FPS, RATE, TICKS = 30, 48000, 15360
SAMPLES = RATE // FPS
EARLY, EXTRA = 46, 30
SHIFT = EARLY - EXTRA
FRAMES = (360, 724, 300, 549, 347 - SHIFT, 360, 560)
HEAD = tuple(accumulate((0, *FRAMES)))
N = HEAD[-1]
IGNITION = 2053 - EARLY
CALLS = tuple(range(IGNITION - 5 * FPS, IGNITION + 1, FPS))
WORDS = ('five', 'four', 'three', 'two', 'one', 'ignition')
# 発射の物理時計。V7 の写っていた最後の p は443。煙だけの8コマは長さを保つ。
OFFSET = 99 + EARLY
COVER = HEAD[5] - 2
INSIDE = HEAD[5] + 5
CLEAR = HEAD[5] + 29
EVENTS = dict(zip(WORDS, CALLS))
EVENTS.update(water=2029 - EARLY, full=2122 - EARLY, release=2179 - EARLY,
              cover=COVER, moon=HEAD[5]+1, planting=HEAD[5]+94, cabin=HEAD[6]+1)


def sample(g):
    if type(g) is not int or not 1 <= g <= N+1:
        raise ValueError(g)
    return (g - 1) * SAMPLES


def approach(f):
    """実体化が終わった塔の周回だけを詰める。接線と加速度を両端で引き継ぐ。"""
    start, end, ramp = 1., 50., 11.
    if f <= start:
        return float(f)
    if f >= end:
        return float(f + EARLY)
    t = min(f - start, end - f)
    d = (t - ramp/2 if t >= ramp else (t/ramp)**2 * t * (1 - .5*t/ramp))
    step = EARLY * d / (end - start - ramp)
    return f + (step if f < (start + end)/2 else EARLY - step)


def physical(g):
    """散水から完全遮蔽の1コマ前まで、過去の力学計算と同じ p で撮る。"""
    if not EVENTS['water'] <= g < COVER:
        raise ValueError(g)
    return g - HEAD[4] + OFFSET


def v7(g):
    """左右比較。延長中は同じ動作の旧画がないため、旧版の同一時刻を静止リピートしない。"""
    if not 1 <= g <= N:
        raise ValueError(g)
    if g <= HEAD[4]:
        return g
    if g < EVENTS['water']:
        return HEAD[4] + round(approach(g - HEAD[4]))
    if g <= 2247 - EARLY:
        return g + EARLY
    if g < COVER:
        # 煙だけに変わるまでの旧31コマを新61コマに割り当てる。比較左のみ。
        return 2278 - round((COVER - g)*31/(31+EXTRA))
    return g + SHIFT


def sequence():
    for scene, length in enumerate(FRAMES, 1):
        for f in range(1, length+1):
            g = HEAD[scene-1] + f
            yield dict(G=g, F=f, scene=scene, PTS=(g-1)*(TICKS//FPS), sample=sample(g), v7=v7(g))


def verify():
    assert N == 3184 and HEAD[5:] == (2264, 2624, 3184)
    assert 1818 <= CALLS[0] <= 1882 and sample(N+1) == 5094400
    assert tuple(physical(EVENTS[k]) for k in ('water','ignition','full','release')) == (195,219,288,345)
    assert physical(COVER-1) == 443 + EXTRA and INSIDE-COVER+1 == 8
    assert v7(COVER) == 2278 and v7(EVENTS['planting']) == 2374 and v7(N) == 3200
    path = [approach(i/8) for i in range(0, 52*8)]
    assert all(.12499 < y-x < .277 for x,y in zip(path,path[1:]))
    pairs = [v7(g) for g in range(1,N+1)]
    assert all(x <= y <= x+3 for x,y in zip(pairs,pairs[1:]))
    return dict(fps=FPS, rate=RATE, total=N, samples=sample(N+1), scenes=FRAMES,
                cuts=HEAD, events=EVENTS, smoke_only=[COVER,INSIDE])


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    print(verify())
    (OUT/'clock.json').write_text(json.dumps(dict(verify(), frames=list(sequence())), indent=2)+'\n')
