"""Cradle01の撮影原板・人物マット・投影の検査と、同じ時計での現像。"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import argparse
import sys

import cv2
import numpy as np

from run import PROOF, STORE, SHOTS, receipt, HERE
sys.path.insert(0, str(HERE.parent))
from develop import ROOT, PRIOR, PRINTS, audit, develop, stock, read, get, sha, number, dump
from motion_sheet import front
from review import track, previous, panel, tile

NUMBERS = tuple(range(45, 178))
DEST = STORE/'plates'
CACHE = STORE/'checks'


@lru_cache(maxsize=1)
def positions():
    with np.load(PROOF/'profile.npz') as data:
        tags = data['tags']
        fingers = np.isin(tags, ['L_Hand']) | np.isin(np.char.rstrip(tags, '123'),
                  ['L_Thumb', 'L_Index', 'L_Mid', 'L_Ring', 'L_Pinky'])
        tri = data['triangles']
        tri = tri[fingers[tri].all(1)]
        keep, ix = np.unique(tri.ravel(), return_inverse=True)
        triangles = ix.reshape(-1, 3)
        points = data['xyz'][:, keep]
        indexed = {int(k): (points[j], focal) for j, (k, focal) in enumerate(data['records'])}
    return indexed, triangles


def projection(f, matte):
    indexed, tri = positions()
    xyz, focal = indexed[f]
    x, y, z = xyz.T
    uv = np.stack((640.-x*focal/z, 360.+y*focal/z, -z), axis=1)
    inside = np.isfinite(front.surfaces(uv, tri, 1280, 720)[0])
    with np.load(matte) as record:
        coverage = record['coverage']
    assert coverage.shape == (720, 1280) and coverage.dtype == np.uint8
    missing = int(np.count_nonzero(inside & (coverage == 0)))
    assert missing == 0, (f, '前景マットの欠落', missing)
    assert f < 68 or inside.sum() > 500, (f, int(inside.sum()))
    return dict(projected=int(inside.sum()), missing=missing,
                protected=int(np.count_nonzero(coverage)))


def frame(f, geometry, contact):
    g = number(4, f)
    filename = f'{f:04}.png'
    png = DEST/filename
    rendered, info = develop(STORE, f)
    assert rendered.shape == (720, 1280, 3) and rendered.dtype == np.uint8
    record = info['input'].with_suffix('.json')
    audit.check(record)
    row = read(record)
    raw = row['knuckle40']
    assert raw == geometry, (f, '独立した室内測定と不一致')
    support = read(ROOT/'Support02/frames'/record.name)
    prior = read(PRIOR/'frames'/record.name)
    for prop in ('camera', 'lights', 'assembly_clock'):
        assert row[prop] == support[prop] == prior[prop]
    for key in ('pen', 'rule', 'band'):
        assert raw['sha256'][key] == support['knuckle40']['sha256'][key] == prior['knuckle40']['sha256'][key]
    if f >= 165:
        assert raw['sha256'] == support['knuckle40']['sha256'], (f, '製図へのつなぎ')
    if f >= 173:
        assert raw['sha256'] == prior['knuckle40']['sha256'], (f, '支給原版との照合')
    distance = min(gap[0] for gap in contact['gaps'].values())
    measured = raw['contacts']['chin']['after']
    error = abs(distance-measured)
    assert error < .02
    matte = STORE/f'mattes/{f:04}.npz'
    assert sha(matte) == row['foreground']['sha256']
    cover = projection(f, matte)
    assert cover['protected'] == row['foreground']['pixels']
    if png.is_file():
        assert np.array_equal(rendered, get(png)), (f, '以前の現像と不一致')
    else:
        temp = png.with_suffix('.writing.png')
        assert cv2.imwrite(str(temp), rendered, [cv2.IMWRITE_PNG_COMPRESSION, 2])
        temp.replace(png)
    reference = PRINTS/f'{g:04}.png'
    delta = cv2.absdiff(rendered, get(reference))
    result = dict(F=f, G=g, file=filename, sha256=sha(png), input=info['input_hash'],
                  receipt=info['receipt'], matte_sha256=sha(matte), seconds=row['seconds'],
                  grade_control=sha(reference), max_difference=int(delta.max()),
                  mean_difference=float(delta.mean()), projection=cover, contact_mm=measured,
                  measurement_difference_mm=error, cuff_mm=raw['linen']['gap_mm'])
    dump(CACHE/f'{f:04}.json', result)
    return result


def validate(rows, poses):
    assert tuple(r['F'] for r in rows) == NUMBERS
    assert len({r['sha256'] for r in rows}) == len(rows)
    assert sorted(p.name for p in DEST.glob('*.png')) == [r['file'] for r in rows]
    pilot = read(STORE/'comparison.json')
    assert [r['frame'] for r in pilot] == list(SHOTS)
    assert all(rows[r['frame']-45]['sha256'] == r['plate'] for r in pilot)
    motion, views, transfer = [], [], []
    last = previous(43)
    for f in range(44, 180):
        old = previous(f)
        image = get(DEST/f'{f:04}.png') if f in NUMBERS else old
        movement = cv2.absdiff(image, last)
        assert int(movement.max()) > 0
        delta = cv2.absdiff(image, old)
        r = dict(F=f, G=number(4, f), frame_mae=float(movement.mean()),
                 V6_mae=float(delta.mean()), V6_max=int(delta.max()))
        if f in NUMBERS:
            r.update({k: rows[f-45][k] for k in ('contact_mm', 'cuff_mm', 'measurement_difference_mm')})
        if 68 <= f <= 130:
            r['motion_error_px'] = track(last, image, poses[f-1], poses[f])
        if 129 <= f <= 177 and f % 2 == 1:
            crop = cv2.resize(image[184:624, 710:1190], (288, 264), interpolation=cv2.INTER_AREA)
            views.append(panel(crop, f'G{number(4, f)}   F{f:03}', True))
        if 143 <= f <= 162:
            transfer.append(panel(image[256:514, 730:1020], f'G{number(4, f)}   F{f:03}', True))
        motion.append(r)
        last = image
    tile(STORE/'release.png', views, 5)
    tile(STORE/'transfer.png', transfer, 5)
    dump(STORE/'image_motion.json', motion)
    dump(STORE/'development.json', dict(take=STORE.name, rig=sha(STORE/'rig.json'),
         stock=sha(Path(stock.__file__)), width=1280, height=720, fps=30, frames=rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ready', action='store_true', help='撮影済みの新規原板のみ先行処理')
    options = parser.parse_args()
    assert read(STORE/'rig.json') == receipt()
    geometry = {r['frame']: r for r in read(PROOF/'automatic.json')}
    contacts = {r['frame']: r for r in read(PROOF/'contacts.json')}
    frames = [f for f in NUMBERS if not options.ready or
              ((STORE/f'frames/{f:04}.json').is_file() and not (CACHE/f'{f:04}.json').is_file())]
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    if frames:
        positions()
    with ThreadPoolExecutor(2) as workers:
        rows = list(workers.map(lambda f: frame(f, geometry[f], contacts[f]), frames))
    if not options.ready:
        validate(rows, contacts)
    print('VERIFIED', len(rows), '原画・前景・接触', STORE, flush=True)


if __name__ == '__main__':
    main()
