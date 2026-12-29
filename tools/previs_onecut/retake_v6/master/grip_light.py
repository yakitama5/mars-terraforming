"""固定した接写の同じ領域を追跡。点状の反射と緩い照り、握った掌の主皺。"""
from timeline import *
from gloss_profile import profile
import numpy as np

SAMPLES = {639: {'index':(503,135), 'middle':(417,153), 'little':(269,201)},
           685: {'middle':(407,166), 'ring':(330,189)}}


def measure(take):
    result = {}
    rows = []
    for mark in ('0639-thumb','0685-thumb','0687.125-palm','0687.500-palm'):
        path = OUT/'scene02'/take/'views'/(mark+'.png')
        assert sha(path)==read(path.with_suffix('.json'))['sha256']
        light = get(path) @ [.0722,.7152,.2126]
        if mark.endswith('thumb'):
            sample = {k:profile(light[y-4:y+5,x-7:x+8]) for k,(x,y) in SAMPLES[int(mark[:4])].items()}
            rows.extend(round(a['span'],2) for a in sample.values())
        else:
            sample = dict(axes=[float(light[y,370:432].mean()) for y in (347,382)])
            rows.extend(round(a,2) for a in sample['axes'])
        result[mark] = dict(sha=sha(path),values=sample)
    print(take,rows)
    return result


if __name__ == '__main__':
    takes=sys.argv[1:]
    assert takes and all(t.isidentifier() for t in takes)
    dest=OUT/'master_tests'/'gloss'
    dest.mkdir(exist_ok=True)
    dump(dest/(takes[-1]+'.json'),dict(samples=SAMPLES,script=sha(Path(__file__)),
        algorithm=sha(HERE/'gloss_profile.py'),takes={t:measure(t) for t in takes}))
