from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
"""実際の照明、露光中の動作と水を残した別角度。検査以外に使用しない。"""
from orbit05 import *
from launch_checks import MACROS
ANGLE={
    220: ((-1.35,13.69,7.82),(-5.1,7.58,1.56),44.),
    221: ((2.1,15.42,6.42),(5.1,7.45,1.61),42.),
    239: ((-12.13,14.58,9.81),(-6.63,6.96,3.84),55.),
    244: ((15.28,-18.,12.15),(6.92,-6.72,4.12),61.),
    248: ((7.94,17.,8.23),(6.46,6.65,3.8),46.),
    250: ((-16.9,-15.2,9.63),(-6.9,-6.4,3.85),54.)}
def point(shot,group,f):
    sc=shot.sc
    n=f+97
    cam=sc.objects.get('Pad inspection')
    if not cam:
        cam=bpy.data.objects.new('Pad inspection',bpy.data.cameras.new('Inspection lens'))
        sc.collection.objects.link(cam)
        cam.parent=shot.cape.root
        cam.data.clip_start=.0005
        cam.data.clip_end=350000.
        cam.rotation_mode='QUATERNION'
        cam.data.dof.use_dof=False
        cam.data.sensor_width=36.
    if group=='macro_top':start,target,mm=ANGLE[n]
    elif group=='macro_toe':
        sign=1 if n<=248 else -1
        start,target,mm=(1.72*sign,-8.05,3.78),(5.72*sign,-5.78,3.98),28
    elif group=='macro_weld':start,target,mm=(-26,-34,14),(0,0,15),38
    elif group=='macro_underside':start,target,mm=(-2.5,-2,-10.5),(0,0,1),14
    elif group=='macro_tower':start,target,mm=(-23,-28,47),(9,-.68,36.),52
    else:start,target,mm=MACROS[n]
    v=Vector(target)-Vector(start)
    sc.camera=cam
    cam.location=start
    cam.rotation_quaternion=v.to_track_quat('-Z','Y')
    cam.data.dof.focus_distance=v.length*pr.scale(636+f)
    cam.data.lens=mm
    shot.dawn.update()
    if hasattr(shot,'ash'):
        shot.ash.glass.update(shot.ash.sun,0.)
    return dict(local=start,target=target,lens=mm,code=sha(Path(__file__)))

def diagnostic():
    import shoot05
    i=sys.argv.index('--')
    folder=Path(sys.argv[i+1])
    shot=shoot05.rig(bpy.context.scene,folder,'launch')
    original=shoot05.update
    def control(shot,group,f):
        rec=original(shot,group,f)
        if group=='sparks':
            # 火の粉以外の近景を外す。散乱を映す幕と灰、レンズのゴーストは使わない。
            shot.ash.glass.update(shot.ash.sun,0.)
            shot.ash.ash.particles.object.hide_render=True
            rec['vfx']['front']['flare']={}
            rec['vfx']['front']['ash_visible']=False
        elif group=='no_sea':
            shot.cape.channel.sea.hide_render=True
            rec['sea']['hidden_for_measure']=True
        rec['diagnostic']=sha(Path(__file__))
        shot.dawn.update()
        return rec
    shoot05.update=control
    shoot05.shoot(shot,folder,sys.argv[i+2])
if __name__=='__main__':
    if sys.argv[sys.argv.index('--')+2].startswith('frames'):
        from beats05 import execute
        execute()
    elif sys.argv[sys.argv.index('--')+2].startswith('flux:'):
        import flux05
        flux05.run()
    else:diagnostic()
