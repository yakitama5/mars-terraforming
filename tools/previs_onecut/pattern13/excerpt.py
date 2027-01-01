"""帆に寄る2秒、36秒の本編、月の引き6秒を、上映原画と同じ順で試写する。"""
import argparse
import tempfile
from pathlib import Path

from schedule import name, folder, inside, baseline, check, once, load, sha, ROOT, BASELINE
from clock9 import CUT, LAST, EXTRA, SPF
from editor import encode, mux
from codec import probe
from concert import MASTER

CLIP='Dear_Mars_V9_R2_voyage.mp4'


def plan(show):
    home=folder('Show',show)
    edition=load(inside(home,'edit.json'))
    check(edition['reference']==BASELINE and edition['edition']==baseline() and
          edition['movie']==sha(inside(home,MASTER)), '上映版が違います')
    order=edition['order'][CUT:LAST]
    check([q['G'] for q in order]==list(range(1231,2551)), '上映Gの連続性')
    patches={q['G']:inside(ROOT,q['image']) for q in order}
    sound=folder('Sound',edition['sound'])
    wav=inside(sound,'insert.wav')
    check(sha(inside(sound,'master.wav'))==edition['pcm'] and
          sha(inside(sound,'cues.json'))==edition['cues'],'音声編集票')
    return home,edition,order,patches,wav


def export(show):
    """全編の圧縮映像を経由せず、前後を含む1,320枚から直接書き出す。"""
    home,_,order,patches,wav=plan(show)
    target=inside(home,CLIP)
    check(not target.exists(),target)
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        silent=Path(tmp)/'Exposure.mp4'
        encode(silent,order,None,None,patches=patches)
        mux(silent,wav,target)
    v,a=probe(target,'-show_streams')['streams']
    check(int(v['nb_frames'])==EXTRA and int(a['duration_ts'])==EXTRA*SPF, '44秒')


def audit(show):
    from audit import inspect
    from foley import raw
    import numpy as np
    home,edition,_,_,wav=plan(show)
    pcm=raw(wav.parent/'master.wav')[CUT*SPF:LAST*SPF]
    check(len(pcm)==EXTRA*SPF and np.array_equal(pcm,raw(wav)),'44秒のPCMが全編と異なる')
    inspection=inspect(home/CLIP,EXTRA,True)
    inspection.update(first=CUT+1,last=LAST,master=edition['movie'],pcm=sha(wav))
    once(folder('Check',show)/'excerpt.json',inspection)
    return inspection


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('show',type=name)
    p.add_argument('--run',action='store_true')
    p.add_argument('--check',action='store_true')
    options=p.parse_args()
    if options.run:
        export(options.show)
    if options.check:
        print(audit(options.show))
    if not (options.run or options.check):
        print(plan(options.show)[0]/CLIP)
