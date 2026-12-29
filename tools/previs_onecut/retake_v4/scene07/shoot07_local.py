from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

"""本カメラと検査用光路。機体を端折らない。主画と反転・飛び・順序の対照は同じ関数。"""
import time
from stage07 import *
from macro07 import lens_test
from transfer03 import array_hash
BASELINES={'main','frames','reverse','repeat','pick','full','jump','resume'}
CONTROL={'legacy','cold','panel','dark','blank','bare','opaque','smooth','lining','moon','cabin','macro','side','ordinary','grainfree','noclamp','oldlight','atmos','wake','nofill','short','low','high','jet','mute'}
def profile(shot,f,variant):
    sc=shot.sc;cy=sc.cycles;rd=sc.render
    close=17<=f<160; space=f>=250
    if variant=='low':close=space=False
    if variant=='high':close=True;space=False
    if variant=='jet':space=True;close=False
    cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=(72,16,.015)if close else (40,12,.024)if space else (36,8,.024)
    if shot.proxy:cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=(20,8,.042)if close else (16,6,.044)
    long=f>16 and variant!='short'
    cy.max_bounces=12 if long else 10
    cy.glossy_bounces=6 if long else 4
    cy.transmission_bounces=6 if long else 4
    cy.transparent_max_bounces=12 if long else 8
    cy.volume_step_rate=.422
    cy.volume_max_steps=1144
    cy.sample_clamp_direct,cy.sample_clamp_indirect=(23.,11.) if variant=='noclamp'else (13.,6.)
    assert cy.device=='GPU' and cy.use_denoising and cy.denoising_use_gpu and cy.denoiser=='OPENIMAGEDENOISE'
    assert rd.use_motion_blur and rd.motion_blur_position=='CENTER'and rd.motion_blur_shutter==.5 and rd.fps==30
    assert not rd.use_persistent_data and cy.use_light_tree and cy.use_adaptive_sampling and cy.seed==0 and not cy.use_animated_seed
    return dict(samples=cy.samples,minimum=cy.adaptive_min_samples,threshold=cy.adaptive_threshold,adaptive=cy.use_adaptive_sampling,seed=cy.seed,animated=cy.use_animated_seed,
        rays=[cy.max_bounces,cy.diffuse_bounces,cy.glossy_bounces,cy.transmission_bounces,cy.transparent_max_bounces,cy.volume_bounces],
        step=[cy.volume_step_rate,cy.volume_max_steps],clamp=[cy.sample_clamp_direct,cy.sample_clamp_indirect],
        device=cy.device,oidn_gpu=cy.denoising_use_gpu,denoiser=cy.denoiser,persistent=rd.use_persistent_data,tree=cy.use_light_tree,
        sensor=[rd.resolution_x,rd.resolution_y,rd.resolution_percentage,rd.pixel_aspect_x,rd.pixel_aspect_y],compositor=rd.compositor_device,
        shutter=[rd.use_motion_blur,rd.motion_blur_position,rd.motion_blur_shutter],fps=[rd.fps,rd.fps_base],look=sc.view_settings.look,view=sc.view_settings.view_transform,
        texture=cy.texture_limit_render,gamma=sc.view_settings.gamma,format=[rd.image_settings.file_format,rd.image_settings.color_mode,rd.image_settings.color_depth])
def apply(shot,f,mode):
    sc=shot.sc;u=f+40
    sc.camera=shot.cam
    if shot.simple:
        shot.settle(f,False)
        return dict(weight=0.,fade=1.,sensor=shot.sensor.update(360+f,'main'),sun=solar(shot.sun,shot.initial,f))
    state=shot.adjust(f,mode)
    use=state['weight']>0.
    shot.settle(f,use)
    if mode=='macro':
        lens_test(sc,shot.route,u)
        bpy.context.view_layer.update()
    if mode=='side':
        cam=bpy.data.objects.new('Sleeve test',bpy.data.cameras.new('Oblique view'))
        sc.collection.objects.link(cam)
        aim=V((-.67,-.17,.963));eye=aim+V((-.79,.17,.045))
        cam.location=eye*S;cam.rotation_euler=view(aim-eye).to_euler()
        cam.data.lens=50;cam.data.clip_start=.035;cam.data.clip_end=350000.
        sc.camera=cam
    first=shot.initial
    if mode=='oldlight':first=(first[0],(1.,.988,.966),lunar_stage.POWER,first[3])
    state['sun']=solar(shot.sun,first,f)
    ship=shot.ship
    shot.liner.hide_render=shot.liner.hide_viewport=mode=='lining'
    if use:
        state['vehicle']=ship.update(sc,u,mode!='legacy',mode)
        state['space']=shot.mars.update(u,shot.cam,mode!='legacy',mode=='blank')
        if mode in ('wake','nofill'):ship.fill.data.energy=0.
        if mode in ('mute','nofill'):
            for o in ship.bounce:o.data.energy=0.
        if mode=='atmos':shot.mars.bodies[1].hide_render=True
        else:shot.mars.bodies[1].hide_render=False
        state['sources']={o.name:[o.data.energy,list(o.data.color),o.hide_render]for o in [*ship.lights,*ship.engines.lights,ship.fill,*ship.bounce]}
        state['navigation']={name:v.default_value for name,v in ship.lamps}
        state['advection']=[[v.default_value,z.default_value]for _,v,z in ship.engines.jets]
        state['body']={o.name:[o.hide_render,o.visible_camera]for o in ship.solids}
        state['mask']=[o.visible_camera for o in shot.mars.bodies]
        state['title']=list(shot.mars.letters.location),list(shot.mars.letters.scale),shot.mars.letters.hide_render
    bpy.context.view_layer.update()
    return state
