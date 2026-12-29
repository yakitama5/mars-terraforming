"""静止専用。粒子対照用の主光路を先に完了し、その後でのみ暗いノズル裏へ検査光を追加。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base05 import *
def run():
    sys.path.insert(0,str(SRC))
    import shoot05 as shooter
    import bpy,macro05,plume,projection
    assert Path(shooter.__file__).parent==SRC
    folder=Path(sys.argv[sys.argv.index('--')+1])
    shot=shooter.rig(bpy.context.scene,folder,'launch')
    shooter.shoot(shot,folder,'frames:250')
    lamp=plume.light(shot.sc,shot.cape.root,'Inspection only - underside',(1.,.93,.82),2.2,(-2.9,2.1,-6.))
    original=shooter.update
    def detail(shot,group,f):
        assert group=='macro_inspection'
        scale=projection.scale(f+636)
        lamp.data.energy=3500*scale**2
        lamp.data.shadow_soft_size=1.8*scale
        info=original(shot,'macro_underside',f)
        info['group']=group
        info['examination']=dict(only=True,name=lamp.name,watts=lamp.data.energy,source=sha(Path(__file__)))
        assert lamp.name in info['lights']
        return info
    shooter.update=detail
    shooter.shoot(shot,folder,'macro_inspection:30,47,133,144')
if __name__=='__main__':
    if '--'in sys.argv:run()
    else:
        import fcntl,launch04
        assert sha(LAND)==read(HERE/'input.json')['land']
        with (HERE/'render.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            launch04.LOCAL=SRC
            launch04.work('underside05',LAND,HERE/'still01',[])

