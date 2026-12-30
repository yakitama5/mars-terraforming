"""月の空気と水面を第3・4章で同時に露光する。"""
from concurrent.futures import ThreadPoolExecutor
import argparse
import time

import cv2 as cv
import numpy as np

import coast
import plates as p


def shoot(g, signature):
    path = coast.HANDOFF / f'{g:04}.png'
    note = path.with_suffix('.json')
    bgr, origin = p.original(g)
    if note.exists():
        prev = p.read(note)
        assert prev['G'] == g and prev['recipe'] == signature
        assert prev['source'] == p.sha(path) and prev['from_sha'] == origin
        return prev
    start = time.monotonic()
    result, meta = coast.grade(g, bgr)
    diff = cv.absdiff(bgr, result)
    assert not np.any((result == 0) & (bgr > 0))
    assert not np.any((result == 255) & (bgr < 255))
    p.write(path, result)
    row = dict(G=g, recipe=signature, source=p.sha(path), from_sha=origin,
               camera=p.sha(p.record(g)), seconds=time.monotonic()-start,
               mean=float(diff.mean()), peak=int(diff.max()), **meta)
    p.save(note, row)
    return row


def run(jobs):
    assert jobs > 0
    coast.HANDOFF.mkdir(parents=True, exist_ok=True)
    coast.air()
    sea = coast.water()
    sea.ocean()
    sea.tracer()
    code = [p.HERE/k for k in ('coast.py', 'plates.py', 'wake.cpp')]
    code += [p.BASE/k for k in ('v3/swell.py', 'retake_v7/skies/troposphere.cpp',
                               'retake_v7/ocean/bake.py', 'retake_v7/ocean/rays.cpp')]
    signature = {str(k.relative_to(p.BASE)): p.sha(k) for k in code}
    # 窓の章の出力を先に用意。時刻と風は毎回Gから求める。
    order = [*range(1385, coast.END+1), *range(coast.START, 1385)]
    with ThreadPoolExecutor(jobs) as pool:
        rows = []
        for row in pool.map(lambda g: shoot(g, signature), order):
            rows.append(row)
            if row['G'] % 20 == 0 or row['G'] == coast.END:
                print('月と海', row['G'], round(row['mean'], 2), flush=True)
    rows.sort(key=lambda r: r['G'])
    assert rows[0]['peak'] == rows[-1]['peak'] == 0
    p.save(coast.HANDOFF/'order.json', rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    run(parser.parse_args().jobs)
