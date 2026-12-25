"""審査用の別カメラ。通常カメラのアニメーションは保持し、試写・本番から明確に分離する。"""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import stage
import moon_path
import shoot06
import mare

ordinary=moon_path.close


def close(sc,moon,n):
    if sc.camera.name!='EVA macro':
        cam=bpy.data.objects.new('EVA macro',bpy.data.cameras.new('EVA inspection'))
        sc.collection.objects.link(cam)
        cam.data.sensor_width=36.
        cam.data.clip_start=.004
        cam.data.clip_end=270000.
        cam.rotation_mode='QUATERNION'
        cam.data.dof.use_dof=True
        sc.camera=cam
    if n not in (149,161,163,172):
        ordinary(sc,moon,n)
        return
    x,y=mare.LM
    p,at,lens={149:((-.93,-.83,.114),(-.546,.082,.083),31.),
               161:((x+1.,y-12.,2.1),(x,y,1.83),38.),
               163:((x+4.,y-2.,12.3),(x,y,.1),37.),
               172:((x+9.,y-.45,1.24),(x,y,.74),34.)}[n]
    p,q=Vector(p),Vector(at)
    cam=sc.camera
    cam.location=moon.root.matrix_world@p
    cam.rotation_quaternion=moon.root.rotation_quaternion@(q-p).to_track_quat('-Z','Y')
    cam.data.lens=lens
    cam.data.dof.focus_distance=moon_path.SCALE*(q-p).length
    cam.data.dof.aperture_fstop=15.


if __name__=='__main__':
    mode,path=sys.argv[sys.argv.index('--')+1:][:2]
    if mode!='inspect' or not Path(path).name.startswith('s06_macro'):
        raise ValueError('点検用に限定')
    moon_path.close=close
    shoot06.Shot.scripts=[*shoot06.Shot.scripts,'probe06.py']
    stage.main()
