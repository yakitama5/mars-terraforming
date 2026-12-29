"""月面の撮影。光路別の入力と実シーンを同時刻に評価し、原板の各状態を保存。"""
from pathlib import Path
import sys,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base06 import *
import bpy,camera_trace,camera06,rig06,plate05,surface06,gate06,numpy as np,eva,lunar_stage
from mathutils import Vector,Matrix,Quaternion
from topography06 import DIR
from eject06 import DST
from render import metal
from transfer03 import array_hash
def configure(sc,preview=False):
    metal(sc)
    rd=sc.render;cy=sc.cycles
    rd.fps=30;rd.fps_base=1.
    rd.use_motion_blur=True;rd.motion_blur_shutter=.5;rd.motion_blur_position='CENTER'
    rd.use_persistent_data=False
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=1280,720,100
    rd.pixel_aspect_x=rd.pixel_aspect_y=1.
    rd.film_transparent=False
    rd.image_settings.file_format='PNG';rd.image_settings.color_mode='RGB'
    rd.image_settings.color_depth='8';rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.gamma=1.
    sc.view_settings.exposure=-.55
    cy.use_light_tree=True
    cy.samples=14 if preview else 36
    cy.adaptive_min_samples=6 if preview else 8
    cy.adaptive_threshold=.046 if preview else .024
    cy.sample_clamp_direct=13.
    cy.sample_clamp_indirect=6.
    cy.max_bounces=10;cy.diffuse_bounces=3;cy.glossy_bounces=4;cy.transmission_bounces=4
    cy.transparent_max_bounces=8;cy.volume_bounces=0;cy.texture_limit_render='8192'
    cy.use_animated_seed=False;cy.seed=0
    sc.view_layers[0].cycles.denoising_store_passes=True
def proof(sc,folder,stage,atm):
    rd=sc.render;cy=sc.cycles
    paths=[Path(mod.__file__).resolve()for mod in list(sys.modules.values())if getattr(mod,'__file__',None)and Path(mod.__file__).resolve().is_relative_to(BASE)and str(mod.__file__).endswith('.py')]
    paths+=[SRC6.parent/'scene02/linear.py',SRC6.parent/'scene04/launch04.py',SRC6/'base06.py']
    manifests=read(HOME/'input.json')
    for k,v in manifests['v3'].items():assert sha(ASSET/k)==v,k
    assert sha(DIR/'floor.npz')==read(DIR/'geometry.json')['terrain']==read(DST/'evidence.json')['ground']
    assert sha(DST/'paths.npz')==read(DST/'evidence.json')['paths']
    assert sha(LAST5/'handoff.json')==manifests['prior']
    assert cy.device=='GPU'and cy.use_denoising and cy.denoising_use_gpu and cy.denoiser=='OPENIMAGEDENOISE'
    cfg=dict(blender=bpy.app.version_string,build=bpy.app.build_hash.decode(),view=sc.view_settings.view_transform,look=sc.view_settings.look,ev=sc.view_settings.exposure,
      hardware=[d.name for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use],resolution=[rd.resolution_x,rd.resolution_y,rd.resolution_percentage],
      pixel=[rd.pixel_aspect_x,rd.pixel_aspect_y],fps=rd.fps,base=rd.fps_base,shutter=[rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position],
      persistent=rd.use_persistent_data,tree=cy.use_light_tree,samples=cy.samples,minimum=cy.adaptive_min_samples,adaptive=cy.use_adaptive_sampling,threshold=cy.adaptive_threshold,
      seed=cy.seed,animated=cy.use_animated_seed,device=cy.device,oidn_gpu=cy.denoising_use_gpu,denoiser=cy.denoiser,glare=[1.35,.14,.32],
      compositor=rd.compositor_device,texture=cy.texture_limit_render,bounces=[cy.max_bounces,cy.diffuse_bounces,cy.glossy_bounces,cy.transmission_bounces,cy.transparent_max_bounces,cy.volume_bounces],
      clamp=[cy.sample_clamp_direct,cy.sample_clamp_indirect],lights=stage.lights,world=sc.world.name,proof=stage.rays,sources=signature(*paths),
      inputs=signature(SRC6/'fit06.py',SRC6/'clothcheck06.py',HOME/'fit06/shape.npz',HOME/'fit06/stats.json',HOME/'input.json',HOME/'survey01/rig.json',DIR/'geometry.json',DIR/'clumps.npy',DIR/'floor.npz',DST/'paths.npz',DST/'evidence.json',*stage.paths),
      track=sha(folder/'track.json'),handles=sha(folder/'handles.json'),smoke=atm.name)
    print('VERIFIED shot',cfg['blender'],cfg['hardware'],cfg['samples'],cfg['resolution'],len(paths),flush=True)
    return seal(folder/'camera.json',cfg)
