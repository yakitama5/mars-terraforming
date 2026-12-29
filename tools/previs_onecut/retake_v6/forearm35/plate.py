"""逆手の取り付け時だけ、回旋後の断面中心と幅を調整する。"""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
elbow = runpy.run_path(str(here.parent / 'elbow33/plate.py'))
inside = elbow['inside']
sys.path.insert(0, str(here))
import spine


def prepare(folder):
    elbow['prepare'](folder)
    c = inside['c']
    for name in ('run.py', 'plate.py', 'spine.py'):
        path = here / name
        target = folder / ('forearm_' + name)
        if target.exists():
            assert c.digest(path) == c.digest(target)
        else:
            c.shutil.copyfile(path, target)
    cuff = inside['extension_cuff_fix']
    finish = cuff.settle
    grip = inside['recoil'].grip

    def settle(body):
        previous = grip.orient
        try:
            grip.orient = spine.orient(previous)
            return finish(body)
        finally:
            grip.orient = previous

    cuff.settle = settle


if __name__ == '__main__':
    path, selection, mode, stages = sys.argv[sys.argv.index('--') + 1:][:4]
    prepare(Path(path))
    inside['host']['plate'].main(Path(path), selection, mode, stages)
