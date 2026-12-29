"""従来の逆手・回内・材質を設定した後で腕の最終段にだけ追加する。"""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
inside = runpy.run_path(str(here.parent / 'inside23/finish/plate.py'))
sys.path.insert(0, str(here))
from fold import install


def prepare(folder):
    inside['prepare'](folder)
    c = inside['c']
    for name in ('run.py', 'plate.py', 'fold.py'):
        path = here / name
        target = folder / ('elbow_' + name)
        if target.exists():
            assert c.digest(path) == c.digest(target)
        else:
            c.shutil.copyfile(path, target)
    cuff = inside['extension_cuff_fix']
    finish = cuff.settle

    def settle(body):
        info = finish(body)
        info['elbow33'] = install(body)
        c.write(folder / 'elbow.json', info['elbow33'])
        return info

    cuff.settle = settle


if __name__ == '__main__':
    path, selection, mode, stages = sys.argv[sys.argv.index('--') + 1:][:4]
    prepare(Path(path))
    inside['host']['plate'].main(Path(path), selection, mode, stages)
