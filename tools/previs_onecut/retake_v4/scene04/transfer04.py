"""承認原画の時計K636をガード付きの時計0へ転写し、同じ全景を再撮影。"""
import sys,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bridge04 import *
def optics(shot):
    sc=shot.sc
    nodes=sc.compositing_node_group.nodes
    image=next(n.image for n in nodes if n.bl_idname=='CompositorNodeImage'and n.image.name.startswith('Lens response'))
    rgba=np.empty(len(image.pixels),'f')
    image.pixels.foreach_get(rgba)
    return dict(grain=array_hash(rgba),glare=shot.bridge.glare.inputs['Strength'].default_value,
          look=sc.view_settings.look,view=sc.view_settings.view_transform,
          night=shot.office.use,day=shot.dawn.use,world=shot.dawn.world_override.name)
def marks(shot):
    c=shot.cape
    return dict(actions={o.name:start for o,start in shot.build.when.items()},sockets=c.sockets,
         day=c.coast.name,hero=c.hero.name,root=c.root.name,frames=[o.name for o in shot.build.frames],
         lights={o.name:dict(energy=o.data.energy,color=list(o.data.color),angle=o.data.angle,type=o.data.type)
                 for o in c.coast.objects if o.type=='LIGHT'},sky=c.sky.name,
         sky_angles=[n.inputs['Angle'].default_value for n in c.sky.node_tree.nodes if n.bl_idname=='ShaderNodeVectorRotate'],
         closure=list(erection.CLOSURES),stations=erection.STATIONS,
         inputs={str(x.relative_to(BASE)):sha(x)for x in c.inputs},
         objects={o.name:dict(parent=o.parent.name if o.parent else None,type=o.type,
             inverse=np.asarray(o.matrix_parent_inverse).tolist(),data=o.data.name if o.data else '',
             hide_baked=o.hide_render,material_slots=[m.material.name if m.material else ''for m in o.material_slots])for o in hardware(shot)})
def weld(shot,dg):
    data={}
    for o in shot.cape.panels:
        entries=[]
        for slot in o.material_slots:
            nt=slot.material.node_tree
            fc,=[fc for fc in curves(nt.animation_data.action)if 'default_value' in fc.data_path]
            actual=fc.evaluate(shot.sc.frame_current_final)
            control=next(n for n in nt.nodes if n.label=='Joint height')
            entries.append(dict(slot=slot.name,axis_z_m=actual,active=not o.hide_render,
                    socket=control.outputs[0].default_value))
        data[o.name]=entries
    return data
def measure(shot,folder,shift):
    sc=shot.sc
    rig=hardware(shot)
    names=[o.name for o in rig]
    src=read(CACHE/'still01c/launch_guard.json')['rows']
    fields=('basis','local','world')
    arrays={key:np.empty((257,len(rig),4,4),'f')for key in fields}
    arrays['visible']=np.empty((257,len(rig)),bool)
    rows=[]
    for i in range(257):
        f=(i-128)/8
        K=N+f
        n=f if shift else K
        if i%8==0:
            tick=int(K)
            if not shift:
                p=shot.put(tick)
                state,channel=p['launch'],p['channel']
            else:
                # 旧時計の負側ガードは室内を露光せず、射場側の行列と空、マスクを照合。
                if tick>=634:state,channel=set_time(shot,int(f))
                else:
                    shot.office.use=True
                    shot.dawn.use=True
                    shot.exposure.change(tick)
                    state=shot.build.update(shot.office,shot.dawn,tick)
                    channel=shot.cape.channel.update(tick)
                    shot.bridge.grain(G0+tick)
            # レンダー除外中も行列を測定。依存グラフの表示評価を止めると休眠中の直前値が残る。
            # 可視判定はhide_renderを維持し、撮影直前にはset_timeで両方のフラグを復元。
            for obj in rig:
                if obj.hide_viewport:obj.hide_viewport=False
        pose=camera_trace.sample(sc,n,0 if shift else N,GLOBAL if shift else G0)
        for k in ('camera_world','projection','global_time_s','focus_m','fstop','shift','clip_m','lens_mm',
                  'fov_x_rad','fov_y_rad','shutter_frames','shutter_position','exposure_ev'):
            assert pose[k]==shot.reference[K][k],(f,k,pose[k],shot.reference[K][k])
        shot.dawn.update()
        dg=shot.dawn.depsgraph
        for j,base in enumerate(rig):
            obj=base.evaluated_get(dg)
            arrays['world'][i,j]=obj.matrix_world
            arrays['basis'][i,j]=obj.matrix_basis
            arrays['local'][i,j]=obj.matrix_local
            arrays['visible'][i,j]=not base.hide_render
        p=shot.cape.root.evaluated_get(dg)
        assert p.scale.x==src[i]['scale']
        assert matrix(p)==src[i]['pad_to_world']
        row=dict(frame=K,f=f,G=G0+K,n=97+f,pad_to_world=matrix(p),scale=p.scale.x,weld=weld(shot,dg),
                ribs={o.name:dict(active=not o.hide_render,depth=o.evaluated_get(dg).data.bevel_depth)for o in shot.build.frames})
        if not i%8:
            if shift:
                channel['horizon']=shot.cape.channel.skyline(p,shot.cam.evaluated_get(dg))
            if K<=N:
                main=read(folder.parent/f'frames/{int(K):04}.json')
                assert main['channel']==channel and main['launch']==state,(f,channel['surface_sha256'])
            mask=None
            if K<634:
                a=shot.exposure.rgba[:,:,0]
                mask=dict(minimum=float(a.min()),maximum=float(a.max()),average=float(a.mean()),sha256=array_hash(a))
            row.update(optics=optics(shot),launch=state,sea=channel,mask=mask)
        rows.append(row)
        if i%32==0:print('PROGRESS',int(shift),n,len(rig),flush=True)
    return rows,names,arrays
