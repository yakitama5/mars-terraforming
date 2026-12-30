"""同じ面の中央と両端でZを測り、積分する光線の長さの単位を検査する。"""
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parents[2]
WORK = BASE/'assets/v8_retake_assets/landscape/tests'
sys.path.insert(0,str(BASE/'retake_v4/scene02'))
from linear import layers


def main():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 2
    sc.cycles.use_denoising = False
    sc.view_layers[0].use_pass_z = True
    cam = sc.camera
    cam.location = (0.,0.,8.)
    cam.rotation_euler = (0.,0.,0.)
    cam.data.lens = 20.
    cam.data.dof.use_dof = False
    for obj in sc.objects:
        if obj.type=='MESH':
            obj.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=24,location=(0.,0.,0.))
    rd = sc.render
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage = 128,72,100
    settings = rd.image_settings
    settings.media_type = 'MULTI_LAYER_IMAGE'
    settings.file_format = 'OPEN_EXR_MULTILAYER'
    settings.color_depth,settings.exr_codec = '32','NONE'
    WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK) as folder:
        path = Path(folder)/'plane.exr'
        rd.filepath = str(path)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        z = next(v for k,v in layers(path).items() if k.endswith('.Depth.Z'))
        print('Z',float(z.min()),float(z.max()),float(z[36,64]),float(z[12,4]),flush=True)
        assert np.max(np.abs(z-8.))<.0001


main()
