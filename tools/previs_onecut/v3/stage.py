"""第3シーン以降の共通撮影。前シーンの承認素材と露光内外のカメラを照合してから撮る。"""
from pathlib import Path
import hashlib
import importlib
import json
import os
import struct
import sys
import time
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from run import dimensions,OUT
from render import metal,digest
import handoff
import metrics
import look


def defaults(sc,mode,height):
    metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1.
    rd.resolution_x,rd.resolution_y=dimensions(mode,height)
    rd.resolution_percentage=100
    rd.pixel_aspect_x=rd.pixel_aspect_y=1.
    rd.use_border=False
    rd.use_motion_blur=True
    rd.motion_blur_shutter=.5
    rd.motion_blur_position='CENTER'
    rd.use_persistent_data=True
    rd.use_compositing=True
    rd.use_sequencer=False
    rd.film_transparent=False
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode='RGB'
    rd.image_settings.color_depth='8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    cy.samples=12 if mode=='preview' else 32
    cy.adaptive_min_samples=4 if mode=='preview' else 8
    cy.adaptive_threshold=.074 if mode=='preview' else .036
    cy.volume_bounces=0
    cy.texture_limit_render='4096'
    cy.use_animated_seed=False


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))


def report(shot,folder,base):
    sc=shot.sc
    rows=[]
    times=[0.,.75,1.,1.25,2.,3.]
    def pose(f):
        m,r=metrics.sample(sc,shot.offset+f,30)
        r.update(frame=f,time_s=(f-1)/30)
        return m,r
    continuity=handoff.incoming(base,[pose(f)[1] for f in times])
    write(folder/'camera_entry.json',continuity)
    if continuity['errors']:
        raise ValueError(('カメラ接続',continuity['errors'][:6]))
    prev,_=pose(0.)
    for n in range(1,shot.count+1):
        m,r=pose(n)
        r.update(metrics.deriv(prev,m,1/30))
        prev=m
        if (r['fps']!=30 or r['shutter_frames']!=.5 or r['view_transform']!='AgX'
                 or not np.isfinite(np.array(m)).all()):
            raise ValueError(('カメラまたは露光',n))
        rows.append(r)
    extras=[]
    for t in (shot.count-.25,shot.count+.25,shot.count+1.):
        extras.append(pose(t)[1])
    write(folder/'camera.json',dict(rows=rows,exit=extras))
    state=dict(samples=rows[-3:],units='m, s, rad, Z-up, -Z camera, +Y up',exposure_samples=extras)
    state.update(shot.end_state())
    terminal=handoff.terminal(state,shot.count)
    state.update(rates=terminal['rates'])
    predicted=handoff.predict(terminal,1)
    mismatch=handoff.step(predicted,extras[-1],1/30)
    for k,tol in [('velocity_m_s',.003),('spin_rad_s',.00018),('ev_s',.001),('lens_mm_s',.005)]:
        if not np.linalg.norm(mismatch[k])<=tol:
            raise ValueError(('出口の速度',k,mismatch[k]))
    write(folder/'end_state.json',state)
    print('TRANSFER',terminal['rates'],flush=True)


def capture(folder,shot,mode,frames,settings,grain):
    sc=shot.sc
    rd=sc.render
    for n in frames:
        if n<0 or n>shot.count or (n==0 and mode in ('preview','final')):
            raise ValueError(n)
        path=folder/f'{n:04}.png'
        record=path.with_suffix('.json')
        if path.is_file() and record.is_file() and digest(path)==json.loads(record.read_text())['sha256']:
            continue
        start=time.monotonic()
        tracking=shot.update(n)
        if sc.frame_current!=shot.offset+n or sc.frame_subframe!=0:
            raise ValueError(('原画時刻',sc.frame_current,n))
        grain(n+shot.offset)
        if (not rd.use_motion_blur or abs(rd.motion_blur_shutter-.5)>1.e-6 or rd.fps!=30
                or sc.cycles.device!='GPU' or not sc.cycles.use_denoising
                or not sc.cycles.denoising_use_gpu or sc.cycles.denoiser!='OPENIMAGEDENOISE'):
            raise RuntimeError('GPUまたは露光パラメータが変化')
        tmp=folder/'pending.png'
        rd.filepath=str(tmp)
        tmp.unlink(missing_ok=True)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(n)
        with tmp.open('rb') as fd:
            header=fd.read(24)
            fd.seek(-12,2)
            if (fd.read()[4:8]!=b'IEND' or struct.unpack('>II',header[16:24])!=tuple(settings['size'])):
                raise ValueError(tmp)
        tmp.replace(path)
        row=dict(frame=n,sha256=digest(path),seconds=round(time.monotonic()-start,3),
                 hidden=tracking,samples=sc.cycles.samples)
        write(record,row)
        print('FRAME_DONE',row,flush=True)


def main():
    mode,directory,selection,height=sys.argv[sys.argv.index('--')+1:][:4]
    folder=Path(directory)
    folder.mkdir(exist_ok=True,parents=True)
    source=Path(bpy.data.filepath)
    scene=int(source.stem[-2:])
    module=importlib.import_module('shoot%02d'%scene)
    state,base=handoff.read(scene-1)
    environment=module.open_scene(source,mode,selection)
    defaults(environment,mode,height)
    shot=module.Shot(environment,mode,folder,state,base)
    grain=look.optics(shot.sc)
    inputs=[OUT/f'scene{scene-1:02}_720p30_mb_v3/handoff.json',look.SKY,*shot.inputs]
    scripts=['stage.py','render.py','metrics.py','look.py','handoff.py','boundary.py',Path(module.__file__).name,*shot.scripts]
    settings=dict(source=digest(source),scripts={name:digest(HERE/name) for name in scripts},
                  dependencies={str(path.relative_to(HERE.parent)):digest(path) for path in inputs},
                  mode=mode,size=list(dimensions(mode,height)),fps=30,shutter=.5,
                  samples=shot.sc.cycles.samples,profile=shot.profile,source_scene=scene)
    marker=folder/'settings.json'
    if marker.is_file() and json.loads(marker.read_text())!=settings:
        raise ValueError('再開するには撮影条件と原画の版を統一する')
    write(marker,settings)
    report(shot,folder,base)
    frames=(range(1,shot.count+1,2 if mode=='preview' else 1) if selection=='all'
            else list(map(int,selection.split(','))))
    capture(folder,shot,mode,frames,settings,grain)


if __name__=='__main__':
    main()
