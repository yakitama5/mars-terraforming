"""カメラの等間隔線形キーに、中央で左右の実微分が等しい2区間を作る。"""
import hashlib,json
import numpy as np


def controls(camera):
    assert camera.rotation_mode=='QUATERNION' and camera.parent is None
    curves={}
    for owner in (camera,camera.data):
        ad=owner.animation_data
        assert ad and not ad.drivers and not ad.nla_tracks
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
        for fc in bag.fcurves:
            key=f'{fc.data_path}[{fc.array_index}]'
            assert key not in curves and not fc.modifiers and not fc.mute
            curves[key]=fc
    return curves


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def quaternion_rate(q,omega):
    w=q[0];v=q[1:]
    return .5*np.r_[-omega@v,w*omega+np.cross(omega,v)]


def world_spin(q,dq):
    a=np.linalg.norm(q)
    q=q/a
    dq=(dq-q*(q@dq))/a
    return 2*(dq[1:]*q[0]-dq[0]*q[1:]-np.cross(dq[1:],q[1:]))


def target(curves,center,rates):
    result={}
    q=np.array([curves[f'rotation_quaternion[{i}]'].evaluate(center)for i in range(4)])
    for name,vec in [('location',rates['velocity_world_m_s']),('rotation_quaternion',quaternion_rate(q,np.asarray(rates['angular_velocity_world_rad_s'])))]:
        for index,v in enumerate(vec):result[f'{name}[{index}]']=float(v)
    for name,key in [('lens','lens_mm_s'),('dof.focus_distance','focus_m_s'),('dof.aperture_fstop','fstop_s')]:
        result[name+'[0]']=rates[key]
    return result


def local(fc,t,step):
    data={k.co.x:k for k in fc.keyframe_points if abs(k.co.x-t)<=step*2}
    return [data[t+i*step]for i in range(-2,3)]


def record(k):
    return dict(co=list(k.co),left=list(k.handle_left),right=list(k.handle_right),
                left_type=k.handle_left_type,right_type=k.handle_right_type,interpolation=k.interpolation)


def freeze(fc,t,h):
    # coは全キー。編集対象の2区間以外は補間の種別も保存する。
    data=[]
    for k in fc.keyframe_points:
        assert k.interpolation=='LINEAR' or k.co.x in (t-h,t)
        data.append([*k.co,None if k.co.x in (t-h,t) else k.interpolation])
    return fingerprint(data)


def slope(a,b,fps):
    return fps*(b[1]-a[1])/(b[0]-a[0])


def measured(curves,t,h,fps,camera):
    result={}
    for name,fc in curves.items():
        p,a,b,c,q=local(fc,t,h)
        v=[record(k)for k in (p,a,b,c,q)]
        if a.interpolation=='BEZIER':
            assert b.interpolation=='BEZIER'
            left=slope(b.handle_left,b.co,fps)
            right=slope(b.co,b.handle_right,fps)
            outer=[slope(a.co,a.handle_right,fps),slope(c.handle_left,c.co,fps)]
        else:
            left=slope(a.co,b.co,fps)
            right=slope(b.co,c.co,fps)
            outer=[left,right]
        adjacent=[slope(p.co,a.co,fps),slope(c.co,q.co,fps)]
        result[name]=dict(keys=v,left=left,right=right,outer=outer,adjacent=adjacent,
             dt=[b.co.x-b.handle_left.x,b.handle_right.x-b.co.x],dy=[b.co.y-b.handle_left.y,b.handle_right.y-b.co.y])
    q=np.array([result[f'rotation_quaternion[{i}]']['keys'][2]['co'][1]for i in range(4)])
    lens=result['lens[0]']['keys'][2]['co'][1]
    rates={}
    for side in ['left','right']:
        vel=lambda path,n:np.array([result[f'{path}[{i}]'][side]for i in range(n)])
        omega=world_spin(q,vel('rotation_quaternion',4))
        dl=result['lens[0]'][side]
        d=lambda sensor:-sensor*dl/(lens**2+.25*sensor**2)
        rates[side]=dict(velocity_world_m_s=vel('location',3).tolist(),angular_velocity_world_rad_s=omega.tolist(),
              lens_mm_s=dl,fov_x_rad_s=d(camera['sensor_mm']),fov_y_rad_s=d(camera['sensor_height_mm']),
              focus_m_s=result['dof.focus_distance[0]'][side],fstop_s=result['dof.aperture_fstop[0]'][side],
              exposure_ev_s=0.)
    return dict(channels=result,rates=rates,delta={k:float(np.linalg.norm(np.subtract(rates['left'][k],rates['right'][k])))for k in rates['left']})


