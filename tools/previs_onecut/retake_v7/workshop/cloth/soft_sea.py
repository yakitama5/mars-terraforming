"""旧版の反射を維持し、Cloth02 の原画に応じた差分を独立保存・再検査する。"""
import argparse
import shutil
import sys
sys.dont_write_bytecode = True
from soft_config import HERE, OCEAN, ORIGINAL, STORE, SHOTS, read, sha, write
from soft_run import approved
sys.path.insert(0, str(HERE.parents[1]))
from ocean import cloth, cradle, cradle_bake

ALL = cradle_bake.ALL
RANGE = cradle_bake.RANGE
WORK = OCEAN/STORE.name
MAPS = cloth.MAPS
SOURCE = OCEAN/'review02.json'
REVIEW = OCEAN/'review03.json'


def install():
    assert OCEAN==cloth.ROOT and MAPS==OCEAN/'silver03'
    b = cradle_bake.module('bake')
    outside = b.paths

    def paths(g):
        if g not in RANGE:
            return outside(g)
        key = f'{g-1384:04}'
        frame = STORE/f'frames/{key}.json'
        # 先行現像時に隣コマを使う場合だけ、同じカメラの旧版から時計を得る。
        if not frame.is_file():
            frame = ORIGINAL/f'frames/{key}.json'
        return STORE/f'plates/{key}.png',frame,STORE/f'mattes/{key}.npz'

    b.paths, b.MAPS = paths, MAPS
    b.LIB = WORK/b.LIB.name
    test = cradle_bake.module('review')
    test.ROOT, test.STILLS, test.MAPS = WORK, WORK/'stills', MAPS
    test.b, test.apply = b, cloth.apply
    return b,test


def check_frame(b, entry):
    g = entry['G']
    assert g in RANGE and g==entry['F']+1384 and not entry['projection']['missing']
    image, receipt, matte = b.paths(g)
    assert receipt.parent.parent==STORE
    old = read(ORIGINAL/'frames'/receipt.name)
    new = read(receipt)
    assert all(new[k]==old[k] for k in ('camera','sky','sea','assembly_clock','knuckle40','lights','foreground'))
    assert sha(image)==entry['sha256'] and sha(receipt)==entry['receipt']
    assert sha(matte)==entry['matte_sha256']==new['foreground']['sha256']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ready', action='store_true')
    partial = parser.parse_args().ready
    assert approved()
    digest = sha(SOURCE)
    prior = {row['g']:row for row in read(SOURCE)['frames']}
    assert list(prior)==list(ALL)
    WORK.mkdir(exist_ok=True)
    MAPS.mkdir(exist_ok=True)
    b,test = install()
    test.STILLS.mkdir(exist_ok=True)
    if not b.LIB.is_file() or not partial:
        b.compile_rays()
    for g in ALL:
        path = MAPS/f'{g:04}.png'
        origin = cradle.MAPS/path.name
        assert sha(origin)==prior[g]['map_sha256']
        if g not in RANGE:
            if not path.is_file():
                tmp = path.with_suffix('.writing.png')
                shutil.copyfile(origin,tmp)
                tmp.replace(path)
            assert sha(path)==prior[g]['map_sha256']
    if partial:
        entries = [read(p) for p in sorted((STORE/'checks').glob('*.json'))]
    else:
        entries = read(STORE/'development.json')['frames']
        assert [r['G'] for r in entries]==list(RANGE)
    count = 0
    for entry in entries:
        g = entry['G']
        check_frame(b,entry)
        path = MAPS/f'{g:04}.png'
        before = sha(path) if path.is_file() else None
        if partial and before:
            continue
        b.render(g)
        if before:
            assert sha(path)==before
        if entry['F'] in SHOTS:
            assert sha(path)==sha(STORE/'maps'/path.name)
        if partial:
            a, z = test.frames(g)
            _, horizon, mask, x, _ = b.camera(g)
            test.photo_checks(g,a,z,mask,horizon,x,horizon[round(x)])
        count+=1
        if count%25==0:
            print('VERIFIED sea',count,g,flush=True)
    assert sha(SOURCE)==digest
    print('VERIFIED',count,'Cloth02 海面',flush=True)
    if partial:
        return
    assert sorted(p.name for p in MAPS.glob('*.png'))==[f'{g:04}.png' for g in ALL]
    test.run()
    cradle_bake.inspect_clip(WORK/'compare.mp4')
    review = read(WORK/'review.json')
    revised = {r['G']:r for r in entries}
    assert [r['g'] for r in review['frames']]==list(ALL)
    for row in review['frames']:
        g = row['g']
        assert not any(row['protected'].values()) and row['new_clip']==0
        assert row['map_sha256']==sha(MAPS/f'{g:04}.png')
        if g in RANGE:
            item = revised[g]
            assert row['source_sha256']==item['sha256']
            row.update(receipt=item['receipt'], matte_sha256=item['matte_sha256'])
        else:
            for key in ('map_sha256','source_sha256'):
                assert row[key]==prior[g][key]
    assert sha(SOURCE)==digest
    review.update(take=STORE.name, development_sha256=sha(STORE/'development.json'),
                  source_review_sha256=digest, projection_checks=len(entries))
    write(REVIEW, review)
    print('VERIFIED', len(ALL), '海面の全コマ', flush=True)


if __name__ == '__main__':
    main()
