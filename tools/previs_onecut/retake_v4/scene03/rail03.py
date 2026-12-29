"""既存の評価後カメラの続き。時刻は全て原板のフレーム番号に格納。"""
import sys
from source03 import *
sys.path[:0]=[str(PRIOR),str(LOCAL.parent),str(BASE/'v3'),str(BASE)]
from shoot import *
import camera_c1 as c1
from flight import axis,basis
from final_frames import settings_valid
OFFSET=756
N=300
G0=1116
H=Vector((92.,24.,-13.6))
AZ=-63.
DESTINATION=axis(AZ,0.)
LENS=43.5
RECEIVE=read(PAST/'handoff.json')
# 時刻、位置、方位、仰角、レンズ、合焦、絞り
POINTS=[
 [34,39.8,33.8,-10.6,-83.,-14.,25.6,35,13.2],
 [55,45.2,38.2,-12.4,-82.,-3.,25.,40,16],
 [70,48.5,40.6,-13.,-79.,1.,26.5,43,20],
 [86,51.6,42.5,-12.5,-71.,7.,38,76,48],
 [102,54.5,44.,-11.,-64.,12.,76,325,110],
 [116,57,44.9,-9.,-63.13,12.56,130,480,128],
 [124,58.5,45.,-8.,-63.,12.6,143,480,128],
 [132,60.,44.7,-7.,-62.975,12.53,134.,480,128],
 [156,65,41,-5.,-62.99,12.,98.,480,128],
 [192,75,34,-6.,-63.,9.,66.,480,128],
 [240,87.25,26.4,-11.7,-63.09,3.94,53.2,480,128],
 [300,*H,AZ,2.2,LENS,480,128]]
# 280f以後は窓に向かう直線の後退。280以前の軌道に滑らかにつなぐ。
RETREAT=2.25
RATES=np.array([*(-np.array(DESTINATION)[:2]*RETREAT),-.46,.067,-.79,-4.8/LENS,0.,0.])/30

def normalize(values):
    values=np.array(values,dtype=float)
    values[-3]=math.log(values[-3])
    values[-2]=1/values[-2]
    return values

def target_rates():
    a=math.radians(AZ)
    dx,dy,dz,daz,de,dl,df,da=RATES*30
    omega=math.radians(de)*np.array((math.cos(a),-math.sin(a),0))-np.array([0,0,math.radians(daz)])
    dl*=LENS
    d=lambda span:-span*dl/(LENS**2+span**2/4)
    return dict(velocity_world_m_s=[dx,dy,dz],angular_velocity_world_rad_s=omega.tolist(),
             lens_mm_s=dl,fov_x_rad_s=d(36.),fov_y_rad_s=d(20.25),focus_m_s=0.,fstop_s=0.,exposure_ev_s=0.)

def camera_path(cam):
    fc=c1.controls(cam)
    def entry(f):
        v=lambda path,k=0:fc[f'{path}[{k}]'].evaluate(f+OFFSET)
        q=Quaternion([v('rotation_quaternion',i)for i in range(4)])
        x,y,z=q@-U
        return normalize([f,*[v('location',i)for i in range(3)],math.degrees(math.atan2(x,y)),math.degrees(math.asin(z)),
                     v('lens'),v('dof.focus_distance'),v('dof.aperture_fstop')])
    base=entry(16)
    end=normalize(POINTS[-1])
    rail=PathCurve(np.array([base,*map(normalize,POINTS),end+np.r_[1.,RATES]*26]))
    rail.m[0]=(base-entry(15.875))[1:]*8
    rail.m[-2:]=RATES
    data=defaultdict(list)
    prev=Quaternion([fc[f'rotation_quaternion[{i}]'].evaluate(772)for i in range(4)])
    for tick in range(16*8+1,(N+17)*8+1):
        t=tick/8
        x,y,z,az,el,lens,focus,stop=rail(t)
        # Z上、レンズ光軸-Z。二重精度で計算し、最後に一度だけ単精度へ格納。
        u,v=math.radians(90+el)*.5,-math.radians(az)*.5
        q=Quaternion((cos(v)*cos(u),cos(v)*sin(u),sin(v)*sin(u),sin(v)*cos(u)))
        if q.dot(prev)<0:q.negate()
        prev=q
        for name,vec in [('location',(x,y,z)),('rotation_quaternion',q),('lens',[math.exp(lens)]),
                ('dof.focus_distance',[1/focus]),('dof.aperture_fstop',[stop]),('clip_start',[.035])]:
            for i,k in enumerate(vec):data[f'{name}[{i}]'].append([t+OFFSET,k])
    assert set(data)==set(fc)
    for name,values in data.items():
        channel=fc[name]
        pts=channel.keyframe_points
        old=np.empty((len(pts),2),'f')
        pts.foreach_get('co',old.ravel())
        out=np.vstack((old[old[:,0]<=772],np.array(values,'f')))
        pts.clear()
        pts.add(len(out))
        pts.foreach_set('co',out.ravel())
        for p in pts:p.interpolation='LINEAR'
        channel.update()
    cam.animation_data.action.update_tag()
    cam.data.animation_data.action.update_tag()
    return dict(points=rail.y.tolist(),times=rail.x.tolist(),slopes=rail.m.tolist())

