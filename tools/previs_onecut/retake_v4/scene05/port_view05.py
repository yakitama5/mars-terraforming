"""排炎路の奥で視野の一部を遮る偏向板を避け、排気口の内側から5口を検査。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base05 import *
def run():
    sys.path.insert(0,str(SRC))
    import shoot05 as shooter
    import bpy,macro05,plume,projection
    from mathutils import Quaternion
    folder=Path(sys.argv[sys.argv.index('--')+1])
    shot=shooter.rig(bpy.context.scene,folder,'launch')
    units=[(plume.light(shot.sc,shot.cape.root,'Probe light '+str(i),(1.,.97,.92),.52,loc),gain)
          for i,(loc,gain) in enumerate([((.1,.1,-2.72),520.),((.1,3.84,-1.34),338.),((.1,-3.84,-1.34),338.),
                                        ((3.84,.1,-1.34),338.),((-3.84,.1,-1.34),338.)])]
    original=macro05.point
    def close(shot,group,f):
        original(shot,'macro_underside',f)
        scale=projection.scale(636+f)
        cam=shot.sc.camera
        cam.location=(.0,.0,-3.32)
        cam.rotation_quaternion=Quaternion((1,0,0),3.141592653589793)
        cam.data.lens=3.9
        for lamp,power in units:
            lamp.data.use_shadow=False
            lamp.data.energy=power*scale**2
            lamp.data.shadow_soft_size=.52*scale
        shot.dawn.update()
        return dict(inspection=True,local=list(cam.location),pose=list(cam.rotation_quaternion),lens=cam.data.lens,
                   light_power=[o.data.energy for o,_ in units],shadow=False,source=sha(Path(__file__)))
    macro05.point=close
    shooter.shoot(shot,folder,'macro_bore:30,47,133,144,146')
if __name__=='__main__':
    if '--' in sys.argv:run()
    else:
        import fcntl,launch04
        assert sha(LAND)==read(HERE/'input.json')['land']
        with (HERE/'render.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            launch04.LOCAL=SRC
            launch04.work('port_view05',LAND,HERE/'still01',[])

