"""灯火の露光確認用。通常のロック・原板・デバイス検証を共有する。"""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shoot import OUT, BASE, SOURCES, launch04

if __name__ == '__main__':
    take, spec = sys.argv[1:]
    assert os.environ['MARS_SERIAL_LOCK'] == str(OUT/'cycles.lock')
    assert take.isidentifier() and take.startswith('markerLens')
    assert spec.startswith('frames:')
    launch04.LOCAL = HERE
    launch04.work('marker_pass', BASE/'assets'/SOURCES[5], OUT/'scene05'/take, [spec])
