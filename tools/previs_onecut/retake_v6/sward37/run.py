"""追走中の逆手と谷の材質を一度の露光で記録。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'inside23'))
from polish import original
if __name__=='__main__':
    original.__file__=__file__
    original.run(*sys.argv[1:],'1234')
