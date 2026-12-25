"""月面で振り向いた人の視線からAURORAの窓へ。600枚、同一カメラ。"""
from math import radians
import bpy
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from run import BASE
from camera_path import film,linear
from flight import key,curve
from moon_path import SCALE,SUN
from orbital_path import Route,COUNT,ORBIT
import liftoff
import eva
import shoot06
import lunar_stage
import orbital_ship
import last_light
import cabin

SOURCE6=BASE/'scene06/colab_bundle/scene06.blend'
SOURCE7=BASE/'scene07/colab_bundle/scene07.blend'


def open_scene(source,mode,selection):
    global inventory
    if source.resolve()!=SOURCE7.resolve():
        raise ValueError('原本違い')
    names,orientation=orbital_ship.inventory(bpy.context.scene)
    inventory=names,tuple(orientation)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE6),load_ui=False,use_scripts=False)
    return lunar_stage.prepare(bpy.context.scene)


def settings(sc,preview,n):
    shoot06.settings(sc,preview,False)
    cy=sc.cycles
    cy.adaptive_min_samples=4 if preview else 8
    if 1<=n<66 and not preview:
        # 入口で細粒のレゴリスに残るサンプル間の差を抑える。F0は前作末尾と同じ積分。
        cy.samples=72
        cy.adaptive_min_samples=16
        cy.adaptive_threshold=.015
    if n>=66:
        close=n<=199
        cy.samples=(20 if close else 12) if preview else (72 if close else 36)
        cy.adaptive_threshold=(.045 if close else .061) if preview else (.016 if close else .025)
        cy.adaptive_min_samples=(8 if close else 4) if preview else (16 if close else 8)
        cy.max_bounces=12
        cy.glossy_bounces=6
        cy.transparent_max_bounces=12
        cy.transmission_bounces=6
        cy.sample_clamp_direct=23.
        cy.sample_clamp_indirect=11.
        cy.volume_step_rate=.422
        cy.volume_max_steps=1144
    if n>=290:
        cy.samples=14 if preview else 40
        cy.adaptive_min_samples=6 if preview else 12


def direct(moon,n):
    # 同一の太陽が曲面を移動する。窓へ視線が戻るところで暁色に変える。
    t=curve(n,74.,91.)
    q=curve(n,164.,161.)
    start=-V(SUN).normalized()
    window=ORBIT@V((.791,.543,.389)).normalized()
    late=ORBIT@last_light.DAY
    ray=start.lerp(window,t).lerp(late,q).normalized()
    sun=moon.sun
    sun.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    sun.data.color=V((1.,.988,.966)).lerp(V((1.,.601,.325)),t).lerp(V((1.,.836,.697)),q)
    sun.data.energy=lunar_stage.POWER-(2.97*t-.96*q)
    sun.data.angle=radians(.53+t*.48-q*.36)
    return list(ray)


def lens_test(sc,route,n):
    # 棚の手前・頭の後ろ・手袋・噴射口・翼の取付部の確認用。カメラのキーは変更しない。
    from orbital_path import view
    from moon_path import world
    h,b=route.head(n)
    if n<=170:
        d={72:(.635,.221,-.118),111:(.551,-.064,.061),133:(.733,.046,.014),
           158:(.7,.117,.008),166:(-.679,.145,.318)}.get(n,(.846,0.,0.))
        c=h+b@V((.107 if d[0]>0 else -.09,0.,-.014))
        eye=h+b@V(d)
        lens=68.
    else:
        a,b,lens={
            179:((.816,14.6,.63),(.26,14.59,.551),37.),
            184:((.14,14.832,.475),(-.067,15.04,.131),45.),
            188:((.611,15.042,.435),(.761,14.799,.139),43.),
            191:((.423,14.946,.476),(.251,15.325,.212),38.),
            194:((.119,15.125,.707),(.206,14.655,.574),29.),
            212:((1.87,14.913,1.215),(.261,14.631,.578),62.),
            244:((1.816,10.153,1.416),(1.876,8.88,.037),57.),
            265:((2.141,-6.982,2.247),(1.867,-4.96,.65),61.),
            290:((4.,-17.,2.),(0.,-16.,.24),29.),
            306:((3.642,-21.904,1.912),(0.,-17.78,1.661),64.),
            325:((6.737,-26.38,3.7),(0.,-17.871,.012),52.),
            346:((13.,-18.6,4.47),(0.,-20.81,.191),43.),
            381:((.2,-30.7,2.48),(0.,-18.491,.109),58.),
        }[n]
        c=route.ship(n)+ORBIT@V(b)
        eye=route.ship(n)+ORBIT@V(a)
    if sc.camera.name!='Orbit macro':
        cam=bpy.data.objects.new('Orbit macro',bpy.data.cameras.new('Orbit inspection'))
        sc.collection.objects.link(cam)
        cam.data.sensor_width=36.
        cam.data.clip_start=.004
        cam.data.clip_end=2.e6
        cam.rotation_mode='QUATERNION'
        cam.data.dof.use_dof=True
        sc.camera=cam
    cam=sc.camera
    cam.parent=sc.objects[eva.HEAD] if n<=170 else sc.objects['AURORA_ROOT']
    cam.matrix_parent_inverse=cam.parent.matrix_world.inverted()
    viewshot=eye,view(c-eye),lens,(c-eye).length,14.,sc.view_settings.exposure
    cam.location,cam.rotation_quaternion,cam.data.lens,cam.data.dof.focus_distance,cam.data.dof.aperture_fstop,_=world(
        route.origin,route.spin,viewshot)


