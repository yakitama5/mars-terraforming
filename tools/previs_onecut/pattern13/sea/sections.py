"""甲板に載せる金具のための、カラックの原寸断面。"""
import bpy
from mathutils import Vector
import nau
import ship
import stage as s


def build(sc,draft,picks):
    root,_,_ = ship.vessel()
    sc.render.fps,sc.render.fps_base = 30,1.
    loft = nau.Loft(root,sc)
    table = {}
    for x in [j*.25 for j in range(-62,-4)]:
        points = []
        for j in range(-15,16):
            p = loft.hull.ray_cast(Vector((x,j*.25,14.)),Vector((0.,0.,-1.)))[0]
            points.append(round(p.z,2) if p else None)
        table[str(x)]=points
    sc.camera.data.type = 'ORTHO'
    sc.camera.data.ortho_scale = 17.
    s.place(sc.camera,(-8.,-.2,20.),(-8.,0.,3.))
    s.world((.6,.7,.85),.82)
    s.light('Top','SUN',(.712,.854,1.),3.2,(-3.,5.,18.),(-5.,0.,3.),7.5)
    return lambda g:None,lambda sc,g:dict(height=table)
