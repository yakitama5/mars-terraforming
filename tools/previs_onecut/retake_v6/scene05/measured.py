"""実際の評価済み機体と追尾カメラを1/8フレームの測定値に照合してから露光する。"""
from pathlib import Path
import os
import sys
import time
SRC6=Path(__file__).resolve().parent
ROOT=SRC6.parents[1]
sys.path[:0]=[str(ROOT/'retake_v4/scene05'),str(SRC6)]
import shoot05 as driver
from base05 import *
import effects05, smoke05, orbit05, bpy, camera_trace
import numpy as np
import optics, patina, blast
import skirts
import axial
import jaws
import deluge
import ascent as sim

def integration(sc,f):
    """煙の密度場は保ち、8次散乱の積分間隔だけを噴射区間で変える。"""
    w=sim.smooth(f,135,231)*(1.-sim.smooth(f,576,686))
    cy=sc.cycles
    cy.volume_step_rate=.35+(.78-.35)*w
    cy.volume_max_steps=88-round(32*w)
    assert cy.volume_bounces==8 and cy.volume_biased

def witness(shot,group,f):
    sc=shot.sc
    cy=sc.cycles
    r=sc.render
    assert (cy.device,cy.denoiser,cy.denoising_use_gpu)==('GPU','OPENIMAGEDENOISE',True)
    assert cy.use_denoising==(group!='rawgrain') and not r.use_persistent_data and r.fps==30 and r.fps_base==1
    assert r.use_motion_blur and r.motion_blur_shutter==.5 and r.motion_blur_position=='CENTER'
    assert sc.view_settings.view_transform=='AgX'and sc.view_settings.look=='AgX - Medium High Contrast'
    c=camera_trace.sample(sc,f,sim.END,sim.OFFSET)
    c['global_frame']=sim.OFFSET+f
    if f<=134 or f>=sim.END-8:
        ref=shot.reference05[f if f<=134 else f-sim.DELTA]
        for k in ('camera_world','position_m','focus_m','lens_mm','fstop','exposure_ev','clip_m','shift'):
            if f>=sim.END-8 and k in ('camera_world','position_m'):
                delta=np.subtract(c[k],ref[k])
                if k=='position_m':delta-=optics.OFFSET_WATER
                else:delta[:3,3]-=optics.OFFSET_WATER
                assert np.abs(delta).max()<1.e-4,(k,delta)
                continue
            if k=='lens_mm' and sim.END-8<=f<sim.END-6:
                assert abs(c[k]-30)<1.e-5
                continue
            assert np.max(np.abs(np.subtract(c[k],ref[k])))<1.e-4,(f,k,c[k],ref[k])
    lamps={o.name:dict(power=o.data.energy,color=list(o.data.color),kind=o.data.type)
           for o in shot.dawn.objects if o.type=='LIGHT' and not o.hide_render and not o.hide_viewport}
    assert [k for k in lamps if k in driver.link.SUN]==driver.link.SUN
    return dict(frame=f,G=sim.OFFSET+f,group=group,mode=shot.mode,source=shot.build_id,camera=c,
        lights=lamps,seed=cy.seed,animated=cy.use_animated_seed,shutter=r.motion_blur_shutter,sim=sim.state(f),
        size=[r.resolution_x,r.resolution_y],samples=cy.samples,minimum=cy.adaptive_min_samples,adaptive=cy.use_adaptive_sampling,
        threshold=cy.adaptive_threshold,tree=cy.use_light_tree,persistent=r.use_persistent_data,denoise=cy.denoiser,
        device=cy.device,gpu_oidn=cy.denoising_use_gpu,oidn_enabled=cy.use_denoising,
        volume=[cy.volume_bounces,cy.volume_step_rate,cy.volume_max_steps],
        clamp=[cy.sample_clamp_direct,cy.sample_clamp_indirect],bounces=[cy.max_bounces,cy.diffuse_bounces,cy.glossy_bounces],
        registration=shot.order_launch,settings=shot.config,inputs=shot.input,film=driver.optics(shot))

