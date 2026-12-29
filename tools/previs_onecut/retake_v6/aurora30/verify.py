"""発光関数と差し替え集合を CPU で確認。引数があれば撮影票を B/01 と照合する。"""
import json
import math
from pathlib import Path
import sys
from run import FIRST, LAST, frames
from vacuum import distribution, fade
if len(sys.argv)>1 and sys.argv[1].startswith('aurora30D'):
    from ballistic import distribution
elif len(sys.argv)>1 and sys.argv[1].startswith('aurora30C'):
    from freejet import distribution
elif len(sys.argv)>1 and sys.argv[1]!='aurora30A':
    from dilation import distribution

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]/'assets/v6_retake_assets'
BASELINE = ROOT/'scene07/previewV6_01/frames'


class Scalar:
    add = staticmethod(lambda a,b: a+b)
    mul = staticmethod(lambda a,b: a*b)
    @staticmethod
    def calc(op,*args):
        return {'MAXIMUM':max, 'DIVIDE':lambda a,b:a/b, 'EXPONENT':math.exp}[op](*args)
    @staticmethod
    def range(d,a,b,x,y):
        t = max(0., min(1., (d-a)/(b-a)))
        return x+(y-x)*t**3*(10+t*(-15+6*t))


def profile(d,r):
    white, blue, edge = distribution(Scalar, d, r*r, 1.)
    return white*.581 + blue + edge*.94


def scan(d):
    value = profile(d,0)
    lo, hi = 0., 10.
    for _ in range(42):
        mid = (lo+hi)/2
        if profile(d,mid) < value/2:
            hi = mid
        else:
            lo = mid
    return dict(d=d, blue=value, half_width=hi, relative=value/profile(0.,0.))


def verify():
    rows = [scan(i/20.) for i in range(241)]
    for a,b in zip(rows,rows[1:]):
        assert b['blue'] < a['blue'] and b['half_width'] > a['half_width']
    assert rows[120]['relative'] < .02
    assert all(profile(i/100,0) > 0 for i in range(-138,1201))
    assert fade(270)==0 and fade(279)==1
    assert all(fade(f) < fade(f+1) for f in range(270,279))
    for invalid in ['270','560','271..560','272..271','271,271','271;dark:272']:
        try:
            frames(invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    assert frames('271,273-274') == [271,273,274]
    changed = frames('271..559')
    assert len(changed)==289 and (FIRST, LAST)==(271,559)
    assert [3040+f for f in range(1,561) if f in changed] == list(range(3311,3600))
    for f in range(1,561):
        row = json.loads((BASELINE/f'{f:04}.json').read_text())
        assert row['G'] == 3040+f and row['frame'] == f
        if f in changed:
            assert row['state']['vehicle']['jets']['lit'] and row['state']['fade'] > 0.
        if f == 560:
            assert row['state']['fade'] == 0.
    return dict(profile=[rows[j] for j in [0,20,40,80,120,160,240]], changed=len(changed),
                preserved=560-len(changed), global_range=[3311,3599])


def receipts(title,spec):
    sys.path.insert(0, str(HERE.parent/'master'))
    from negative import fresh
    folder = ROOT/'scene07'/title
    checked = []
    for f in frames(spec):
        p, _ = fresh(folder,7,f,False)
        a = json.loads((BASELINE/f'{f:04}.json').read_text())['state']
        b = json.loads(p.with_suffix('.json').read_text())['state']
        for k in ('sun','space','weight','fade','body','navigation','mask','title','advection'):
            assert a[k] == b[k], (f,k)
        for k in ('camera_world','lens_mm','focus_m','fstop','global_time_s','exposure_ev'):
            assert a['view']['camera'][k] == b['view']['camera'][k], (f,k)
        assert a['view']['actual'] == b['view']['actual']
        assert a['vehicle']['jets']['axis'] == b['vehicle']['jets']['axis']
        assert b['vehicle']['jets']['finish'] == fade(f)
        for k,v in a['sources'].items():
            if not k.startswith('Nozzle glow '):
                assert b['sources'][k] == v
        checked.append(f)
    return checked


if __name__ == '__main__':
    evidence = verify()
    if len(sys.argv)>1:
        evidence['receipts'] = receipts(*sys.argv[1:])
    print(json.dumps(evidence,indent=2))
