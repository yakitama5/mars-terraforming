"""試写候補と採用原画の現像。再撮影の入力、元の演技、光学値を照合する。"""
from pathlib import Path
import sys
import time
import cv2
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import (BASE, OUT, NEGATIVE, FIRST, LAST, ENTRY, EXIT, PULL, RETURN,
                      ref, load, write, sha)
from lift8 import START, STOP, RIBS, BOUNCE
from lining8 import LINING, selected as hem_frames
from graphite8 import MARK, START_PEN, END_PEN, plan as ink_plan
from fibre8 import FIBRE, gain
from reveal8 import RISE, FIRST_RIB, LAST_RIB
from run import frames
from window8 import verify_v7, develop


def baseline():
    begin = time.monotonic()
    checked = []
    index = load(NEGATIVE.parent/'order.json')
    assert len(index)==3200
    for g in range(FIRST,LAST+1):
        f = g-FIRST+1
        item = index[g-1]
        assert item['G']==g and item['source']==sha(NEGATIVE/f'{g:04}.png')
        if ENTRY<=f<=EXIT or START<=f<=STOP:
            checked.append(verify_v7(f))
        else:
            checked.append(dict(G=g,F=f,source=item['source']))
        if f%30==0:
            print('VERIFIED V7',f,round(time.monotonic()-begin,2),flush=True)
    write(OUT/'control.json',dict(frames=checked,original=sha(NEGATIVE.parent/'order.json'),
                                  seconds=time.monotonic()-begin))


def validate(folder, f, row, old):
    assert row['samples']==44 and row['min_samples']==12
    assert row['device']=='GPU' and row['oidn_gpu'] and row['denoiser']=='OPENIMAGEDENOISE'
    assert row['settings']==sha(folder/'settings.json')
    assert row['recipe']==sha(folder/'recipe.json')
    for key in ('frame','output_frame','assembly_clock','global_frame','room','graphite','launch'):
        assert row[key]==old[key],(f,key)
    a,b = row['camera'],old['camera']
    assert a.keys()==b.keys()
    for key in a.keys()-{'focus_m','fstop'}:
        assert a[key]==b[key],(f,key)
    key = 'focus8' if f<=EXIT else 'lift8'
    measure = row[key]
    assert measure['take']==folder.name
    assert measure['original_m']==b['focus_m'] and measure['original_fstop']==b['fstop']
    assert abs(measure['focus_m']-a['focus_m'])<2.e-5 and abs(measure['fstop']-a['fstop'])<2.e-5
    if f<=EXIT:
        # 元の指、手、袖、鉛筆、定規の変形後頂点と机・頬・指腹の検査を再現する。
        assert row['knuckle40']==old['knuckle40'],(f,'hand')
        if folder.name in (LINING,MARK,FIBRE):
            base = load(OUT/RETURN/f'frames/{f:04}.json')
            for tag in ('knuckle40','graphite','camera','room','launch','samples',
                        'min_samples','threshold','registration'):
                assert base[tag]==row[tag],(f,tag)
            assert dict(base['focus8'],take=folder.name)==row['focus8']
            if folder.name==FIBRE:
                current = row['lights']['Print']
                power = base['lights']['Print']
                assert row['fibre8']==dict(gain=gain(f),prior=power)
                assert dict(base['lights'],Print=current)==row['lights']
                assert abs(current-power*gain(f))<1.e-5
            else:
                assert row['lights']==base['lights']
            if folder.name in (MARK,FIBRE):
                rehearsal = load(OUT/'graphite.json')['samples'][str(f)]
                assert row['graphite8']==rehearsal==ink_plan(f)
    if f>=488:
        assert row['quay']==old['quay'],(f,'water')
    if folder.name==RISE:
        base = load(OUT/BOUNCE/f'frames/{f:04}.json')
        for field in ('launch','camera','graphite','room'):
            assert row[field]==base[field],(f,field)
        trial = load(OUT/'reveal.json')[str(f)]
        for field in ('chalk','phase','reflection','light_ratio','axis','origin'):
            assert measure[field]==trial[field],(f,field)
    return measure


def proof(folder, f):
    row = load(folder/f'frames/{f:04}.json')
    prior = load(ref(f)/f'frames/{f:04}.json')
    measure = validate(folder,f,row,prior)
    g = FIRST+f-1
    reference = NEGATIVE/f'{g:04}.png'
    meta = load(NEGATIVE.parent/f'log/{g:04}.json')
    assert sha(reference)==meta['source']
    image, log = develop(folder,f,row,prior,g,meta)
    assert image.shape==(720,1280,3) and image.dtype==np.uint8
    previous = cv2.imread(str(reference))
    changed = cv2.absdiff(image,previous)
    log.update(G=g,F=f,from_sha=meta['source'],take=folder.name,measured=measure,
               color_mae=float(changed.mean()),added_white=int(((image==255)&(previous!=255)).sum()),
               added_black=int(((image==0)&(previous!=0)).sum()))
    return image,log


def save(path, image):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_suffix('.writing.png')
    if not cv2.imwrite(str(tmp),image,[cv2.IMWRITE_PNG_COMPRESSION,2]):
        raise IOError(path)
    tmp.replace(path)


def process(take, spec):
    folder = OUT/take
    allowed = (ENTRY,EXIT) if take in (PULL,RETURN,LINING,MARK,FIBRE) else (START,STOP)
    assert take in (PULL,RETURN,LINING,MARK,FIBRE,RIBS,BOUNCE,RISE)
    for rel,signature in load(folder/'settings8.json').items():
        assert sha(BASE/rel)==signature,rel
    selected = tuple(frames(spec))
    if take==LINING:
        assert set(selected)<=hem_frames()
    if take in (MARK,FIBRE):
        allowed = START_PEN,END_PEN
    if take==RISE:
        allowed = FIRST_RIB,LAST_RIB
    assert allowed[0]<=min(selected)<=max(selected)<=allowed[1]
    elapsed = time.monotonic()
    for f in selected:
        g = f+FIRST-1
        target = folder/f'prints/{g:04}.png'
        image, log = proof(folder,f)
        save(target,image)
        log['source'] = sha(target)
        log['recipe'] = {s:sha(Path(__file__).parent/s) for s in ('develop8.py','window8.py')}
        write(target.with_suffix('.json'),log)
        print('DEVELOPED',take,f,g,round(log['color_mae'],3),
              round(time.monotonic()-elapsed,1),flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['control']:
        baseline()
    else:
        process(*sys.argv[1:])
