"""実際に追加撮影した30コマだけを現像。噴流、散水と氷片は同一の物理時計。"""
from pathlib import Path
import argparse
import sys
import time

import cv2

from steam import RISE, FLIGHT, HERE, hardware, tl, show
from rise import START, STOP
import expose


def develop(p):
    f = p-99
    g = p-show.OFFSET+show.HEAD[4]
    assert p == show.physical(g) and START <= p <= STOP
    path = RISE/f'frames/{p:04}.json'
    raw = tl.read(path)
    assert raw['cut8']==dict(F=g-show.HEAD[4], G=g, p=p, camera=p)
    assert tl.sha(RISE/'manifolds.npy')==tl.sha(FLIGHT/'manifolds.npy')
    plate = RISE/f'prints/{f:04}.png'
    plate.parent.mkdir(exist_ok=True)
    log = plate.with_suffix('.json')
    if not log.exists():
        start = time.monotonic()
        image, row = expose.develop(RISE,f,hardware())
        assert row['scatter']==row['atmosphere']['embers']['count']==0
        assert row['atmosphere']['peak_jet']==0. and row['subframes']==3
        assert cv2.imwrite(str(plate),image,[cv2.IMWRITE_PNG_COMPRESSION,2])
        row.update(show=raw['cut8'], record=tl.sha(path), sha256=tl.sha(plate),
                   recipe=tl.sha(Path(__file__)), upstream=tl.sha(Path(expose.__file__)),
                   seconds=time.monotonic()-start)
        tl.dump(log,row)
    row = tl.read(log)
    assert row['record']==tl.sha(path) and row['sha256']==tl.sha(plate)
    assert row['recipe']==tl.sha(__file__) and row['upstream']==tl.sha(Path(expose.__file__))
    print(p,g,round(row['sim'][0],4),row['ice'],round(row['seconds'],2),flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--available',action='store_true')
    args=cli.parse_args()
    for p in range(START,STOP+1):
        if not args.available or (RISE/f'frames/{p:04}.json').is_file():
            develop(p)
