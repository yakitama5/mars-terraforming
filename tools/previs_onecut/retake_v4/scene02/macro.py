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
import camera_trace,fields,look,time
from throw import world
from contact import prune
from mathutils import Quaternion

sc=bpy.context.scene
metal(sc)
folder=Path(sys.argv[sys.argv.index('--')+1])
selection=sys.argv[sys.argv.index('--')+2]
sc.frame_set(694)
rims(sc)
a,s,b,w=list(grip.actors(sc))[1]
rd=sc.render
rd.resolution_x,rd.resolution_y,rd.resolution_percentage=960,540,100
rd.fps=30
rd.use_motion_blur=True
rd.motion_blur_shutter=.5
rd.motion_blur_position='CENTER'
sc.cycles.samples=36
sc.cycles.adaptive_min_samples=8
sc.cycles.adaptive_threshold=.023
rd.use_persistent_data=False
sc.cycles.use_light_tree=False
rd.image_settings.file_format='PNG'
rd.image_settings.color_depth='8'
rd.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.frame_set(694)
objects=set([b,w,*a.children_recursive,*s.children_recursive])
prune(sc,objects)
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE','FONT')and o not in objects:
        o.hide_render=True
rd.use_compositing=False
camera=bpy.data.cameras.new('Inspection')
camera.lens=62.
camera.clip_start=.012
camera.dof.use_dof=False
obj=bpy.data.objects.new('Tracked hand',camera)
sc.collection.objects.link(obj)
sc.camera=obj
obj.rotation_mode='QUATERNION'
for j,axis in enumerate([R*.90-D*.61+U*.31,R*.84+D*.79+U*.18]):
    group=f'angle{j+1}'
    (folder/group).mkdir(exist_ok=True)
    obj.animation_data_clear()
    obj.rotation_quaternion=(-axis).to_track_quat('-Z','Y')
    for f in map(int,selection.split(',')):
        start=time.monotonic()
        for k in range(-3,4):
            t=f+k/8
            sc.frame_set(int(t),subframe=t%1)
            center=world(a,'R_Hand').lerp(world(a,'R_Forearm'),.18)
            key(obj,t,location=center+axis.normalized()*1.55)
        sc.frame_set(f)
        path=folder/group/f'{f:04}.png'
        rd.filepath=str(path)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        row=dict(frame=f,sha256=digest(path),motion_blur=.5,seconds=time.monotonic()-start,
                 camera=[list(v)for v in obj.matrix_world])
        path.with_suffix('.json').write_text(json.dumps(row))
        print('SHOT',group,f,round(row['seconds'],2),flush=True)
