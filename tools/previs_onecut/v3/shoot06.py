"""煙から真空への乗り継ぎと、旗の打ち込みから一人が立ち上がるまで。"""
import bpy
import backlight
import blackout
import liftoff
import lunar_stage
import moon_path
import lunar_checks
from math import exp
from flight import curve
from plume import light
from camera_path import film

MOON=['moon_path.py','mare.py','highlands.py','regolith.py','lunar_dust.py','eva.py','pennant.py','lunar_stage.py',
      'gauntlet.py','breccia.py','camera_path.py','retime.py','materials.py','flight.py','spray.py','liftoff.py']


def open_scene(source,mode,selection):
    return lunar_stage.prepare(bpy.context.scene)


def settings(sc,preview,air):
    cy=sc.cycles
    cy.sample_clamp_direct=13.
    cy.sample_clamp_indirect=6.
    cy.diffuse_bounces=2
    cy.volume_bounces=8 if air else 0
    cy.volume_biased=True
    cy.volume_step_rate=.35
    cy.volume_max_steps=88
    cy.max_bounces=10
    cy.glossy_bounces=3 if air else 5
    cy.transmission_bounces=4
    cy.transparent_max_bounces=8
    cy.samples=12 if preview else (24 if air else 36)
    cy.use_light_tree=True
    cy.adaptive_threshold=.063 if preview else (.033 if air else .024)


class Shot:
    count=moon_path.COUNT
    offset=1050
    profile='Moonrise'
    scripts=MOON+['lunar_checks.py','plume.py','boil_grid.py','weather_grid.py','pressure.py',
                  'blackout.py','optical_flare.py','backlight.py','pyro.swift']

    def __init__(self,sc,mode,folder,state,base):
        self.sc=sc
        self.preview=mode=='preview'
        self.inspect=mode=='inspect'
        self.folder=folder
        self.cam=film(sc,0,self.count,base,lambda n:moon_path.path(base,n))
        self.moon=lunar_stage.Moon(sc,*moon_path.transform(base))
        self.dark=blackout.void()
        sc.world=self.dark
        self.ash=backlight.Veil(sc,offset=360)
        self.skylight=light(sc,self.ash.root,'Reflected pad light',(.976,.835,.687),
                            1.461,(1.792,.497,-1.147))
        self.inputs=self.moon.inputs+self.ash.inputs
        sc.cycles.texture_limit_render='8192'
        liftoff.timeline(sc,self.offset,self.count)
        lunar_checks.touch(self.moon,sc,self.offset,self.ash.state(),state,folder)

    def update(self,n):
        sc=self.sc
        sc.frame_set(n+self.offset)
        settings(sc,self.preview,n<29)
        sc.world=self.dark if n<=3 else self.moon.sky
        close=self.inspect and self.folder.name.startswith('s06_macro')
        if close:
            moon_path.close(sc,self.moon,n)
            bpy.context.view_layer.update()
        active=self.moon.update(n,close or self.folder.name.startswith('s06_full'))
        info=active['veil']=self.ash.update(n)
        # 逆光が弱まるより先に風下側の煤の光学深さを落とす。
        # 角度の違う複数の数値流体を通り、月面の斜光が先に右手前に届く。
        pad=curve(n,3,8)*(1.-curve(n,12,14))
        self.skylight.data.energy=872.*pad
        self.skylight.hide_viewport=self.skylight.hide_render=pad<=0.
        coal=self.ash.coal
        coal.depth.default_value*=exp(-.062*max(0.,n-4.)**2)
        coal.mass.default_value*=1.-.782*curve(n,5.,12.)
        self.ash.weight.default_value*=1.-.905*curve(n,6.,14.)
        info.update(scatter=pad,density=self.ash.weight.default_value,
                    optical_depth=coal.depth.default_value)
        bpy.context.view_layer.update()
        return active

    def end_state(self):
        self.sc.frame_set(self.count+self.offset)
        self.moon.sun.data.energy=lunar_stage.POWER
        return dict(moon=self.moon.state(),film_clock=self.count+self.offset)
