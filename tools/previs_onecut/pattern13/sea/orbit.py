"""新01〜03。手前の斜帆から三本檣の船の左舷、航海士、船尾灯へ。"""
import math

import bpy
from mathutils import Matrix, Vector

import canvas
import marine
import ocean
import ship
import stage as s
import tide
from clock9 import blend, check, ease, smooth
from sea import rig, swell, deck, stern, escort, breakers, rebound
from sea.driver import tighten, transmitted
from sea.course import approach, moment

Z = Vector((0., 0., 1.))
DRIVER = Matrix.Rotation(-1.925, 3, 'Z')
ORIGIN = DRIVER @ Vector((-22.7, -39., 12.8))
MOON = (DRIVER @ Vector((.022, 1., .378))).normalized()


def local(pt):
    return ORIGIN + DRIVER @ Vector(pt)


def move_keys(previous, offset):
    # V9の帆は旧01のローカル時刻、うねりは外洋での経過秒を使って作る。
    for action in set(bpy.data.actions)-previous:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for pt in curve.keyframe_points:
                            pt.co_ui.x += offset


def driver(sc):
    before = set(sc.objects)
    previous = set(bpy.data.actions)
    sc.frame_end = 90
    canvas.build(sc, True, 1)
    for owner in (sc.camera, sc.camera.data, sc):
        owner.animation_data_clear()
    move_keys(previous, 1230)
    cloth = set(sc.objects)-before
    root = s.obj("Companion • lateen")
    root.rotation_euler = DRIVER.to_euler()
    root.location = ORIGIN
    for obj in cloth:
        if not obj.parent:
            obj.parent = root
    tip = rig.foregear(root)
    sail = bpy.data.objects["Course • raised canvas"]
    tighten(root,sail)
    beam = transmitted(root,sail)
    for g in range(1288, 1398):
        n = g-1290
        heel = smooth(6.,47.,n)
        root.location = ORIGIN + DRIVER @ Vector((-.006*n*heel,.011*n*heel,
            heel*(.54*math.sin(.071*n)+.12*math.cos(.14*n))))
        root.rotation_euler = (DRIVER @ Matrix.Rotation(.068*math.sin(.11*n)*heel,3,'Y')).to_euler()
        s.key(root,g,'location','rotation_euler')
        beam(g,orbit(g)[0],MOON)
    return root, tip


def sea_light():
    # 同じ月の方向で楫と舷側を縁取り、海から空の青を返す。
    previous = set(bpy.context.scene.objects)
    ocean.lighting()
    added = set(bpy.context.scene.objects)-previous
    for lamp in added:
        if lamp.type!='LIGHT':
            continue
        if lamp.name in ('Glitter','Halo'):
            s.place(lamp, MOON*60., (0.,0.,0.))
        elif lamp.name in ('Gunwale • reflected sky', 'Trough • rail', 'Silver edge'):
            p = lamp.location
            s.place(lamp,(p.x,-p.y,p.z),(-2.,3.,5.))
        elif lamp.name.startswith("Crest •"):
            lamp.data.energy = 0.
        elif lamp.name=='Sail light':
            s.place(lamp,(22.,-18.,21.),(0.,0.,5.))
        # 甲板・舷側の空からの返りは水面に第二の発光像を作らない。
        if lamp.name not in ("Glitter","Halo"):
            lamp.visible_glossy = False
        if lamp.name == "Glitter":
            lamp.data.energy = .051
            lamp.data.angle = math.radians(1.52)
        if lamp.name == "Halo":
            lamp.data.energy = .071
            lamp.data.angle = math.radians(11.86)
        if lamp.name == "Gunwale • reflected sky":
            lamp.data.energy = 2700.
        energy = lamp.data.energy
        lamp.data.energy = 0.
        s.key(lamp.data,1294,'energy')
        lamp.data.energy = energy
        s.key(lamp.data,1328,'energy')
        if lamp.data.type == 'SUN':
            # 船尾の覆いの下へ入る。外光の円盤が球面を通って炎のそばで
            # 四つに分裂するため、上からの直射を落とし空の回り込みを残す。
            s.key(lamp.data,1561,'energy')
            lamp.data.energy = 0.
            s.key(lamp.data,1595,'energy')
    bg = bpy.context.scene.world.node_tree.nodes.get("Background")
    for frame, color, intensity in [(1294,(.153,.235,.377),.132),(1328,(.188,.345,.571),.248)]:
        bg.inputs[0].default_value = (*color,1.)
        bg.inputs[1].default_value = intensity
        for node in bg.inputs[:2]:
            s.key(node,frame,'default_value')


