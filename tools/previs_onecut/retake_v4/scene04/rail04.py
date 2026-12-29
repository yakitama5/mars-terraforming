"""海の実キーから研究者へ、発射台の相似系へ移るカメラ。"""
from stage04 import *
import numpy as np
from retime import curves
import camera_c1 as c1
import camera_trace
import bridge03 as previous
from check04 import verified
from math import degrees,asin,atan2
G0=1416
N=636
END=N+16
SURVEY=CACHE/'survey01'
TRACK=PREVIOUS/'qa/track.json'
HANDLES=PREVIOUS/'qa/handles.json'
def frame(sc,n):
    row=camera_trace.sample(sc,n,N,G0)
    row['global_frame']=G0+n
    return row

def approach(ch):
    def entry(f):
        v=lambda path,i=0:ch[f'{path}[{i}]'].evaluate(f)
        p=ROTATION.inverted()@(Vector([v('location',i)for i in range(3)])-LOCATION)
        q=ROTATION.inverted()@Quaternion([v('rotation_quaternion',i)for i in range(4)])
        x,y,z=q@Vector((0,0,-1))
        return np.array([*p,degrees(atan2(-x,y)),degrees(asin(z)),v('lens'),
                         1/v('dof.focus_distance'),v('dof.aperture_fstop'),0.])
    first=entry(16)
    speed=(first-entry(15.875))*240
    # 速度を5次の滑らかな重みで混ぜた積分形。旧F18時点に戻らない。
    def integral(n,i,last,exit_velocity):
        u=min(1.,(n-16)/(last-16))
        w=u**4*(2.5-3*u+u*u)
        return first[i]+(last-16)/30*(speed[i]*u+(exit_velocity-speed[i])*w)+max(n-last,0.)*exit_velocity/30
    t=np.array([16,34,56,76,116])
    poses=np.array([first,
       [-.012,integral(34,1,34,-.36),integral(34,2,31,-.02),-.25,1.5,37.6,1/64,88,.009],
       [-.058,-.060,1.226,-1.53,1.,32.8,.212,48,.027],
       [-.160,-.580,1.186,-3.84,.15,30.1,.46,34,.036],
       pr.room_path(116.)])
    slopes=np.array([speed,
       [-.036,-.36,-.02,-1.,-.57,-6.6,.073,-62,.023],
       [-.106,-.70,-.05,-2.4,-1.,-5.71,.385,-33,.014],
       [-.167,-.72,-.062,-3.,-1.37,-.32,.24,-11,.006],
       (pr.room_path(116.00001)-pr.room_path(115.99999))*1.5e6])
    def path(n):
        j=int(np.searchsorted(t,n))-1
        length=t[j+1]-t[j]
        u=(n-t[j])/length
        a=(1-u)**2*((1+2*u)*poses[j]+u*length/30*slopes[j])
        b=u*u*((3-2*u)*poses[j+1]+(u-1)*length/30*slopes[j+1])
        x,y,z,yaw,alt,f,inv,stop,ev=a+b
        if j==0:y,z=integral(n,1,34,-.36),integral(n,2,31,-.02)
        return room.space((x,y,z)),ROTATION@pr.lens(yaw,alt),float(f),float(1./inv),float(stop),float(ev)
    return path,dict(times=t.tolist(),poses=poses.tolist(),slopes=slopes.tolist())

def key_track(sc,cam):
    ch=c1.controls(cam)
    path,plan=approach(ch)
    # 紙面の芯を定規の手前の縁から見通す。机での投影中心を残し、視線ごと軸回りに俯瞰へ移す。
    plan['clear_lead']=dict(axis=[1.,-.286,0.],pivot=[.135,.42,.7826],times=[209,263,358],degrees=-9.2)
    tip=plan['clear_lead']
    axis=ROTATION@Vector(tip['axis']).normalized()
    pivot=room.space(tip['pivot'])
    def advance(u):
        u=max(0.,min(1.,u))
        return u*u*u*(10.+u*(-15.+6.*u))
    data={k:[]for k in ch}
    exposure=[[t,0]for t in (-16.,0.,16.)]
    prev=Quaternion([ch[f'rotation_quaternion[{i}]'].evaluate(16)for i in range(4)])
    for tick in range(129,END*8+1):
        n=tick/8
        p,q,lens,focus,stop,ev=path(n) if n<116 else pr.move(None,n)
        a,b,c=tip['times']
        if a<n<c:
            weight=advance((n-a)/(b-a))*(1-advance((n-b)/(c-b)))
            orbit=Quaternion(axis,math.radians(tip['degrees']*weight))
            p=pivot+orbit@(p-pivot)
            q=orbit@q
        if q.dot(prev)<0:q.negate()
        assert q.dot(prev)>.999
        prev=q
        for name,a in [('location',p),('rotation_quaternion',q),('lens',[lens]),
            ('dof.focus_distance',[focus]),('dof.aperture_fstop',[stop]),('clip_start',[.035])]:
            for j,v in enumerate(a):data[f'{name}[{j}]'].append([n,v])
        exposure.append([n,ev])
    def set_keys(fc,co):
        pts=fc.keyframe_points
        pts.clear()
        pts.add(len(co))
        pts.foreach_set('co',np.asarray(co,'f').ravel())
        for k in pts:k.interpolation='LINEAR'
        fc.update()
    for name,fc in ch.items():
        co=np.empty((len(fc.keyframe_points),2),'f')
        fc.keyframe_points.foreach_get('co',co.ravel())
        assert len(co)==257 and co[-1,0]==16
        set_keys(fc,np.vstack((co,data[name])))
    ev,=[fc for fc in curves(sc.animation_data.action)if fc.data_path=='view_settings.exposure']
    set_keys(ev,exposure)
    for owner in (cam,cam.data,sc):owner.animation_data.action.update_tag()
    return plan,ev

