"""第3章の挿入時計。G は上映順、F はカット内。双方とも1始まり。"""
from hashlib import sha256
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
OLD = ASSETS / "v8_retake_assets"
BASE = OLD / "prints/RunE/plates"
OUT = ASSETS / "v9_retake_assets"
INPUT = OUT / "sourceR1"
SFX = OLD / "sound"
FILM = "Dear_Mars_720p30_mb_v9_sfx.mp4"
MUTE = "Dear_Mars_720p30_mb_v9.mp4"
LIGHT = "Dear_Mars_v9_preview.mp4"
PRIOR = OLD / "master/Dear_Mars_720p30_mb_v8_sfx.mp4"
FPS, RATE = 30, 48000
SPF = RATE // FPS
CUT = 1230
V8_N = 3184
LENGTHS = (90, 180, 120, 120, 150, 120, 270, 270)
START = tuple(CUT + 1 + sum(LENGTHS[:i]) for i in range(len(LENGTHS)))
EXTRA = sum(LENGTHS)
LAST = CUT + EXTRA
N = V8_N + EXTRA
TITLES = ("帆が月をさらう", "月光の筋を船が切る", "揺れが止まる、一瞬", "針を海図に置く",
          "月にも、離れた光がある", "その点を、もう一度見る", "点が山になる", "同じ月を、違う目で見る")
V8_MARKS = {"window": 1385, "five": 1857, "four": 1887, "three": 1917, "two": 1947,
            "one": 1977, "ignition": 2007, "release": 2133, "landing": 2265,
            "planting": 2358, "visor": 2625, "switch": 2740}
OLD_CHAPTERS = (1, 361, 1085, 1385, 1934, 2265, 2625)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def from_v8(old):
    check(1 <= old <= V8_N, f"V8 G{old}")
    return old if old <= CUT else old + EXTRA


def prior(g):
    check(1 <= g <= N, f"V9 G{g}")
    if CUT < g <= LAST:
        return None
    return g if g <= CUT else g - EXTRA


def cut_frame(g):
    check(CUT < g <= LAST, f"挿入範囲外 G{g}")
    k = sum(g >= a for a in START)
    return k, g - START[k - 1] + 1


def source(g, plates, original=BASE):
    old = prior(g)
    return (original / f"{old:04}.png") if old else plates / f"{g:04}.png"


def sample(g):
    return (g - 1) * SPF


def timecode(g):
    m, n = divmod(g - 1, 60 * FPS)
    return f"{m:02}:{n // FPS:02}:{n % FPS:02}"


def smooth(a, b, t):
    u = max(0., min(1., (t - a) / (b - a)))
    return u * u * (3. - 2. * u)


def ease(a, b, t):
    u = max(0., min(1., (t - a) / (b - a)))
    return u**3 * (10. + u * (-15. + u * 6.))


def blend(a, b, t):
    return a + (b - a) * t


def sha(path):
    h = sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".writing.json")
    tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    tmp.replace(path)


def load(path):
    return json.loads(path.read_text())


def frames(spec, low, high):
    if spec == "all":
        return list(range(low, high + 1))
    result = []
    for part in spec.split(","):
        a, b = (int(x) for x in (part.split("..") + [part])[:2])
        check(low <= a <= b <= high, part)
        result.extend(range(a, b + 1))
    check(len(result) == len(set(result)), "重複指定")
    return result


CHAPTERS = tuple(map(from_v8, OLD_CHAPTERS))
MARKS = {name: from_v8(g) for name, g in V8_MARKS.items()}


if __name__ == "__main__":
    print("全長", timecode(N + 1), N, sample(N + 1))
    for i, (g, n, title) in enumerate(zip(START, LENGTHS, TITLES, strict=True), 1):
        print(f"{i:02}", title, timecode(g), g, g+n-1)
    for key, g in MARKS.items():
        print(key, timecode(g), g, sample(g))
