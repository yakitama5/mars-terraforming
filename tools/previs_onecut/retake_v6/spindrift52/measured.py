"""散水単体の同条件試験。点火を早める前の旧時刻で透明層の上限と破断を比較。"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'scene05'),str(HERE.parent)]
from spray21 import measured as rain
from ignition26 import membrane
from spindrift52 import water
base=rain.base

def stage(shot,folder,spec):
    shot.tails=rain.setup(shot)
    membrane.build(shot.deluge.fan.obj)
    water.install(shot)
    base.driver.update=expose
    rain.old_shoot(shot,folder,spec)

def expose(shot,group,f):
    row=rain.expose(shot,group,f)
    row['membrane']=membrane.adjust(shot,f,rain.NAME)
    row["torrent39"]=water.update(shot,f)
    assert shot.sc.cycles.transparent_max_bounces==48
    return row

def pin(path,record):
    if path.name=='negative.json':
        record=dict(record,torrent39=water.identity(),sheet=base.sha(Path(membrane.__file__)),entry=base.sha(Path(__file__)))
    return rain.provenance(path,record)

if __name__=='__main__':
    i=sys.argv.index('--')
    base.seal=pin
    base.driver.shoot=stage
    base.run(Path(sys.argv[i+1]),sys.argv[i+2])
