"""朝の発射場、点火、離床から逆光の煙の中へ。"""
import bpy
import coastal
import liftoff
import launch_checks
import plume
import spray
import skirt
import backlight
import blackout
from camera_path import film


def open_scene(source,mode,selection):
    return liftoff.select(bpy.context.scene)


class Shot:
    count=liftoff.FRAMES
    offset=690
    profile='Ignition'
    scripts=[*coastal.FILES,'liftoff.py','launch_checks.py','plume.py','boil_grid.py','weather_grid.py',
             'spray.py','skirt.py','backlight.py','pyro.swift','pressure.py','optical_flare.py','sound_water.py',
             'blackout.py']

    def __init__(self,sc,mode,folder,state,base):
        self.sc=sc
        self.preview=mode=='preview'
        self.inspect=mode=='inspect'
        self.folder=folder
        self.cam=film(sc,0,self.count,base,lambda n:liftoff.path(base,n))
        cape=self.cape=coastal.Cape(sc)
        sc.world=cape.sky
        self.inputs=cape.inputs.copy()
        sc.frame_set(0)
        launch_checks.entry(folder,cape,state)
        self.sight=launch_checks.Sight(cape,base,folder)
        liftoff.hardware(sc,cape)
        self.burn=plume.Ignition(sc,cape)
        self.deluge=spray.Firemain(sc,cape.root)
        self.detail=skirt.Hardware(cape)
        self.sun=blackout.Daylight(sc,cape)
        self.ash=backlight.Veil(sc)
        self.inputs.extend(self.ash.inputs)
        self.inputs.extend(self.burn.cells.inputs)
        sc.cycles.texture_limit_render='8192'
        liftoff.timeline(sc,self.offset)
        launch_checks.bracket_motion(self)

    def update(self,n):
        sc=self.sc
        sc.frame_set(n+self.offset)
        cy=sc.cycles
        cy.sample_clamp_direct=13.
        cy.sample_clamp_indirect=6.
        cy.diffuse_bounces=2
        cy.volume_bounces=8
        cy.volume_biased=True
        cy.volume_step_rate=.35
        cy.volume_max_steps=88
        cy.max_bounces=10 if n>123 else 7
        cy.glossy_bounces=3
        cy.transmission_bounces=4
        cy.transparent_max_bounces=8
        cy.samples=12 if self.preview else (24 if n>134 else 32)
        # 点火時に光源が倍増しても、太陽の鏡面反射を同じ精度で抽選する。
        cy.use_light_tree=True
        cy.adaptive_threshold=.063 if self.preview else .033
        hidden=self.sight.update(n,self.folder.name.startswith('s05_macro'))
        fx=self.burn.update(n)
        fx['particles']=self.deluge.update(n)
        fx['service']=self.detail.update(n)
        fx['daylight']=self.sun.update(n,self.inspect and self.folder.name.startswith('s05_unmasked'))
        sc.frame_set(n+self.offset)
        if self.inspect and self.folder.name.startswith('s05_macro'):
            launch_checks.close(self,n)
            bpy.context.view_layer.update()
        fx['veil']=self.ash.update(n)
        sea=self.cape.channel.update(n+690) if n<300 else None
        bpy.context.view_layer.update()
        dg=bpy.context.view_layer.depsgraph
        gaps=self.cape.gaps(dg)
        height=self.cape.hero.evaluated_get(dg).matrix_basis.translation.z
        if abs(height-liftoff.altitude(n))>.0001:
            raise ValueError('離床高度')
        return dict(channel=sea,gap_mm=gaps['maximum_gap_mm'],off=hidden,height_m=height,fx=fx,
                    steps=cy.volume_max_steps,ray_march=cy.volume_biased)

    def end_state(self):
        self.sc.frame_set(self.count+self.offset)
        pad=self.cape.root.matrix_world.inverted()
        state=self.cape.state(self.offset+self.count)
        exit_poses={name:[list(row) for row in pad@self.sc.objects[name].matrix_world]
                    for name in state['moored_local']}
        speed=(liftoff.altitude(self.count+.25)-liftoff.altitude(self.count-.25))*60.
        state.update(closed=False,exit_local=exit_poses,linear_m_s=[0.,0.,speed],
                     height_m=liftoff.altitude(self.count))
        return dict(cape=state,smoke=self.ash.state(),film_clock=self.count+self.offset)