def ocean_set(sc,draft):
    previous = set(bpy.data.actions)
    sc.frame_end = 420
    from sea.transom import soaked
    root, verified, images = ship.vessel()
    soaked(root,ship.SCALE)
    sc.render.fps, sc.render.fps_base = 30, 1.
    loft = rig.ShortSail(root,sc)
    loft.rig()
    frame = escort.basis(ORIGIN,DRIVER)
    surface = swell.mesh(sc,draft,frame)
    ship_spray = swell.spray()
    shoulder = breakers.water(swell.level)
    near_spray = escort.spindrift(frame,swell.level)
    def spray(f):
        ship_spray(f)
        near_spray(f)
        shoulder(tide.time(f))
    move_keys(previous,1290)
    sea_light()
    return root, loft, surface, spray, verified, images


def ride(g):
    t = tide.time(g-1290)
    height, heel, trim = swell.body(t)
    return Vector((0.,0.,height)), (heel,trim,.012*math.cos(1.32*t))


def orbit(g):
    """帆の縫い代を右へ流したまま降り、広角へ送りながら桁を右にかわす。"""
    n = g-1290
    u = n-4.
    x, z, d = canvas.path(min(n,18.)+59.)
    r = smooth(4.,18.,n)
    x = blend(x,-.79-.014*u,r) + 7.43*ease(4.,70.,n) + 5.99*ease(45.,108.,n)
    z = blend(z,-2.01-.053*u,r) - 4.76*ease(4.,53.,n) + 3.56*ease(54.,93.,n)
    d = blend(d,2.04-.041*u,r)+6.26*ease(4.,54.,n)-13.25*ease(51.,107.,n)
    d += .24*ease(4.,19.,n)*ease(39.,20.,n)
    # 縫い代が横に向きを変える間も、裾に向かう流れを止めない。
    # 旧画の帆の表面へ一度近付いてから、退きと右への弧を一続きにする。
    x+=.099*(ease(3.,16.,n)-ease(16.,31.,n))
    angle = .143*ease(5.,65.,n) + .144*ease(60.,105.,n)
    pitch = .126*ease(7.,49.,n) + .027*ease(51.,92.,n)
    eye = local((x,-d,z))
    aim = DRIVER @ Vector((math.sin(angle),math.cos(angle),pitch))
    lens = 44.-22.65*ease(4.,48.,n) - 3.30*ease(56.,96.,n)
    focus = 1./blend(1./max(d-.176-.123*smooth(59.,78.,59.+n),.48),
                     1./(43.-12.*smooth(59.,98.,n)),smooth(21.,46.,n))
    stop = 5.6+12.5*smooth(31.,70.,59.+n)-10.*smooth(18.,59.,n)
    shutter = .213-.082*smooth(45.,53.,59.+n)-.071*smooth(55.,81.,59.+n)
    shutter += .44*smooth(22.,56.,n)
    return eye,eye+aim,lens,focus,stop,shutter


