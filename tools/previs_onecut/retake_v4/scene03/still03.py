"""同じ時刻から何度でも再評価する。制御画は独立のサブフォルダへ出す。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail03 import *
from land03 import inherited,foliage,descend,valley,extend_wind
from night03 import Sky,BANKS,sea,cirrus_audit,old
from camera_path import previous_set,enable
import sea_link

SWAP=119
WATER=162
SURVEY=CACHE/'survey01'
STILLS=[0,3,55,124,240,300]

def approval(folder,sc,preview,patch,sky,ground):
    rd,cy=sc.render,sc.cycles
    assert patch['sha256']==read(SURVEY/'controls.json')['sha256']
    scripts=[*(LOCAL/p for p in ('source03.py','launch03.py','extension03.py','splice03.py','strikes03.py','rail03.py','survey03.py','profile03.py','contacts03.py','skin03.py','clouds03.py','land03.py','night03.py','still03.py')),*(BASE/'v3'/f'{name}.py'for name in ('camera_path','moonlight','materials','ocean','swell','weather_grid','sea_link','cirrus_audit','look','flight','fields','hunt','render'))]
    inputs=[BANK/name for name in ('verified.json','land.blend','wind.json','dust.json','overlap.json','impact.json','impact_scan.json','contacts.json','pads.json','load.json','target.json','cast.json')]
    inputs.extend([SURVEY/'controls.json',SURVEY/'trace.json',SURVEY/'metrics.json',old.PHOTO,look.SKY,*sky.files,PAST/'handoff.json'])
    record=dict(blender=bpy.app.version_string,resolution=[rd.resolution_x,rd.resolution_y],pixel=[rd.pixel_aspect_x,rd.pixel_aspect_y],
           fps=rd.fps,shutter=rd.motion_blur_shutter,center=rd.motion_blur_position,view=sc.view_settings.view_transform,
           look=sc.view_settings.look,device=cy.device,denoise=cy.denoiser,oidn_gpu=cy.denoising_use_gpu,
           light_tree=cy.use_light_tree,persistent=rd.use_persistent_data,seed=cy.seed,preview=preview,
           scripts={str(p.relative_to(BASE)):sha(p)for p in sorted(scripts)},inputs={str(p.relative_to(BASE)):sha(p)for p in inputs},
           source=sha(Path(bpy.data.filepath)),count=N,global_start=G0,stage_start=OFFSET,patch=patch['sha256'],ground=ground)
    config=folder/'settings.json'
    if config.exists():assert read(config)==record
    else:dump(config,record)
    return sha(config)

class Take:
    def __init__(self,sc,folder):
        self.sc=sc
        self.preview=folder.name.startswith('preview')
        self.field,self.grain,self.patch=mount(sc,self.preview)
        shared=inherited(sc,self.field)
        save(folder/'shared.json',shared)
        self.groups,self.bounds=foliage(sc,self.field)
        cy=sc.cycles
        self.base={k:getattr(cy,k) for k in ('volume_step_rate','volume_max_steps','max_bounces','glossy_bounces','transmission_bounces','transparent_max_bounces')}
        descend(sc)
        extend_wind(sc)
        self.pockets=valley(sc)
        self.land=previous_set(sc,[sc.camera])
        self.sky=Sky(sc)
        self.water=sea(sc)
        self.glare=next(n for n in sc.compositing_node_group.nodes if n.bl_idname=='CompositorNodeGlare')
        self.reference={v['frame']:v for v in read(SURVEY/'trace.json')['rows']}
        self.config=approval(folder,sc,self.preview,self.patch,self.sky,self.bounds)
        self.restore=[]
        print('VERIFIED setup',self.config,self.base,flush=True)

    def put(self,n,variant):
        sc=self.sc
        for o,r,v in self.restore:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        self.restore=[]
        ground=n<SWAP
        wet=n>=WATER
        if variant in ('no_ground','no_sea'):ground=wet=False
        if variant=='ground':ground=True
        if variant=='sea':wet=True
        enable(self.land,ground)
        extended=n>0 and variant!='no_extra'
        if ground:
            for obj in self.pockets:obj.hide_render=n<6
            for o,a,b in self.groups:
                mesh=b if extended else a
                if o.data!=mesh:o.data=mesh
        sky=self.sky.update(n,variant)
        wave=self.water.update(n+420-N,OFFSET+n,wet)
        cy=sc.cycles
        for key,v in self.base.items():setattr(cy,key,v)
        if n>3:
            u=curve(n,3,85)
            cy.volume_step_rate=(1.-u)*self.base['volume_step_rate']+u*.84
            cy.volume_max_steps=round((1-u)*self.base['volume_max_steps']+u*348)
        if n>=SWAP:
            cy.max_bounces=5
            cy.glossy_bounces=3
            cy.transmission_bounces=4
            cy.transparent_max_bounces=8
        cy.samples=16 if self.preview else 32
        cy.adaptive_min_samples=6 if self.preview else 8
        cy.adaptive_threshold=.055 if self.preview else .031
        self.glare.inputs['Strength'].default_value=.14*(1-curve(n,23,31))
        clock(sc,n)
        if ground:
            self.restore=[(o,o.hide_render,o.hide_viewport)for o in sc.objects]
            hunt.cull(sc,n+OFFSET)
        self.grain(G0+n)
        pose=frame(sc,n)
        target=self.reference[n]
        for k in ('camera_world','lens_mm','focus_m','fstop','exposure_ev','shutter_frames','shutter_position','global_time_s'):
            assert pose[k]==target[k],(n,k)
        assert np.max(np.abs(np.subtract(pose['projection'],target['projection'])))<2.e-5
        if not self.preview:assert settings_valid(sc.render,cy)
        if ground:
            lamps=relight.state(sc)
            if n==0:
                subset={k:lamps[k]for k in RECEIVE['lights']}
                assert subset==RECEIVE['lights']
        else:lamps={}
        sky.update(center=list(self.sky.orb.matrix_world.translation),radius=self.sky.orb.scale.x,
                   matrices=[[list(r)for r in o.matrix_world]for o,_ in self.sky.banks])
        if not self.preview and n>=45 and variant=='frames':
            sky['transmission']=cirrus_audit.measure(sc.camera,self.sky,BANKS)
        return dict(frame=n,global_frame=n+G0,variant=variant,camera=pose,sky=sky,sea=wave,ground=ground,lamps=lamps,
            grass=self.field.active+(self.bounds['extra']if extended else 0)if ground else 0,
            glare=self.glare.inputs['Strength'].default_value,grain=G0+n,
            samples=cy.samples,min_samples=cy.adaptive_min_samples,threshold=cy.adaptive_threshold,light_tree=cy.use_light_tree,
            persistent=sc.render.use_persistent_data,oidn_gpu=cy.denoising_use_gpu,device=cy.device,denoiser=cy.denoiser,
            volume_rate=cy.volume_step_rate,volume_steps=cy.volume_max_steps,settings=self.config)

def capture(sc,folder,spec):
    shot=Take(sc,folder)
    for entry in spec.split(';'):
        group,frames=entry.split(':')
        sub=folder/group
        sub.mkdir(exist_ok=True)
        for f in frames.split(','):
            n=int(f)
            path=sub/f'{n:04}.png'
            record=path.with_suffix('.json')
            if path.exists() and record.exists():
                original=read(record)
                assert original['sha256']==sha(path) and original['settings']==shot.config
                continue
            print('BEGIN_FRAME',group,n,flush=True)
            start=time.monotonic()
            row=shot.put(n,group)
            sc.render.filepath=str(path)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            row.update(sha256=sha(path),seconds=time.monotonic()-start)
            save(record,row)
            print('SHOT',group,n,round(row['seconds'],3),flush=True)

if __name__=='__main__':
    i=sys.argv.index('--')
    capture(bpy.context.scene,Path(sys.argv[i+1]),sys.argv[i+2])
