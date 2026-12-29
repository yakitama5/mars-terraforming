"""射場を回る低空軌道を前作の実キー接線へつなぎ、側方運動を点火前に終える。"""
from base05 import *
import bridge04 as link, projection as pr, liftoff, mobile, camera_c1 as c1, camera_trace
from mathutils import Vector,Quaternion
from retime import curves
from flight import curve,key
from camera_path import linear
from math import atan2,hypot,degrees,radians,cos,sin
import bpy,numpy as np

def spline(rows,begin=None,finish=None):
    a=np.asarray(rows,dtype=float)
    x,y=a[:,0],a[:,1:]
    h=np.diff(x)[:,None]
    m=np.diff(y,axis=0)/h
    v=np.zeros_like(y)
    # 最小曲率の三次。端点の位置と勾配を固定し、中間は二階まで連続にする。
    M=np.eye(len(a));v[0]=m[0] if begin is None else begin
    v[-1]=m[-1] if finish is None else finish
    for j in range(1,len(y)-1):
        l,r=h[j-1,0],h[j,0]
        M[j,j-1:j+2]=r,2*(l+r),l
        v[j]=3*(r*m[j-1]+l*m[j])
    v=np.linalg.solve(M,v)
    def sample(t):
        i=max(0,min(len(y)-2,int(np.searchsorted(x,t))-1))
        u=(t-x[i])/h[i,0]
        return (1-u)**2*((1+2*u)*y[i]+u*h[i,0]*v[i])+u*u*((3-2*u)*y[i+1]+(u-1)*h[i,0]*v[i+1])
    return sample

def initial(row):
    x,y,z=row['position_m'];m=np.array(row['pose'])
    phi=degrees(atan2(y,x))
    yaw=degrees(atan2(m[0,2],-m[1,2]))
    tilt=degrees(math.asin(-m[2,2]))
    roll=degrees(atan2(m[2,0],m[2,1]))
    return np.array([hypot(x,y),z,phi,tilt,row['lens'],1/row['focus_pad'],row['fstop'],yaw-90-phi,roll])
def approach():
    input=read(LAST/'qa/pad.json')['guard']
    start,past,old=[initial(input[j])for j in [-1,-2,-3]]
    speed=(3*start-4*past+old)*4
    # 半径・方位は同一時刻。点火前に回り込みを完全に解く。
    rows=[[16,*start],
          [24,249,64.4,-94.5,-1.15,34.8,1/251,15,0,0],
          [40,211,44.5,-102,4.,28.75,1/212,12,0,0],
          [54,164,32,-111,8.35,23.65,1/165,9.5,0,0],
          [66,120,21,-122,8.55,21.6,1/120,7.5,0,0],
          [84,64,10,-144,4.,22,1/64,6.3,0,0],
          [93,39,5.42,-164,2.25,21,1/39,6.3,0,0],
          [103,25.55,5.04,-192.93,1.9,19.65,1/25.55,6.3,0,0],
          [113,23,4.36,-220,3.15,19.6,1/23,6.3,0,0],
          [123,21.38,2.36,-248,6.32,19.6,1/21.38,6.3,0,0],
          [134,19.8,1.45,-266,8.55,19.3,1/19.8,6.3,0,0]]
    forward=.36/65
    end=[-forward,0,0,.055,0,forward/19.8**2,0,0,0]
    return spline(rows,speed,end),dict(start=start.tolist(),initial_speed=speed.tolist(),rows=rows,end=end)
TILT=[(231,8.55),(240,9),(248,9.24),(260,9.62),(270,10.10),(280,11.30),(290,14.55),(296,17.04),
      (300,18.28),(305,19.34),(310,21.26),(315,27.04),(318,34.16),(320,39.92),(323,49.30),
      (325,56.04),(327,62.92),(329,69.44),(332,77.15),(334,81.01),(337,85.60),(338,86.77),
      (340,88.45),(342,89.43),(344,89.87),(347,90),(354,90.28),(360,90.45)]
pitch=spline(TILT,.055,.56/30)
def after(n):
    # 静止感を避けるため低速で36cmだけ前進し、移動を消さずに軸上の加速へ。
    t=n-296
    if t<0:d=19.44-.36*t/65
    else:
        u=min(t/51,1)
        d=19.44*(1-curve(n,296,51))-.36/65*51*u*(1-u)**3*(1+3*u)
    a=max(0,min((n-329)/16,1))
    z=1.45+.95/30*(16*a**4*(2.5-3*a+a*a)+max(0,n-345))
    tilt=float(pitch(n)[0]) if n<360 else 90.45+(n-360)*.56/30
    mm=19.3-.3*curve(n,231,65)-6.16*curve(n,304,26)+17.16*curve(n,338,16)
    target=hypot(d,max(0,liftoff.altitude(n)-z))
    inv=(1-curve(n,334,20))/target+curve(n,334,20)/3.28
    return d,z,-266,tilt,mm,inv,6.3-4.95*curve(n,316,38),0,0
