"""撮影票・表示フレーム・V6の現像を照合し、V7 の G をファイル名に使う。"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import sys

import cv2
import numpy as np

from takes import BASE, HERE, V6, REF, STORE, KEYS, SILVER, EARLY, LATE, TAKES
from takes import frames, reference, folder

sys.path[:0] = [str(HERE.parent), str(V6 / 'director')]
import clock7
import capture
from timeline import dump, get, read, sha
import stock

cv2.setNumThreads(1)
OLD = REF / 'C/01/show'


@lru_cache
def original():
    return read(OLD / 'frames.json')


def clocks(key, f):
    s, first, last, _ = TAKES[key]
    assert first <= f <= last
    new = clock7.HEAD[s - 1] + f
    old = clock7.v6(new)
    o = original()[old - 1]
    assert (o['G'], o['scene'], o['frame']) == (old, s, f)
    expected = {SILVER: 'silver07' if f >= 80 else 'C/01',
                EARLY: 'C/01', LATE: 'aurora05'}
    assert o['origin'] == expected[key]
    path = OLD / f'plates/{old:04d}.png'
    assert sha(path) == o['source']
    return s, new, old, path


def developed(key, where, f):
    scene, first, last, _ = TAKES[key]
    path = where / f'frames/{f:04d}.png'
    rec = read(path.with_suffix('.json'))
    assert rec['sha256'] == sha(path)
    if key == SILVER and f < 80 and where == reference(key, f):
        return stock.finish(get(path), 1, f)
    result, info = capture.develop(scene, f, where, [first, last])
    assert info['input_hash'] == rec['sha256']
    assert result.shape == (720, 1280, 3) and result.dtype == np.uint8
    return result


def baseline(key, f):
    _, g, old, path = clocks(key, f)
    target = developed(key, reference(key, f), f)
    diff = cv2.absdiff(get(path), target)
    assert not np.any(diff), (old, f, diff.max(), diff.mean())
    return dict(G=g, F=f, v6=old, key=key, max_error=int(diff.max()))


def snapshot(key, where, f):
    p = where / f'frames/{f:04d}.json'
    q = reference(key, f) / f'frames/{f:04d}.json'
    row, ref = read(p), read(q)
    if key == SILVER:
        for k in ('samples', 'motion_blur', 'frame'):
            assert row[k] == ref[k], (k, f)
    else:
        for k in ('frame', 'samples', 'phase', 'G', 'exposure', 'mode'):
            assert row[k] == ref[k], (k, f)
        # 移動・カメラ・噴射・素材の状態は全部照合。電池と塗膜はアニメーションしない。
        for name in ('state', 'after'):
            assert row[name].keys() == ref[name].keys(), f
            for k, value in row[name].items():
                assert value == ref[name][k], (key, f, name, k)
        assert row['state_sha'] == ref['state_sha'] and row['after_sha'] == ref['after_sha']
    return dict(raw=sha(p), v6_receipt=sha(q), seconds=row['seconds'],
                v6_seconds=ref['seconds'], raw_sha256=row['sha256'], input=p.with_suffix('.png'))


def write(path, pixels):
    if path.exists():
        assert np.array_equal(cv2.imread(str(path)), pixels), path
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(path), pixels, [cv2.IMWRITE_PNG_COMPRESSION, 2]):
            raise IOError(path)


def expose(root, dest, key, f):
    where = root / key
    s, g, old, path = clocks(key, f)
    data = snapshot(key, where, f)
    out = dest / f'plates/{g:04d}.png'
    pixels = developed(key, where, f)
    write(out, pixels)
    delta = cv2.absdiff(get(path), pixels)
    return dict(G=g, scene=s, F=f, v6=old, take=root.name, key=key,
                sha256=sha(out), v6_sha256=sha(path), mae=float(delta.mean()),
                peak=int(delta.max()), changed=int((delta.max(axis=2) > 3).sum()), **data)


def proof(key, src, seq):
    files = sorted(int(x.stem) for x in (src / 'frames').glob('*.json'))
    assert files == sorted(seq) and files == sorted(int(x.stem) for x in (src / 'frames').glob('*.png'))
    if key == SILVER:
        capture.silver(src)
        assert read(src / 'settings.json') == read(reference(key, 106) / 'settings.json')
        shape = read(src / 'recipe.json')['silver']['hull']
    else:
        data = read(src / 'source.json')
        prior = reference(key, seq[0])
        previous = read(prior / 'source.json')
        programs = data.pop('source')
        assert previous.pop('source').items() <= programs.items()
        assert data == previous, key
        assert all(sha(BASE / k) == v for k, v in programs.items())
        for k, value in data['inputs'].items():
            path = src / k[4:] if k.startswith('run/') else BASE / k
            assert sha(path) == value, k
        assert sha(src / 'guard/channels.json') == sha(prior / 'guard/channels.json')
        before, after = read(prior / 'aurora.json'), read(src / 'aurora.json')
        shape = after.pop('hull')
        assert before == after, key
    return dict(settings=shape, drawing=capture.equipment(src, TAKES[key][0], seq))


def consistency(hardware):
    front = hardware[SILVER]['settings']
    assert front['space'] == 1. and len(front['bounds']) == 7
    atlas = read(reference(SILVER, 106) / 'recipe.json')['silver']['relief']
    assert front['layers']['AUR_silver_MLI']['image'] == atlas
    for key in (EARLY, LATE):
        back = hardware[key]['settings']
        assert back['space'] == 14.5 and back['bounds'].keys() == front['bounds'].keys()
        for name, obj in front['bounds'].items():
            other = back['bounds'][name]
            for field in ('order', 'nodes', 'links'):
                assert obj[field] == other[field], (key, name, field)
            # 大きなシーン座標を逆変換したときの単精度誤差を1mmまで許容する。
            assert np.allclose(obj['corners'], other['corners'], rtol=0., atol=.001)
        for name, opt in front['layers'].items():
            for field, value in opt.items():
                other = back['layers'][name][field]
                if field == 'bump_m':
                    assert np.allclose(other, value, atol=1.e-7)
                else:
                    assert value == other, (key, name, field)


def make(take, spec, workers=2):
    clock7.verify()
    workers = int(workers)
    assert 1 <= workers <= 4
    selected = spec == 'all'
    pairs = [(k, f) for k in KEYS for f in frames(k, spec)]
    with ThreadPoolExecutor(workers) as pool:
        if take == 'control':
            rows = list(pool.map(lambda p: baseline(*p), pairs))
            dump(STORE / f'survey/develop-{spec}.json', rows)
            print('VERIFIED V6 print', len(rows), 'frames, max error', max(r['max_error'] for r in rows))
            return
        root = folder(take)
        dest = STORE / 'Selected' if selected else root / 'print'
        hardware = {k: proof(k, root / k, frames(k, spec)) for k in KEYS}
        consistency(hardware)
        code = [Path(__file__), Path(capture.__file__), Path(stock.__file__), Path(clock7.__file__)]
        receipt = dict(sources={str(p.relative_to(BASE)): sha(p) for p in code},
                       hardware=hardware, original=sha(OLD / 'frames.json'))
        if (dest / 'index.json').exists():
            prior = read(dest / 'index.json')
            assert all(r['take'] == take for r in prior)
        rows = []
        for i, row in enumerate(pool.map(lambda p: expose(root, dest, *p), pairs)):
            rows.append(row)
            if i % 20 == 0:
                print(row['key'], row['G'], i + 1, '/', len(pairs), flush=True)
    assert len({row['sha256'] for row in rows}) == len(rows)
    assert [r['G'] for r in rows] == sorted(r['G'] for r in rows)
    if selected:
        assert [r['G'] for r in rows] == [*range(61, 255), *range(2825, 3200)]
    dump(dest / 'receipt.json', receipt)
    dump(dest / 'index.json', rows)
    print('VERIFIED', len(rows), 'frames', dest)


if __name__ == '__main__':
    make(*sys.argv[1:])
