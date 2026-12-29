"""F756の露光中に発生する短い加速度のピークと投影差を原寸で評価。"""
from patch_curve import *


def rotation(q):
    w,x,y,z=(q/np.linalg.norm(q,axis=1)[:,None]).T
    return np.stack((1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w,
                     2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w,
                     2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y),axis=1).reshape(-1,3,3)


def inspect():
    src=TAKE/'qa/handles.json'
    report=read(src)
    t=np.linspace(755.75,756.25,4097)
    terminal=read(TAKE/'handoff.json')['terminal']
    delta=t-756
    def coords(ctx,kind,n):return np.stack([ctx[f'{kind}[{i}]']for i in range(n)],axis=1)
    def recon(kind):
        values={}
        rates={}
        for name,row in report[kind]['channels'].items():
            f,d,_=evaluate(row['keys'],t)
            values[name]=f
            rates[name]=d
        q=coords(values,'rotation_quaternion',4)
        dq=coords(rates,'rotation_quaternion',4)
        return dict(position=coords(values,'location',3),velocity=coords(rates,'location',3),matrix=rotation(q),
            spin=np.stack([camera_c1.world_spin(v,r)for v,r in zip(q,dq)]),lens=values['lens[0]'])
    def project(ctx,points):
        local=np.einsum('nki,nk->ni',ctx['matrix'],np.asarray(points)-ctx['position'])
        assert (local[:,2]<0).all()
        return local[:,:2]/(-local[:,2:])*ctx['lens'][:,None]*np.array([1280/36,-720/20.25])+[640,360]
    original=recon('pre')
    actual=recon('post')
    report_points={'beast':terminal['animal']['tripo::Head_1']['p'],'runner':terminal['B']['points']['Head'],
                   'shaft':terminal['B']['points']['butt'],'tip':terminal['B']['points']['tip']}
    root=np.asarray(terminal['position_m'])
    basis=np.asarray(terminal['camera_world'])[:3,:3]
    for depth in (8,16,40,200):
        for i in [-1,1]:
            for j in [-1,1]:
                report_points[f'{depth}_{i}_{j}']=root+depth*(basis@np.array([18*i/terminal['lens_mm'],10.125*j/terminal['lens_mm'],-1]))
    err={k:norm(project(actual,p)-project(original,p))for k,p in report_points.items()}
    speed=norm(actual['velocity'])
    spin=norm(actual['spin'])
    acc=norm(np.gradient(actual['velocity'],t/30,axis=0))
    accel=norm(np.gradient(actual['spin'],t/30,axis=0))
    # F756の被写体を空間に固定し、カメラ補正による差分のみを測る。
    result=dict(actual_range_mps=[speed.min(),speed.max()],angular_range_rad_s=[spin.min(),spin.max()],
        peak_acc_m_s2=[t[acc.argmax()],acc.max()],peak_ang_acc_rad_s2=[t[accel.argmax()],accel.max()],
        peak_displacement_m=norm(actual['position']-original['position']).max(),
        peak_projection_px={k:v.max()for k,v in err.items()},above_100_m_s2_s=float(np.count_nonzero(acc>100)/(8192*30)),
        frames=[t[0],t[-1]],samples=len(t),description='カメラのみの差。各被写体基準点をF756で空間に固定し、奥行8、16、40、200mで画面四隅の仮想点も比較。')
    folder=TAKE/'limit'
    folder.mkdir(exist_ok=True)
    plot(folder/'exposure.png','実ハンドルの露光内加速度と補正前後の画面差。被写体はF756の空間位置に固定。',t,[
          ('m/s',dict(speed=speed)),('m/s2',dict(acc=acc)),('rad/s',dict(spin=spin)),('rad/s2',dict(alpha=accel)),
          ('mm',dict(shift=norm(actual['position']-original['position'])*1000)),
          ('px',{k:err[k]for k in ['beast','runner','shaft','tip']})],[755.875,756,756.125])
    result['hashes']={str(p.relative_to(HOME)):digest(p) for p in [src,TAKE/'qa/validation.json',TAKE/'handoff.json',Path(__file__).resolve(),folder/'exposure.png']}
    save(folder/'exposure.json',result)
    print({k:v for k,v in result.items() if k not in ['hashes','description']})
    assert max(result['peak_projection_px'].values())<.02


if __name__=='__main__':inspect()
