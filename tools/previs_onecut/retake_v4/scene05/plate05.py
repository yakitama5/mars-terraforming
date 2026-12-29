"""境界の測光用。時計を動かしても舞台・光・カメラが固定された単独の変位地表。"""
from pathlib import Path
import sys,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base05 import *
import bpy,numpy as np
from mathutils import Vector,Quaternion
from render import metal
import camera_trace,regolith,mare,moon_path,look
from transfer03 import array_hash

def empty(name,w,h):
    sc=bpy.data.scenes.new(name)
    bpy.context.window.scene=sc
    metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1.
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=w,h,100
    rd.pixel_aspect_x=rd.pixel_aspect_y=1
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.use_persistent_data=False
    ims=rd.image_settings
    ims.file_format='PNG'
    ims.color_depth,ims.color_mode,ims.compression='8','RGB',15
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    cy.samples=32
    cy.use_light_tree=True
    cy.use_adaptive_sampling=False
    cy.max_bounces=10
    cy.diffuse_bounces=2
    cy.glossy_bounces=3
    cy.volume_bounces=8
    cy.transmission_bounces=4
    cy.transparent_max_bounces=8
    cy.sample_clamp_direct=0.
    cy.sample_clamp_indirect=6.
    cy.volume_biased=True
    cy.volume_step_rate=.35
    cy.volume_max_steps=88
    cy.seed=0
    cy.use_animated_seed=False
    sc.view_layers[0].cycles.denoising_store_passes=True
    data=bpy.data.cameras.new('Fixed sensor')
    obj=bpy.data.objects.new(name+' optical axis',data)
    sc.collection.objects.link(obj)
    obj.rotation_mode='QUATERNION'
    data.sensor_width=36.
    data.sensor_fit='HORIZONTAL'
    data.clip_start=.035
    data.clip_end=350000.
    data.dof.use_dof=True
    sc.camera=obj
    return sc
def archive(sc,path):
    # 非圧縮・線形のNoisy Imageを使う。GPU OIDN出力も保存し、差分前のデノイズは避ける。
    ims=sc.render.image_settings
    ims.media_type='MULTI_LAYER_IMAGE'
    ims.file_format='OPEN_EXR_MULTILAYER'
    ims.color_depth='32'
    ims.exr_codec='NONE'
    exr=path.with_suffix('.exr')
    bpy.data.images['Render Result'].save_render(str(exr),scene=sc)
    ims.media_type='IMAGE'
    ims.file_format='PNG'
    ims.color_depth,ims.color_mode,ims.compression='8','RGB',15
    sys.path.insert(0,str(SRC.parent/'scene02'))
    from linear import layers
    parts=layers(exr)
    prefix=sc.view_layers[0].name+'.'
    print('STEP linear parts',list(parts),flush=True)
    raw={}
    for name,kind in [('F','Noisy Image'),('combined','Combined')]:
        channels=[parts[prefix+kind+'.'+k]for k in 'RGB']
        channels.append(parts.get(prefix+kind+'.A',parts[prefix+'Combined.A']))
        raw[name]=np.stack(channels,axis=-1)
        assert np.all(np.isfinite(raw[name]))
    np.savez(path.with_suffix('.npz'),**raw)
    hashes=dict(parts=list(parts),npz=sha(path.with_suffix('.npz')),source=sha(exr))
    # 元の32bit浮動小数値はNPZへ無圧縮で保存済み。巨大な中間EXRは重複させない。
    with np.load(path.with_suffix('.npz'))as data:
        assert all(np.array_equal(data[k],v)for k,v in raw.items())
    del parts
    exr.unlink()
    return hashes
