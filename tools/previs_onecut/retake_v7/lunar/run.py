"""tools/previs_onecut から retake_v6/serial.py 経由で起動する。"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'retake_v6'))
from shoot import OUT, BASE, SOURCES, launch04
from life31.run import frames

STORE = BASE / 'assets/v7_retake_assets/lunar/scene06'


def main(take, spec, *checks):
    if os.environ.get('MARS_SERIAL_LOCK') != str(OUT / 'cycles.lock'):
        raise RuntimeError('GPU の排他が必要です')
    if not take.isidentifier():
        raise ValueError(take)
    def group(label, seq):
        return label + ':' + ','.join(map(str, frames('S6:' + seq)['S6']))

    shots = [group('frames', spec)]
    for pair in checks:
        label, selection = pair.split(':')
        if label not in ('tips','rear','boots','console','nodust','noarms'):
            raise ValueError(label)
        shots.append(group(label, selection))
    launch04.LOCAL = HERE
    launch04.work('stage', BASE / 'assets' / SOURCES[6], STORE / take,
                  ['native', ';'.join(shots)])


if __name__ == '__main__':
    main(*sys.argv[1:])
