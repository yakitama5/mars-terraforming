"""海から開いた中央窓を抜け、設計者の手元から発射台へ。"""
import json
from pathlib import Path
import bpy
from camera_path import film,mix
from flight import curve
from moonlight import HOME,Night
from ocean import Water
import workshop,designer_bank,projection,sea_link
import coastal,erection,detail04

LAST_NIGHT=420


def open_scene(source,mode,selection):
    return workshop.select(bpy.context.scene)


class Shot:
    count=projection.COUNT
    offset=0
    profile='Night workshop'
    scripts=[*designer_bank.FILES,'workshop.py','projection.py','sea_link.py','materials.py',
             'moonlight.py','ocean.py','swell.py','weather_grid.py','portrait.py','erection.py','detail04.py',*coastal.FILES]

    def __init__(self,sc,mode,folder,state,base):
        self.sc=sc
        self.preview=mode=='preview'
        self.folder=folder
        self.base=base
        self.office=sc.view_layers[0]
        self.evidence=designer_bank.proof(Path(bpy.data.filepath))
        (folder/'tools.json').write_text(json.dumps(self.evidence,ensure_ascii=False,indent=2))
        self.study=workshop.Study(sc)
        self.eyes=detail04.Eyes(sc)
        self.sky=Night(sc,False,LAST_NIGHT,LAST_NIGHT+self.count,-LAST_NIGHT,lambda n:HOME)
        self.water=Water(sc)
        sea_link.verify(self.water,self.sky,state,LAST_NIGHT,folder)
        self.inputs=[*self.sky.inputs,designer_bank.BANK,designer_bank.AUDIT,designer_bank.PROOF]
        self.night=workshop.group(sc,'Moonlit bay',[self.water.obj,self.sky.orb,self.sky.lamp,
                                   *(o for o,slots in self.sky.banks)])
        self.cam=film(sc,0,self.count,base,lambda n:projection.move(base,n))
        self.cape=coastal.Cape(sc)
        self.build=erection.Erection(self.cape)
        self.inputs.extend(self.cape.inputs)
        self.dawn=sc.view_layers.new('Cape')
        self.dawn.world_override=self.cape.sky
        self.exposure=None
        self.inspect=mode=='inspect'
        self.details=self.inspect and folder.name.startswith('s04_macro')
        sc.render.use_simplify=False
        sc.cycles.texture_limit_render='8192'
        for layer in (self.office,self.dawn):
            for col in [self.night,*self.study.collections,*self.build.collections]:
                workshop.available(layer,col,False)
        for col in [self.study.set,self.cape.vehicle,self.build.ribs]:
            workshop.available(self.office,col,True)
        detail04.inspect(self)
        for col in [self.study.set,self.cape.vehicle,self.build.ribs]:
            workshop.available(self.office,col,False)

    def update(self,n):
        if not self.exposure:
            self.exposure=erection.Exposure(self.sc,self.office,self.dawn)
        self.office.use=n<workshop.DAY_CUT
        self.dawn.use=n>574
        layer=self.office if n<workshop.DAY_CUT else self.dawn
        if bpy.context.window.view_layer!=layer:
            bpy.context.window.view_layer=layer
        self.exposure.change(n)
        launch=self.build.update(self.office,self.dawn,n)
        channel=self.cape.channel.update(n) if n>574 else None
        study=self.study.update(self.office,n)
        weather=self.sky.update(n+LAST_NIGHT)
        open_sea=n<294
        workshop.available(self.office,self.night,open_sea)
        water=self.water.update(n+LAST_NIGHT,n,open_sea)
        self.sc.frame_set(n)
        cy=self.sc.cycles
        # Scene 3 と同じ直接光の上限を維持。反射だけを別の露出で補正しない。
        cy.sample_clamp_direct=13.
        cy.sample_clamp_indirect=6.
        cy.diffuse_bounces=1 if n<36 else 2
        self.sc.render.use_simplify=n<26
        cy.texture_limit_render='4096' if n<26 else '8192'
        cy.volume_step_rate=1.75
        cy.volume_max_steps=208
        cy.max_bounces=5 if n<34 else 7
        cy.glossy_bounces=3
        cy.transmission_bounces=4
        cy.transparent_max_bounces=8
        cy.samples=12 if self.preview else 32
        cy.adaptive_threshold=.063 if self.preview else .033
        if self.details:
            detail04.close_lens(self,n)
        if 620<=n<=690 and not self.details:
            layer.update()
            dg=layer.depsgraph
            channel['horizon']=self.cape.channel.skyline(self.cape.root.evaluated_get(dg),
                                                       self.cam.evaluated_get(dg))
        if n>=666:
            self.dawn.update()
            dg=self.dawn.depsgraph
            committed=self.cape.gaps(dg)
            raw=max(o.location.length for o in self.cape.stages+self.cape.panels)
            launch['verified']=dict(frame=n,layer=self.dawn.name,original_offset_mm=raw*1000.,
                driven_offset_mm=max(committed['origin_residual_mm'].values()),gap_mm=committed['maximum_gap_mm'])
            if n>=683:
                launch['verified']['sockets']=self.cape.verify_latched(dg)
            if abs(dg.scene_eval.frame_current-n)>0 or committed['maximum_gap_mm']>.1:
                raise ValueError('発射台で段間が開いた')
        return dict(room=study,sea=water,sky=weather,launch=launch,channel=channel,
                    framing=self.eyes.marks(self,n))

    def end_state(self):
        return dict(office=self.evidence['contacts'],cape=self.cape.state(self.count))