def build(sc, draft, picks):
    check(min(picks)>=1288 and max(picks)<=1710, "新01〜04範囲")
    sc.frame_start = 1
    # 01〜03を分割撮影しても反射と投影、読み込んだソースを同じに保つ。
    # ほやの中だけ撮り直しても同じ反射、同じ照明と撮影票を得る。
    exterior = not draft or min(picks) <= 1620
    if exterior:
        actor, tip = driver(sc)
    root, rigging, surface, spray, verified, images = ocean_set(sc,draft)
    if exterior:
        # 手前の艇の甲板と索も実物の船殻に下ろす。横帆の直下を通る。
        hull = next(o for o in root.children if o.instance_collection)
        escort.deck(actor,hull)
    lamp = deck.build(root)
    from sea.beacon import build as build_beacon
    beacon = build_beacon(root,surface)
    rigging.lantern = deck.LAMP+Z*.155
    flame = stern.flame(sc,lamp,True)
    navigator = None
    if exterior:
        from sea.watch import Watch
        from sea.helm import camera
        navigator = Watch(root,draft)
        from sea.moonlight import bounce
        bounce(root,navigator)
        for g in range(1286,1611):
            root.location,root.rotation_euler = ride(g)
            navigator.pose(g)
    # 海面や真鍮を照らす補助面の屈折像をほやの正面に出さない。
    # 発光する気体・照り返しを受ける鉄枠・灯具内の光源は維持する。
    internal = set(lamp.root.children_recursive)
    for item in sc.objects:
        if item.type=='LIGHT' and item.data.type=='AREA' and item not in internal:
            # 手前の麻帆を通る改訂1の月光は必要。僚船が完全に画角を離れてから
            # 透過光の寄与を止め、ほやに寄るときに光源の矩形を映さない。
            if exterior and item.parent==actor:
                s.key(item,1428,'visible_transmission')
                item.visible_transmission = False
                s.key(item,1429,'visible_transmission')
            else:
                item.visible_transmission = False
    cam = sc.camera
    cam.data.dof.use_dof = True
    cam.data.clip_end = 3000.
    sc.frame_start, sc.frame_end = 1288, 1710
    prior = None
    for g in range(1287,1713):
        root.location, root.rotation_euler = ride(g)
        s.key(root,g,'location','rotation_euler')
        if g>=1597:
            shutter = stern.key_camera(cam,root,stern.lamp_view(g))
        elif g<=1415:
            f = moment(g)
            eye,target,lens,focus,stop,shutter = orbit(f) if f<=1368 else approach(f,orbit)
            shutter *= 1.-.341*(smooth(1328.,1343.,g)-smooth(1361.,1380.,g))
            shutter *= 1.-.716*(smooth(1368.,1387.,g)-smooth(1393.,1407.,g))
            if g>1406:
                shutter *= 1.-.411*smooth(1406.,1419.,g)
            s.place(cam,eye,target)
            cam.data.lens = lens
            cam.data.dof.focus_distance = focus
            cam.data.dof.aperture_fstop = stop
        else:
            check(g not in picks or navigator is not None, "甲板")
            if navigator is not None:
                shutter = stern.key_camera(cam,root,camera(g,navigator,root,orbit),.82*smooth(1415.,1443.,g)+.18*smooth(1549.,1588.,g))
            else:
                shutter = stern.key_camera(cam,root,stern.lamp_view(g))
        if exterior:
            rebound.sighting(cam,g)
        q = cam.rotation_quaternion.copy()
        if prior and prior.dot(q)<0.:
            q.negate()
            cam.rotation_quaternion=q
        prior = q
        sc.render.motion_blur_shutter = shutter
        s.key(sc.render,g,'motion_blur_shutter')
        s.camera_key(cam,g)
        if g==1710:
            s.camera_key(cam,g+.31)

    def setup(g):
        spray(g-1290)
        flame(g)

    def card(sc,g):
        def mark(pt):
            return s.follow(sc,root.matrix_world @ Vector(pt))
        eye = cam.matrix_world.translation
        hit,at,_,_ = surface.ray_cast(eye+5.*Z,-Z)
        check(hit and eye.z>at.z, f"カメラと海面 G{g}")
        frame = dict(view=marine.optical(cam),verified_assets=verified,textures=images,
                     ship_x=tide.time(g-1290)*tide.SPEED,pose=list(root.rotation_euler),
                     bow=mark((11.69,0.,0.)),stem=mark((15.,0.,7.)),stern=mark((-13.69,0.,0.)),
                     mast=mark((-3.03,0.,27.8)),lamp=mark(rigging.lantern),clearance=eye.z-at.z,
                     shutter=sc.render.motion_blur_shutter,moon=list(MOON),
                     deck_local=list(root.matrix_world.inverted()@eye),
                     lamp_local=list(lamp.root.matrix_world.inverted()@eye),
                     plume=s.follow(sc,lamp.light.matrix_world.translation),
                     hood=mark(deck.LAMP+Z*.396),bail=mark(deck.LAMP+Z*.457),
                     power=lamp.light.data.energy,
                     beacon=s.follow(sc,beacon.matrix_world.translation))
        if exterior:
            obj = sc.objects["Clew • downhaul"]
            edge = obj.matrix_world @ obj.data.splines[0].points[0].co.xyz
            frame.update(leech=s.follow(sc,edge),sail_local=list(actor.matrix_world.inverted()@eye))
        if navigator is not None and g<1592:
            frame["navigator"] = navigator.card(sc,g)
        return frame
    if exterior:
        rebound.finish(sc)
    return setup,card