def run(sc,folder):
    shot=Fixed(sc,folder)
    assert shot.config==sha(folder.parent/'settings.json')
    assert shot.order==sha(folder.parent/'registration.json')
    assert shot.signature==sha(folder.parent/'entrance.json')
    controls=read(SURVEY/'controls.json')
    track=read(SURVEY/'track.json')
    shot.put(N)
    objects=marks(shot)
    dump(folder/'equipment.json',objects)
    first,names,A=measure(shot,folder,False)
    dump(folder/'native.json',first)
    np.savez_compressed(folder/'kinematics.npz',names=names,**A)
    state=move_clock(shot,track,controls)
    dump(folder/'shifted_keys.json',state)
    second,clone,B=measure(shot,folder,True)
    dump(folder/'shifted.json',second)
    assert clone==names
    errors={}
    for k in A:
        if k=='visible':
            assert np.array_equal(A[k],B[k])
            continue
        d=np.abs(A[k]-B[k])
        i,j,r,c=np.unravel_index(np.argmax(d),d.shape)
        mask=A['visible']
        errors[k]=dict(all=float(d.max()),active=float(d[mask].max()),frame=first[i]['frame'],item=names[j],row=int(r),column=int(c))
    dump(folder/'errors.json',errors)
    print('VERIFIED TRANSFER',len(names),errors,flush=True)
    for r,t in zip(first,second):
        for k in r:
            if r[k]!=t[k]:raise ValueError((r['frame'],k,str(r[k])[:220],str(t[k])[:220]))
    assert max(v['all']for v in errors.values())<=1.e-6
    start=time.monotonic()
    print('BEGIN_FRAME probe 0',flush=True)
    state0,water=set_time(shot,0)
    camera=camera_trace.sample(sc,0,0,GLOBAL)
    assert optics(shot)==first[128]['optics']
    cy=sc.cycles
    assert cy.samples==32 and cy.device=='GPU'and cy.denoising_use_gpu and not cy.use_light_tree
    assert not sc.render.use_persistent_data and sc.render.motion_blur_shutter==.5
    output=folder/'probe/0000.png'
    output.parent.mkdir(exist_ok=True)
    sc.render.filepath=str(output)
    assert 'FINISHED'in bpy.ops.render.render(write_still=True)
    elapsed=time.monotonic()-start
    dump(output.with_suffix('.json'),dict(camera=camera,seconds=elapsed,sha256=sha(output),settings=shot.config,registration=shot.order,
           optics=optics(shot),water=water,assembly=state0,transfer=sha(Path(__file__)),bridge=sha(LOCAL/'bridge04.py')))
    print('SHOT probe 0',round(elapsed,3),flush=True)
if __name__=='__main__':run(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))