def update(shot,group,f):
    sc=shot.sc
    sc.camera=shot.cam
    # 停止中のボリュームは非表示の間に時刻を送ってもFカーブを評価しない。
    # 先に依存グラフに戻してから時刻を送る。通常順と逆順の両方で検査する。
    if 697<f<739 and group!='clear' and shot.reflux.bank.hide_viewport:
        shot.reflux.bank.hide_viewport=False
        shot.dawn.update()
    sc.frame_set(f)
    state,sea=driver.link.set_time(shot,f)
    shot.dawn.update()
    effects05.controls(shot,group,f)
    integration(sc,f)
    sc.cycles.use_denoising=group!='rawgrain'
    if shot.preview:
        # 前景が混ざる瞬間だけ粒の収束を追加で比べる。比較は一度に一変数だけ。
        veil=719<=f<=738
        sc.cycles.samples=16 if veil and group!='low'else 10
        sc.cycles.adaptive_min_samples=4
        sc.cycles.adaptive_threshold=.067
    else:
        if 135<=f<739:
            sc.cycles.samples=24
            sc.cycles.adaptive_min_samples=8
            sc.cycles.adaptive_threshold=.038
    patina.update(shot,f)
    vfx=blast.site(shot,f,group)
    vfx['spray']=shot.wake.droplets
    vfx['shear']=axial.evaluate(shot,f,group)
    vfx['deck']=shot.rebound.update(f)
    vfx['deck_proof']=shot.rebound.audit
    for ob,k in shot.straps:
        k.value=1.-sim.smooth(f,37,61)
        ob.hide_viewport=ob.hide_render=f<38
    shot.dawn.update()
    dg=shot.dawn.depsgraph
    bank=vfx['return']
    if bank['mass']>0.:
        # 非表示から再度有効にした直後の未評価の位置を採用しない。
        actual_steam=list(shot.reflux.bank.evaluated_get(dg).location)
        t=(f-715.)/30.
        expected=[2.37-4.9*t,-1.56+1.816*t,-9.842+1.08*t]
        err=max(abs(x-y) for x,y in zip(actual_steam,expected))
        assert err<.00001,(f,actual_steam,expected)
        bank.update(position=actual_steam,expected=expected,error_m=err)
    # ローカルの評価済み機体で計画位置を直接検証。親変換の往復は倍精度で独立検算。
    body=shot.cape.hero.evaluated_get(dg)
    actual=list(body.matrix_basis.translation)
    origin=np.array(shot.cape.root.evaluated_get(dg).matrix_world,dtype=np.float64)
    world=np.array(body.matrix_world,dtype=np.float64)
    back=np.linalg.solve(origin,world)[:3,3]
    scale=max(1.,float(np.abs(origin[:3,3]).max()),float(np.abs(world[:3,3]).max()))
    limit=8*np.finfo(np.float32).eps*scale
    err=float(np.abs((origin@np.r_[actual,1.])[:3]-world[:3,3]).max())
    assert err<=limit,(f,actual,back,err,limit)
    vfx['placement_check']=dict(global_error_m=err,bound_m=float(limit),inverse=back.tolist(),
        origin=origin.tolist(),vehicle=world.tolist())
    assert np.max(np.abs(np.subtract(actual,[0.,0.,sim.height(f)])))<.0001,actual
    vfx['evaluated']=actual
    if f>=sim.RELEASE and hasattr(shot,'heel'):
        vfx['passage']=jaws.pose(shot,dg)
    return dict(witness(shot,group,f),assembly=state,sea=sea,vfx=vfx)

def run(folder,spec):
    assert os.environ['MARS_SERIAL_LOCK']==str(ROOT/'assets/v6_retake_assets/cycles.lock')
    optics.install()
    driver.timing=optics.timing
    shot=driver.rig(bpy.context.scene,folder,'launch')
    print('STEP LEGACY',shot.preview,flush=True)
    signals=read(HERE/'final01/outgoing.json')
    assert shot.outgoing['post']['rates']==signals['post']['rates']
    seal(folder/'datum.json',dict(meters=list(optics.OFFSET_WATER),relative_to='v4 atmosphere01',
          source=signals['terminal']['camera_world'],current=shot.outgoing['terminal']['camera_world']))
    seal(folder/'trajectory.json',sim.trajectory(121.70))
    finish=patina.build(shot)
    finish['fin']=skirts.taper(shot)
    finish['pistons']=jaws.prepare(shot)
    finish['spillage']=patina.nozzles(shot)
    shot.rebound=skirts.Rebound(shot)
    print('STEP SURFACE',finish,flush=True)
    blast.clock(shot)
    print('STEP VOLUME',len(shot.trench),flush=True)
    deps={p.name:sha(p)for p in [SRC6/(k+'.py')for k in ('ascent','optics','blast','launch','boil','patina','structure','wake','rake','reflux','skirts','scud','axial','jaws','heatshield','drizzle','wind_integral','deluge')]}
    deps['measured.py']=sha(SRC6/'measured.py')
    deps['steel_mask.py']=sha(SRC6/'steel_mask.py')
    shot.build_id=seal(folder/'negative.json',dict(base=shot.build_id,programs=deps,finish=finish,
            contacts=sha(deluge.TABLE),
            physics=sha(folder/'trajectory.json'),smoke=sha(blast.boil.OUT/'simulation.json'),wake=shot.wake.manifest))
    driver.update=update
    for f in (134,345,405,690,705,747,698,724,747):
        result=update(shot,'frames',f)
        if f==sim.RELEASE:jaws.measure(shot,folder)
        print('TEST',f,result['vfx']['evaluated'],result['vfx']['active'],flush=True)
    driver.shoot(shot,folder,spec)

if __name__=='__main__':
    pos=sys.argv.index('--')
    run(Path(sys.argv[pos+1]),sys.argv[pos+2])
