"""劇中の光源のまま、構造を別角度で確認する。"""
from mathutils import Vector
import bpy

VIEWS = [
    ((0,-35,1),(0,-15.5,0),55),
    ((30,-2,3),(0,0,0),26),
    ((-28,3,-6),(0,0,0),26),
    ((14,-30,10),(0,-6,0),28),
    *(( (sign*5,y-2,z+2), (sign*1.86,y,z), 70)
       for y,z in ((8.89,0),(-4.96,.61)) for sign in (-1,1)),
    ((0,0,55),(0,0,0),30),
]


def setup(scene, index):
    cam = scene.camera
    ship = scene.objects['AURORA_ROOT']
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    scene.render.use_motion_blur = False
    cam.data.dof.use_dof = False
    eye, target, cam.data.lens = VIEWS[index-1]
    position = ship.matrix_world.translation
    q = ship.matrix_world.to_quaternion()
    cam.location = position + q @ Vector(eye)
    cam.rotation_quaternion = (q @ (Vector(target)-Vector(eye))).to_track_quat('-Z','Y')
    bpy.context.view_layer.update()
