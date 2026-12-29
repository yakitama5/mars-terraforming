"""retake_v6/serial.py の中でのみ Cycles を起動する。"""
import os
import sys

from takes import BASE, HERE, KEYS, REF, SILVER, V6, folder, frames


def run(take, selector, spec):
    if os.environ.get('MARS_SERIAL_LOCK') != str(REF / 'cycles.lock'):
        raise RuntimeError('撮影機の排他が必要です')
    sys.path.insert(0, str(V6))
    from shoot import launch04, SOURCES
    launch04.LOCAL = HERE
    selected = KEYS if selector == 'both' else (selector,)
    for key in selected:
        numbers = ','.join(map(str, frames(key, spec)))
        dest = folder(take) / key
        if key == SILVER:
            asset = BASE / 'assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend'
            launch04.work('leaving', asset, dest, [numbers])
        else:
            launch04.work('returning', BASE / 'assets' / SOURCES[7], dest,
                          ['native', 'frames:' + numbers])


if __name__ == '__main__':
    run(*sys.argv[1:])
