"""F756の前後1/8fだけカメラの実補間を差し替える。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from shoot import *
import camera_c1,continuity
import numpy as np
from final_frames import settings_valid

read=lambda p:json.loads(p.read_text())


def series(sc,take,mode):
    previous=OUT/'final01'
    cfg=read(previous/'settings.json')
    for path,h in cfg['scripts'].items():assert digest(HERE.parents[1]/path)==h,path
    original=read(previous/'handoff.json')
    first=read(HERE/'review.json')['finals'][0]
    assert first['take']=='final01' and first['verdict']=='FAIL'
    assert first['handoff_sha256']==digest(previous/'handoff.json') and first['validation_sha256']==digest(previous/'qa/validation.json')
    assert digest(Path(bpy.data.filepath))==cfg['source'] and digest(look.SKY)==cfg['sky']
    assert bpy.app.version_string==cfg['blender']
    metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=1280,720,100
    rd.pixel_aspect_x,rd.pixel_aspect_y=1,1
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.use_persistent_data=False
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    make(sc)
    rims(sc)
    relight.configure(sc,'chosen')
    assert settings_valid(rd,cy) and cy.seed==cfg['seed']
    print('CHECKED',rd.use_persistent_data,cy.use_light_tree,cy.device,cy.denoiser,cy.denoising_use_gpu,flush=True)
    cam=sc.camera
    f=END
    sc.frame_set(f)
    print('CAMERA',cam.name,cam.parent,cam.rotation_mode,list(camera_c1.controls(cam)),flush=True)
    params=continuity.tangent()
    terminal=original['terminal']
    def values():
        curves=camera_c1.controls(cam)
        return {k:[float(fc.evaluate(t/512))for t in range((f*512)-128,f*512+129)]for k,fc in curves.items()}
    raw=values()
    patch=camera_c1.patch(cam,f,params,terminal)
    print('ACTUAL',patch['post']['delta'],patch['analytic_error'],flush=True)
    current=values()
    for name,prior in raw.items():
        assert current[name][:65]==prior[:65] and current[name][-65:]==prior[-65:]
        assert current[name][128]==prior[128]
    # 同一の時刻に戻した場合と、別データに時刻を移した場合を検査。
    for fc in camera_c1.controls(cam).values():
        if fc.data_path=='clip_start':continue
        for k in fc.keyframe_points:
            if abs(k.co.x-f)<=.125:
                if k.co.x<f:k.handle_right=(k.co.x,k.co.y)
                elif k.co.x>f:k.handle_left=(k.co.x,k.co.y)
                else:k.handle_left=k.handle_right=(k.co.x,k.co.y)
    camera_c1.restore(cam,patch,f)
    assert current==values()
    patch.update(input=raw,output=current,subdivision=512,center_index=128,frames=[t/512 for t in range(f*512-128,f*512+129)],
        module_sha=digest(Path(camera_c1.__file__)),source=digest(Path(__file__)))
    patch["shift"]=camera_c1.verify_shift(cam,patch,terminal)
    print("SHIFT",patch["shift"]["max_eval_error"],flush=True)
    if mode=='check':
        save(take/'test.json',patch)
        return
    ref=read(take/'test.json')
    assert ref['sha256']==patch['sha256'] and ref['output']==patch['output']
    field=fields.Fields(sc)
    grain=look.optics(sc)
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    sc.frame_set(756)
    field.update(sc,756)
    # 照明、時間、対象点・実投影を別の評価で確認する。
    measured=[]
    for t in [754.,755.]+[756+x/128 for x in range(-32,33)]+[757.]:
        a=camera_trace.sample(sc,t,END,360)
        a.update(animal=list(sc.objects['Armature'].matrix_world@sc.objects['Armature'].pose.bones['tripo::Head_1'].head),
                 staff=matrix4(sc.objects['Staff 2'].matrix_world),lights=camera_c1.fingerprint(relight.state(sc)))
        measured.append(a)
    patch['evaluated']=measured
    patch['exposure_ev_range']=[min(a['exposure_ev']for a in measured),max(a['exposure_ev']for a in measured)]
    assert patch['exposure_ev_range']==[terminal['exposure_ev']]*2
    save(qa/'handles.json',patch)
    for n in [754,755,756]:
        group='frames' if n==756 else 'spot'
        folder=take/group
        folder.mkdir(exist_ok=True)
        path=folder/f'{n:04}.png'
        assert not path.exists()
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
        pose=camera_trace.sample(sc,n,END,360)
        before=read(previous/f'frames/{n:04}.json')
        for k,v in pose.items():assert v==before['camera'][k],(n,k)
        cull=[o.name for o,r,v in prior if not r and o.hide_render]
        active=[o.name for o,r,v in prior if not o.hide_render and o.name.startswith(('Cloud ','Basin cloud ','Acacia ','Steppe ','Wool undercoat','Ankle wool'))]
        layers=[len(layer[0].data.vertices)for layer in field.layers]
        lighting=relight.state(sc)
        assert layers==before['layer_counts'] and field.block==before['field_block']
        assert active==before['visible'] and cull==before['culled'] and lighting==before['lighting']
        assert settings_valid(rd,cy) and sc.view_settings.view_transform=='AgX'
        rd.filepath=str(path)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        for o,r,v in prior:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        row=dict(frame=n,persistent=rd.use_persistent_data,light_tree=cy.use_light_tree,oidn_gpu=cy.denoising_use_gpu,
                 lighting=lighting,field_block=field.block,visible=active,culled=cull,layer_counts=layers,
                 sha256=digest(path),samples=cy.samples,min_samples=cy.adaptive_min_samples,threshold=cy.adaptive_threshold,
                 motion_blur=rd.use_motion_blur,seconds=time.monotonic()-start,camera=pose,origin='final02',
                 reference=digest(previous/'settings.json'),handles=digest(qa/'handles.json'))
        save(path.with_suffix('.json'),row)
        print('SHOT',group,n,round(row['seconds'],2),flush=True)


def matrix4(m):return [list(row)for row in m]


if __name__=='__main__':
    q=sys.argv.index('--')
    series(bpy.context.scene,Path(sys.argv[q+1]),sys.argv[q+2])
