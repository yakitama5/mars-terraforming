"""Blenderから読み戻した実ハンドルを時間の3次式として解き直して速度を照合。"""
from patch_movie import *
from score import norm
import camera_c1


def evaluate(keys,times):
    values=[]
    rates=[]
    width=[]
    for a,b in zip(keys,keys[1:]):
        start,end=a['co'][0],b['co'][0]
        x=times[(times>=start)&(times<end if end<times[-1]else times<=end)]
        if a['interpolation']=='LINEAR':
            y=np.interp(x,[start,end],[a['co'][1],b['co'][1]])
            slope=np.full_like(x,camera_c1.slope(a['co'],b['co'],30))
        else:
            p=np.array([a['co'],a['right'],b['left'],b['co']])
            # 非線形の時間軸。単調性を確認し、t(u)=fの根を二分する。
            def calc(u):
                v=1-u
                return np.stack((v**3,3*v*v*u,3*v*u*u,u**3),axis=1)@p
            lo=np.zeros_like(x)
            hi=lo+1.
            for _ in range(52):
                u=(lo+hi)*.5
                low=calc(u)[:,0]<x
                lo=np.where(low,u,lo)
                hi=np.where(low,hi,u)
            v=1-u
            derivative=np.stack((3*v*v,6*v*u,3*u*u),axis=1)@np.diff(p,axis=0)
            assert min(derivative[:,0])>0
            width.append(float(min(derivative[:,0])))
            y=calc(u)[:,1]
            slope=30*derivative[:,1]/derivative[:,0]
        values.append(y)
        rates.append(slope)
    return np.concatenate(values),np.concatenate(rates),width


def pack(p,t,keys):
    data={}
    rates={}
    errors={}
    for name,item in p[keys]['channels'].items():
        v,d,width=evaluate(item['keys'],t)
        values=p['output'if keys=='post'else'input'][name]
        delta=float(abs(v-values).max())
        errors[name]=dict(max_error=delta,min_dt_du=width)
        assert delta<.00001,(name,delta)
        data[name]=v
        rates[name]=d
    collect=lambda obj,key,n:np.stack([obj[f'{key}[{i}]']for i in range(n)],axis=1)
    q=collect(data,'rotation_quaternion',4)
    dq=collect(rates,'rotation_quaternion',4)
    spin=np.array([camera_c1.world_spin(a,b)for a,b in zip(q,dq)])
    v=collect(rates,'location',3)
    lens=data['lens[0]']
    dl=rates['lens[0]']
    return dict(values={k:x.tolist() for k,x in data.items()},errors=errors,raw_slope={k:x.tolist()for k,x in rates.items()},
        velocity=v.tolist(),speed=norm(v).tolist(),omega=spin.tolist(),spin=norm(spin).tolist(),
        field_x=(-36*dl/(lens**2+18**2)).tolist(),field_y=(-20.25*dl/(lens**2+10.125**2)).tolist())


def inspect():
    qa=TAKE/'qa'
    patch=read(qa/'handles.json')
    t=np.asarray(patch['frames'])
    old=pack(patch,t,'pre')
    new=pack(patch,t,'post')
    before,after=patch['pre'],patch['post']
    assert patch['sha256']==camera_c1.fingerprint(after['channels'])
    check=[]
    for name,controls in after['channels'].items():
        p,a,b,c,q=controls['keys']
        z=before['channels'][name]['keys']
        assert [r['co']for r in controls['keys']]==[r['co']for r in z]
        assert a['interpolation']==b['interpolation']=='BEZIER'
        assert a['right_type']==b['left_type']==b['right_type']==c['left_type']=='FREE'
        assert camera_c1.slope(b['left'],b['co'],30)==camera_c1.slope(b['co'],b['right'],30)==controls['left']==controls['right']
        assert controls['outer']==controls['adjacent']
        check.append(dict(channel=name,dy=controls['dy'],dt=controls['dt'],slope=controls['left'],outer=controls['outer']))
    assert len(check)==10
    assert not any(after['delta'].values())
    assert after['rates']==patch['shift']['measured']['rates']
    limits=dict(velocity_world_m_s=.003,angular_velocity_world_rad_s=.00018,fov_x_rad_s=.00018,fov_y_rad_s=.00018)
    assert all(patch['analytic_error'][k]<limit for k,limit in limits.items())
    assert min(new['speed'])>16 and min(new['spin'])>.08
    delta=np.stack([np.subtract(new['values'][f'location[{i}]'],old['values'][f'location[{i}]'])for i in range(3)],axis=1)
    trace=read(BASE/'qa/continuity.json')
    for row in trace['samples']:
        if row['f'] not in (755.,755.75,755.875,756.,756.125,756.25,757.):continue
        actual=next(a for a in patch['evaluated']if a['frame']==row['f'])
        assert camera_c1.fingerprint(row['lamps'])==actual['lights']
        assert row['staff']['B']['matrix_world']==actual['staff']
        p=np.array(row['rigs']['animal']['bones']['tripo::Head_1'])[:3,3]
        assert norm(p-actual['animal'])<.00001
    report=dict(t=t.tolist(),old=old,new=new,summary=check,max_position_delta_m=norm(delta).max(),
        max_lens_delta_mm=float(np.max(abs(np.subtract(new['values']['lens[0]'],old['values']['lens[0]'])))),
        checked_poses=len(patch['evaluated']),handle_sha=patch['sha256'],errors=patch['analytic_error'])
    save(qa/'slope.json',report)
    tables=[]
    for axis in range(3):
        tables.append(('v'+str(axis)+' m/s',{k:np.asarray(r['velocity'])[:,axis]for k,r in [('linear',old),('actual',new)]}))
    for axis in range(3):
        tables.append(('w'+str(axis)+' rad/s',{k:np.asarray(r['omega'])[:,axis]for k,r in [('linear',old),('actual',new)]}))
    for label,k in [('mm/s','lens[0]'),('focus m/s','dof.focus_distance[0]'),('fstop/s','dof.aperture_fstop[0]')]:
        tables.append((label,{tag:r['raw_slope'][k]for tag,r in [('linear',old),('actual',new)]}))
    for label,k in [('fov-x rad/s','field_x'),('fov-y rad/s','field_y'),('m/s','speed')]:
        tables.append((label,{tag:r[k]for tag,r in [('linear',old),('actual',new)]}))
    plot(qa/'slope.png','実ハンドルから解いた時間微分。旧直線と本番02。F756の露光±0.25f、縦線が両端と中央。',t,tables,[755.875,756,756.125])
    print('CURVE',report['max_position_delta_m'],report['max_lens_delta_mm'],flush=True)


if __name__=='__main__':inspect()
