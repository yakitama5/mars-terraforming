"""レンズと人物を載せる前に、柱とアーチの抜けを確認する。"""
from mathutils import Vector
import stage as s

from bench.room import build_room
from bench.tracking import desk_shot


def build(sc, draft, picks):
    room = build_room(draft)
    sc.render.film_transparent = False
    sc.cycles.volume_step_rate = .35
    cam = sc.camera
    cam.data.dof.use_dof = True
    for g in range(1790,2028):
        eye,target,mm,stop,focus=desk_shot(g)
        s.place(cam, eye, target)
        cam.data.lens = mm
        cam.data.dof.aperture_fstop = stop
        cam.data.dof.focus_distance = focus
        s.camera_key(cam, g)

    def card(sc,g):
        return dict(post=s.follow(sc,(1.,-.67,1.13)),
                    arch=s.follow(sc,(2.95,1.22,1.75)),
                    window=s.follow(sc,(2.,.27,1.50)))

    return room.pose, card
