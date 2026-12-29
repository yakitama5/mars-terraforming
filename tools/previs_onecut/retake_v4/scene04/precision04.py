"""単精度の位置差分、保存した実ハンドルの片側二次差分、実接線を別々に記録。"""
from exposure04 import *
def one_sided(original,edge):
    t=original['frame']+np.arange(-2048,2049)/8192
    post=original['post']
    z={k:evaluate(v['keys'],t)[0]for k,v in post['channels'].items()}
    n=2048
    take=lambda root,m:np.column_stack([z[f'{root}[{i}]']for i in range(m)])
    p=take('location',3)
    q=take('rotation_quaternion',4)
    q/=np.linalg.norm(q,axis=1,keepdims=True)
    lens=z['lens[0]']
    def delta(i):
        u,v=q[n],q[n+i]
        b=float(u@v)
        a=u[0]*v[1:]-v[0]*u[1:]-np.cross(v[1:],u[1:])
        if b<0:b=-b;a=-a
        d=np.linalg.norm(a)
        omega=a*(2*math.atan2(d,b)/max(1.e-30,d))
        def diff(x):return x[n+i]-x[n]
        return dict(velocity_world_m_s=diff(p),angular_velocity_world_rad_s=omega,
            lens_mm_s=diff(lens),fov_x_rad_s=diff(2*np.arctan(18./lens)),
            fov_y_rad_s=diff(2*np.arctan(10.125/lens)),focus_m_s=diff(z['dof.focus_distance[0]']),
            fstop_s=diff(z['dof.aperture_fstop[0]']),exposure_ev_s=0.)
    def derive(j):
        d=delta(j);e=delta(2*j)
        return {k:np.asarray((4*v-e[k])*(30*8192/(2*j))).tolist()for k,v in d.items()}
    def diff(a,b):
        return {k:float(np.linalg.norm(np.subtract(a[k],b[k])))for k in a}
    slope=post['rates']['left']
    assert slope==post['rates']['right']
    def report(l,r):
        return dict(left=l,right=r,gap=diff(l,r),left_error=diff(l,slope),right_error=diff(r,slope))
    precise={str(j/8192):report(derive(-j),derive(j))for j in (1024,512,256,128,64,32,16,8,4,2,1)}
    raw=edge['one_sided']
    actual={str(h):report(raw['left_'+str(h)],raw['right_'+str(h)])for h in (.25,.125)}
    result=dict(tangent=slope,empirical=actual,bezier=precise)
    print(edge['terminal']['frame'],[(k,row['gap']['velocity_world_m_s'],row['gap']['angular_velocity_world_rad_s'])for k,row in [*actual.items(),*list(precise.items())[::3]]])
    final=list(precise.values())[-1]['gap']
    assert final['velocity_world_m_s']<.003 and final['angular_velocity_world_rad_s']<.00018
    return result
if __name__=='__main__':
    path=CACHE/'survey01'
    data=read(path/'trace.json')['edges']
    old=read(PREVIOUS/'qa/handles.json')
    new=read(path/'controls.json')
    dump(path/'derivatives.json',dict(entry=one_sided(old,data['0']),exit=one_sided(new,data['636'])))
