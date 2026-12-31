"""露光せずに窓辺の両手、頭部、金具とカメラの距離を計測。Blender -b 用。"""
from pathlib import Path
import argparse
from types import SimpleNamespace
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from film import OUT
import bpy
from mathutils import Vector
import stage as s
from clock9 import frames,save,check
from window import tracking
from window.observation import Observation, aim


def measure(args):
    sc=s.reset(640,1,cpu=True)
    sc.camera.rotation_mode="QUATERNION"
    if args.room:
        from window import survey
        return survey.theatre(sc,args,OUT/'Window'/args.take)
    room=SimpleNamespace(root=s.obj('Workshop'))
    scope=SimpleNamespace(glass=s.obj('Telescope'))
    t=Observation(room,scope,not args.full_mesh)
    report={}
    for g in frames(args.frames,2008,2316):
        tracking.key(sc.camera,g)
        scope.glass.matrix_world=aim(g)[0]
        stats=t.pose(g)
        sc.frame_set(g)
        bpy.context.view_layer.update()
        p=t.measure(sc,g)
        p.update(stats=stats)
        report[str(g)]=p
        print("POSE",g,*(round(stats[k]['scale'],3) for k in
               ['RightHand','LeftHand','RightFoot','LeftFoot']),
               [round(x,3) for x in stats['shift']],
               [round(x,2) for x in stats['eye_mm']],p['tube_mm'],p['camera_mm'],flush=True)
    dest=OUT/'Window'/args.take
    save(dest/'survey.json',report)
    print('Grip',p['grip'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument("take")
    parser.add_argument("frames")
    parser.add_argument("--room",action="store_true")
    parser.add_argument("--full-mesh",action="store_true")
    measure(parser.parse_args(sys.argv[sys.argv.index("--")+1:]))
