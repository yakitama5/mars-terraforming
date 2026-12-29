"""火星の同一時刻を両方の原板に置く。接点の前後で実際の露光とFCurveを計測。"""
from pathlib import Path
import sys,os,time,json,math
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
V4=BASE/'retake_v4'
OLD=BASE/'assets/v4_retake_assets'
VAULT=BASE/'assets/v5_retake_assets'
assert os.environ['MARS_SERIAL_LOCK']==str(VAULT/'cycles.lock')
out,mode,selection,route=sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+5]
out=Path(out)
s=1 if route=='space' else 2
T=360 if s==1 else 0
sys.path[:0]=[str(V4/f'scene{s:02}'),str(V4),str(HERE)]
import shoot as legacy
import camera_c1 as c1, camera_trace as trace
from timing01 import START,END,CUT
from render import digest as sha
A=START-CUT
B=END
reference=OLD/f'scene{s:02}/final01'


def read(path):
    return json.loads(path.read_text())


def dump(path,data):
    if path.is_file():
        assert read(path)==data,path
        return
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False))
    temp.replace(path)


def setup():
    sc=bpy.context.scene
    legacy.metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=1280,720,100
    rd.pixel_aspect_x=rd.pixel_aspect_y=1
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.use_persistent_data=s==1
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    cfg=read(reference/'settings.json')
    assert sha(Path(bpy.data.filepath))==cfg['source']
    assert sha(legacy.look.SKY)==cfg['sky']
    assert bpy.app.version_string==cfg['blender']=='5.3.1'
    assert cy.device=='GPU' and cy.denoising_use_gpu and cy.use_denoising and cy.denoiser=='OPENIMAGEDENOISE'
    if s==1:
        ship=legacy.retake(sc)
        sc.objects['title'].hide_render=False
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=96,16,.016
    else:
        ship=None
        legacy.make(sc)
        legacy.rims(sc)
        legacy.relight.configure(sc,'chosen')
        assert not cy.use_light_tree and not rd.use_persistent_data and cy.seed==cfg['seed']
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=32,8,.031
    return sc,ship,cfg


def inspect(sc):
    cam=sc.camera
    curves=c1.controls(cam)
    print('STEP',s,list(curves),flush=True)
    points={}
    for name,fc in curves.items():
        entries={}
        for k in fc.keyframe_points:
            x=k.co.x-T
            if (s==1 and (A-2<=x<=A or x==0)) or (s==2 and B<=x<=B+5):
                r=c1.record(k)
                for key in ['co','left','right']:r[key][0]-=T
                entries[str(int(2*x))]=r
        points[name]=entries
    camera=trace.sample(sc,T,T,360-T)
    if s==1 and 'clip_start[0]' not in curves:
        near=camera['clip_m'][0]
        points['clip_start[0]']={str(x*2):dict(co=[x,near],left=[x-.25,near],right=[x+.25,near],interpolation='LINEAR') for x in (A-2,A-1,A,0)}
    take=dict(scene=s,curves=points,camera=camera,original=sha(reference/'settings.json'))
    return take


def main():
    sc,ship,cfg=setup()
    raw=inspect(sc)
    if mode=='handles':
        dump(out/'inputs.json',raw)
        print('VERIFIED',route,sha(out/'inputs.json'),flush=True)
        return
    from dual_rail import install
    files=[out.parent/name/'inputs.json' for name in ('start01','return01')]
    assert read(files[s-1])==raw
    cameras=[read(p) for p in files]
    src={str(p.relative_to(BASE)):sha(p) for p in [Path(__file__),HERE/'dual_rail.py',HERE/'timing01.py',
        V4/'camera_trace.py',V4/'camera_c1.py',V4/'scene02/prologue.py',*files]}
    cfg=dict(old=sha(reference/'settings.json'),scene=s,size=[1280,720],fps=30,shutter=.5,position='CENTER',
             samples=sc.cycles.samples,min_samples=sc.cycles.adaptive_min_samples,
             source=cfg['source'],sky=cfg['sky'],scripts=src,blender=bpy.app.version_string,
             color='AgX',device='Metal M5 Pro',denoiser=sc.cycles.denoiser)
    dump(out/'settings.json',cfg)
    muted=[o for o in sc.objects if o.type in ('MESH','VOLUME','CURVE') and o.name not in ('Mars','title') and not o.hide_viewport]
    if s==2:
        for o in muted:o.hide_viewport=True
    info=install(sc,T,cameras,read(OLD/'scene01/final01/handoff.json')['analytic'])
    if s==2:
        for o in muted:o.hide_viewport=False
    dump(out/'rail.json',info)
    shoot(sc,ship,info)


