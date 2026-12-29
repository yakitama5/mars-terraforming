"""時刻のハンドルも含めて共有する。1/8コマの差分と接点の実ハンドル微分は別に残す。"""
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
import camera_c1 as c1
import camera_trace as trace
from timing01 import START,END,CUT

BASE=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(BASE/'retake_v4/scene02'))
import prologue
prologue.Vector=Vector
A=START-CUT
B=END
POSE=['camera_world','projection','focus_m','fstop','clip_m','exposure_ev']
SPIN=[f'rotation_quaternion[{i}]' for i in range(4)]
LIE=[f'location[{i}]' for i in range(3)]


def construct(cameras,analytic):
    left,right=[e['curves'] for e in cameras]
    q=np.array([left[k]['0']['co'][1] for k in SPIN])
    d=np.array([right[k][str(2*B)]['co'][1] for k in LIE])
    d=d/np.linalg.norm(d)
    polarity=1 if q@np.array([right[k][str(2*B)]['co'][1] for k in SPIN])>0 else -1
    spin=c1.quaternion_rate(q,np.array(analytic['angular_velocity_world_rad_s']))
    velocity=dict(zip(LIE+SPIN,np.r_[d,spin]))
    assert left.keys()==right.keys(),(list(left),list(right))
    plan={}
    for name,source in left.items():
        ln={int(i)*.5:e for i,e in source.items()}
        rn={int(i)*.5:e for i,e in right[name].items()}
        assert rn[B]['interpolation']=='LINEAR'
        sign=polarity if name in SPIN else 1
        a=ln[A]['co'][1]
        b=rn[B]['co'][1]*sign
        if ln[A-1]['interpolation']=='LINEAR':
            v=a-ln[A-1]['co'][1]
        else:
            assert ln[A-1]['interpolation']=='BEZIER'
            v=c1.slope(ln[A]['left'],ln[A]['co'],1)
        u=2*(sign*rn[B+.5]['co'][1]-b)
        target=ln[0]['co'][1] if name not in LIE else velocity[name]*8/30
        target=float(np.float32(target))
        dy=4*velocity.get(name,0)/30
        unit=float(abs(np.spacing(np.float32(abs(target)+abs(dy)))))
        # 0.25 等の指数境界をまたぐときは中心も粗い側のULPに合わせる。
        target=round(target/unit)*unit
        delta=round(float(dy)/unit)*unit
        assert float(np.float32(target+delta))-target==target-float(np.float32(target-delta))
        knots=[dict(co=ln[t]['co'],left=ln[t]['left'],right=ln[t]['right'],
                    interpolation=ln[t]['interpolation']) for t in (A-2,A-1)]
        knots.extend([dict(co=[A,a],left=ln[A]['left'],right=[A+4,a+4*v],interpolation='BEZIER'),
            dict(co=[0,target],left=[-4,target-delta],right=[4,target+delta],interpolation='BEZIER'),
            dict(co=[B,b],left=[B-4,b-4*u],right=[B+.25,b+.25*u],interpolation='LINEAR')])
        for x,k in sorted(rn.items()):
            if x<=B:continue
            value=k['co'][1]*sign
            knots.append(dict(co=[x,value],left=[x-.125,value],right=[x+.125,value],interpolation='LINEAR'))
        plan[name]=knots
    return plan