def capture(shot,f,state):
    sc=shot.sc
    snap=camera_trace.sample(sc,f,0,F0)
    assert snap['lens_mm']==sc.camera.data.lens and snap['exposure_ev']==sc.view_settings.exposure
    dg=bpy.context.evaluated_depsgraph_get()
    sky=shot.stage
    items=[sky.shell,sky.glass,sky.head,shot.sun]
    if state['weight']>0:
        items+=[shot.ship.root,shot.ship.cabin[0],*shot.mars.bodies]
    if state['weight']<1 and state['weight']==0:items+=[sky.body,sky.flag]
    versions={}
    for obj in items:
        e=obj.evaluated_get(dg)
        versions[obj.name]=dict(matrix=mat(e.matrix_world),geometry=array_hash(lunar.eva.raw(e.data))if e.type=='MESH'else None)
    return dict(camera=snap,actual=versions,layers=[v.name for v in shot.layers if v.use])
def prepare(shot):
    sc=shot.sc
    hardware=[d.name for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use]
    assert bpy.app.version_string=='5.3.1' and len(hardware)==1 and 'Apple M5 Pro'in hardware[0]
    inputs=[CACHE/'input.json',PRIOR/'handoff.json',HOME/'input.json',HOME/'fit06/shape.npz',HOME/'survey01/rig.json',lunar.DIR/'geometry.json',lunar.DIR/'clumps.npy',lunar.DIR/'floor.npz',lunar.DST/'paths.npz',*shot.stage.paths]
    if not shot.simple:inputs+=[shot.folder/'membership.json',shot.folder/'entry.json',shot.folder/'breathing.json']
    setup=dict(blender=bpy.app.version_string,build=bpy.app.build_hash.decode(),hardware=hardware,profile='proxy' if shot.proxy else 'native',
        standalone=shot.simple,source=code(),inputs=signature(*inputs),tracking=sha(shot.folder/'guard/channels.json'),seating=shot.stage.rays)
    setup['inputs']={('run/'+str((BASE/k).relative_to(shot.folder))if (BASE/k).is_relative_to(shot.folder)else k):v for k,v in setup['inputs'].items()}
    return seal(shot.folder/'source.json',setup)
def run(folder,quality,sequence):
    assert quality in ('solo','native','proxy')
    shot=Stage(folder,simple=quality=='solo',proxy=quality=='proxy')
    sc=shot.sc
    identity=prepare(shot)
    modes={group for group,f in lunar.sequence(sequence)}
    for test in ['opaque','smooth','bare']:
        if test in modes:
            assert modes=={test}
            cabin.coat(sc,test)
    for group,f in lunar.sequence(sequence):
        mode='main'if group in BASELINES else group
        assert mode=='main'or mode in CONTROL
        assert 0<=f<=560
        path=folder/group/f'{f:04}.png'
        path.parent.mkdir(exist_ok=True)
        old=path.with_suffix('.json')
        if old.exists():
            meta=read(old)
            assert sha(path)==meta['sha256']and identity==meta['source']
            print('VERIFIED RESUME',group,f,flush=True);continue
        print('BEGIN_FRAME',group,f,flush=True)
        start0=time.monotonic()
        state=apply(shot,f,mode)
        setting=profile(shot,f,mode)
        before=capture(shot,f,state)
        state['setting']=setting
        state['view']=before
        sc.render.filepath=str(path)
        assert 'FINISHED'in bpy.ops.render.render(write_still=True,scene=sc.name)
        after=capture(shot,f,state)
        seconds=time.monotonic()-start0
        meta=dict(source=identity,mode=mode,group=group,frame=f,G=F0+f,phase=f+40,seconds=seconds,sha256=sha(path),state=state,
             exposure=[f-.25,f+.25],state_sha=c1.fingerprint(state),after=after,after_sha=c1.fingerprint(after),samples=setting['samples'])
        dump(old,meta)
        print('SHOT',group,f,round(seconds,3),flush=True)
        if before!=after:print('STEP recheck',f,[k for k in before if before[k]!=after[k]],flush=True)
        if sc.camera!=shot.cam:
            alt=sc.camera;sc.camera=shot.cam;bpy.data.objects.remove(alt,do_unlink=True)
if __name__=='__main__':
    folder,args=start()
    run(folder,*args)

