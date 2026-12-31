"""04〜06 仮撮影。火口を通した舞台の引き継ぎ。"""
import bpy
from mathutils import Vector
import stage as s
import craft as c
from clock9 import smooth

from bench.combustion import halation, set_flame
from bench.lantern import build_lantern, lantern_camera
from bench.candle import build_candle, LIGHT, CANDLE
from bench.glass import build_lens, paraxial_length
from bench.hand import build_hand
from bench.catchlight import transom
from bench.reflection import Exposure
from bench.contacts import grip, approach, vertices
from bench.tracking import handglass, pullback


def light_deck():
    # 船セット準備前の比較用。月光と甲板の返りを分離する。
    s.light("Moonlit deck", "AREA", (.423,.592,1.), 2.12, (-.35,-.056,.392),(0.,0.,.15),(.17,.53))
    s.light("Rail", "AREA", (.521,.64,1.), 1.03, (.441,.26,.31),(0.,0.,.15),(.113,.57))
    s.light("Low bounce", "AREA", (1.,.57,.24), .288, (.174,-.358,.02),(0.,0.,.15),(.187,.51))
    c.box("Rail", (0.,0.,-.048),(2.7,.201,.096),c.wood(wet=1.),bevel=.0027)


def light_workshop():
    oak = c.wood("Oak")
    c.box("Bench",(0.,0.,.75),(1.9,.84,.06),oak,bevel=.002)
    c.box("Back wall",(0.,2.,1.55),(4.,.07,3.1),oak,bevel=.002)
    for z in (.78,1.31,1.97):
        c.box("Shelf",(-.21,1.8,z),(2.46,.38,.054),oak,bevel=.002)
    s.light("Amber wall", "AREA", (1.,.58,.297), 15., (-.74,-.157,1.489),LIGHT,(.397,.319))
    s.light("Window", "AREA", (.527,.676,1.), 23., (.415,.549,1.96),LIGHT,(.47,.86))
    s.light("Floor return", "AREA", (1.,.849,.632), 5., (.52,-.495,1.386),LIGHT,(.154,.614))


def build(sc, draft, picks):
    sc.render.film_transparent = False
    sc.cycles.volume_step_rate = .35
    sc.cycles.volume_bounces = 2
    sc.cycles.max_bounces = 9
    sc.cycles.transmission_bounces = 8
    sc.cycles.sample_clamp_indirect = 32.
    s.world((.119,.18,.308), .092)
    before = set(sc.objects)
    if min(picks) <= 1710:
        lamp = build_lantern()
        light_deck()
    ship = set(sc.objects) - before
    if max(picks) > 1710:
        candle = build_candle(bridge=True)
        exposure = Exposure(candle)
        light_workshop()
        transom()
        mount = s.obj("Inspection • optical centre")
        lens = build_lens(mount, draft)
        hand = build_hand(mount, draft)
        bpy.context.view_layer.update()
        skin = vertices(hand)
        fit = grip(skin)
        for g in range(1709, 1856):
            mount.location, mount.rotation_euler = handglass(g)
            s.key(mount, g, 'location', 'rotation_euler')
    workshop = set(sc.objects) - ship - before
    halo = halation(sc)
    cam = sc.camera
    cam.data.dof.use_dof = True
    for g in range(1617,1856):
        if g <= 1710:
            eye, target, mm, stop = lantern_camera(g)
            focus = (Vector(eye)-Vector(target)).length
        else:
            eye, target, mm, stop, focus = pullback(g)
        s.place(cam, eye, target)
        cam.data.lens = mm
        cam.data.dof.focus_distance = focus
        cam.data.dof.aperture_fstop = stop
        s.camera_key(cam, g)
        # 前後の空間をまたぐ移動が半コマの露光に入らないよう、閉じた間だけで切り替える。
        if g == 1710 or g == 1711:
            s.camera_key(cam, g + (.31 if g == 1710 else -.31))

    def setup(g):
        for o in ship:
            o.hide_render = g > 1710
        for o in workshop:
            o.hide_render = g <= 1710
        # 画面を覆う一瞬だけ同じ太さ・気流の発光体を引き継ぐ。
        if g > 1710:
            halo.default_value = .118 + .261*(1.-smooth(1711.,1719.,g))
            candle.pose(g)
            exposure.pose(g)
            candle.heat.default_value *= .924 + .076*smooth(1711.,1719.,g)
        else:
            set_flame(g, lamp, halo)

    def card(sc,g):
        gas = lamp if g <= 1710 else candle
        return dict(power=gas.light.data.energy, halation=halo.default_value,
                    plume=s.follow(sc,gas.light.matrix_world.translation),
                    glass=s.follow(sc,mount.location) if g>1710 else None,
                    contact_mm=fit if g>1710 else None,
                    clearance=approach(skin,mount.matrix_world) if g>1710 else None,
                    focal=paraxial_length() if g>1710 else None)

    return setup, card