def pose(f,path):
    n=97+f
    d,z,phi,beta,mm,inv,stop,yaw,roll=path(f) if f<134 else after(n)
    # f134のシャッター頭にも横速度を残さない。方位成分だけ5次で5/8f前に送る。
    if 103<f<134:
        y=path(min(134.,f+.625*curve(f,103,30.375)))
        phi,yaw,roll=y[2],y[7],y[8]
    s=pr.scale(636+f)
    p=pr.FOOT+pr.ORBIT@Vector((s*d*cos(radians(phi)),s*d*sin(radians(phi)),s*z))
    q=pr.ORBIT@pr.lens(phi+90+yaw,beta,roll)
    ev=float(liftoff.APERTURE(n)[0])*curve(f,16,40)
    return p,q,mm,s/inv,stop,ev

def extend(fc,extra):
    pts=fc.keyframe_points
    orig=np.empty((len(pts),2),'f')
    pts.foreach_get('co',orig.ravel())
    assert len(pts)==257 and orig[-1,0]==16.
    pts.add(len(extra))
    pts.foreach_set('co',np.vstack((orig,np.asarray(extra,'f'))).ravel())
    for k in pts:k.interpolation='LINEAR'
    fc.update()

def bake(shot,folder):
    cam,sc=shot.cam,shot.sc
    sc.frame_end=END+16
    ch=c1.controls(cam)
    path,plan=approach()
    data={name:[] for name in ch}
    ev=[]
    prev=Quaternion([ch[f'rotation_quaternion[{i}]'].evaluate(16)for i in range(4)])
    for i in range(129,(END+16)*8+1):
        f=i/8
        p,q,lens,focus,stop,v=pose(f,path)
        if q.dot(prev)<0:q.negate()
        assert q.dot(prev)>.9999,(f,q,prev)
        prev=q
        for name,vals in [('location',p),('rotation_quaternion',q),('lens',[lens]),('dof.focus_distance',[focus]),
                   ('dof.aperture_fstop',[stop]),('clip_start',[.035])]:
            for j,value in enumerate(vals):data[f'{name}[{j}]'].append([f,value])
        ev.append([f,v])
    for name,fc in ch.items():extend(fc,data[name])
    exp,=[fc for fc in curves(sc.animation_data.action) if fc.data_path=='view_settings.exposure']
    extend(exp,ev)
    for owner in (cam,cam.data,sc):owner.animation_data.action.update_tag()
    terminal=camera_trace.sample(sc,END,END,G5)
    axis=pr.ORBIT@pr.lens(-176,0)@Vector((1,0,0))
    v=dict(velocity_world_m_s=[0.,0.,.95],angular_velocity_world_rad_s=list(axis*radians(.56)),lens_mm_s=0.,
           fov_x_rad_s=0.,fov_y_rad_s=0.,focus_m_s=0.,fstop_s=0.,exposure_ev_s=0.)
    patch=c1.patch(cam,END,v,terminal)
    prev=read(LAST/'qa/handles.json')
    c1.restore(cam,prev,0)
    for owner in (cam,cam.data):owner.animation_data.action.update_tag()
    patch.update(terminal=terminal,analytic=v,output=link.previous.values(cam,END))
    for t,r in [(0,prev),(END,patch)]:
        check=c1.measured({k:fc for k,fc in ch.items()if k in r['post']['channels']},t,.125,30,r['terminal'])
        assert check['rates']==r['post']['rates'] and not any(check['delta'].values())
        assert all(o['outer']==o['adjacent']for o in check['channels'].values())
        for fc in [exp,ch['clip_start[0]']]:assert len({fc.evaluate(t+j/512)for j in range(-128,129)})==1
    test=c1.verify_shift(cam,patch,terminal)
    assert max(test['max_eval_error'].values())==0
    for k,rows in read(LAST/'qa/track.json')['channels'].items():
        assert all(ch[k].evaluate(t)==v for t,v in rows)
    track=dict(exposure_ev=[[j/8,exp.evaluate(END+j/8)]for j in range(-128,129)],global_last=G5+END,original=END,
        step=.125,handles=patch['sha256'],original_radius=16,original_start=END-16,original_end=END+16,
        channels={k:[[i/8,fc.evaluate(END+i/8)]for i in range(-128,129)]for k,fc in ch.items()})
    for k,obj in [('approach',plan),('outgoing',patch),('shift',test),('track',track),('keys',dict(data,ev=ev))]:
        seal(folder/(k+'.json'),obj)
    shot.outgoing=patch
    return patch

def timing(shot):
    sc,c=shot.sc,shot.cape
    for i,h in enumerate((88.,63.,36.)):
        o=sc.objects[f'Swing arm {h}']
        start=49+16*i
        for j in range(start*8,(start+52)*8+1):
            key(o,j/8,**mobile.articulation(o,curve(j/8,start,51)))
        linear(o)
    hinges=sorted([o for o in sc.objects if o.name.startswith('Clamp hinge')],key=lambda o:o.name)
    assert len(hinges)==4
    for i,o in enumerate(hinges):
        for j in range(144*32,164*32+1):
            key(o,j/32,rotation_euler=(0.,0.,-2.55*curve(j/32+97,242.75+.105*i,17)))
        linear(o)
    for j in range(150*8,280*8+1):
        key(c.hero,j/8,location=(0,0,liftoff.altitude(j/8+97)))
    linear(c.hero)
    shot.hinges=hinges
