"""目標原画の撮影。全物体は元の速度で露光する。"""
import sys
from pathlib import Path
import json
import math
import time
import bpy
from mathutils import Matrix
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V3 = HERE.parents[1]/'v3'
sys.path[:0] = [str(HERE), str(V3), str(V3.parent)]
sys.path.insert(0,str(HERE.parent))
from shot_path import *
from render import digest, metal
import camera_trace,fields,look,relight
def main(folder,probe=None):
    sc = bpy.context.scene
    metal(sc)
    rd, cy = sc.render, sc.cycles
    preview = folder.name.startswith('preview')
    sequence = preview or folder.name.startswith('final')
    rd.fps, rd.fps_base = 30, 1
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = 1280,720,100
    if preview:
        rd.resolution_x, rd.resolution_y = 854,480
        rd.pixel_aspect_x, rd.pixel_aspect_y = 1,854*9/(480*16)
    rd.use_motion_blur, rd.motion_blur_shutter, rd.motion_blur_position = True,.5,'CENTER'
    rd.use_persistent_data = True
    rd.image_settings.file_format = 'PNG'
    rd.image_settings.color_mode, rd.image_settings.color_depth = 'RGB','8'
    rd.image_settings.compression = 15
    sc.view_settings.view_transform = 'AgX'
    make(sc)
    rims(sc)
    if probe:probe.setup(sc)
    else:relight.configure(sc,"chosen")
    selection=sys.argv[sys.argv.index('--')+2]
    assert not sequence
    frames=[int(n)for n in selection.split(',') if n.isdigit()]
    field=fields.Fields(sc)
    grain=look.optics(sc)
    inputs=dict(source=digest(Path(bpy.data.filepath)),sky=digest(look.SKY))
    scripts=[*(HERE/name for name in ('relight.py','shot_path.py','stage.py','throw.py','openhand.py','forearm.py','stitch.py','footclock.py','animal.py','build.py','rig.py','runners.py','donor.py','mammoth.py','shoot.py','run.py')),V3/'hunt.py',V3/'fields.py',V3/'render.py',V3/'look.py']
    scripts.extend(V3/(name+'.py')for name in ('flight','grip','grip_skin','column','column_math','column_check','resistance','load_transfer','groom','leather','stride','run_cycle','wrist_seam','carry','huntqa','retime'))
    scripts.extend([V3.parent/'v4/s02_terrain.py',V3.parent/'v4/s02_performers.py',HERE.parent/'camera_trace.py'])
    inputs.update(original=digest(V3.parent/'assets/v2_gallery_models/_pipeline_runs/scene02/colab_bundle/scene02.blend'),
                  donor=digest(REF/'african-elephant-bull-rigged-animated.glb'),motion=digest(REF/'run.npz'),
                  entry=digest(OUT.parent/'scene01/final01/handoff.json'))
    config = dict(**inputs, scripts={str(p.relative_to(V3.parent)):digest(p) for p in scripts},
                  pixel_aspect=[rd.pixel_aspect_x,rd.pixel_aspect_y],size=[rd.resolution_x,rd.resolution_y], fps=30, shutter=.5, position='CENTER',
                  light_tree=cy.use_light_tree,persistent=rd.use_persistent_data,seed=cy.seed,
                  color='AgX', device='Metal M5 Pro', denoiser=cy.denoiser, blender=bpy.app.version_string)
    marker = folder/'settings.json'
    if marker.exists() and json.loads(marker.read_text()) != config:
        raise RuntimeError('入力が変化。別テイクを使用')
    marker.write_text(json.dumps(config, indent=2))
    group='keys'
    (folder/group).mkdir(exist_ok=True)
    for index,n in enumerate(frames):
        if probe:
            group=f"take{index:02}"
            (folder/group).mkdir(exist_ok=False)
        path=folder/group/f'{n:04}.png'
        record=path.with_suffix('.json')
        if path.exists() and record.exists() and digest(path)==json.loads(record.read_text())['sha256']:continue
        print('BEGIN_FRAME',n,flush=True)
        start=time.monotonic()
        sc.frame_set(n)
        field.update(sc,n)
        prior=[(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        hunt.cull(sc,n)
        cy.samples=32
        cy.adaptive_min_samples=8
        cy.adaptive_threshold=.031
        grain(n+360)
        assert rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
        pose=camera_trace.sample(sc,n,END,360)
        lighting=relight.state(sc)
        rd.filepath=str(path)
        if probe:probe.before(sc,path)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        if probe:probe.after(sc,path)
        for o,r,v in prior:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        row=dict(frame=n,lighting=lighting,field_block=field.block,layer_counts=[len(layer[0].data.vertices) for layer in field.layers],
                 sha256=digest(path),samples=cy.samples,min_samples=cy.adaptive_min_samples,threshold=cy.adaptive_threshold,motion_blur=rd.use_motion_blur,seconds=time.monotonic()-start,camera=pose)
        record.write_text(json.dumps(row))
        print('SHOT',group,n,round(row['seconds'],2),flush=True)


if __name__=='__main__':main(Path(sys.argv[sys.argv.index('--')+1]))
