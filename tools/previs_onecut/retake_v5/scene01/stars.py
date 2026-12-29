"""草原へ入る原板でも天の川を原寸で投影。F12の露光後に元カメラの全キーへ戻す。"""
from pathlib import Path
import sys,os,time
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bridge as b
import camera_trace as trace
from dual_rail import install
from bridge import sha,read,dump,out,BASE,OLD,V4
import numpy as np
import bpy
import json


def values(cam):
    return {k:cam[k]for k in ['camera_world','shift','lens_mm','focus_m','fstop','clip_m','exposure_ev']}


def run():
    assert b.route=='entry' and b.mode=='native'
    sc,_,old=b.setup()
    raw=b.inspect(sc)
    files=[out.parent/name/'inputs.json' for name in ('start01','return01')]
    cameras=[read(p)for p in files]
    assert raw==cameras[1]
    rd,cy=sc.render,sc.cycles
    assert rd.use_simplify and cy.texture_limit_render=='4096'
    cy.texture_limit_render='8192'
    cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=96,16,.016
    assert cy.texture_limit_render=='8192'
    paths=[HERE/'bridge.py',Path(__file__),HERE/'timing01.py',HERE/'dual_rail.py',
         V4/'camera_trace.py',V4/'camera_c1.py',V4/'scene02/prologue.py',*files]
    src={str(p.relative_to(BASE)):sha(p) for p in paths}
    cfg=dict(old=sha(b.reference/'settings.json'),scene=2,size=[1280,720],fps=30,shutter=.5,position='CENTER',
             samples=cy.samples,min_samples=cy.adaptive_min_samples,threshold=cy.adaptive_threshold,
             source=old['source'],sky=old['sky'],scripts=src,blender=bpy.app.version_string,
             color='AgX',device='Metal M5 Pro',denoiser=cy.denoiser,limit=cy.texture_limit_render)
    dump(out/'settings.json',cfg)
    mute=[o for o in sc.objects if o.type in ('MESH','VOLUME','CURVE') and o.name not in ('Mars','title') and not o.hide_viewport]
    for o in mute:o.hide_viewport=True
    cam=sc.camera
    saved=[]
    for owner in [cam,cam.data]:
        ad=owner.animation_data
        original=ad.action
        handle=ad.action_slot.identifier
        ad.action=original.copy()
        ad.action_slot=next(i for i in ad.action.slots if i.identifier==handle)
        saved.append((ad,original,handle))
    rail=install(sc,0,cameras,read(OLD/'scene01/final01/handoff.json')['analytic'])
    assert rail==read(out.parent/'in01/rail.json')
    dump(out/'rail.json',rail)
    for o in mute:o.hide_viewport=False
    field=b.legacy.fields.Fields(sc)
    grain=b.legacy.look.optics(sc)
    frames=[]
    assert b.selection.startswith('frames:')
    for word in b.selection[7:].split(','):
        lo,hi=(word.split('..')if '..'in word else (word,word))
        frames.extend(range(int(lo),int(hi)+1))
    assert len(frames)==len(set(frames)) and min(frames)>=0 and max(frames)<=245
    restored=False
    (out/'frames').mkdir(exist_ok=True)
    # F12 の中央露光は F11.75〜12.25。F13の露光前縁はF12.75。
    for f in sorted(frames,key=lambda t:t>b.END):
        path=out/f'frames/{f:04}.png'
        meta=path.with_suffix('.json')
        if meta.exists():
            assert sha(path)==read(meta)['sha256'] and read(meta)['settings']==sha(out/'settings.json')
            continue
        if not restored and f>b.END:
            for ad,old,handle in saved:
                ad.action=old
                ad.action_slot=next(i for i in old.slots if i.identifier==handle)
            sc.frame_set(1)
            for r in rail['samples']:
                if 12<=r['relative_frame']<=15:
                    assert values(r)==values(trace.sample(sc,r['frame'],0,360))
            restored=True
        assert restored==(f>b.END)
        start=time.monotonic()
        print('BEGIN_FRAME',f,flush=True)
        sc.frame_set(f)
        field.update(sc,f)
        prior=[(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        b.legacy.hunt.cull(sc,f)
        extra=dict(lighting=b.legacy.relight.state(sc),field_block=field.block,
                   layer_counts=[len(layer[0].data.vertices)for layer in field.layers])
        grain(f+360)
        pose=trace.sample(sc,f,0,360)
        if f>0:
            ref=read(OLD/f'scene02/final02/frames/{f:04}.json')
            assert all(ref[k]==extra[k]for k in extra)
            if restored:assert values(ref['camera'])==values(pose),f
        if not restored:
            baseline=read(out.parent/f'in01/frames/{f:04}.json')
            assert values(pose)==values(baseline['camera'])
        rd.filepath=str(path)
        assert rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        for o,r,v in prior:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        row=dict(**extra,frame=f,scene=2,group='frames',camera=pose,sha256=sha(path),settings=sha(out/'settings.json'),
            rail=sha(out/'rail.json'),samples=cy.samples,min_samples=cy.adaptive_min_samples,
            threshold=cy.adaptive_threshold,motion_blur=True,restored=restored,seconds=time.monotonic()-start)
        dump(meta,row)
        print('SHOT frames',f,round(row['seconds'],2),flush=True)


if __name__=='__main__':run()
