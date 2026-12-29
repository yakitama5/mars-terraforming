"""inside23/polish.py と同じ撮影処理に、肘の局所補正を追加する。"""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'inside23'))
from polish import original

if __name__ == '__main__':
    original.__file__ = __file__
    original.run(*sys.argv[1:], '1234')
