"""室内組み上げ後に、既存のペン・尺と全材質変更後の両方の評価位置を検査。"""
from pathlib import Path
import sys,json,tempfile
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'scene04')]
import assemblycheck as check, motion12Film, nail_bed, dimension, leader, vellum, instruments25
import numpy as np
from basis04 import dump
from timing04 import source
old=check.night
def night(sh,folder):
    vellum.mount(sh)
    old(sh,folder)
check.night=night
class Done(Exception):pass
def start(sh):
    motion12Film.performance(sh)
    sc=sh.sc
    nail_bed.dress(sc)
    dimension.install(sc)
    leader.install(sh)
    def snapshot(f):
        sh.study.update(sh.office,max(36,source(f)))
        sc.frame_set(f)
        sh.office.update()
        data=[]
        for ob in instruments25.tools(sc):
            obj=ob.evaluated_get(sh.office.depsgraph)
            m=np.array(obj.matrix_world)
            v=np.array([x.co[:]for x in obj.data.vertices])
            data.append(v@m[:3,:3].T+m[:3,3])
        return np.concatenate(data)
    before={f:snapshot(f)for f in (120,230,270,290,307,312,325,330,350,370,400,423)}
    instruments25.install(sh)
    for f,x in before.items():
        y=snapshot(f)
        print('VERIFIED instruments25-position',f,len(y),float(np.abs(x-y).max()),flush=True)
        assert np.array_equal(x,y)
    raise Done()
check.performance=start
with tempfile.TemporaryDirectory(dir=HERE)as temp:
    folder=Path(temp)
    dump(folder/'motion08.json',dict())
    try:check.inspect(folder)
    except Done:print('VERIFIED installed',flush=True)
