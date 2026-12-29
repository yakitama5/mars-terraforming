"""納品PNG、撮影票、承認試料、試写の4点を最終照合する。"""
from pathlib import Path
import sys

import cv2
import numpy as np

from preview import RANGES, WAV
from review import Review, camera, label, project, track_grid
from develop import BASE, KEYS, TAKES, clock7, consistency, dump, read, sha, write


def replay(main, pilot):
    consistency(main.source)
    assert main.source.keys() == pilot.source.keys() == set(KEYS)
    for k in KEYS:
        assert main.source[k]['settings'] == pilot.source[k]['settings']
        assert len(main.source[k]['drawing']['measured']) == TAKES[k][2] - TAKES[k][1] + 1
    assert list(main.rows) == [*range(61, 255), *range(2825, 3200)]
    assert sorted(int(p.stem) for p in (main.dest/'plates').glob('*.png')) == list(main.rows)
    assert len({row['sha256'] for row in main.rows.values()}) == len(main.rows)
    checks = []
    for g, row in main.rows.items():
        plate = main.dest / f'plates/{g:04}.png'
        source = BASE / row['input']
        assert sha(plate) == row['sha256'] and sha(source) == row['raw_sha256']
        ticket = source.with_suffix('.json')
        assert sha(ticket) == row['raw']
        payload = read(ticket)
        assert payload['frame'] == row['F'] and payload['sha256'] == row['raw_sha256']
        assert g == row['F'] + clock7.HEAD[row['scene']-1] and row['v6'] == clock7.v6(g)
        a = cv2.imread(str(plate), cv2.IMREAD_UNCHANGED)
        assert a.shape == (720, 1280, 3) and a.dtype == np.uint8
        if g in pilot.rows:
            other = pilot.rows[g]
            ref = pilot.dest / f'plates/{g:04}.png'
            assert sha(ref) == other['sha256']
            t = read((BASE / other['input']).with_suffix('.json'))
            key = 'recipe' if row['scene'] == 1 else 'source'
            assert payload[key] == t[key], (g, key)
            d = cv2.absdiff(a, cv2.imread(str(ref)))
            checks.append(dict(G=g, F=row['F'], peak=int(d.max()),
                               mae=float(d.mean()), over2=int((d.max(axis=2)>2).sum())))
    assert len(checks) == len(pilot.rows)
    return checks


def clips(main):
    movies = []
    for s, first, last in RANGES:
        path = main.work / f'flight-{s}.mp4'
        info = read(path.with_suffix('.json'))
        assert info['sha256'] == sha(path) and sha(WAV) == info['master']
        assert info['clock']['ok'] and info['clock']['sha256'] == sha(path)
        assert info['clock']['checks']['audio']['padding'] == 0
        rows = info['frames']
        assert [r['F'] for r in rows] == list(range(first, last+1))
        assert len({r['decoded'] for r in rows}) == len(rows)
        assert info['samples'] == [clock7.sample(clock7.HEAD[s-1]+t) for t in (first, last+1)]
        for row in rows:
            if row['G'] in main.rows:
                assert row['sha256'] == main.rows[row['G']]['sha256']
        movies.append(dict(scene=s, sha=sha(path), audio=info['master'], frames=len(rows),
                           min_psnr=info['min_psnr'], clock=info['clock']['checks']))
    return movies


def context(main, area):
    """箔の周期成分が最大の窓と、部材外の最大差を実際の画面の連続画像で照合する。"""
    pivot = track_grid()[53, 32]
    for track in read(main.work / 'motion.json'):
        s = track['scene']
        pages = []
        for period in (2, 3):
            hit = track['v7'][f'period{period}']['worst']
            if hit is None:
                continue
            tiles = []
            for f in range(hit['start'], hit['end']+1):
                x, y = np.rint(project(pivot, camera(s, f))).astype(int)
                crop = np.s_[y-44:y+44, x-84:x+84]
                pair = [img[crop] for img in main.images(s, f)]
                tiles.append(label(np.vstack(pair), f'S{s}  F{f}   /   {period}f'))
            pages.extend([np.hstack(tiles[:6]), np.hstack(tiles[6:])])
        peak = max([r for r in area if r['scene'] == s], key=lambda r: r['outside_max'])
        x, y = peak['xy']
        x, y = int(np.clip(x, 84, 1196)), int(np.clip(y, 56, 664))
        crop = np.s_[y-56:y+56, x-84:x+84]
        tiles = []
        for f in range(peak['F']-2, peak['F']+4):
            a, b = [img[crop] for img in main.images(s, f)]
            delta = cv2.convertScaleAbs(cv2.absdiff(a, b), alpha=6.)
            tiles.append(label(np.vstack((a, b, delta)), f"S{s}  F{f}   /   x6"))
        pages.append(np.hstack(tiles))
        write(main.work / f'recheck-{s}.png', np.vstack(pages))


def inspect(approved):
    main = Review('Selected')
    pilot = Review(approved)
    checks = replay(main, pilot)
    output = main.work
    steps = read(output / 'steps.json')
    area = read(output / 'coverage.json')
    joins = [r for r in read(output/'joins.json') if r['entry']]
    assert len(steps) == 567 and len(joins) == 6 and [r['G'] for r in area] == list(main.rows)
    context(main, area)
    sources = {p.name: sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))}
    data = dict(frames=len(main.rows), index=sha(main.dest/'index.json'),
                recipe=sha(main.dest/'receipt.json'), scripts=sources, approved=approved,
                reference=sha(pilot.dest/'index.json'), pilot=checks, clips=clips(main),
                joins=joins, seconds={k: main.source[k]['drawing']['seconds'] for k in KEYS},
                largest_changes=sorted(steps, key=lambda r: abs(r['delta']), reverse=True)[:8],
                strongest_indirect=sorted(area, key=lambda r: r['outside_max'], reverse=True)[:8])
    dump(output / 'acceptance.json', data)
    print('VERIFIED', len(main.rows), data['index'], 'pilot peak', max(r['peak'] for r in checks))


if __name__ == '__main__':
    inspect(sys.argv[1])
