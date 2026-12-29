"""実機の露光t0を複製し、別光路だけを本番と同じ適応・クランプで撮る。月面は未合成。"""
from pathlib import Path
import sys,time,fcntl
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from final05 import *
TARGET=TAKE/'clamp'
def run(folder):
    import layer05,plate05,bpy
    src=read(TAKE/'frames/0263.json')
    assert src['vfx']['front']==read(LAB/'primary_b/0263.json')['state']['front']
    def capture(sc,take,group,f,state):
        assert f==263 and group=='primary_b'and state['t']==0 and state['G']==2315
        assert state['front']==src['vfx']['front'] and all(src['vfx']['film'][k]==v for k,v in state['film'].items())
        assert state['components']==read(LAB/'primary_b/0263.json')['state']['components']
        for k in ('camera_world','projection','lens_mm','focus_m','clip_m','fstop','exposure_ev','global_time_s'):
            assert state['camera'][k]==src['camera'][k]
        cy=sc.cycles;rd=sc.render
        cy.texture_limit_render='8192'
        cy.sample_clamp_direct,cy.sample_clamp_indirect=src['clamp']
        cy.use_adaptive_sampling=src['adaptive']
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=src['samples'],src['minimum'],src['threshold']
        assert (rd.resolution_x,rd.resolution_y,rd.fps,rd.motion_blur_shutter,rd.motion_blur_position)==(1280,720,30,.5,'CENTER')
        assert rd.use_motion_blur and not rd.use_persistent_data and cy.use_light_tree
        assert cy.device=='GPU' and cy.use_denoising and cy.denoising_use_gpu and cy.denoiser=='OPENIMAGEDENOISE'
        assert [cy.volume_bounces,cy.volume_step_rate,cy.volume_max_steps]==src['volume']
        assert [cy.max_bounces,cy.diffuse_bounces,cy.glossy_bounces]==src['bounces']
        assert cy.seed==src['seed'] and not cy.use_animated_seed
        assert sc.view_settings.view_transform=='AgX'and sc.view_settings.look==src['camera']['look']
        group='isolated'
        p=take/group/f'{f:04}.png'
        p.parent.mkdir(exist_ok=True)
        config={k:src[k]for k in ('seed','animated','samples','minimum','threshold','adaptive','volume','tree','bounces','clamp','denoise','device','gpu_oidn','size')}
        inputs={str(p.relative_to(BASE)):sha(p)for p in [Path(__file__),SRC/'layer05.py',SRC/'plate05.py',TAKE/'frames/0263.json',LAB/'primary_b/0263.json']}
        if p.with_suffix('.json').exists():
            row=read(p.with_suffix('.json'))
            assert sha(p)==row['sha256'] and sha(p.with_suffix('.npz'))==row['linear']['npz']and row['sources']==inputs
            return
        print('BEGIN_FRAME',group,f,flush=True)
        start=time.monotonic()
        rd.filepath=str(p)
        assert 'FINISHED'in bpy.ops.render.render(write_still=True,scene=sc.name)
        linear=plate05.archive(sc,p)
        dt=time.monotonic()-start
        dump(p.with_suffix('.json'),dict(frame=f,state=state,linear=linear,group=group,sha256=sha(p),seconds=dt,settings=config,
              samples=cy.samples,metal=True,oidn=True,seed=cy.seed,view=sc.view_settings.view_transform,look=sc.view_settings.look,
              shutter=rd.motion_blur_shutter,position=rd.motion_blur_position,fps=rd.fps,sources=inputs))
        print('SHOT',group,f,round(dt,3),flush=True)
    layer05.capture=capture
    layer05.session(folder,'primary','0:b')
if __name__=='__main__':
    if '--'in sys.argv:run(Path(sys.argv[sys.argv.index('--')+1]))
    else:
        import launch04
        assert sha(LAND)==read(TAKE/'approved.json')['land']
        assert len(list((TAKE/'frames').glob('*.png')))==264 and len(list((TAKE/'restart').glob('*.json')))==13
        launch04.LOCAL=SRC
        with (HERE/'render.lock').open('a')as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            launch04.work('proof_clamp05',LAND,TARGET,[])