def shoot(sc,ship,info):
    rd,cy=sc.render,sc.cycles
    wanted=selection.split(';')
    groups=[]
    for item in wanted:
        grp,numbers=item.split(':')
        assert grp in ('frames','control')
        ids=[]
        for n in numbers.split(','):
            lo,hi=(n.split('..') if '..' in n else (n,n))
            ids.extend(range(int(lo),int(hi)+1))
        groups.append((grp,ids))
    if s==1:
        bodies=[sc.objects[k] for k in ('Mars','Mars_atmosphere')]
        parts=[o for o in ship.children_recursive if o.type in ('MESH','LIGHT')]
        sc.frame_set(START)
        points=legacy.metrics.local_points(ship)
    else:
        field=legacy.fields.Fields(sc)
    grain=legacy.look.optics(sc)
    if s==1:aperture=legacy.Aperture(sc)
    identity=sha(out/'rail.json')
    for group,ids in groups:
        (out/group).mkdir(exist_ok=True)
        for f in ids:
            assert (s==1 and START<=f<=CUT) or (s==2 and 0<=f<=END)
            path=out/group/f'{f:04}.png'
            record=path.with_suffix('.json')
            if record.exists():
                row=read(record)
                assert sha(path)==row['sha256'] and row['rail']==identity
                continue
            print('BEGIN_FRAME',group,f,flush=True)
            start=time.monotonic()
            sc.frame_set(f)
            extra={}
            if s==1:
                legacy.visibility(sc,f,bodies)
                sc.objects['title'].hide_render=False
                for part in parts:part.hide_render=group=='control'
            else:
                field.update(sc,f)
                prior=[(o,o.hide_render,o.hide_viewport) for o in sc.objects]
                legacy.hunt.cull(sc,f)
                extra.update(lighting=legacy.relight.state(sc),field_block=field.block,
                             layer_counts=[len(layer[0].data.vertices) for layer in field.layers])
                if f>0:
                    ref=read((OLD/'scene02/final02/frames'/path.name).with_suffix('.json'))
                    assert all(ref[k]==extra[k] for k in extra)
            grain(f+360-T)
            pose=trace.sample(sc,f,T,360-T)
            if s==1:
                rel=np.asarray(sc.camera.matrix_world.inverted()@ship.matrix_world)
                xyz=points @ rel[:3,:3].T+rel[:3,3]
                assert np.all(xyz[:,2]<-.3)
                uv=.5+xyz[:,:2]/xyz[:,2:]*[-pose['lens_mm']/36,pose['lens_mm']/20.25]
                bounds=np.round([uv.min(0),uv.max(0)],6).tolist()
                area=path.with_suffix('.exr')
                result=aperture.integrate(area,bounds)
                result.update(sha256=sha(area),bounds=bounds)
                extra.update(area=result,ship_world=trace.matrix(ship.matrix_world))
            rd.filepath=str(path)
            assert rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            if s==2:
                for o,r,v in prior:
                    if o.hide_render!=r:o.hide_render=r
                    if o.hide_viewport!=v:o.hide_viewport=v
            row=dict(**extra,frame=f,scene=s,group=group,camera=pose,sha256=sha(path),settings=sha(out/'settings.json'),
                     rail=identity,samples=cy.samples,min_samples=cy.adaptive_min_samples,
                     threshold=cy.adaptive_threshold,motion_blur=True,seconds=time.monotonic()-start)
            dump(record,row)
            print('SHOT',group,f,round(row['seconds'],2),flush=True)


if __name__=='__main__':main()