def replace(cam,T,plan):
    old=c1.controls(cam)
    if 'clip_start[0]' not in old:cam.data.keyframe_insert(data_path='clip_start',frame=T)
    curves=c1.controls(cam)
    assert curves.keys()==plan.keys()
    measured={}
    for name,fc in curves.items():
        knots=plan[name]
        pts=fc.keyframe_points
        pts.clear()
        pts.add(len(knots))
        pts.foreach_set('co',np.array([[T+k['co'][0],k['co'][1]] for k in knots],dtype='f').ravel())
        for h,k in zip(pts,knots,strict=True):
            h.interpolation=k['interpolation']
            h.handle_left_type=h.handle_right_type='FREE'
            h.handle_left=T+k['left'][0],k['left'][1]
            h.handle_right=T+k['right'][0],k['right'][1]
        fc.update()
        c=pts[3]
        assert c.co.x==T and c.handle_left.x==T-4 and c.handle_right.x==T+4
        l=c1.slope(c.handle_left,c.co,30)
        r=c1.slope(c.co,c.handle_right,30)
        assert l==r,(name,l,r)
        measured[name]=dict(left=l,right=r,knots=[c1.record(k)for k in pts])
    q=np.array([measured[k]['knots'][3]['co'][1] for k in SPIN])
    rates={}
    for side in ('left','right'):
        omega=c1.world_spin(q,np.array([measured[k][side] for k in SPIN]))
        speed=[measured[k][side] for k in LIE]
        assert measured['lens[0]'][side]==measured['dof.focus_distance[0]'][side]==0.
        assert measured['dof.aperture_fstop[0]'][side]==measured['clip_start[0]'][side]==0.
        rates[side]=dict(velocity_world_m_s=speed,angular_velocity_world_rad_s=omega.tolist(),
             lens_mm_s=0.,fov_x_rad_s=0.,fov_y_rad_s=0.,focus_m_s=0.,fstop_s=0.,exposure_ev_s=0.)
    return dict(channels=measured,rates=rates,
                delta={k:float(np.linalg.norm(np.subtract(rates['left'][k],rates['right'][k])))for k in rates['left']})


def install(sc,T,cameras,analytic):
    prologue.END=T
    def observe(x):
        r=prologue.measure(sc,x+T)
        if x==0 and 'terminator_px' not in r:
            n=Vector(r['sun_direction'])
            u=n.cross(Vector((0,0,1))).normalized()
            v=n.cross(u)
            center=sc.objects['Mars'].matrix_world.translation
            clip=np.asarray(r['projection'])@np.linalg.inv(r['camera_world'])
            arc=[]
            for a in np.linspace(0,2*np.pi,96,endpoint=False):
                normal=u*np.cos(a)+v*np.sin(a)
                p=center+17400*normal
                if normal.dot(sc.camera.matrix_world.translation-p)>0:
                    xyzw=clip@np.r_[np.asarray(p),1.]
                    arc.append(([640,360]+xyzw[:2]/xyzw[3]*[640,-360]).tolist())
            r['terminator_px']=arc
        r['relative_frame']=x
        r['global_time_s']=(359+x)/30.
        return r
    outside=np.arange(-136,-127)/8 if T else np.arange(96,125)/8
    orig=[observe(float(x)) for x in outside]
    plan=construct(cameras,analytic)
    post=replace(sc.camera,T,plan)
    now=[observe(float(x)) for x in outside]
    matched={k:max(float(abs(np.subtract(a[k],b[k])).max())for a,b in zip(orig,now)) for k in POSE}
    print('STEP outside',matched,flush=True)
    assert max(matched.values())==0
    rows=[observe(i/8) for i in range(-122,123)]
    report=trace.measure(rows,T)
    fine=[observe(i/64) for i in range(-16,17)]
    for data in [rows,fine]:
        p=np.array([r['position_m']for r in data])
        speed=np.linalg.norm(np.diff(p,axis=0),axis=1)*30/(data[1]['frame']-data[0]['frame'])
        uv=np.array([r['mars_center_px'] for r in data])
        d=np.diff(uv,axis=0)
        assert speed.min()>0 and all(r['exposure_ev']==rows[0]['exposure_ev'] for r in data)
        print('VERIFIED path',len(data),speed.min(),speed.max(),'Mars pixels',d.max(axis=0),d.min(axis=0),flush=True)
    report.update(fps=30,post=post,plan=plan,unchanged=matched,fine=fine)
    return report
