"""試写解像度のF0一枚だけを撮影し、Scene 1の試写末尾と同じ時刻を検査。"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))


def shoot_zero():
    from series import bpy,metal,make,rims,relight,settings_valid,fields,look,digest,END
    from prologue import measure
    import json,time
    target=Path(sys.argv[sys.argv.index('--')+1])
    take=target.parent
    cfg=json.loads((take/'settings.json').read_text())
    assert digest(Path(bpy.data.filepath))==cfg['source']
    for k,v in cfg['scripts'].items():assert digest(HERE.parents[1]/k)==v
    sc=bpy.context.scene
    metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=854,480,100
    rd.pixel_aspect_x,rd.pixel_aspect_y=cfg['pixel_aspect']
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.use_persistent_data=False
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    make(sc)
    rims(sc)
    relight.configure(sc,'chosen')
    field=fields.Fields(sc)
    grain=look.optics(sc)
    import hunt
    (target/'keys').mkdir(exist_ok=True)
    path=target/'keys/0000.png'
    assert not path.exists()
    print('BEGIN_FRAME 0',flush=True)
    start=time.monotonic()
    sc.frame_set(0)
    field.update(sc,0)
    hunt.cull(sc,0)
    cy.samples=cfg['samples']
    cy.adaptive_min_samples=cfg['min_samples']
    cy.adaptive_threshold=cfg['threshold']
    grain(360)
    camera=measure(sc,0)
    assert settings_valid(rd,cy) and sc.view_settings.view_transform=='AgX'
    rd.filepath=str(path)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    data=dict(frame=0,camera=camera,settings=digest(take/'settings.json'),sha256=digest(path),
         motion_blur=rd.use_motion_blur,light_tree=cy.use_light_tree,persistent=rd.use_persistent_data,
         oidn_gpu=cy.denoising_use_gpu,samples=cy.samples,seconds=time.monotonic()-start)
    path.with_suffix('.json').write_text(json.dumps(data,default=lambda r:r.item()))
    print('SHOT keys 0',data['seconds'],flush=True)


if __name__=='__main__':
    if '--' in sys.argv:shoot_zero()
    else:
        from run import run
        assert sys.argv[1:]==['preview02','0']
        run('scene02','preview02/zero',Path(__file__).resolve())
