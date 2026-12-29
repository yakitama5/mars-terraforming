"""書斎の露光済み画像、手指、人物マットを確認し、V6と同じ現像を施す。"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import sys
import cv2
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ROOT = BASE/'assets/v7_retake_assets/workshop'
sys.path.insert(0, str(BASE/'retake_v6/master'))
import negative
import stock
from knuckle40 import audit
from timeline import OUT, dump, get, number, read, sha

PRIOR = OUT/'scene04/still86B'
PRINTS = OUT/'C/01/show/plates'


def develop(folder, f):
    raw, info = negative.select_plate(4, f, {4: (folder, f, f)}, False)
    mask = negative.foreground(info['input'], f)
    return stock.finish(raw, 4, f, actor=mask), info


def frame(folder, f, dest):
    name = f'{f:04}.png'
    g = number(4, f)
    reference = PRINTS/f'{g:04}.png'
    rendered, info = develop(folder, f)
    record = info['input'].with_suffix('.json')
    audit.check(record)
    row = read(record)
    prev = read(PRIOR/'frames'/record.name)
    assert row['camera'] == prev['camera']
    assert row['lights'] == prev['lights']
    assert row['assembly_clock'] == prev['assembly_clock']
    actual = row['knuckle40']['sha256']
    expected = read(ROOT/'native_check'/record.name)['sha256']
    prior = prev['knuckle40']['sha256']
    for key in ('body', 'pen', 'rule'):
        assert actual[key] == expected[key], (f, key, '室内の独立検査と不一致')
    for key in ('pen', 'rule', 'band'):
        assert actual[key] == prior[key], (f, key, '支給の製図用具か右袖が変化')
    if f >= 173:
        assert actual == prior, (f, '製図への戻りで頂点に差異')
    assert rendered.shape == (720, 1280, 3) and rendered.dtype == np.uint8
    ref = get(reference)
    if f in (45, 52, 87, 120, 139, 156, 177):
        old, _ = develop(PRIOR, f)
        assert np.array_equal(old, ref), (f, 'V6の現像条件に差異')
    delta = cv2.absdiff(ref, rendered)
    png = dest/name
    if png.is_file():
        assert np.array_equal(get(png), rendered), (f, '別テイクの原画が存在')
    else:
        assert cv2.imwrite(str(png), rendered, [cv2.IMWRITE_PNG_COMPRESSION, 2])
    return dict(F=f, G=g, file=png.name, sha256=sha(png), input=info['input_hash'],
                receipt=info['receipt'], seconds=row['seconds'], grade_control=sha(reference),
                max_difference=int(delta.max()), mean_difference=float(delta.mean()))


def numbers(spec):
    for token in spec.split(','):
        if '..' in token:
            lo, hi = map(int, token.split('..'))
            yield from range(lo, hi+1)
        else:
            yield int(token)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('take')
    parser.add_argument('frames')
    parser.add_argument('--deliver', action='store_true')
    args = parser.parse_args()
    assert args.take.isidentifier()
    folder = ROOT/args.take
    frames = list(numbers(args.frames))
    assert 1 <= min(frames) <= max(frames) <= 248
    dest = (ROOT if args.deliver else folder)/'plates'
    dest.mkdir(exist_ok=True)
    if args.deliver:
        assert frames == list(range(45, 178))
        for name, digest in read(folder/'rig.json').items():
            assert sha(HERE/name) == digest
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(lambda f: frame(folder, f, dest), frames))
    if args.deliver:
        assert list(sorted(p.name for p in dest.glob('*.png'))) == [r['file'] for r in rows]
        assert len(set(r['sha256'] for r in rows)) == len(rows)
    dump(dest.parent/'development.json', dict(take=args.take, rig=sha(folder/'rig.json'),
         stock=sha(Path(stock.__file__)), width=1280, height=720, fps=30, frames=rows))
    print('VERIFIED', len(rows), dest)


if __name__ == '__main__':
    main()