def capture(sc,folder,group,f,state):
    p=folder/group/f'{f:04}.png'
    p.parent.mkdir(exist_ok=True)
    if p.exists() and p.with_suffix('.json').exists():
        rec=read(p.with_suffix('.json'))
        assert rec['sha256']==sha(p) and rec['linear']['npz']==sha(p.with_suffix('.npz'))
        assert json.loads(json.dumps(state))==rec['state']
        return
    start=time.monotonic()
    print('BEGIN_FRAME',group,f,flush=True)
    sc.render.filepath=str(p)
    assert sc.cycles.device=='GPU' and sc.cycles.use_denoising and sc.cycles.denoising_use_gpu
    assert not sc.cycles.use_adaptive_sampling and sc.cycles.sample_clamp_direct==0
    assert 'FINISHED'in bpy.ops.render.render(write_still=True,scene=sc.name)
    linear=archive(sc,p)
    dt=time.monotonic()-start
    dump(p.with_suffix('.json'),dict(frame=f,state=state,linear=linear,group=group,sha256=sha(p),seconds=dt,samples=sc.cycles.samples,
        metal=True,oidn=True,seed=sc.cycles.seed,view=sc.view_settings.view_transform,look=sc.view_settings.look,
        shutter=sc.render.motion_blur_shutter,position=sc.render.motion_blur_position,fps=sc.render.fps,
        sources={str(x.relative_to(BASE)):sha(x)for x in [Path(__file__),SRC/'base05.py',SRC/'launch05.py',V3/'render.py',SRC.parent/'scene02/linear.py']}))
    print('SHOT',group,f,round(dt,3),flush=True)

def fixed(sc):
    cam=sc.camera
    p,q,lens,focus,stop,ev=moon_path.track(105)
    s=moon_path.SCALE
    cam.location=p*s
    cam.rotation_quaternion=q
    cam.data.lens=lens
    cam.data.dof.focus_distance=focus*s
    cam.data.dof.aperture_fstop=stop/s
    sc.view_settings.exposure=ev
    root=regolith.attach(sc,None,None,'Surface reference')
    root.scale=(s,)*3
    sun=regolith.attach(sc,None,bpy.data.lights.new('Low lunar sun','SUN'),'Low lunar sun')
    sun.data.energy=7.247
    sun.data.angle=math.radians(.53)
    sun.data.color=(1.,.988,.966)
    sun.rotation_mode='QUATERNION'
    sun.rotation_quaternion=Vector(moon_path.SUN).to_track_quat('-Z','Y')
    sc.world=bpy.data.worlds.new('Vacuum')
    sc.world.color=(0,0,0)
    return root,sun
def run(folder):
    sc=empty('Lunar photometry',1280,720)
    root,sun=fixed(sc)
    print('STEP reference displaced ground',flush=True)
    field=mare.Field()
    tiles=regolith.terrain(sc,root,field)
    for o in tiles:
        if o.data.shape_keys:
            o.data.shape_keys.animation_data_clear()
            o.data.shape_keys.key_blocks[1].value=0
    xy=np.array([[0,0],[.04,.05],[-.08,-.13],[.081,.12],[-.07,.04]])
    points=np.c_[xy,field.sample(*xy.T)]*moon_path.SCALE
    assert not sc.camera.parent and not sc.camera.constraints and not sc.camera.animation_data and not sc.camera.data.animation_data
    matches={}
    for j in range(-130,131):
        t=j/8
        row=camera_trace.sample(sc,t,0,G5+END)
        eye=np.array(row['camera_world'])
        inv=np.linalg.inv(eye)
        p=points@inv[:3,:3].T+inv[:3,3]
        pixels=p[:,:2]*[-1.,1.]*(1280/36*row['lens_mm'])/p[:,2:]+[640,360]
        proof={k:row[k]for k in ('position_m','camera_world','projection','lens_mm','focus_m','fstop','exposure_ev','clip_m','fov_x_rad','fov_y_rad')}
        proof.update(pixels=pixels.tolist(),surface=[list(a)for a in root.matrix_world],sun=[list(a)for a in sun.matrix_world])
        if j==-130:master=proof
        assert proof==master
        matches[str(t)]=row['global_time_s']
    camera=camera_trace.sample(sc,0,0,G5+END)
    proof=dict(camera=camera,matches=matches,points=points.tolist(),fixed=master,max_mm=0.,max_px=0.,scale=moon_path.SCALE,
        origin=list(root.location),rotation=list(root.matrix_world.to_quaternion()),terrain=array_hash(field.z),tiles=len(tiles),
        power=sun.data.energy,angle=sun.data.angle,color=list(sun.data.color),direction=moon_path.SUN,exposure_ratio=2**(-.55+.84),
        inputs={str(p.relative_to(BASE)):sha(p)for p in [V3/f'{name}.py'for name in ('regolith','mare','highlands','moon_path','materials')]})
    dump(folder/'lunar.json',proof)
    capture(sc,folder,'lunar',0,proof)
if __name__=='__main__':run(Path(sys.argv[sys.argv.index('--')+1]))
