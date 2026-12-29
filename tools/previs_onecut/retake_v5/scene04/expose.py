"""支給済みのv4工房原板に俯瞰の新しい実カメラを置く。S4の入口・出口はv4を使う。"""
import os
import sys
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(BASE/'retake_v4/scene04')]
from timing04 import START, OVERHEAD, SKIP, camera_sample, source
import bpy
import numpy as np
import fixed04, camera_trace, projection as pr
from rail04 import curves
from basis04 import read, dump, sha
from camera_path import linear

assert os.environ['MARS_SERIAL_LOCK']==str(BASE/'assets/v5_retake_assets/cycles.lock')


def build(shot,folder):
    sc=shot.sc
    cam=shot.cam.copy()
    cam.data=shot.cam.data.copy()
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.name='Into the blueprint'
    sc.collection.objects.link(cam)
    cam.rotation_mode='QUATERNION'
    for k in range((START-2)*8,(OVERHEAD+3)*8+1):
        t=k/8
        p,q,lens,focus,ap,ev=camera_sample(pr,t)
        if k>(START-2)*8 and q.dot(prev)<0:q.negate()
        prev=q
        cam.location=p
        cam.rotation_quaternion=q
        cam.data.lens=lens
        cam.data.dof.focus_distance=focus
        cam.data.dof.aperture_fstop=ap
        for owner,fields in [(cam,['location','rotation_quaternion']),
                             (cam.data,['lens','dof.focus_distance','dof.aperture_fstop'])]:
            for field in fields:owner.keyframe_insert(data_path=field,frame=t)
    linear(cam)
    linear(cam.data)
    sc.camera=cam
    rows=[camera_trace.sample(sc,i/8,OVERHEAD,0) for i in range((START-1)*8,(OVERHEAD+2)*8+1)]
    positions=np.array([r['position_m'] for r in rows])
    v=np.diff(positions,axis=0)*240
    speed=np.linalg.norm(v,axis=1)
    dot=np.sum(v[1:]*v[:-1],axis=1)
    assert speed.min()>0 and dot.min()>0
    equivalence={}
    for f,k in [(START,START),(OVERHEAD,510),(OVERHEAD+1,511)]:
        row=rows[(f-START+1)*8]
        old=shot.reference[k]
        diffs={key:float(np.max(abs(np.subtract(row[key],old[key]))))
               for key in ('camera_world','lens_mm','focus_m','fstop')}
        assert max(diffs.values())<.00001,(f,diffs)
        equivalence[f]=diffs
    for row in rows:
        row['exposure_ev']=camera_sample(pr,row['frame'])[-1]
    dump(folder/'arc.json',dict(samples=rows,delta=equivalence,min_m_s=float(speed.min()),
         peak_m_s=float(speed.max()),dot_min=float(dot.min()),script=sha(Path(__file__)),
         timing=sha(HERE/'timing04.py')))
    print('VERIFIED blueprint rail',speed.min(),speed.max(),equivalence,flush=True)
    sc.camera=shot.cam
    return cam


def capture(folder,quality,selection):
    sc=bpy.context.scene
    shot=fixed04.Fixed(sc,folder)
    assert shot.preview==(quality=='proxy'),folder
    camera=build(shot,folder)
    exposure,=[fc for fc in curves(sc.animation_data.action) if fc.data_path=='view_settings.exposure']
    identity=sha(folder/'arc.json')
    for part in selection.split(';'):
        group,frames=part.split(':')
        assert group in ('frames','repeat','holdout')
        options=[]
        for token in frames.split(','):
            if '..' in token:
                a,b=map(int,token.split('..'))
                options.extend(range(a,b+1))
            else:
                options.append(int(token))
        for f in options:
            assert START<=f<=OVERHEAD
            path=folder/group/f'{f:04}.png'
            path.parent.mkdir(exist_ok=True)
            record=path.with_suffix('.json')
            if record.is_file():
                row=read(record)
                assert row['sha256']==sha(path) and row['v5_arc']==identity and row['settings']==shot.config
                print('VERIFIED cached',f,flush=True)
                continue
            print('BEGIN_FRAME',group,f,flush=True)
            begin=time.monotonic()
            exposure.mute=False
            sc.animation_data.action.update_tag()
            # 支給の手、鉛筆、定規は演技を含む全期間を元の速度で保持。
            row=shot.put(f)
            k=source(f)
            row['original_camera']=row.pop('camera')
            row['room']=shot.study.update(shot.office,k)
            if group=='holdout':
                for col in shot.study.collections[1:]:fixed04.room.available(shot.office,col,False)
            sc.camera=camera
            exposure.mute=True
            sc.animation_data.action.update_tag()
            ev=camera_sample(pr,f)[-1]
            sc.view_settings.exposure=ev
            shot.office.update()
            snap=camera_trace.sample(sc,f,OVERHEAD,0)
            assert abs(snap['exposure_ev']-ev)<1e-6,(snap['exposure_ev'],ev)
            row.update(v5_arc=identity,assembly_clock=k,actor_clock=f,camera=snap,
                       lights={o.name:o.data.energy for o in shot.office.objects if o.type=='LIGHT'and not o.hide_render})
            rd,cy=sc.render,sc.cycles
            assert rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
            assert cy.device=='GPU' and cy.denoising_use_gpu and cy.denoiser=='OPENIMAGEDENOISE'
            rd.filepath=str(path)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            row.update(sha256=sha(path),seconds=time.monotonic()-begin)
            dump(record,row)
            print('SHOT',group,f,round(row['seconds'],3),flush=True)


if __name__=='__main__':
    i=sys.argv.index('--')+1
    capture(Path(sys.argv[i]),*sys.argv[i+1:i+3])
