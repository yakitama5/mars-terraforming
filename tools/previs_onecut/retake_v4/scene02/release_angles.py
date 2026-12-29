"""本線の角度とBの真横に置いた検査カメラ。1/8fの整数インデックスで原画を個別保存。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
if '--'not in sys.argv:
    from run import run
    assert sys.argv[1:] == ['angles06','support']
    run('scene02','angles06',Path(__file__).resolve())
else:
    from shoot import *
    from throw import world
    folder=Path(sys.argv[sys.argv.index('--')+1])
    sc=bpy.context.scene
    metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=1280,720,100
    rd.pixel_aspect_x,rd.pixel_aspect_y=1,1
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    make(sc)
    rims(sc)
    relight.configure(sc,'chosen')
    primary=sc.camera
    arm,staff,_,_=list(grip.actors(sc))[1]
    camera=bpy.data.cameras.new('Running side')
    camera.lens=43.
    camera.clip_start=.035
    camera.dof.use_dof=False
    side=bpy.data.objects.new('Running side',camera)
    sc.collection.objects.link(side)
    side.rotation_mode='QUATERNION'
    side.rotation_quaternion=(-R-U*.046).to_track_quat('-Z','Y')
    grid=fields.Fields(sc)
    grain=look.optics(sc)
    cy.samples=32
    cy.adaptive_min_samples=8
    cy.adaptive_threshold=.031
    # 両者は同じ追走用草株セルを使う。診断用カメラでは画角外だった遠景の草が省かれる。
    moments=(707.5,718.5,720.,722.)
    for f in moments:
        sc.camera=primary
        sc.frame_set(int(f))
        grid.update(sc,int(f))
        sc.frame_set(int(f),subframe=f%1)
        center=world(arm,'Pelvis')
        center.z=-23.06
        at=center+R*4.75+D*.13+U*.219
        for dt in (-.375,0,.375):
            key(side,f+dt,location=at+D*(4.33*dt/30))
        for name,cam in [('primary',primary),('side',side)]:
            sc.camera=cam
            tick=round(f*8)
            path=folder/name/f'{tick:04}.png'
            path.parent.mkdir(exist_ok=True)
            assert not path.exists()
            print('BEGIN_FRAME',tick,flush=True)
            start=time.monotonic()
            sc.frame_set(int(f),subframe=f%1)
            prior=[(o,o.hide_render,o.hide_viewport)for o in sc.objects]
            hunt.cull(sc,f)
            grain(int(f)+360)
            pose=camera_trace.sample(sc,f,END,360)
            rd.filepath=str(path)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            assert abs(sc.frame_current_final-f)<1.e-6,(sc.frame_current_final,f)
            for o,r,v in prior:
                if o.hide_render!=r:o.hide_render=r
                if o.hide_viewport!=v:o.hide_viewport=v
            row=dict(frame=tick,exposure_f=f,sha256=digest(path),samples=cy.samples,min_samples=cy.adaptive_min_samples,
                motion_blur=rd.motion_blur_shutter,seconds=time.monotonic()-start,camera=pose)
            save(path.with_suffix('.json'),row)
            print('SHOT',name,tick,round(row['seconds'],2),flush=True)
