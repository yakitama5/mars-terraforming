"""第1章の銀箔だけを再撮影する。serial.py 経由、従来の面積積分区間には入らない。"""
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
FIRST, LAST = 56, 254
PICKS = (90, 99, 106, 115, 140, 180)


def frames(spec):
    if spec == 'picks':
        return PICKS
    result = []
    for token in spec.split(','):
        match = re.fullmatch(r'([0-9]+)(?:(?:\.\.|-)([0-9]+))?', token)
        if not match:
            raise ValueError(token)
        a, b = match.groups()
        if not FIRST <= int(a) <= int(b or a) <= LAST:
            raise ValueError(token)
        result.extend(range(int(a), int(b or a) + 1))
    if len(result) != len(set(result)):
        raise ValueError('コマ重複')
    return result


def main(take, spec, quality):
    sys.path.insert(0, str(HERE.parent))
    from shoot import OUT, BASE, launch04
    assert os.environ['MARS_SERIAL_LOCK'] == str(OUT/'cycles.lock')
    assert re.fullmatch('cladding32A[0-9]*', take) and quality == 'final'
    launch04.LOCAL = HERE
    blend = BASE/'assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend'
    launch04.work('silver', blend, OUT/'cladding32'/take, [','.join(map(str, frames(spec)))])


if __name__ == '__main__':
    main(*sys.argv[1:])