def clock(sc,f):
    t=OFFSET+f
    sc.frame_set(math.floor(t),subframe=t%1)

def frame(sc,f):
    row=camera_trace.sample(sc,OFFSET+f,N+OFFSET,360)
    row.update(frame=f,time_s=(f-1)/30,global_frame=f+G0,stage=OFFSET+f)
    return row

def values(cam,f):
    return {k:[fc.evaluate(f+i/512)for i in range(-128,129)] for k,fc in c1.controls(cam).items()}

def projected(row,xyz):
    h=np.array(row['camera_world'])
    v=(np.asarray(xyz)-h[:3,3])@h[:3,:3]
    return np.array([640,360])+np.array([1,-1])*(1280/36*row['lens_mm'])*v[...,:2]/-v[...,2,None]

def mount(sc,preview=False):
    metal(sc)
    assert bpy.app.version_string=='5.3.1'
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
    assert settings_valid(rd,cy) and cy.seed==read(PAST/'settings.json')['seed']
    sc.frame_end=OFFSET+N+17
    cam=sc.camera
    clock(sc,0)
    field=fields.Fields(sc)
    field.update(sc,756)
    assert field.active==61489
    plan=camera_path(cam)
    terminal=frame(sc,N)
    prior=values(cam,OFFSET+N)
    patch=c1.patch(cam,OFFSET+N,target_rates(),terminal)
    patch.update(analytic=target_rates(),terminal=terminal,plan=plan,input=prior,output=values(cam,OFFSET+N),
                 shift=c1.verify_shift(cam,patch,terminal),module_sha=sha(Path(c1.__file__)))
    assert max(patch['shift']['max_eval_error'].values())==0.
    assert patch['analytic_error']['velocity_world_m_s']<.003 and patch['analytic_error']['angular_velocity_world_rad_s']<.00018
    c1.restore(cam,RECEIVE['handles'],OFFSET)
    inbound=values(cam,OFFSET)
    assert inbound==read(PAST/'qa/handles.json')['output']
    actual=c1.measured({k:v for k,v in c1.controls(cam).items()if k in RECEIVE['handles']['post']['channels']},OFFSET,.125,30,RECEIVE['terminal'])
    assert actual['rates']==RECEIVE['actual_one_sided']
    for f in (0,N):
        pose=frame(sc,f)
        ref=terminal if f else RECEIVE['terminal']
        for k in ('camera_world','projection','fov_x_rad','fov_y_rad','focus_m','fstop','exposure_ev','lens_mm','clip_m'):
            assert pose[k]==ref[k],(f,k,pose[k],ref[k])
    patch['entry']=dict(evaluated=inbound,measured=actual)
    if preview:
        rd.resolution_x,rd.resolution_y=854,480
        rd.pixel_aspect_x,rd.pixel_aspect_y=1,854*9/(16*480)
    grain=look.optics(sc)
    print('VERIFIED C1',patch['post']['rates']['left'],patch['analytic_error'],flush=True)
    return field,grain,patch
