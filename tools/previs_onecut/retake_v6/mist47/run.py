"""最後の燃焼が見えなくなるまで吸収量を測る。旧試験の撮影設定を引き継ぐ。"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from opacity36 import run as base
def sequence(spec):
    assert spec=='730..740'
    return list(range(730,741))
base.HERE=HERE
base.frames=sequence
if __name__=='__main__':
    base.run(*sys.argv[1:])
