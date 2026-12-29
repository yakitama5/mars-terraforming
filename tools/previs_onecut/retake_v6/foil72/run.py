"""第1章の銀箔だけを撮影する。serial.py 経由で起動。"""
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cladding32.run import frames
from shoot import BASE, OUT, launch04


def main(take, spec, quality):
    assert os.environ['MARS_SERIAL_LOCK'] == str(OUT/'cycles.lock')
    assert re.fullmatch('cladding32F[0-9]*', take) and quality == 'final'
    sequence = frames(spec)
    assert sequence and min(sequence) >= 80
    launch04.LOCAL = HERE
    blend = BASE/'assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend'
    launch04.work('foil', blend, OUT/'cladding32'/take, [','.join(map(str, sequence))])


if __name__ == '__main__':
    main(*sys.argv[1:])
