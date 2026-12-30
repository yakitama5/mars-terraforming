"""V7の動き検査を同じ条件で新旧に適用する。他章の時刻を発射場の時計でずらさない。"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]/'retake_v7/review'),str(HERE.parent)]
from clock8 import V7, OUT, N
import cadence
from cadence import tl


def measure(take):
    if take=='V7':
        movie = V7/'master/Dear_Mars_720p30_mb_v7_sfx.mp4'
        reference = '9f2c09a763f7132d074c2a00bef6b9e977377c8d20f0bfaaa80afb14f3aec58d'
        n = 3200
    else:
        folder = OUT/'prints'/take
        movie = folder/'Dear_Mars_720p30_mb_v8_sfx.mp4'
        reference = tl.read(folder/'encoded.json')['sha256']
        n = N
    gallery = OUT/'review'/take
    gallery.mkdir(exist_ok=True,parents=True)
    rows = cadence.read_movie(movie,reference,n,gallery/'motion.json')
    result = cadence.observations(rows)
    assert result['total']==n-2
    tl.dump(gallery/'observations.json',result)
    print(take,result['reliable'],'/ ',result['total'],len(result['pulses']),len(result['review']))
    print(result['review'][:20])


if __name__=='__main__':
    for take in sys.argv[1:]:
        assert take.isidentifier()
        measure(take)
