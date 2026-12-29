"""元のポーズと組み立て検査を通った原板の上で、材質と地形だけを適用。"""
from pathlib import Path
import sys,runpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OLD=ROOT/'life31'
sys.path[:0]=[str(OLD),str(ROOT)]
from settle46 import relief
import scree,seam31
relief.apply()
folder=Path(sys.argv[sys.argv.index('--')+1])
job={'scene06':'lunar','scene07':'approach'}[folder.parent.name]
base=seam31.setup
def setup(original,entry):
    scope=base(original,entry)
    import pack
    from gasket45 import collar
    pack.fit=collar.fit
    scree.install(scope)
    unit=scope[entry]
    signature=unit.signature
    def sign(*paths):
        return signature(*paths,OLD/'seam31.py',OLD/'scree.py',OLD/'pack.py',
                ROOT/'gasket45/collar.py',HERE/'bed.py',HERE/'relief.py',HERE/'envelope.py')
    unit.signature=sign
    return scope
seam31.setup=setup
runpy.run_path(str(OLD/(job+'.py')))
