"""点火時の水を7番まで分裂させる。既存の原板では組み立て方を変えない。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent),str(here.parent/'scene05')]
from ignition26 import measured as rig
from surf59 import water
from refinery51 import rims
from bolts62 import seats
i=sys.argv.index('--')
folder=Path(sys.argv[i+1])
assert folder.name.startswith('launch26WY')
def trace(path,record):
    if path.name=='negative.json':
        record=dict(record,primary={k:rig.base.sha(here/k) for k in ('run.py','measured.py')},
                    fasteners=rig.base.sha(Path(seats.__file__)))
    return rig.provenance(path,record)
ordinary=rims.build
def assemble(shot):
    plated=ordinary(shot)
    shot.bolt_log=seats.build(shot)
    print('STEP SEATS',shot.bolt_log,flush=True)
    return plated
rims.build=assemble
rig.stream=water
rig.base.seal=trace
rig.base.driver.shoot=rig.install
rig.base.run(folder,sys.argv[i+2])
