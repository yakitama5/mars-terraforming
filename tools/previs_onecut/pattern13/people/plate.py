"""衣装、眼球、手首を同じ寸法で見比べるためのテストステージ。"""
from math import radians, sin, cos
import stage as s
import bpy
from mathutils import Vector, Matrix
from people.measure import HEIGHTS
from people.source import body


def lights(sc):
    s.world((.385,.48,.612),.234)
    s.light("Port","AREA",(1.,.798,.662),13.6,(-.819,-.947,2.04),(0.,0.,1.52),(.622,.762))
    s.light("Sill","AREA",(.42,.623,1.),21.,(.795,.338,1.975),(0.,0.,1.43),(.321,.963))
    s.light("Catch","AREA",(1.,.916,.748),2.74,(.327,-.85,1.51),(0.,0.,1.56),(.172,.47))
    s.light("Felt","AREA",(.921,.653,.512),3.11,(-.31,-.75,.37),(0.,0.,.43),(.511,.574))
    sc.camera.data.type="ORTHO"
    sc.render.use_motion_blur=False


def frame(sc,angle,target,width):
    cam=sc.camera
    a=radians(angle)
    s.place(cam,Vector((3.*sin(a),-3.*cos(a),0.))+Vector(target),target)
    cam.data.ortho_scale=width


def build(sc,draft,picks):
    person="navigator" if picks[0]<1700 else "astronomer"
    obj=body(person,HEIGHTS[person])
    lights(sc)

    def setup(g):
        at=1.595 if person=='navigator' else 1.591
        menu=[(0.,(0.,0.,1.287),1.756),(0.,(0.,0.,at),.592),(0.,(0.,0.,at),.217),
              (65.,(0.,0.,at),.518),(-97.,(0.,0.,at),.47),
              (0.,(-.386,0.,.91),.651),(90.,(0.,-.055,.94),.655),
              (180.,(0.,.0,1.),2.97),(0.,(0.,0.,.874),3.21)]
        frame(sc,*menu[g%10])
    return setup,lambda sc,g:dict(who=person)
