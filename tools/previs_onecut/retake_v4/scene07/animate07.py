"""全FCurveを同じfへ登録。共有時刻の実ハンドルを必ず最後に戻す。"""
from prior07 import *
from approach07 import *
import rig06,orbital_ship as shipkit
def curves(ob):
    ad=ob.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
def write(ob,fields,times):
    channels={}
    for owner,key,data in fields:
        owner.keyframe_insert(data_path=key,frame=float(times[0]))
        channels[key if owner==ob else owner.path_from_id(key)]=np.array(data).reshape(len(times),-1)
    for fc in curves(ob):
        col=channels[fc.data_path][:,fc.array_index]
        pts=fc.keyframe_points;pts.clear();pts.add(len(times))
        pts.foreach_set('co',np.column_stack([times,col]).astype('f').ravel())
        for pt in pts:pt.interpolation='LINEAR'
        fc.update()
    ob.animation_data.action.update_tag()
def extend(ob,fields,after):
    before=np.arange(-130,129)/8
    ts=np.r_[before,after]
    vals={}
    for fc in curves(ob):
        vals[fc.data_path,fc.array_index]=np.array([fc.evaluate(t)for t in before])
    rows=[]
    for owner,key,items in fields:
        path=key if owner==ob else owner.path_from_id(key)
        data=np.array(items,dtype='f').reshape(len(after),-1)
        cols=[]
        for i in range(data.shape[1]):
            old=vals.get((path,i))
            if old is None:
                assert path=='clip_end',path
                old=np.full(len(before),350000.)
            cols.append(old)
        base=np.column_stack(cols)
        if key=='rotation_quaternion':
            data*=np.r_[1.,np.cumprod(np.sign((data[1:]*data[:-1]).sum(1)))][:,None]
            if base[-1]@data[0]<0:data*=-1
        rows.append((owner,key,np.vstack([base,data])))
    write(ob,rows,ts)
    for fc in curves(ob):
        if fc.data_path=='clip_end':continue
        assert np.array_equal(np.array([fc.evaluate(t)for t in before]),vals[fc.data_path,fc.array_index])
def camera(stage,path,folder):
    sc=stage.sc
    cam=sc.camera
    data=cam.data
    ts=np.arange(129,4497)/8
    p,q,l,focus,stop,ev=zip(*(path.camera(f)for f in ts))
    extend(cam,[(cam,'location',p),(cam,'rotation_quaternion',q)],ts)
    extend(data,[(data,'lens',l),(data,'dof.focus_distance',focus),(data,'dof.aperture_fstop',stop),
        (data,'clip_start',np.full(len(ts),.035)),(data,'clip_end',[350000.+1650000.*curve(f,17.,38.)for f in ts])],ts)
    extend(sc,[(sc,'view_settings.exposure',ev)],ts)
    patch=read(folder/'guard/handles.json')
    c1.restore(cam,patch,0)
    sc.frame_end=562;sc.frame_set(0)
    post=c1.measured(c1.controls(cam),0,.125,30,patch['terminal'])
    assert post['rates']==patch['post']['rates']and not any(post['delta'].values())
    seal(folder/'entry.json',post)
    print('VERIFIED extended camera',post['delta'],flush=True)
def player(stage,path,folder):
    arm=stage.arm
    times=np.arange(129,945)/8
    scale=suit.raw['objects'][lunar.eva.SUIT]['scale'][0]
    rot={k:[]for k in suit.pose(376)[1]}
    par={k:v['parent'].split(':')[-1] if v['parent'] else None for k,v in suit.rig.items()}
    W={}
    for k in rot:
        u,_,v=np.linalg.svd(np.array(suit.rig[k]['rest'])[:3,:3]/scale)
        W[k]=u@v
    hips=[];head=[];turns=[];limits=[];motion=[]
    for f in times:
        P,D,margins,delta=standing(f)
        limits.append(list(margins.values()))
        m=suit.helmet(P,D)
        h,q=path.head(f+40)
        assert np.linalg.norm(np.array(h)-m[:3,3])<.000001
        head.append(h);turns.append(q)
        hips.append(W['Hips'].T@(P['Hips']-suit.B['Hips'])/scale)
        for k in rot:rot[k].append(W[k].T@D.get(par[k],suit.I).T@D[k]@W[k])
        motion.append(dict(f=f,adjustment=delta.tolist(),breath=breathe(f),reach=margins,local={k:v.tolist()for k,v in P.items()}))
    assert np.min(limits)>.003
    fields=[]
    for bone in arm.pose.bones:
        k=bone.name.split(':')[-1]
        if k in rot:fields.append((bone,'rotation_quaternion',rig06.quats(rot[k])))
        if k=='Hips':fields.append((bone,'location',hips))
    extend(arm,fields,times)
    stamp=stage.head
    times=np.arange(129,4497)/8
    h,q=zip(*(path.head(f+40)for f in times))
    extend(stamp,[(stamp,'location',h),(stamp,'rotation_quaternion',q)],times)
    seal(folder/'breathing.json',motion)
    print('VERIFIED standing',len(times),np.min(limits),flush=True)
def seated(cargo,path):
    rig=next(o for o in cargo['S07 Pilot'].children_recursive if o.type=='ARMATURE')
    base=cargo[shipkit.ROOT].matrix_world.normalized().inverted()@rig.matrix_world
    bn=[rig.pose.bones['mixamorig:'+k]for k in ('Neck','Head')]
    frames=[(base@b.bone.matrix_local).to_quaternion()for b in bn]
    ts=np.arange(-130,2337)/8
    rows=[[],[]]
    for f in ts:
        q=ORBIT.inverted()@path.head(40+f)[1]
        drive=Q(Z,radians(18))@q@Q(Z,-math.pi/2)
        if drive.w<0:drive.negate()
        for b,frame,amount,series in zip(bn,frames,(.58,.42),rows):
            b.rotation_mode='QUATERNION'
            series.append(frame.inverted()@Q().slerp(drive,amount)@frame)
    write(rig,[(b,'rotation_quaternion',series)for b,series in zip(bn,rows)],ts)
    return rig
def vehicle(moon,path,cargo,group):
    original=shipkit.rig
    shipkit.rig=seated
    try:ship=shipkit.Ship(moon,path,cargo,group)
    finally:shipkit.rig=original
    ts=np.arange(-130,4497)/8
    root=ship.root
    write(root,[(root,'location',[path.ship(f+40)for f in ts])],ts)
    moon.sc.frame_set(0)
    return ship

