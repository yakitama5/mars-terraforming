"""水際と甲板で共用する光学系と前景の索。"""
import math
from mathutils import Vector
import rigging as rig
import stage as s
from clock9 import smooth,blend


def optical(cam):
    matrix = cam.matrix_world.to_3x3().normalized()
    return dict(eye=list(cam.matrix_world.translation),rotation=[v for row in matrix for v in row],
                center=[.5-cam.data.shift_x,.5+cam.data.shift_y*16./9.],
                focal=1280.*cam.data.lens/cam.data.sensor_width)


def stay(cam,sc,deck):
    # 手前の艇の索。カメラからの距離が変わっても切り返しで同じ傾き。
    pivot=s.obj("Stay • track",None,cam)
    d=.66 if deck else 1.58
    k=d*cam.data.sensor_width/cam.data.lens
    a,b=Vector((.239*k,.6*k,0.)),Vector((-.239*k,-.6*k,0.))
    rig.cable("Taut hemp",a,b,.0105*k,rig.hemp(.68),pivot,True)
    def place(f):
        g=(1500 if deck else 1320)+f
        slip=1.128*smooth(1500.,1470.,g)
        cx=.198+slip-.033*smooth(1500.,1525.,g)
        if deck:
            cx+=.019*math.sin((g-1500)*.085)
        x=(cx-.5+cam.data.shift_x)*d*cam.data.sensor_width/cam.data.lens
        pivot.location=(x,0.,-d)
        s.key(pivot,f,'location')
    def report():
        return [s.follow(sc,pivot.matrix_world@q) for q in (a,b)]
    return place,report
