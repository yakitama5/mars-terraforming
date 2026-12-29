"""撮影に用いたリグと地面を再評価。地球を通る視線に対し遮る面を調べる。"""
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ground
ground.use()
import bpy
import camera06, movement06, touch06, rig06, planet06, lunar_stage, orbit
from base06 import start, read, dump, sha

for mod in (movement06,touch06,rig06,planet06):
    mod.DIR=ground.DIR
camera06.track=orbit.track


if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(ground.OUT.parent/'cycles.lock')
    folder,(quality,selection)=start()
    sc=lunar_stage.prepare(bpy.context.scene)
    if quality=='geometry':
        assert selection in ('focus','full')
        movement06.verify(sc,folder,selection=='full')
    else:
        assert quality=='sight' and selection in ('proxy','native')
        planet06.analyze(sc,folder,[selection])
    modules=[movement06,touch06,rig06,planet06,orbit,ground,camera06]
    for key in ('reframe','crescent','sweep','canopy','left_arc','atrium'):
        if key in sys.modules:modules.append(sys.modules[key])
    dump(folder/'sources.json',dict(sources={Path(m.__file__).name:sha(Path(m.__file__)) for m in modules},
        ground=sha(ground.DIR/'floor.npz'),mode=quality,selection=selection))
