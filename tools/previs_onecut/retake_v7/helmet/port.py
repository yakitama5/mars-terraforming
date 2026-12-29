"""前章末の移動と装具を引き継ぎ、日射と照明の双方で光学面を評価する。"""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
V6=HERE.parents[1]/'retake_v6'
sys.path[:0]=[str(HERE),str(HERE.parent/'lunar'),str(V6/'life31'),str(V6)]
import seam31

load=seam31.setup


def setup(original,entry):
    scope=load(original,entry)
    from base06 import seal
    import coating

    shot=scope[entry]
    old=seam31.attach

    def attach(stage,t,folder):
        old(stage,t,folder)
        assert t==0
        seal(folder/'shell.json',coating.apply(stage))
        stage.sc.frame_set(0)

    signature=shot.signature

    def sign(*paths):
        return signature(*paths,HERE/'port.py',HERE/'coating.py',HERE.parent/'lunar/lunar_detail.py')

    seam31.attach=attach
    shot.signature=sign
    return scope


seam31.setup=setup
runpy.run_path(str(V6/'union54/bed.py'))
