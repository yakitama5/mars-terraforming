"""煙が薄まり、影が透過する区間だけ同じ吸収項と種で測り直す。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mist06 import *
def run(folder,kind,spec):
    assert kind=='screen'
    h,_=check()
    sc=plate05.empty('Smoke transfer',1280,720)
    cam=extend(sc,folder,h)
    preview=folder.name.startswith('proxy')
    if preview:
        sc.render.resolution_x,sc.render.resolution_y=854,480
        sc.render.pixel_aspect_x,sc.render.pixel_aspect_y=1.,1281/1280
    look.optics(sc)
    direct=layer05.vault(sc)
    holder=bridge05.front(sc,h)
    cy=sc.cycles
    cy.texture_limit_render='8192'
    cy.sample_clamp_direct=13.;cy.sample_clamp_indirect=6.
    cy.samples=64 if preview else 128;cy.adaptive_min_samples=6 if preview else 8
    cy.use_adaptive_sampling=kind!='screen'
    cy.adaptive_threshold=.055 if preview else .031
    if kind=='screen':

        direct.default_value=1.
        depth=analytic(sc,holder)
    assert cy.device=='GPU' and cy.use_denoising and cy.denoising_use_gpu and cy.denoiser=='OPENIMAGEDENOISE'
    assert cy.use_light_tree and not sc.render.use_persistent_data and sc.render.use_motion_blur
    cfg=dict(blender=bpy.app.version_string,kind=kind,size=[sc.render.resolution_x,sc.render.resolution_y],
         pixel=[sc.render.pixel_aspect_x,sc.render.pixel_aspect_y],volume=[cy.volume_bounces,cy.volume_step_rate,cy.volume_max_steps],
         bounces=[cy.max_bounces,cy.diffuse_bounces,cy.glossy_bounces],samples=cy.samples,minimum=cy.adaptive_min_samples,seed=cy.seed,
         animated=cy.use_animated_seed,clamp=[cy.sample_clamp_direct,cy.sample_clamp_indirect],tree=cy.use_light_tree,adaptive=cy.use_adaptive_sampling,
         threshold=cy.adaptive_threshold,gpu=cy.device,driver=cy.denoiser,oidn_gpu=cy.denoising_use_gpu,view=sc.view_settings.view_transform,look=sc.view_settings.look,
         inputs=sha(HOME/'input.json'),guard=sha(folder/'drift.json'),hardware=sha(LAST5/'handoff.json'),
         sources=signature(Path(__file__),SRC6/'base06.py',SRC6/'mist06.py',*[SRC6.parent/'scene05'/p for p in ['bridge05.py','layer05.py','plate05.py','flux05.py','smoke05.py']]))
    assert cfg['blender']=='5.3.1' and cfg['volume']==h['smoke']['volume']and cfg['bounces']==h['smoke']['bounces']
    identity=seal(folder/f'{kind}.json',cfg)
    transfer={r['t']:r for r in read(LAST5/'proof/transfer.json')['rows']}
    from shoot05 import sequence
    for group,t in sequence(spec):
        assert 10<=t<=20
        path=folder/group/f'{t:04}.png'
        path.parent.mkdir(exist_ok=True)
        if path.with_suffix('.json').exists():
            rec=read(path.with_suffix('.json'))
            assert sha(path)==rec['sha256'] and rec['identity']==identity and sha(path.with_suffix('.npz'))==rec['linear']['npz']
            print('VERIFIED RESUME',group,t,flush=True);continue
        print('BEGIN_FRAME',group,t,flush=True)
        start=time.monotonic()
        state=signal(sc,holder,t,transfer)
        if kind=='screen':
            sc.objects['Far extinction'].visible_camera=False
            depth.default_value=state['front']['actual_depth']
            sc.view_layers[0].update()
            assert sc.world.lightgroup=='Screen'and not sc.objects['Far extinction'].visible_camera
        if kind=='measure':
            dump(path.with_suffix('.check'),state)
            print('STEP measure',t,flush=True);continue
        sc.render.filepath=str(path)
        assert 'FINISHED'in bpy.ops.render.render(write_still=True,scene=sc.name)
        outputs=(flux05.extract if kind=='screen'else plate05.archive)(sc,path)
        if kind=='front':
            ghost=holder.ash.glass.pixels
            np.save(path.with_suffix('.npy'),ghost)
            assert state['ghost']==array_hash(np.load(path.with_suffix('.npy')))
            outputs['ghost_file']=sha(path.with_suffix('.npy'))
        dt=time.monotonic()-start
        dump(path.with_suffix('.json'),dict(frame=t,group=group,state=state,identity=identity,linear=outputs,seconds=dt,sha256=sha(path),samples=cy.samples))
        print('SHOT',group,t,round(dt,3),flush=True)
if __name__=='__main__':
    root,args=start()
    run(root,*args)