class Shot:
    count=COUNT
    offset=1290
    profile='In transit'
    scripts=shoot06.Shot.scripts+['shoot06.py','orbital_path.py','orbital_ship.py','thrusters.py',
                                  'last_light.py','cabin.py','orbital_checks.py']

    def __init__(self,sc,mode,folder,state,base):
        names,rotation=inventory
        self.sc=sc
        self.folder=folder
        self.preview=mode=='preview'
        self.test=next((k for k in ['full','macro','dark','cold','moon','cabin','blank','opaque','smooth','bare','panel','lining']
                        if mode=='inspect' and folder.name.startswith('s07_'+k)),'')
        prior=state['moon']
        self.moon=moon=lunar_stage.Moon(sc,V(prior['origin']),Q(prior['spin']))
        self.inputs=[SOURCE6,*moon.inputs]
        self.head=head=sc.objects[eva.HEAD]
        sc.world=moon.sky
        sc.frame_set(240)
        self.route=route=Route(base,prior,moon.root.matrix_world.inverted()@head.matrix_world)
        self.cam=film(sc,240,self.count,base,route,far=2000000.)
        cargo,group=orbital_ship.obtain(sc,SOURCE7,names)
        self.ship=ship=orbital_ship.Ship(moon,route,cargo,group)
        self.mars=last_light.Mars(sc,moon,route,ship,Q(rotation))
        for n in range(4,self.count+4):
            p,r=route.head(n)
            key(head,240+n,location=p,rotation_quaternion=r)
        linear(head)
        sc.cycles.texture_limit_render='8192'
        liftoff.timeline(sc,1050,240+self.count)
        self.layers=last_light.aperture_layers(sc,moon,ship,head,self.mars.sky)
        self.liner=cabin.sleeve(sc,group)
        self.liner.hide_render=self.liner.hide_viewport=self.test=='lining'
        cabin.coat(sc,self.test)
        self.optics=None
        import orbital_checks
        orbital_checks.trace(self,state)

    def update(self,n):
        sc=self.sc
        if not self.optics:
            self.optics=last_light.OpticalPrint(sc,self.layers)
        value=self.optics.update(n,self.test)
        bpy.context.window.view_layer=self.layers[int(value>0.)]
        sc.frame_set(self.offset+n)
        settings(sc,self.preview,n)
        inspect=self.test=='macro'
        if inspect:
            lens_test(sc,self.route,n)
            bpy.context.view_layer.update()
        control=inspect or self.test=='full'
        land=self.moon.update(240+n,control) if value<1. else {}
        direction=direct(self.moon,n)
        vessel=self.ship.update(sc,n,control,self.test) if value>0. else {}
        planet=self.mars.update(n,self.cam,control,self.test=='blank')
        bpy.context.view_layer.update()
        return dict(excluded=land.get('excluded',0)+vessel.get('excluded',0),lunar=land,space=vessel,
                    orbit=planet,transition=value,sun=direction)

    def end_state(self):
        self.sc.frame_set(self.offset+self.count)
        return dict(planet=list(self.mars.center),attitude=list(ORBIT),clock=self.offset+self.count,
                    nose=list(self.route.ship(self.count)),helmet=self.moon.rays,
                    illumination=direct(self.moon,self.count),origin=list(self.route.origin),
                    spin=list(self.route.spin),scale=SCALE)
