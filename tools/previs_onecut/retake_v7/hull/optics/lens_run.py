"""G230前後の調査と独立した短尺撮影用の入口。採用済み原画へ書き込まない。"""
from pathlib import Path
import os
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from takes import BASE, STORE, V6, REF

OUT = STORE / 'optics'
SOURCE = BASE / 'assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend'
HULL = STORE / 'Hull01/outbound'


def direct(name, program, spec):
    assert re.fullmatch('[A-Z][A-Za-z0-9]{3,25}', name)
    assert program in ('camera_probe', 'exposure')
    assert os.environ['MARS_SERIAL_LOCK'] == str(REF/'cycles.lock')
    sys.path.insert(0, str(V6))
    from shoot import launch04
    launch04.LOCAL = HERE
    launch04.work(program, SOURCE, OUT/name, [spec])


if __name__ == '__main__':
    direct(*sys.argv[1:])
