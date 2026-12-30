"""草・足・接地影の控えを旧撮影のリグで撮る。呼び出しはV6の機器ロック下に限定。"""
import json
import os
from pathlib import Path
import sys
import time
import tempfile

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure as rig

BASE = rig.BASE
W, H = rig.W, rig.H
ARGS = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
WORK = rig.ROOT/ARGS['take']
NAME = ARGS['name']


def pose_race(sc):
    # カメラを組み直す時点で、草と粒子の時間制御も受け取る。
    sys.path.insert(0,str(BASE/'retake_v6/scene02'))
    import plate, second_unit
    unit = plate.c
    crew = second_unit.store(unit)
    rig.OUT = WORK
    rig.install(NAME)
    from render import metal
    metal(sc)
    restore = []
    def put(g,t):
        for o,r,v in restore:
            if o.hide_render!=r:
                o.hide_render=r
            if o.hide_viewport!=v:
                o.hide_viewport=v
        for data,original,crushed in crew['arrays']:
            data[:] = original if t>=620 else crushed
        crew['fields'].update(sc,int(t))
        pose = unit.camera_trace.sample(sc,t,756,360)
        restore[:] = [(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        unit.hunt.cull(sc,t)
        crew['grain'](g)
        return pose
    return put


def pose_valley(sc):
    sys.path.insert(0,str(BASE/'retake_v4/scene03'))
    import still03
    setup = WORK/'rig'/NAME
    setup.mkdir(exist_ok=True,parents=True)
    if NAME=='dusk':
        take = still03.Take(sc,setup)
        return lambda g,t:take.put(g-1084,'frames')['camera']
    field,grain,_ = still03.mount(sc)
    restore = []
    def put(g,t):
        for o,r,v in restore:
            if o.hide_render!=r:
                o.hide_render=r
            if o.hide_viewport!=v:
                o.hide_viewport=v
        field.update(sc,int(t))
        pose = still03.camera_trace.sample(sc,t,756,360)
        restore[:] = [(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        still03.hunt.cull(sc,t)
        grain(int(t)+360)
        return pose
    return put


def clear(sc):
    # 読み込んだシーン内の旧足跡の体積だけを無効化する。破片と草の変形は残す。
    items = [o for o in sc.objects if o.type=='VOLUME' and o.name.startswith('Footstep ')]
    volumes = {o.data for o in items}
    assert len(volumes)==1 and next(iter(volumes)).name.startswith('Dust • dense')
    material = next(iter(volumes)).materials[0]
    tree = material.node_tree
    fog = next(n for n in tree.nodes if n.type=='PRINCIPLED_VOLUME')
    for key in ('Density','Emission Strength'):
        target = fog.inputs[key]
        assert target.is_linked
        for link in list(target.links):
            tree.links.remove(link)
        target.default_value=0.
    for o in items:
        o.visible_camera=False
        o.visible_shadow=False
    return items


def bounds(items, camera):
    result = []
    view = np.linalg.inv(np.array(camera['camera_world']))
    lens = W*camera['lens_mm']/camera['sensor_mm']
    for o in items:
        if o.hide_render or o.color[3]<=0.00001:
            continue
        mat = np.array(o.matrix_world)
        obj = view@mat
        corners = np.array(o.bound_box)
        assert np.all(np.ptp(corners,axis=0)>1.)
        xyz = corners@obj[:3,:3].T+obj[:3,3]
        depth = -xyz[:,2]
        if max(depth)<.03:
            continue
        if min(depth)<.03:
            rect = [0,0,W,H]
        else:
            uv = [W/2,H/2]+xyz[:,:2]*[lens,-lens]/depth[:,None]
            rect = np.r_[uv.min(axis=0),uv.max(axis=0)].tolist()
        if rect[2]<-64 or rect[3]<-64 or rect[0]>=W+64 or rect[1]>=H+64:
            continue
        result.append(dict(object=o.name,alpha=float(o.color[3]),matrix=mat.tolist(),box=rect))
    return result


def blades(sc,output):
    # 足跡を横切る、評価後の穂・短い草・毛を含めた一番手前の距離。
    from linear import layers
    with tempfile.TemporaryDirectory(dir=WORK) as folder:
        path = Path(folder)/'camera.exr'
        settings = sc.render.image_settings
        settings.media_type = 'MULTI_LAYER_IMAGE'
        settings.file_format = 'OPEN_EXR_MULTILAYER'
        settings.color_depth,settings.exr_codec = '32','NONE'
        bpy.data.images['Render Result'].save_render(str(path),scene=sc)
        settings.media_type,settings.file_format = 'IMAGE','PNG'
        settings.color_depth,settings.color_mode,settings.compression = '8','RGB',15
        channels = layers(path)
        z = next(v for k,v in channels.items() if k.endswith('.Depth.Z'))
        assert z.shape==(H,W)
        distance = np.where((z>0)&(z<100.),z,0.).astype('f2')
        file = output.with_suffix('.npz')
        np.savez_compressed(file,distance=distance)
        return rig.sha(file)


def record(sc,items,put,source,output):
    g,t = source['G'],source['stage']
    start = time.monotonic()
    pose = put(g,t)
    origin = source['camera']
    assert abs(sc.frame_current_final-t)<.0001
    for key in ('camera_world','lens_mm','focus_m','fstop','exposure_ev','shutter_frames'):
        assert np.max(np.abs(np.subtract(pose[key],origin[key])))<.0002,(key,pose[key],origin[key])
    volumes = bounds(items,pose)
    rd,cy = sc.render,sc.cycles
    assert (rd.resolution_x,rd.resolution_y)==(W,H) and rd.use_motion_blur
    assert rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
    assert cy.device=='GPU' and cy.use_denoising
    cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold = 32,8,.031
    rect = [0,0,W,H]
    if volumes and g>=925:
        masks = np.array([item['box'] for item in volumes])
        rect = np.r_[masks[:,:2].min(axis=0),masks[:,2:].max(axis=0)]
        rect += [-100,-100,100,100]
        rect = np.r_[np.floor(rect[:2]/16),np.ceil(rect[2:]/16)]*16
        rect = np.clip(rect,0,[W,H,W,H]).astype(int).tolist()
    rd.use_border = rect!=[0,0,W,H]
    rd.use_crop_to_border = False
    rd.border_min_x,rd.border_max_x=rect[0]/W,rect[2]/W
    rd.border_min_y,rd.border_max_y=1.-rect[3]/H,1.-rect[1]/H
    assert rect[0]<rect[2] and rect[1]<rect[3]
    print('PLATE',g,t,len(volumes),rect,flush=True)
    depth = None
    if not volumes:
        import shutil
        shutil.copyfile(BASE/source['path'],output)
    else:
        sc.view_layers[0].use_pass_z=True
        rd.filepath=str(output)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        depth = blades(sc,output)
    note = dict(G=g,stage=t,camera=source['metadata'],base=source['raw'],bounds=volumes,
                rect=rect,code=ARGS['code'],blend=ARGS['blend'],samples=cy.samples,
                denoising=cy.denoiser,blades=depth,source=rig.sha(output),seconds=time.monotonic()-start)
    output.with_suffix('.json').write_text(json.dumps(note,indent=2,allow_nan=False)+'\n')
    print('CLEAR',g,t,round(note['seconds'],2),flush=True)


def main():
    assert Path(os.environ['MARS_SERIAL_LOCK'])==BASE/'assets/v6_retake_assets/cycles.lock'
    assert ARGS['take'].isalnum() and rig.sha(bpy.data.filepath)==ARGS['blend']
    assert all(v==rig.sha(HERE/k) for k,v in ARGS['code'].items())
    scene = bpy.context.scene
    put = pose_race(scene) if NAME in ('oat','run') else pose_valley(scene)
    items = clear(scene)
    for source in ARGS['rows']:
        record(scene,items,put,source,WORK/f"{source['G']:04}.png")


main()
