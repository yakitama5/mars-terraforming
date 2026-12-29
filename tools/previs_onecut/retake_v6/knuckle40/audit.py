"""撮影JSONのうち実際に露光した人体・袖と道具を確認。標準ライブラリのみ。"""
from pathlib import Path
import hashlib
import json
import math
import re
import sys

def verify(row):
    assert math.isfinite(row['frame'])
    assert set(row['sha256'])=={'body','pen','rule','band','linen'}
    assert all(re.fullmatch('[0-9a-f]{64}',v) for v in row['sha256'].values())
    assert len(set(row['sha256'].values()))==5
    assert row['anchor_mm']<1.e-6 and row['flips']==0,row
    moves=row['max_mm']
    assert moves['head']==moves['seam']==0.
    assert .1<moves['L fingers']<2. and .1<moves['R fingers']<2.
    assert .1<moves['left']<8. and 0.<moves['right']<2.
    for key in ('pen','rule','chin','band'):
        d=row['contacts'][key]
        assert d['hits_after']==d['hits_before']==0,(key,d)
        assert d['near_shift']<.0001 and d['near_mm']<.001,(key,d)
        assert 0<=d['before']<10000. and 0<=d['after']<10000.
        if min(d['before'],d['after'])<=2.:
            assert abs(d['before']-d['after'])<.001,(key,d)
    hem=row['contacts']['hem']
    assert hem['hits_before']==hem['hits_after'],hem
    cloth=row['linen']
    assert cloth['intersections']==cloth['self_hits']==0,cloth
    assert cloth['gap_mm']>.1 and (cloth['desk_mm'] is None or cloth['desk_mm']>0.),cloth
    before,after=row['desk_mm']
    assert after>=0. and (before>2. or abs(before-after)<.001),(before,after)
    return True

def check(path):
    row=json.loads(path.read_text())
    assert hashlib.sha256(path.with_suffix('.png').read_bytes()).hexdigest()==row['sha256']
    if all(row['room'][1:3]):
        assert row['knuckle40']['frame']==row['frame']
        verify(row['knuckle40'])
    return True

if __name__=='__main__':
    paths=[Path(s) for s in sys.argv[1:]]
    assert paths
    for path in paths:check(path)
    print('VERIFIED',len(paths))
