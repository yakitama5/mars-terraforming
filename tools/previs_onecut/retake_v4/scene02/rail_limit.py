"""終端のカーブ接線、一定刻みの差分、Blenderの線形キー区間の傾きを分離する。"""
from replay import *
from score import norm


def inspect(take):
    rig=read(take/'qa/continuity.json')
    design=rig['analytical']
    camera=read(take/'camera.json')
    centers={r['frame']:r for r in camera['rows']}
    curve=np.array(design['rail'])
    slopes=np.array(design['derivatives_per_frame'])
    x,y=curve[:,0],curve[:,1:]
    D,R,U=[np.asarray(a)for a in (design['forward'],design['right'],[0,0,1])]
    stage=np.asarray(design['stage_rotation'])
    def solve(f):
        i=np.searchsorted(x,f)-1
        h=x[i+1]-x[i]
        s=(f-x[i])/h
        blend=s*s*(3-2*s)
        r,d,z,az,el,lens,focus,stop=(1-blend)*y[i]+blend*y[i+1]+h*s*(1-s)*((1-s)*slopes[i]-s*slopes[i+1])
        p=[-.247,-1.037,-24]+D*(design['target_speed']*(f-541)/30-7.95+d)+R*(1.45+r)
        u,v,_=(p-design['stage_origin'])@stage
        radius=np.hypot(u,v*.78)
        assert 13<radius<43 and v<57
        a=(radius-13)/44
        p[2]+=z+.038*np.sin(u*.33+v*.21)+.031*np.cos(v*.48-u*.19)+a*a*(3-2*a)*(.98*np.sin(u*.064+v*.054+.75*np.sin(v*.018))+.76*np.cos(v*.088-u*.048))
        az,el=np.radians([az,el])
        gaze=(np.cos(az)*D+np.sin(az)*R)
        gaze/=norm(gaze)
        direction=gaze*np.cos(el)+U*np.sin(el)
        right=np.cross(gaze,U)
        m=np.stack((right,np.cross(right,direction),-direction),axis=1)
        optics=np.r_[lens,2*np.arctan(np.array([18,10.125])/lens),focus,stop]
        return p,m,optics
    def actual(f):
        a=centers[f]
        return np.array(a['position_m']),np.array(a['camera_world'])[:3,:3],np.array([a[k]for k in ['lens_mm','fov_x_rad','fov_y_rad','focus_m','fstop']])
    def measure(provider,a,b):
        p,m,x=provider(a)
        q,n,y=provider(b)
        k=30/(b-a)
        z=n@m.T
        skew=(z-z.T)*.5
        return dict(velocity_world_m_s=((q-p)*k).tolist(),angular_velocity_world_rad_s=(skew[[2,0,1],[1,2,0]]*k).tolist(),
                    lens_mm_s=(y[0]-x[0])*k,fov_x_rad_s=(y[1]-x[1])*k,fov_y_rad_s=(y[2]-x[2])*k)
    def error(values):return {k:float(norm(np.atleast_1d(np.subtract(v,design[k]))))for k,v in values.items()}
    samples=[]
    for i in range(1,12):
        h=2.**-i
        val=measure(solve,756-h,756+h)
        row=dict(step=h,analytic_center=val,bias=error(val))
        if h>=.125:
            calc=measure(actual,756-h,756+h)
            row.update(measured=calc,observed=error(calc))
        samples.append(row)
    key_errors=[]
    for f in np.arange(755,757.01,.125):
        p,m,lens_a=actual(f);q,n,lens_b=solve(f)
        key_errors.append(dict(f=f,position_m=norm(p-q),matrix_max=abs(m-n).max(),lens_mm=abs(lens_a[0]-lens_b[0])))
    assert max(r['position_m']for r in key_errors)<.00002
    assert max(r['matrix_max']for r in key_errors)<.000003
    assert samples[-1]['bias']['velocity_world_m_s']<.00005
    assert samples[-1]['bias']['angular_velocity_world_rad_s']<.00001
    before=measure(actual,755.875,756)
    after=measure(actual,756,756.125)
    save(take/'qa/tangent_limit.json',dict(steps=samples,keys=key_errors,linear_interval_before=before,linear_interval_after=after,
         note='解析軌道のみ刻みを縮めて極限を検査。実キー間は線形であり微小な傾き差がある。次作では同じ0.125fキーを引き継ぎ、両側の同じ刻みで比較。'))
    print('LIMIT',samples[2]['bias'],samples[-1]['bias'],'keys',max(k['position_m']for k in key_errors),flush=True)


if __name__=='__main__':inspect(OUT/'final01')