def patch(camera,t,rates,terminal,h=.125,fps=30):
    curves=controls(camera)
    goal=target(curves,t,rates)
    subset={k:curves[k]for k in goal}
    before=measured(subset,t,h,fps,terminal)
    frozen={k:freeze(v,t,h)for k,v in curves.items()}
    for name,fc in subset.items():
        p,a,b,c,q=local(fc,t,h)
        assert all(k.interpolation=='LINEAR' for k in [p,a,b,c])
        a.interpolation=b.interpolation='BEZIER'
        a.handle_right_type=b.handle_left_type=b.handle_right_type=c.handle_left_type='FREE'
        # 直線の変位が奇数ULPなら1/2の変位を厳密に表せない。外端のみ1区間分を使う。
        for k,near,side in [(a,p,'handle_right'),(c,q,'handle_left')]:
            dx,dy=k.co.x-near.co.x,k.co.y-near.co.y
            scale=.5 if float(np.float32(k.co.y+.5*dy))-k.co.y==.5*dy else 1.
            setattr(k,side,(k.co.x+dx*scale,k.co.y+dy*scale))
        span=h*.5
        dy=goal[name]*span/fps
        # 左右のうち粗いULPを使って同じ量子化変位を保つ。
        bound=np.float32(abs(b.co.y)+abs(dy))
        ulp=float(abs(np.spacing(bound)))
        dv=round(dy/ulp)*ulp
        b.handle_left=(t-span,b.co.y-dv)
        b.handle_right=(t+span,b.co.y+dv)
        fc.update()
    assert all(freeze(fc,t,h)==frozen[name]for name,fc in curves.items())
    after=measured(subset,t,h,fps,terminal)
    for name,row in after['channels'].items():
        assert row['dt']==[h*.5]*2 and row['dy'][0]==row['dy'][1] and row['left']==row['right'],name
        assert row['outer']==row['adjacent'],(name,row['outer'],row['adjacent'])
        if goal[name]!=0:assert row['left']!=0
    assert max(after['delta'].values())==0
    errors={k:float(np.linalg.norm(np.subtract(rates[k],v)))for k,v in after['rates']['left'].items()}
    evidence=dict(frame=t,step=h,fps=fps,pre=before,post=after,analytic_error=errors,
                  unchanged=frozen,goal_per_second=goal,sha256=fingerprint(after['channels']))
    return evidence


def restore(camera,report,new_center):
    """同じ原板の整数時間シフト後に使用。近傍5キーの値が一致しなければ停止する。"""
    curves=controls(camera)
    t=report['frame']
    offset=new_center-t
    assert offset==int(offset)
    channels=report['post']['channels']
    assert fingerprint(channels)==report['sha256']
    for name,row in channels.items():
        fc=curves[name]
        pts=local(fc,new_center,report['step'])
        for p,s in zip(pts,row['keys']):
            assert p.co.x==s['co'][0]+offset and p.co.y==s['co'][1],name
        for i,sides in [(1,['right']),(2,['left','right']),(3,['left'])]:
            k=pts[i]
            rec=row['keys'][i]
            k.interpolation=rec['interpolation']
            k.handle_left_type=k.handle_right_type='FREE'
            for side in sides:
                setattr(k,'handle_'+side+'_type','FREE')
                x,y=rec[side]
                setattr(k,'handle_'+side,(x+offset,y))
        fc.update()
        pts=local(fc,new_center,report['step'])
        for i,sides in [(1,['right']),(2,['left','right']),(3,['left'])]:
            for side in sides:
                x,y=row['keys'][i][side]
                assert list(getattr(pts[i],'handle_'+side))==[x+offset,y],(name,i,side,list(getattr(pts[i],'handle_'+side)),[x+offset,y])


def verify_shift(source,report,terminal,new_center=0):
    """描画に参加しない検査用カメラへ時間を移し、五つのキー値だけから実ハンドルを復元する。"""
    import bpy
    dt=new_center-report['frame']
    data=bpy.data.cameras.new('C1 transfer probe')
    obj=bpy.data.objects.new('C1 transfer probe',data)
    obj.rotation_mode='QUATERNION'
    try:
        for name,row in report['post']['channels'].items():
            path,index=name[:-1].split('[')
            index=int(index)
            for k in row['keys']:
                f,value=k['co']
                if path in ('location','rotation_quaternion'):
                    getattr(obj,path)[index]=value
                    obj.keyframe_insert(path,index=index,frame=f+dt)
                else:
                    owner=data.dof if path.startswith('dof.') else data
                    attr=path.split('.')[-1]
                    setattr(owner,attr,value)
                    owner.keyframe_insert(attr,frame=f+dt)
        curves=controls(obj)
        for fc in curves.values():
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
        restore(obj,report,new_center)
        result=measured(curves,new_center,report['step'],report['fps'],terminal)
        assert result['rates']==report['post']['rates'] and not any(result['delta'].values())
        original=controls(source)
        ts=np.arange(-128,129)/512
        errors={key:max(abs(original[key].evaluate(t+report['frame'])-fc.evaluate(t+new_center))for t in ts)
                for key,fc in curves.items()}
        return dict(frame=new_center,time_offset=dt,measured=result,max_eval_error=errors)
    finally:
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.cameras.remove(data)
