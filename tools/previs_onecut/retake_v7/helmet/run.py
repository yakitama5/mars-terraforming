"""月と機内をつなぐヘルメットの表面を再撮影。第7章のカメラと船の姿勢は共通。"""
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'retake_v6'))
from shoot import OUT, BASE, SOURCES, launch04
from life31.run import frames


def run(take,spec):
    assert take.isidentifier() and take.startswith('Shield')
    if os.environ.get('MARS_SERIAL_LOCK')!=str(OUT/'cycles.lock'):
        raise RuntimeError('撮影機の排他が必要です')
    numbers=frames('S7:'+spec)['S7']
    assert min(numbers)>=17 and max(numbers)<=110
    launch04.LOCAL=HERE
    target=BASE/'assets/v7_retake_assets/helmet/scene07'/take
    launch04.work('port',BASE/'assets'/SOURCES[7],target,
                  ['native','frames:'+','.join(map(str,numbers))])


if __name__=='__main__':
    run(*sys.argv[1:])
