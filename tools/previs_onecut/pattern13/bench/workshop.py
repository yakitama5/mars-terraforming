"""05〜07。工房の全景と近接ショットを同じセットの連続した軌道で撮影。"""
import bpy
import numpy as np
from mathutils import Vector
import stage as s
from clock9 import smooth, ease, check

from bench.room import build_room
from bench.glass import build_lens, paraxial_length, RADIUS, BEVEL, CURVE, RIM, IOR
from bench.combustion import halation
from bench.hand import build_hand
from bench.lens_grip import PINCH, PALM, NAILS
from bench.polish import animate_pads, build_rubbing, RUB
from bench.action import holding, polishing, knuckles, TUBE_BASE, TUBE_AXIS, TUBE_MOUTH
from bench.reflection import windbreak, diagram
from bench.contacts import grip, approach, vertices, clearance, cover
from bench.look import framing, reflected, facial_light
from bench.complexion import weather
from bench.fitting import dress_cuffs, tint_barrel, pinch, wax
from bench.highlights import Spark, Eyes, under_glass
from bench.scratches import Scratch, location
from bench import detail


def build_action(sc,draft,picks,scholar=None):
    check(1711 <= min(picks) and max(picks) <= 2010,"05〜07 は G1711〜2010")
    sc.render.film_transparent = False
    sc.cycles.volume_step_rate = .48
    sc.cycles.use_light_tree = True
    sc.cycles.volume_bounces = 2
    sc.cycles.max_bounces = 9
    sc.cycles.transmission_bounces = 8
    sc.cycles.sample_clamp_indirect = 32.
    room = build_room(draft)
    reflected(sc,room)
    detail.dioptrics(room)
    detail.abrasive(room)
    under_glass(room.dish)
    room.barrel.location=TUBE_BASE
    from bench.saddle import install
    install(room,TUBE_MOUTH,TUBE_AXIS)
    from bench.aperture import inspect as inspect_opening
    cell=inspect_opening(bpy.data.objects["Objective • trial cell"])
    tint_barrel(room.barrel)
    candle = room.candle
    windbreak(candle)
    wax(candle.root)
    halo = halation(sc)
    mount = s.obj("Inspection • optical centre",parent=room.root)
    lens = build_lens(mount, draft)
    shine = Spark(lens,candle)
    flaw = Scratch(mount)
    flex = s.obj("Inspection • leveled knuckles",parent=mount)
    flex.rotation_mode = 'QUATERNION'
    hand = build_hand(flex, draft, PINCH, PALM, NAILS)
    pinch(hand)
    from bench.support import fit, keratin
    fit(hand)
    cloth = s.obj("Tripoli • working surface",parent=room.root)
    cloth.rotation_mode = 'QUATERNION'
    right = build_rubbing(cloth,draft)
    weather(hand)
    weather(right)
    detail.fingers(hand,PINCH)
    keratin(hand)
    from bench.highlights import RimShade
    shadow=RimShade(hand)
    detail.fingers(right,RUB)
    bpy.context.view_layer.update()
    cam = sc.camera
    cam.data.dof.use_dof = True
    player = scholar(room,draft) if scholar else None
    if player:
        catch=Eyes(player)
        dress_cuffs(player)
        player.cuffs.fit(hand,right)
    for g in range(1709,2013):
        mount.location, mount.rotation_euler = holding(g)
        s.key(mount,g,'location','rotation_euler')
        flex.location,flex.rotation_quaternion = knuckles(g)
        shadow.pose(g,flex)
        s.key(flex,g,'location','rotation_quaternion')
        cloth.location,cloth.rotation_quaternion = polishing(g)
        animate_pads(cloth,g)
        s.key(cloth,g,'location','rotation_quaternion')
        eye,target,mm,stop,focus=framing(g)
        s.place(cam, eye, target)
        cam.data.lens = mm
        cam.data.dof.focus_distance = focus
        cam.data.dof.aperture_fstop = stop
        s.camera_key(cam,g)
        # 布を離してからの近接パンでは指の離れと口金の輪郭を残す。
        cloth_release=ease(1945.,1956.,g)-ease(1978.,1986.,g)
        sweep=ease(1978.,1986.,g)-ease(1999.,2008.,g)
        sc.render.motion_blur_shutter=.5-.393*cloth_release-.331*sweep
        sc.render.motion_blur_shutter-=.263*(ease(1777.,1786.,g)-ease(1791.,1801.,g))
        sc.render.motion_blur_shutter-=.267*(ease(1907.,1919.,g)-ease(1936.,1947.,g))
        sc.render.motion_blur_shutter-=.204*(ease(1726.,1730.,g)-ease(1731.,1736.,g))
        # 像の倒立とガラスが頬を離れる瞬間の二重像を短くする。
        sc.render.motion_blur_shutter-=.098*(ease(1787.,1791.,g)-ease(1793.,1797.,g))
        sc.render.motion_blur_shutter-=.341*(ease(1853.,1859.,g)-ease(1865.,1875.,g))
        s.key(sc.render,g,'motion_blur_shutter')
        if player:
            player.pose(g)

    def setup(g):
        room.pose(g)
        facial_light(room,g)
        halo.default_value = .118 + .261*(1.-smooth(1711.,1719.,g))
        candle.heat.default_value *= .924 + .076*smooth(1711.,1719.,g)
        shine.pose(g)
        flaw.pose(g)
        if player:
            catch.pose(g,candle)

    def card(sc,g):
        a,b = mount.matrix_world,cloth.matrix_world
        handspace = flex.matrix_world
        skin = vertices(hand)
        fingertips = vertices(right)
        local = flex.matrix_local
        v = skin@np.array(local.to_3x3(),dtype='f').T + np.array(local.translation,dtype='f')
        fingers = grip(v,skin)
        data=dict(stria=flaw.flare.default_value,power=candle.light.data.energy, halation=halo.default_value,
                  streak=[s.follow(sc,a@location(t/20.)) for t in range(21)] if 1806<=g<=1836 else None,
                  plume=s.follow(sc,candle.light.matrix_world.translation),
                  source=list(candle.light.matrix_world.translation),
                  surface=dict(curve=CURVE,polished=RADIUS-BEVEL,edge=RIM+2.*BEVEL,ior=IOR),
                  glass=s.follow(sc,a.translation), pad=s.follow(sc,b.translation),
                  bowl=s.follow(sc,room.dish.matrix_world.translation),
                  objective=s.follow(sc,room.barrel.matrix_world@Vector((0.,0.,.935))),
                  aperture=s.follow(sc,(.056,-.326,.786)),
                  barrel=dict(cell=cell,base=list(TUBE_BASE),axis=list(TUBE_AXIS),mouth=list(TUBE_MOUTH)),
                  contact_mm=fingers, clearance=approach(skin,handspace),
                  rest=clearance(skin,handspace), rub=clearance(fingertips,b),
                  hand_to_glass_mm=cover(fingertips,b,a),
                  lens=[list(v) for v in a], cloth=[list(v) for v in b],
                  focal=paraxial_length(), reflector=diagram(),
                  glare=round(shine.heat.default_value,6),
                  emery=round(shine.edge.default_value,6),
                  moisture=round(shine.damp.default_value,6))
        if player:
            data["performer"]=player.notes(g)
            data['hem_trace_mm']=player.cuffs.trace()
        return data

    return setup,card


def build(sc,draft,picks):
    from bench.player import Scholar
    return build_action(sc,draft,picks,Scholar)
