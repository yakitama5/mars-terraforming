"""実際の65骨と元メッシュを使用する。形状と骨格を同じ時刻列に刻む。"""
import bpy,numpy as np,retime,eva,pennant,lunar_stage
from mathutils import Matrix,Quaternion
from mitt06 import *
from topography06 import DIR
def write_keys(ob,fields,times):
    # (RNA object, datapath, array[n,k])。Bézierのオーバーシュートを避ける。
    ob.animation_data_clear()
    for src,path,vals in fields:src.keyframe_insert(data_path=path,frame=times[0])
    channels={(path if src==ob else src.path_from_id(path)):np.asarray(vals).reshape(len(times),-1)for src,path,vals in fields}
    action=ob.animation_data.action
    for fc in action.layers[0].strips[0].channelbag(ob.animation_data.action_slot).fcurves:
        value=channels[fc.data_path][:,fc.array_index]
        pts=fc.keyframe_points;pts.add(len(times)-1)
        pts.foreach_set('co',np.stack((times,value),axis=1).astype('f').ravel())
        for point in pts:point.interpolation='LINEAR'
        fc.update()
    action.update_tag()
def quats(values):
    a=np.array([Matrix(m.tolist()).to_quaternion()for m in values])
    return a*np.r_[1.,np.cumprod(np.sign((a[:-1]*a[1:]).sum(1)))][:,None]
def bake(sc,soil,radio=0.):
    sc.frame_set(84)
    arm=sc.objects['Armature']
    body=sc.objects[eva.BODY]
    head=sc.objects[eva.HEAD]
    post=sc.objects[eva.POST]
    flag,paths=pennant.load(sc,S)
    ray=eva.equipment(sc,S)
    sc.frame_set(84)
    info=gloves(sc)
    print('STEP gloves',len(body.data.vertices),flush=True)
    for ob in [arm,head,post]:ob.animation_data_clear()
    times=np.arange(-130,3011)/8
    qs=[];hs=[];hips=[];rot={k:[]for k in pose(0)[1]};ms=[]
    scale=raw['objects'][eva.SUIT]['scale'][0]
    W={k:np.array(v['rest'])[:3,:3]/scale for k,v in rig.items()}
    for k in W:
        u,_,v=np.linalg.svd(W[k]);W[k]=u@v
    par={k:v['parent'].split(':')[-1] if v['parent'] else None for k,v in rig.items()}
    for f in times:
        P,D,M=pose(f,soil,radio)
        ms.append(list(M.values()))
        for k,values in rot.items():
            values.append(W[k].T@D.get(par[k],I).T@D[k]@W[k])
        hips.append(W['Hips'].T@(P['Hips']-B['Hips'])/scale)
        h=helmet(P,D);hs.append(h[:3,3]);qs.append(h[:3,:3])
    assert np.min(ms)>.003
    armature=[]
    for b in arm.pose.bones:
        k=b.name.split(':')[-1];b.rotation_mode='QUATERNION';b.matrix_basis=Matrix.Identity(4)
        if k in rot:armature.append((b,'rotation_quaternion',quats(rot[k])))
        if k=='Hips':armature.append((b,'location',hips))
    write_keys(arm,armature,times)
    post.rotation_mode=head.rotation_mode='QUATERNION'
    post.rotation_quaternion=(1.,0.,0.,0.)
    write_keys(head,[(head,'location',hs),(head,'rotation_quaternion',quats(qs))],times)
    write_keys(post,[(post,'location',[planted(f,soil)for f in times])],times)
    wind=flag.data.shape_keys
    write_keys(wind,[(wind.key_blocks[i+1],'value',[cloth(f,i)for f in times])for i in range(2)],times)
    ts=np.arange(152*8,222*8)/8
    pads=body.data.shape_keys
    keys=[]
    for s in SIDES:
        u=np.array([opening(s,t)*8 for t in ts])
        for i in range(1,9):
            k=pads.key_blocks[s+str(i)]
            keys.append((k,'value',np.maximum(0.,1.-np.abs(u-i))))
        k=pads.key_blocks[s+'Comfort']
        start=170 if s==R else 191
        keys.append((k,'value',[step(t,start,start+12)for t in ts]))
    keys.append((pads.key_blocks['Index cushion'],'value',[compression_pad(t)/.00138 for t in ts]))
    write_keys(pads,keys,ts)
    sc.frame_set(94)
    P,D,M=pose(94,soil,radio)
    actual={b.name.split(':')[-1]:np.array(arm.matrix_world@b.matrix)for b in arm.pose.bones}
    diff=max(np.linalg.norm(actual[k][:3,3]-p)for k,p in P.items())
    error=np.max(np.abs(np.array(head.matrix_world)-helmet(P,D)))
    print('VERIFIED rig',diff,error,list(post.scale),np.min(ms,axis=0),flush=True)
    assert diff<.000060 and error<.000005
    return info,flag,ray,paths
def proof(sc,folder):
    info,flag,ray,paths=bake(sc,read(DIR/'geometry.json')['z'])
    arm=sc.objects['Armature'];body=sc.objects[eva.BODY]
    d=body.data
    d.calc_loop_triangles()
    tri=np.empty((len(d.loop_triangles),3),'i');d.loop_triangles.foreach_get('vertices',tri.ravel())
    w=np.zeros((len(d.vertices),len(body.vertex_groups)),'f')
    for v in d.vertices:
        for g in v.groups:w[v.index,g.group]=g.weight
    flag.data.calc_loop_triangles()
    ft=np.empty((len(flag.data.loop_triangles),3),'i');flag.data.loop_triangles.foreach_get('vertices',ft.ravel())
    ids={s+k:v for s in SIDES for k,v in info[s].items()}
    np.savez(folder/'body.npz',points=eva.located(d,body.matrix_world),weights=w,tri=tri,flag=eva.raw(flag.data),ft=ft,**ids)
    for t in [85,94,121,135,143,153,*range(155,183,2),185,193,200,204,206,207,208,212,219,220,223,230,243,275,340,360]:
        sc.frame_set(t)
        current=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        p=eva.located(current.data,current.matrix_world)
        np.save(folder/f'{t}.npy',p)
    dump(folder/'proof.json',ray)
    print('VERIFIED rig state',len(p),flush=True)
