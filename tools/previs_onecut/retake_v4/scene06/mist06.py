"""前作の終端カメラを実キーで移し、Fと解析透過Tを別の起動で撮影する。"""
from pathlib import Path
import sys,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base06 import *
import bpy,numpy as np,bridge05,plate05,layer05,look,flux05,camera_trace,camera_c1 as c1
from mathutils import Vector,Quaternion
from materials import Shader
from transfer03 import array_hash
from retime import curves
def footprint(rows,reference):
    inv=np.linalg.inv(reference)
    hits=[]
    for r in rows:
        M=inv@r['camera_world']
        f=r['lens_mm']
        # 全画面に加えピクセルフィルタ2pxと開口の外接正方形までチェック。
        a=.0005*f/r['fstop']
        xx=.5*r['sensor_mm']*(1+4/512)/f
        yy=.5*r['sensor_height_mm']*(1+4/288)/f
        for x in (-xx,xx):
            for z in (-yy,yy):
                end=M@np.r_[np.array([x,z,-1])*r['focus_m'],1.]
                for u in (-a,a):
                    for v in (-a,a):
                        point=M@np.array([u,v,0,1])
                        ray=end-point
                        assert ray[2]<0
                        for depth in (-7.72,-9.76):
                            hit=point+ray*((depth-point[2])/ray[2])
                            hits.append(hit[:2])
    extent=np.max(np.abs(hits),axis=0)
    assert np.all(extent<[15.,11.]),extent
    return dict(extent=extent.tolist(),margin=([15.,11.]-extent).tolist(),rays=len(hits)//2,intersections=len(hits),poses=len(rows))


def extend(sc,folder,h):
    cam,_=bridge05.restore_guard(sc,folder,h)
    ref=read(folder/'guard.json')['rows']
    ps=[np.array(row['position_m'])for row in ref[-2:]]
    q1,q2=[Quaternion(row['rotation_quaternion_wxyz']).normalized()for row in ref[-2:]]
    r=q2@q1.inverted()
    # atan2で微小角を保持。
    v=np.array(r[1:]);u=v/np.linalg.norm(v);angle=2*math.atan2(np.linalg.norm(v),r.w)
    fc=c1.controls(cam)
    controls=[fc[f'location[{i}]']for i in range(3)]+[fc[f'rotation_quaternion[{i}]']for i in range(4)]
    for i in range(1,123):
        t=16+i/8
        pos=ps[1]+i*(ps[1]-ps[0])
        rot=Quaternion(Vector(u),angle*i)@q2
        for curve,x in zip(controls,[*pos,*rot]):
            p=curve.keyframe_points.insert(t,x,options={'FAST'})
            p.interpolation='LINEAR'
    for curve in controls:curve.update()
    cam.animation_data.action.update_tag()
    patch=read(LAST5/'qa/handles.json')
    verify=c1.measured({k:v for k,v in fc.items()if k in patch['post']['channels']},0.,.125,30,patch['terminal'])
    assert verify['rates']==h['actual_one_sided']and not any(verify['delta'].values())
    rows=[]
    for i in range(-128,251):
        row=camera_trace.sample(sc,i/8,0,G0)
        if i<=128:
            assert row==ref[i+128],(i,[k for k in row if row[k]!=ref[i+128][k]])
        rows.append(row)
    stats=camera_trace.measure(rows,0)
    v=np.array([r['velocity_world_m_s']for r in stats['samples']])
    assert np.min(np.linalg.norm(v,axis=1))>.87
    coverage=footprint(rows,h['smoke']['front']['reference'])
    seal(folder/'drift.json',dict(rows=rows,signature=verify['rates'],edge=stats,coverage=coverage))
    print('VERIFIED drift',len(rows),coverage,flush=True)
    return cam
def analytic(sc,holder):
    layer=sc.view_layers[0]
    for label in ('Screen','Smoke'):layer.lightgroups.add(name=label)
    sc.world.lightgroup='Screen'
    for o in sc.objects:
        if o.type in ('VOLUME','MESH','CURVE','LIGHT','CURVES','FONT'):o.lightgroup='Smoke'
    layer.update()
    far=sc.objects['Far extinction']
    far.visible_camera=False
    s=Shader(sc.world.node_tree)
    normal=list(far.matrix_world.to_quaternion()@Vector((0.,0.,1.)))
    direction=s.node('NewGeometry').outputs['Incoming']
    angle=s.calc('MAXIMUM',.001,s.calc('ABSOLUTE',s.vec('DOT_PRODUCT',direction,normal)))
    depth=s.value('Ray optical depth',0.)
    length=s.calc('DIVIDE',s.mul(depth,-2.04),angle)
    color=s.node('CombineXYZ',*[s.calc('EXPONENT',s.mul(length,1.-k))for k in (.095,.073,.067)])
    bg=next(n for n in s.tree.nodes if n.type=='BACKGROUND')
    s.out(bg,'Color',color.outputs[0])
    return depth
def signal(sc,holder,t,transfer):
    cam=camera_trace.sample(sc,t,0,G0)
    effects=bridge05.step(sc,holder,t)
    field,film=bridge05.grain(t,sc.render.resolution_x,sc.render.resolution_y)
    sensor=next(n.image for n in sc.compositing_node_group.nodes if n.type=='IMAGE' and n.image.name.startswith('Lens response'))
    rgba=np.ones((*field.shape,4),'f')
    rgba[:,:,:3]=field[:,:,None]
    sensor.pixels.foreach_set(rgba.ravel())
    sensor.update()
    sc.view_layers[0].update()
    film['hash']=array_hash(rgba)
    objs={}
    for o in sorted(holder.ash.root.children_recursive,key=lambda o:o.name):
        if o.hide_render:continue
        node=o.evaluated_get(sc.view_layers[0].depsgraph)
        item=objs[o.name]=dict(world=mat(node.matrix_world),matrix=array_hash(np.array(node.matrix_world)))
        if o.type=='VOLUME':item['file']=Path(o.data.filepath).name
        if o.type=='LIGHT':item['power']=node.data.energy
        if o.type=='MESH'and o.data.shape_keys:
            xyz=np.empty(len(o.data.vertices)*3,'f');item['sha']=[]
            for key in o.data.shape_keys.key_blocks:
                key.data.foreach_get('co',xyz.ravel());item['sha'].append(array_hash(xyz))
    if t<=16:
        prior=transfer[t]
        assert effects==prior['state'] and {k:v['matrix']for k,v in objs.items()}==prior['components']
        for obj in read(LAST5.parent/f'layer01/survey_b/{263+t:04}.json')['state']['components']:
            if obj['visible']:
                for key in ('file','power','sha'):
                    if key in obj:assert objs[obj['name']][key]==obj[key],(key,obj['name'],t)
        if field.shape==(720,1280):assert film['hash']==prior['hash']
    return dict(t=t,n=360+t,G=G0+t,camera=cam,film=film,front=effects,objects=objs,ghost=array_hash(holder.ash.glass.pixels))
def run(folder,kind,spec):
    h,_=check()
    sc=plate05.empty('Smoke transfer',1280,720)
    cam=extend(sc,folder,h)
    preview=folder.name.startswith('proxy')
    if preview:
        sc.render.resolution_x,sc.render.resolution_y=854,480
        sc.render.pixel_aspect_x,sc.render.pixel_aspect_y=1.,1281/1280
    look.optics(sc)
    direct=layer05.vault(sc)
    holder=bridge05.front(sc,h)
    cy=sc.cycles
    cy.texture_limit_render='8192'
    cy.sample_clamp_direct=13.;cy.sample_clamp_indirect=6.
    cy.samples=14 if preview else 32;cy.adaptive_min_samples=6 if preview else 8
    cy.use_adaptive_sampling=kind!='screen'
    cy.adaptive_threshold=.055 if preview else .031
    if kind=='screen':
        if preview:cy.samples=16
        direct.default_value=1.
        depth=analytic(sc,holder)
    assert cy.device=='GPU' and cy.use_denoising and cy.denoising_use_gpu and cy.denoiser=='OPENIMAGEDENOISE'
    assert cy.use_light_tree and not sc.render.use_persistent_data and sc.render.use_motion_blur
    cfg=dict(blender=bpy.app.version_string,kind=kind,size=[sc.render.resolution_x,sc.render.resolution_y],
         pixel=[sc.render.pixel_aspect_x,sc.render.pixel_aspect_y],volume=[cy.volume_bounces,cy.volume_step_rate,cy.volume_max_steps],
         bounces=[cy.max_bounces,cy.diffuse_bounces,cy.glossy_bounces],samples=cy.samples,minimum=cy.adaptive_min_samples,seed=cy.seed,
         animated=cy.use_animated_seed,clamp=[cy.sample_clamp_direct,cy.sample_clamp_indirect],tree=cy.use_light_tree,adaptive=cy.use_adaptive_sampling,
         threshold=cy.adaptive_threshold,gpu=cy.device,driver=cy.denoiser,oidn_gpu=cy.denoising_use_gpu,view=sc.view_settings.view_transform,look=sc.view_settings.look,
         inputs=sha(HOME/'input.json'),guard=sha(folder/'drift.json'),hardware=sha(LAST5/'handoff.json'),
         sources=signature(Path(__file__),SRC6/'base06.py',*[SRC6.parent/'scene05'/p for p in ['bridge05.py','layer05.py','plate05.py','flux05.py','smoke05.py']]))
    assert cfg['blender']=='5.3.1' and cfg['volume']==h['smoke']['volume']and cfg['bounces']==h['smoke']['bounces']
    identity=seal(folder/f'{kind}.json',cfg)
    transfer={r['t']:r for r in read(LAST5/'proof/transfer.json')['rows']}
    from shoot05 import sequence
    for group,t in sequence(spec):
        assert 0<=t<=29
        path=folder/group/f'{t:04}.png'
        path.parent.mkdir(exist_ok=True)
        if path.with_suffix('.json').exists():
            rec=read(path.with_suffix('.json'))
            assert sha(path)==rec['sha256'] and rec['identity']==identity and sha(path.with_suffix('.npz'))==rec['linear']['npz']
            print('VERIFIED RESUME',group,t,flush=True);continue
        print('BEGIN_FRAME',group,t,flush=True)
        start=time.monotonic()
        state=signal(sc,holder,t,transfer)
        if kind=='screen':
            sc.objects['Far extinction'].visible_camera=False
            depth.default_value=state['front']['actual_depth']
            sc.view_layers[0].update()
            assert sc.world.lightgroup=='Screen'and not sc.objects['Far extinction'].visible_camera
        if kind=='measure':
            dump(path.with_suffix('.check'),state)
            print('STEP measure',t,flush=True);continue
        sc.render.filepath=str(path)
        assert 'FINISHED'in bpy.ops.render.render(write_still=True,scene=sc.name)
        outputs=(flux05.extract if kind=='screen'else plate05.archive)(sc,path)
        if kind=='front':
            ghost=holder.ash.glass.pixels
            np.save(path.with_suffix('.npy'),ghost)
            assert state['ghost']==array_hash(np.load(path.with_suffix('.npy')))
            outputs['ghost_file']=sha(path.with_suffix('.npy'))
        dt=time.monotonic()-start
        dump(path.with_suffix('.json'),dict(frame=t,group=group,state=state,identity=identity,linear=outputs,seconds=dt,sha256=sha(path),samples=cy.samples))
        print('SHOT',group,t,round(dt,3),flush=True)
if __name__=='__main__':
    root,args=start()
    run(root,*args)