def alternate(sc,mode,stage,t,main):
    target=Vector((0,0,0))
    if mode=='console':
        M=stage.arm.matrix_world@stage.arm.pose.bones['mixamorig:Spine2'].matrix
        B=rig06.B['Spine2']
        origin=M.translation/S
        chest=M.to_3x3()@Matrix(np.array(rig06.rig['Spine2']['rest'])[:3,:3]).inverted()@Matrix(rig06.rz(-65).tolist())
        target=origin+(chest@Vector((.21,-.093,.087)))/S
        pos=target+(chest@Vector((.42,.587,.156)))/S;lens=62
    elif mode=='boots':
        target=Vector((-.41,.0,.183));pos=target+Vector((.827,-.24,.115));lens=34
    elif mode=='rear':
        target=stage.post.location+Vector((0,0,1.25));pos=target+Vector((.46,.64,.126));lens=44
    elif mode=='tips':
        target=stage.post.location+Vector((0,0,1.248));pos=target+Vector((.66,-.18,-.066));lens=43
    else:return main
    cam=bpy.data.objects.new('Contact '+mode,bpy.data.cameras.new('Macro'))
    sc.collection.objects.link(cam)
    cam.rotation_mode='QUATERNION'
    cam.location=pos*S;cam.rotation_quaternion=(target-pos).to_track_quat('-Z','Y')
    cam.data.lens=lens;cam.data.clip_end=350000.;cam.data.clip_start=.035
    cam.data.dof.use_dof=True;cam.data.dof.focus_distance=(target-pos).length*S;cam.data.dof.aperture_fstop=22/S
    return cam
def sequence(spec):
    for entry in spec.split(';'):
        group,times=entry.split(':')
        assert group.isidentifier()
        for t in times.split(','):
            if '..'in t:
                a,b=map(int,t.split('..'))
                for f in range(a,b+1):yield group,f
            else:yield group,int(t)
def run(folder,quality,spec):
    preview=quality=='proxy'
    assert quality in ('proxy','native')
    atm=HOME/('proxy01'if preview else 'atmosphere01')
    sc=lunar_stage.prepare(bpy.context.scene)
    configure(sc,preview)
    stage=surface06.Mare(sc,read(DIR/'geometry.json')['z'])
    main=camera06.bake(sc,folder)
    if preview:
        sc.render.resolution_x,sc.render.resolution_y=854,480
        sc.render.pixel_aspect_x,sc.render.pixel_aspect_y=1.,1281/1280
    lens=gate06.Sensor(sc,atm)
    identity=proof(sc,folder,stage,atm)
    for group,t in sequence(spec):
        path=folder/group/f'{t:04}.png'
        path.parent.mkdir(exist_ok=True)
        mode=group if group not in ('main','repeat','reverse','frames','pick','resume')else 'main'
        assert mode in ('main','lunar','raw','oldT','bare','ordinary','nodust','fine','flat','noarms','nopost','plain','sky','nolander','ground','suit','tips','boots','rear','console','left','right')
        if path.with_suffix('.json').exists():
            rec=read(path.with_suffix('.json'))
            assert sha(path)==rec['sha256']and rec['identity']==identity and rec['linear']['npz']==sha(path.with_suffix('.npz'))
            print('VERIFIED RESUME',group,t,flush=True);continue
        print('BEGIN_FRAME',group,t,flush=True)
        begin=time.monotonic()
        sc.camera=main
        stage.update(t,mode)
        sc.camera=alternate(sc,mode,stage,t,main)
        optical=lens.update(t,mode)
        sc.view_layers[0].update()
        snap=camera_trace.sample(sc,t,0,G0)
        state=stage.update(t,mode)
        assert snap==camera_trace.sample(sc,t,0,G0)
        sc.render.filepath=str(path)
        assert 'FINISHED'in bpy.ops.render.render(write_still=True,scene=sc.name)
        linear=plate05.archive(sc,path)
        seconds=time.monotonic()-begin
        dump(path.with_suffix('.json'),dict(group=group,frame=t,G=t+G0,identity=identity,variant=mode,sha256=sha(path),linear=linear,samples=sc.cycles.samples,
              seconds=seconds,body=state,camera=snap,optics=optical))
        print('SHOT',group,t,round(seconds,3),flush=True)
        if sc.camera!=main:
            detail=sc.camera;sc.camera=main
            bpy.data.objects.remove(detail,do_unlink=True)
if __name__=='__main__':
    folder,args=start()
    run(folder,*args)
