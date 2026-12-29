"""v4の原板にレンズと踏圧を適用し、原板時計で演技を撮る。"""
import sys
from pathlib import Path
import json
import subprocess
import time
import shutil

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'retake_v4/scene02'
sys.path[:0]=[str(HERE),str(OLD)]
import shoot
import bpy
import shot_path
import camera_trace, camera_c1, fields, look, relight, hunt
from render import digest, metal
import lens, footing
from timing import END, source, reuse, output, GATE

V4=ROOT/'assets/v4_retake_assets/scene02/final02'


def read(path):
    return json.loads(path.read_text())


def write(path,data):
    tmp=path.with_suffix('.pending')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,default=lambda x:x.item()))
    tmp.replace(path)


def capture(sc,folder,selection,mode):
    preview=mode=='preview'
    rd,cy=sc.render,sc.cycles
    metal(sc)
    rd.fps,rd.fps_base=30,1
    rd.resolution_percentage=100
    rd.resolution_x,rd.resolution_y=(854,480) if preview else (1280,720)
    rd.pixel_aspect_x,rd.pixel_aspect_y=1,854*9/(480*16) if preview else 1
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    shot_path.PathCurve=lens.Lens
    shot_path.make(sc)
    shot_path.rims(sc)
    relight.configure(sc,'chosen')
    handoff=read(V4/'handoff.json')
    camera_c1.restore(sc.camera,handoff['handles'],756)
    field=fields.Fields(sc)
    grain=look.optics(sc)
    lens.seed(sc)
    qa,saved=footing.prepare(sc,field)
    write(folder/'foot.json',qa)
    terminal=camera_trace.sample(sc,756,756,360)
    for key in ('camera_world','lens_mm','focus_m','fstop'):
        assert terminal[key]==read(V4/'frames/0756.json')['camera'][key],key
    write(folder/'terminal.json',dict(camera=terminal,actual=handoff['actual'],handles=handoff['handles']))
    import trajectory
    write(folder/'trajectory.json',trajectory.inspect(sc,handoff,terminal))
    if selection=='probe':
        import geometry04
        geometry04.inspect(sc,folder)
        return
    frames=folder/'frames'
    frames.mkdir(exist_ok=True)
    cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=(12,4,.065) if preview else (32,8,.031)
    settings=dict(blender=bpy.app.version_string,source=digest(Path(bpy.data.filepath)),
                  scripts={p.name:digest(p) for p in HERE.glob('*.py') if p.name in ('capture.py','footing.py','lens.py','timing.py','contact_mesh.py','trajectory.py')},
                  samples=cy.samples,preview=preview,shutter=.5,fps=30,denoiser=cy.denoiser,
                  device=cy.device,oidn_gpu=cy.denoising_use_gpu,light_tree=cy.use_light_tree)
    cfg=folder/'settings.json'
    if cfg.exists():assert read(cfg)==settings,'設定が変化。別テイクを使用'
    write(cfg,settings)
    for name,sha in settings['scripts'].items():
        snapshot=folder/name
        if not snapshot.exists():shutil.copyfile(HERE/name,snapshot)
        assert digest(snapshot)==sha
    write(folder/'mapping.json',[dict(frame=f,source=source(f),reuse=reuse(f)) for f in range(1,END+1)])
    if selection=='gate':seq=[output(k) for k in GATE]
    elif selection=='all':seq=range(1,END+1)
    elif '-' in selection:
        a,b=map(int,selection.split('-'))
        seq=range(a,b+1)
    else:seq=list(map(int,selection.split(',')))
    print('READY',folder,flush=True)
    corrected=[data.copy() for data,_ in saved]
    for n in seq:
        assert 1<=n<=END
        f=source(n)
        path=frames/f'{n:04}.png'
        meta=path.with_suffix('.json')
        if meta.exists():
            assert digest(path)==read(meta)['sha256']
            print('CACHE',n,flush=True)
            continue
        if reuse(n):
            src=V4/f'frames/{int(f):04}.png'
            assert digest(src)==read(src.with_suffix('.json'))['sha256']
            if preview:
                subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(src),'-vf',
                                'scale=854:480:flags=lanczos,setsar=1','-frames:v','1',str(path)],check=True)
            else:
                shutil.copyfile(src,path)
            write(meta,dict(frame=n,source=f,sha256=digest(path),origin=str(src),seconds=0))
            print('REUSE',n,flush=True)
            continue
        print('BEGIN_FRAME',n,f,flush=True)
        start=time.monotonic()
        for (data,original),new in zip(saved,corrected):
            data[:]=original if f>=620 else new
        field.update(sc,int(f))
        pose=camera_trace.sample(sc,f,756,360)
        prior=[(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        hunt.cull(sc,f)
        grain(n+360)
        rd.filepath=str(path)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        for o,r,v in prior:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        row=dict(frame=n,source=f,camera=pose,sha256=digest(path),seconds=time.monotonic()-start,
                 origin='scene02',settings=digest(cfg),actual_frame=sc.frame_current_final)
        assert abs(row['actual_frame']-f)<.0001
        write(meta,row)
        print('SHOT',n,row['seconds'],row['actual_frame'],flush=True)


if __name__=='__main__':
    folder,selection,mode=sys.argv[sys.argv.index('--')+1:][:3]
    capture(bpy.context.scene,Path(folder),selection,mode)
