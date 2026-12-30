"""第2章と第3章の上映原画。前後への依存を持たず、未完のコマから再開する。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from functools import lru_cache
import platform
import shutil
import time

import cv2 as cv
import numpy as np

import bodies
import coast
import day
import ground
import plain
import plates as p
import powder
import retread
import rise
import sweep
import take_shutter

FIRST, LAST = 361, 1384
PLATES = p.OUT/'plates'
NOTES = p.OUT/'receipts'


@lru_cache(maxsize=1)
def dependencies():
    files = [p.HERE/k for k in (
        'develop.py', 'plates.py', 'day.py', 'day.cpp', 'plain.py', 'field.cpp', 'bodies.py',
        'powder.py', 'powder.cpp', 'sweep.py', 'sweep.cpp', 'coast.py', 'wake.cpp',
        'retread.py', 'clean_ground.py', 'ground.py', 'rise.py',
        'measure.py', 'tail.py', 'project.cpp', 'depth.py', 'take_shutter.py', 'shutter.py')]
    files.extend(p.BASE/k for k in (
        'retake_v7/skies/troposphere.cpp', 'retake_v7/ocean/bake.py', 'retake_v7/ocean/rays.cpp',
        'retake_v6/master/stock.py', 'retake_v6/master/skyplate.py', 'retake_v6/master/timeline.py',
        'retake_v6/master/skylight.py','retake_v6/master/clouds.py',
        'retake_v6/nanokit.py', 'assets/v6_retake_assets/reference/kit/lensfilm/lensfilm.py',
        'retake_v7/finish/response.py', 'assets/planets/moon.jpg',
        'retake_v4/scene02/linear.py','v3/swell.py', 'assets/v4_retake_assets/scene02/motion01/dust.json',
        'assets/v4_retake_assets/scene03/motion01/dust.json', 'assets/v7_retake_assets/prints/RunA/order.json'))
    files.extend(powder.TAKE/f'{k}.json' for k in ('stalk', 'steps', 'foot'))
    return {str(f.relative_to(p.BASE)): p.sha(f) for f in files}


def signed(g):
    used = ['develop.py', 'plates.py', 'order.json']
    if 480 < g < 752:
        used += ['day.py', 'day.cpp', 'troposphere.cpp']
    if 578 <= g <= 1188:
        used += ['plain.py', 'field.cpp', 'day.cpp', 'troposphere.cpp', 'measure.py', 'project.cpp']
    if 1082 <= g <= 1188:
        used.append('tail.py')
    if 731 <= g <= 1168:
        used += ['bodies.py', 'powder.py', 'powder.cpp', 'stalk.json', 'steps.json', 'foot.json', 'dust.json']
    if retread.FIRST <= g <= retread.LAST:
        used += ['retread.py','clean_ground.py','ground.py','linear.py','stock.py','response.py',
                 'skyplate.py','timeline.py','nanokit.py','lensfilm.py','skylight.py','clouds.py']
    if rise.START <= g <= rise.END:
        used += ['rise.py','moon.jpg']
    if take_shutter.START <= g <= take_shutter.END:
        used += ['take_shutter.py', 'shutter.py']
    if 902 <= g <= 1168:
        used.append('sweep.py')  # 土煙にも旧走路の標高を使う。
    if 939 <= g <= 1062:
        used.append('sweep.cpp')
    if g >= coast.START:
        used += ['coast.py', 'wake.cpp', 'swell.py', 'troposphere.cpp', 'rays.cpp', 'bake.py']
    flat = ''.join(k+v for k,v in dependencies().items() if k.split('/')[-1] in used)
    if retread.FIRST <= g <= retread.LAST:
        receipt = ground.HOME/f'{g:04}.json'
        proof = p.read(receipt)
        assert proof['G']==g and proof['source']==p.sha(receipt.with_suffix('.png'))
        if proof['blades'] is not None:
            assert proof['blades']==p.sha(receipt.with_suffix('.npz'))
        flat += p.sha(receipt)
    return hashlib.sha256(flat.encode()).hexdigest()


def handoff(g, origin):
    source = coast.HANDOFF / f'{g:04}.png'
    note = p.read(source.with_suffix('.json'))
    assert note['G']==g and note['from_sha']==origin and note['source']==p.sha(source)
    assert note['camera']==p.sha(p.record(g))
    assert all(dependencies()[k]==v for k,v in note['recipe'].items())
    return source, note


def overlay(g, bgr, origin):
    record = {}
    base,depth = bgr,None
    if retread.FIRST <= g <= retread.LAST:
        base,depth,info = ground.clear(g,bgr)
        record.update(info)
    take = plain.Take(g, base) if 578 <= g <= 1188 else None
    if depth is not None:
        take.ground_depth = np.where(depth>0.,depth,take.d)
    shift = np.zeros_like(bgr,'f')
    if rise.START <= g <= rise.END:
        moon,info = rise.exposure(g,bgr)
        shift += moon
        record.update(info)
    if 480 < g < 752:
        sunlight, meta = day.grade(g,bgr,None if take is None else take.tag)
        shift += sunlight
        record.update(meta)
    if take is not None:
        proof = p.read(p.OUT/f'projection/{g:04}.json')
        assert max(abs(proof['replay_delta']),abs(take.stage-proof['stage']))<.0002
        assert all(p.sha(p.HERE/k)==v for k,v in proof['code'].items())
        if g>=1082:
            assert 'tail.py' in proof['code']
        record.update(geometry=proof['pass_sha'], stage=take.stage, lift=take.lift)
        land, meta = plain.strata(take)
        shift += land
        record.update(meta)
        if 731 <= g <= 1168:
            if g <= 903:
                layer, info = bodies.awn(take)
                shift += layer
                record.update(info)
            if g >= 884:
                layer, info = bodies.animal(take)
                shift += layer
                record.update(info)
                people, info = bodies.hunters(take)
                shift += people
                record.update(info)
            layer, info = powder.grade(take)
            shift += layer
            record.update(info)
            if 939 <= g <= 1062:
                leaf, info = sweep.stems(take)
                shift += leaf
                record.update(info)
    if g >= coast.START:
        path, receipt = handoff(g,origin)
        wet = cv.imread(str(path))
        record['shore'] = receipt['source']
        touched = np.abs(shift).max(axis=2)>.5
        if base is not bgr:
            touched |= cv.absdiff(base,bgr).max(axis=2)>0
            base = ground.restore(wet,base.astype('f')-bgr)
        else:
            base = wet
        record['shared_px'] = int(np.sum(touched & (cv.absdiff(bgr,wet).max(axis=2)>0)))
    return p.expose(base,shift), record


def shoot(g):
    assert FIRST<=g<=LAST
    start = time.monotonic()
    bgr, old = p.original(g)
    receipt = NOTES/f'{g:04}.json'
    path = PLATES/f'{g:04}.png'
    sign = signed(g)
    if receipt.is_file():
        prior = p.read(receipt)
        assert prior['G']==g and prior['recipe']==sign and prior['from_sha']==old
        assert prior['source']==p.sha(path)
        return prior
    assert bgr.dtype==np.uint8 and bgr.shape==(p.H,p.W,3)
    if g<=480:
        # 第1章と連続する火星への追加は統合側で一括。
        shutil.copyfile(p.ORIG/f'plates/{g:04}.png',path)
        result, extra = bgr, {}
    elif g >= 1188:
        source, note = handoff(g,old)
        shutil.copyfile(source,path)
        result, extra = cv.imread(str(path)), dict(shore=note['source'])
    else:
        result, extra = overlay(g,bgr,old)
        p.write(path,result)
    assert not np.any((result == 0) & (bgr > 0))
    assert not np.any((result == 255) & (bgr < 255))
    diff = cv.absdiff(bgr,result)
    row = dict(G=g, from_sha=old, source=p.sha(path), recipe=sign, seconds=time.monotonic()-start,
               mean=float(diff.mean()), peak=int(diff.max()), changed=int(np.sum(diff.max(axis=2)>0)), **extra)
    p.save(receipt,row)
    return row


def run(jobs,trial=None):
    global PLATES, NOTES
    assert jobs>0
    destination = p.OUT
    if trial is not None:
        if not trial.isalnum():
            raise ValueError('比較先は英数字で指定する')
        destination = p.OUT/'tests'/trial
    PLATES, NOTES = destination/'plates', destination/'receipts'
    start = time.monotonic()
    NOTES.mkdir(parents=True,exist_ok=True)
    PLATES.mkdir(parents=True,exist_ok=True)
    keys = dependencies()
    day.air()
    plain.engine()
    powder.engines()
    sweep.engine()
    ground.optics()
    rise.albedo()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for row in pool.map(shoot,range(FIRST,LAST+1)):
            rows.append(row)
            if row['G']%20==0 or row['G']==LAST:
                print('原画',row['G'],round(row['mean'],3),round(time.monotonic()-start,1),flush=True)
    assert len({r['source'] for r in rows})==LAST-FIRST+1
    assert [r['G'] for r in rows]==list(range(FIRST,LAST+1))
    p.save(destination/'production.json',dict(seconds=time.monotonic()-start, workers=jobs,
        python=platform.python_version(),numpy=np.__version__,opencv=cv.__version__,
        code=keys, rows=rows))
    p.save(destination/'order.json',[{k:r[k] for k in ('G','source','from_sha')} for r in rows])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--trial')
    args = parser.parse_args()
    run(args.jobs,args.trial)