def rates(f):
    # 前後の光学式から5点中心差分。単精度の比較用に0.5fを使う。
    def vec(t):
        p,q,lens,focus,stop,ev=pr.move(None,t)
        return np.r_[list(p),list(q),lens,focus,stop,ev]
    h=.5
    a,b,z,c,d=[vec(f+i*h)for i in range(-2,3)]
    speed=(a-8*b+8*c-d)*(30/(12*h))
    fov=lambda s:float(-s*speed[7]/(z[7]**2+.25*s**2))
    return dict(velocity_world_m_s=speed[:3].tolist(),angular_velocity_world_rad_s=c1.world_spin(z[3:7],speed[3:7]).tolist(),
             lens_mm_s=float(speed[7]),fov_x_rad_s=fov(36),fov_y_rad_s=fov(20.25),
             focus_m_s=float(speed[8]),fstop_s=float(speed[9]),exposure_ev_s=float(speed[10]))

def actual(cam,report,t,ev):
    result=c1.measured({k:v for k,v in c1.controls(cam).items()if k in report['post']['channels']},t,.125,30,report['terminal'])
    assert result['rates']==report['post']['rates'] and not any(result['delta'].values())
    for r in result['channels'].values():assert r['outer']==r['adjacent']
    assert all(ev.evaluate(t+k/512)==0 for k in range(-128,129))
    return result

def receive(sc,folder):
    checked=verified()
    stage=folder/('preview03'if folder.name.startswith('preview')else 'ocean03')
    stage.mkdir(exist_ok=True,parents=True)
    track=read(TRACK)
    incoming=read(HANDLES)
    shot,cam,state=previous.rebuild(sc,stage,track,incoming)
    if not shot.preview:assert shot.config==sha(PREVIOUS/'settings.json')
    previous.extend_air(shot.sky,320)
    sc.frame_end=END
    plan,ev=key_track(sc,cam)
    terminal=frame(sc,N)
    pre=previous.values(cam,N)
    v=rates(N)
    patch=c1.patch(cam,N,v,terminal)
    c1.restore(cam,incoming,0.)
    for owner in (cam,cam.data):owner.animation_data.action.update_tag()
    assert previous.values(cam,0)==incoming['output']
    entry=actual(cam,incoming,0.,ev)
    actual(cam,dict(patch,terminal=terminal),N,ev)
    shift=c1.verify_shift(cam,patch,terminal)
    assert max(shift['max_eval_error'].values())==0.
    channels=c1.controls(cam)
    for k,keys in track['channels'].items():
        assert all(channels[k].evaluate(t)==value for t,value in keys),k
    outgoing=dict(exposure_ev=[[i/8,ev.evaluate(N+i/8)]for i in range(-128,129)],global_last=G0+N,original=N,step=.125,handles=patch['sha256'],original_radius=16,original_start=N-16,original_end=END,
            channels={name:[[i/8,fc.evaluate(N+i/8)]for i in range(-128,129)]for name,fc in channels.items()})
    patch.update(terminal=terminal,analytic=v,input=pre,output=previous.values(cam,N),module_sha=sha(Path(c1.__file__)),
                 plan=plan,entry=entry,shift=shift,checked=checked)
    for f in (N,0):
        pose=frame(sc,f)
        ref=terminal if f else incoming['terminal']
        for k in ('camera_world','fov_x_rad','focus_m','fstop','exposure_ev','lens_mm','clip_m','shift','shutter_frames','look'):
            assert pose[k]==ref[k],(f,k,pose[k],ref[k])
        if not shot.preview:assert pose['projection']==ref['projection']
    print('VERIFIED C1',patch['post']['rates']['left'],patch['analytic_error'],plan['poses'][0],flush=True)
    return shot,patch,outgoing


def shift_launch(sc,cam,outgoing,patch):
    # 旧端の夜と異なり、K620〜633は夜側EVがまだ減衰中。シーン側にも257実キーを復元。
    clone,state=previous.camera_copy(sc,cam,outgoing,patch)
    ev,=[fc for fc in curves(sc.animation_data.action) if fc.data_path=='view_settings.exposure']
    pts=ev.keyframe_points
    pts.clear()
    v=np.array(outgoing['exposure_ev'],'f')
    pts.add(len(v))
    pts.foreach_set('co',v.ravel())
    for k in pts:k.interpolation='LINEAR'
    ev.update()
    sc.animation_data.action.update_tag()
    return clone,state
