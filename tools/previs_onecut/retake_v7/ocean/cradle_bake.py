"""Cradle01の露光・前景を使う海面差分。既存のsilver01とreview.jsonは読み取り専用。"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

import cv2

HERE = Path(__file__).resolve().parent
if not __package__:
    sys.path.insert(0, str(HERE.parent))
from ocean import cradle, glints

WORK = cradle.ROOT/'Cradle01'
MAPS = cradle.MAPS
PLATES = cradle.ROOT.parent/'workshop/Cradle01'
RANGE = range(1429, 1562)
ALL = range(1278, 1629)


def module(name):
    # CLI専用。既存版を参照する他のモジュールの入出力先・キャッシュを変えない。
    spec = importlib.util.spec_from_file_location('ocean._cradle_'+name, HERE/(name+'.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text())


def install():
    WORK.mkdir(exist_ok=True)
    MAPS.mkdir(exist_ok=True)
    bake = module('bake')
    original = bake.paths

    def paths(g):
        if g not in RANGE:
            return original(g)
        number = f'{g-1384:04}'
        info = PLATES/'frames'/(number+'.json')
        if not info.is_file():
            # 先行現像時に限り、未露光の隣接コマのカメラ速度を既存の同一視点から得る。
            # 原画・マットは常に新規テイク。最終検査は全コマを揃えて再生成する。
            info = original(g)[1]
        return PLATES/'plates'/(number+'.png'), info, PLATES/'mattes'/(number+'.npz')

    bake.paths = paths
    bake.MAPS = MAPS
    bake.LIB = WORK/bake.LIB.name
    bake.compile_rays()
    test = module('review')
    test.ROOT = WORK
    test.STILLS = WORK/'stills'
    test.STILLS.mkdir(exist_ok=True)
    test.MAPS = MAPS
    test.b = bake
    test.apply = cradle.apply
    return bake, test, original


def validate(bake, original, entry):
    g = entry['G']
    assert g in RANGE and g == entry['F']+1384
    image, meta, matte = bake.paths(g)
    assert meta.parent.parent == PLATES
    assert sha(image) == entry['sha256'] and sha(meta) == entry['receipt']
    assert entry['projection']['missing'] == 0
    old, new = read(original(g)[1]), read(meta)
    assert sha(matte) == entry['matte_sha256'] == new['foreground']['sha256']
    assert all(new[k] == old[k] for k in ('camera', 'sky', 'sea', 'lights', 'assembly_clock'))


def inspect_clip(path):
    stream = cv2.VideoCapture(str(path))
    assert stream.isOpened() and stream.get(cv2.CAP_PROP_FPS) == 30
    for g in ALL:
        ok, image = stream.read()
        assert ok and image.shape == (720, 1280, 3), g
    assert not stream.read()[0]
    stream.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ready', action='store_true', help='先行現像済み原画の差分のみ検査')
    ready = parser.parse_args().ready
    bake, test, original = install()
    existing = glints.ROOT/'review.json'
    prior = sha(existing)
    records = {r['g']: r for r in read(existing)['frames']}
    assert list(records) == list(ALL)
    for g in ALL:
        original_map = glints.MAPS/f'{g:04}.png'
        assert sha(original_map) == records[g]['map_sha256']
        if g in RANGE:
            continue
        copy = MAPS/original_map.name
        if not copy.is_file():
            tmp = copy.with_suffix('.writing.png')
            shutil.copyfile(original_map, tmp)
            tmp.replace(copy)
        assert sha(copy) == records[g]['map_sha256']
    if ready:
        entries = [read(p) for p in sorted((PLATES/'checks').glob('*.json'))]
    else:
        entries = read(PLATES/'development.json')['frames']
        assert [r['G'] for r in entries] == list(RANGE)
    for entry in entries:
        validate(bake, original, entry)
    count = 0
    for entry in entries:
        g = entry['G']
        path = MAPS/f'{g:04}.png'
        earlier = sha(path) if path.exists() else None
        if ready and earlier:
            continue
        bake.render(g)
        if earlier:
            assert sha(path) == earlier, (g, '先行撮影との差分')
        count += 1
        if ready:
            before, after = test.frames(g)
            _, horizon, mask, x, _ = bake.camera(g)
            test.photo_checks(g, before, after, mask, horizon, x, horizon[round(x)])
        if g % 20 == 0:
            print('海面', g, flush=True)
    print('VERIFIED', count, 'Cradle01 海面', flush=True)
    assert sha(existing) == prior
    if ready:
        return
    assert sorted(p.name for p in MAPS.glob('*.png')) == [f'{g:04}.png' for g in ALL]
    test.run()
    inspect_clip(WORK/'compare.mp4')
    review = read(WORK/'review.json')
    revised = {r['G']: r for r in entries}
    for row in review['frames']:
        g = row['g']
        if g in RANGE:
            assert row['source_sha256'] == revised[g]['sha256']
            row.update(matte_sha256=revised[g]['matte_sha256'], receipt=revised[g]['receipt'])
        else:
            assert row['map_sha256'] == records[g]['map_sha256']
            assert row['source_sha256'] == records[g]['source_sha256']
    assert sha(existing) == prior
    review.update(take=PLATES.name, development_sha256=sha(PLATES/'development.json'),
                  source_review_sha256=prior, projection_checks=len(entries))
    tmp = cradle.ROOT/'.review02.writing.json'
    tmp.write_text(json.dumps(review, indent=2, allow_nan=False, ensure_ascii=False)+'\n')
    tmp.replace(cradle.ROOT/'review02.json')
    print('VERIFIED', len(ALL), '全コマ', flush=True)


if __name__ == '__main__':
    main()
