"""最初の打撃の露光終了までは前作と同じ姿勢。竿元の画面位置から引き始めを解く。"""
from stunt06 import *
from math import atan2,asin,hypot
def rotation(yaw,pitch):
    return np.array([[cos(yaw),-sin(yaw)*sin(pitch),-sin(yaw)*cos(pitch)],
                     [-sin(yaw),-cos(yaw)*sin(pitch),-cos(yaw)*cos(pitch)],
                     [0.,cos(pitch),-sin(pitch)]])
def root_angle(p,l,x,y):
    n=unit(-p)
    a=unit(np.array([(x-640)*36/1280/l,(360-y)*36/1280/l,1.]))
    pitch=asin(n[2]/hypot(a[1],a[2]))-atan2(a[1],a[2])
    yaw=atan2(n[0],n[1])-asin(a[0]/hypot(n[0],n[1]))
    return yaw,pitch
def project(p,angles,l,points):
    r=rotation(*angles)
    local=(points-p)@r
    return [640.,360.]+local[...,:2]/-local[...,2:3]*[1.,-1.]*l*(1280/36)
a0=read(LAST5/'handoff.json')['lunar']['camera']
hold=94.25
m=np.array(a0['camera_world'])
line=np.r_[m[:3,3]/S,atan2(-m[0,2],-m[1,2]),asin(-m[2,2]),a0['lens_mm'],a0['focus_m']/S,a0['fstop']*S]
def path():
    rows=[[hold,*line]]
    for t,x,y,z,a,b,l,focus,ap in [
     (101,-0.177,-.417,.169,504,519,34.,.452,21.1),
     (106,-0.305,-.770,.243,573,548,32.9,.792,19.4),
     (113,-0.572,-1.83,.59,-.115,.55,30,1.83,15.4),
     (121,-0.621,-2.53,.80,-.16,.769,27.3,2.50,12.2),
     (130,-0.608,-2.94,.962,-.19,.855,28.7,2.91,10.8),
     (143,-0.595,-3.14,1.06,-.203,.896,31,3.09,10.6),
     (166,-0.553,-3.30,1.15,-.2,.93,32,3.24,9.5),
     (204,-0.492,-3.40,1.34,-.325,1.152,37.5,3.08,8.2),
     (229,-.56,-4.12,1.44,-.51,1.14,36,3.87,6.8),
     (266,-.81,-5.765,1.55,-.695,1.16,35.4,5.69,6.4),
     (288,-.87,-5.94,1.56,-.72,1.19,35.3,5.88,6.1),
     (322,-.71,-5.16,1.555,-.59,1.28,36.8,5.,6.5),
     (360,-.48,-3.22,1.59,-.47,1.518,42,2.96,7.0),
     (378,-.41,-2.362,1.613,-.435,1.53,44.4,2.11,7.18)]:
        pos=np.array([x,y,z])
        if t<=106:yaw,pitch=root_angle(pos,l,a,b)
        else:yaw,pitch=atan2(a-x,-y),atan2(b-z,hypot(a-x,y))
        rows.append([t,x,y,z,yaw,pitch,l,focus,ap])
    final=np.array([.12,1.45,.04,-.024,-.011,4.,-1.47,.30])/30
    out=Curve(rows,{288:[-.00075,0,.00016,.00004,.00007,0,0,0],360:final,378:final})
    # 出発区間は五次。最初の速度/加速度を共に0、101では隣接三次の接線を保つ。
    def sample(t):
        if t<=hold:return line
        if t<101:
            h=101-hold;u=(t-hold)/h
            return out(t)-u*u*(1-u)**3*(3*(out.y[1]-line)-h*out.v[1])
        # 終端前後は一定速度を挟み、1/8f両側で方向と光学を接線に揃える。
        weight=step(t,354,359)*(1-step(t,361,366))
        return out(t)*(1-weight)+(out(360)+(t-360)*final)*weight
    return sample
track=path()
def bake(sc,folder):
    import bpy,moon_path,camera_trace,camera_c1 as c1
    from rig06 import write_keys,quats
    cam=bpy.data.objects.new(a0['camera'],bpy.data.cameras.new('Hasselblad | Gate'))
    sc.collection.objects.link(cam)
    sc.camera=cam
    cam.rotation_mode='QUATERNION'
    d=cam.data;d.sensor_width=36.;d.sensor_fit='HORIZONTAL'
    d.clip_start=.035;d.clip_end=350000.
    d.dof.use_dof=True
    times=np.arange(-130,3011)/8
    rows=np.array([track(t)for t in times])
    q=quats([rotation(*r[3:5])for r in rows])
    origin,quat,lens,focus,aperture,ev=moon_path.track(105)
    q[times<=hold]=quat[:]
    pos=rows[:,:3]*S
    pos[times<=hold]=(origin*S)[:]
    write_keys(cam,[(cam,'location',pos),(cam,'rotation_quaternion',q)],times)
    write_keys(d,[(d,'lens',rows[:,5]),(d,'dof.focus_distance',rows[:,6]*S),(d,'dof.aperture_fstop',rows[:,7]/S),(d,'clip_start',np.full(len(rows),.035))],times)
    sc.view_settings.exposure=ev
    write_keys(sc,[(sc,'view_settings.exposure',np.full(len(rows),ev))],times)
    sc.frame_end=377
    terminal=camera_trace.sample(sc,N,N,G0)
    f=track(N)
    omega=np.array([cos(f[3]),-sin(f[3]),0])*-.011+np.array([0,0,.024])
    deriv=lambda d: -4.*d/(42**2+(.5*d)**2)
    rates=dict(velocity_world_m_s=(np.array([.12,1.45,.04])*S).tolist(),angular_velocity_world_rad_s=omega.tolist(),lens_mm_s=4.,fov_x_rad_s=deriv(36),
        fov_y_rad_s=deriv(20.25),focus_m_s=-1.47*S,fstop_s=.30/S,exposure_ev_s=0.)
    patch=c1.patch(cam,N,rates,terminal)
    patch.update(terminal=terminal,analytic=rates)
    test=c1.verify_shift(cam,patch,terminal)
    assert max(test['max_eval_error'].values())==0
    ch=c1.controls(cam)
    thumb=dict(exposure_ev=[[j/8,ev]for j in range(-128,129)],global_last=G0+N,original=N,
        step=.125,handles=patch['sha256'],original_radius=16,original_start=N-16,original_end=N+16,
        channels={k:[[i/8,fc.evaluate(N+i/8)]for i in range(-128,129)]for k,fc in ch.items()})
    for name,value in [('handles',patch),('shift',test),('track',thumb)]:seal(folder/(name+'.json'),value)
    for t in [-16.25,0.,hold]:
        check=camera_trace.sample(sc,t,0,G0)
        diff={k:(a0[k],v) for k,v in check.items()if k not in ['frame','time_s','global_time_s','relative_frame']and v!=a0[k]}
        assert not diff,diff
    print('VERIFIED camera',patch['post']['delta'],flush=True)
    return cam
if __name__=='__main__':
    for t in [94,95,98,101,103,106,109,113,118,121,126,130,140,143,149,153,170,190,204,240,270,288,360]:
        a=track(t)
        P,D,M=pose(t)
        pix=project(a[:3],a[3:5],a[5],np.array([[0,0,0],P[L+'Hand'],P[R+'Hand'],P['Head']+Z*.16,[24.,300.,48.5]]))
        print(t,np.round(np.degrees(a[3:5]),2),np.round(pix).astype(int).ravel())
