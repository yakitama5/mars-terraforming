"""Scene 2 の降下全域の照合。v3 実測と前作の終端から独立に復元し、誤った凍結を回帰検査する。"""
from score import *
from sheets import OLD,S1


def smooth(f):
    x=np.clip(f,0,1)
    return x**3*(10-15*x+6*x*x)


def unit(x):
    return x/norm(x)


def slerp(a,b,t):
    a,b=unit(a),unit(b)
    if a@b<0:b=-b
    theta=math.acos(np.clip(a@b,-1,1))
    if theta<1e-7:return unit((1-t)*a+t*b)
    return unit(math.sin((1-t)*theta)*a+math.sin(t*theta)*b)


def frames(path):
    return {r['frame']:r for r in read(path/'camera.json')['rows']}


def certificates(track,v3,entry):
    tests=[]
    for f in range(1,342):
        src,actual=v3[f],track[f]
        mix=smooth(f/35)
        # v3 の追加の横オフセットは v4 では使わない。拡張区間の視線は別途照合。
        xyz=(1-mix)*np.asarray(entry['position_m'])+mix*np.asarray(src['position_m'])-smooth((f-310)/64)*np.array([.017,-.058,.008])
        q=slerp(np.array(entry['rotation_quaternion_wxyz']),np.array(src['rotation_quaternion_wxyz']),mix)
        rot=2*math.acos(min(1,abs(q@unit(np.array(actual['rotation_quaternion_wxyz'])))))
        target=2*np.arctan(src['sensor_mm']*np.array([1,9/16])/(2*src['lens_mm']))
        tests.append(dict(f=f,xyz_m=norm(xyz-actual['position_m']),attitude_rad=rot,
               fov_x_rad=abs(target[0]-actual['fov_x_rad']),fov_y_rad=abs(target[1]-actual['fov_y_rad']),
               reference_m=xyz.tolist(),reference_q=q.tolist(),reference_fov=target.tolist()))
    return tests


def metrics(track,lo,hi,step=.125):
    ticks=np.arange(lo,hi+.0001,step)
    get=lambda k:np.asarray([track[f][k]for f in ticks])
    p=get('position_m')
    q=get('rotation_quaternion_wxyz')
    q/=norm(q)[:,None]
    rate=30/step
    rot=2*np.arccos(np.clip(abs(np.sum(q[1:]*q[:-1],axis=1)),0,1))*rate
    v=np.diff(p,axis=0)*rate
    acceleration=np.diff(v,axis=0)*rate
    fov=np.column_stack((get('fov_x_rad'),get('fov_y_rad')))
    focal=np.diff(fov,axis=0)*rate
    def peak(a,t):
        i=np.argmax(a)
        return dict(value=float(a[i]),f=float(t[i]))
    return dict(speed_m_s=peak(norm(v),ticks[1:]),acc_m_s2=peak(norm(acceleration),ticks[1:-1]),
                angular_rad_s=peak(rot,ticks[1:]),fov_x_rad_s=peak(abs(focal[:,0]),ticks[1:]),fov_y_rad_s=peak(abs(focal[:,1]),ticks[1:]),
                frozen_after_60=[float(f) for f,u in zip(ticks[1:],norm(v))if f>=60 and u==0])


def plot_motion(qa,current,previous,v3):
    for lo,hi,label in [(0,405,'full'),(28,64,'entry'),(206,262,'sky'),(308,375,'bridge')]:
        ticks=np.arange(lo,hi+.001,.125)
        p=np.asarray([current[f]['position_m']for f in ticks])
        v=np.asarray([current[f]['velocity_world_m_s']for f in ticks])
        w=np.degrees([current[f]['angular_velocity_world_rad_s']for f in ticks])
        focus=np.asarray([current[f]['focus_m']for f in ticks])
        def axes(z):return dict(X=z[:,0],Y=z[:,1],Z=z[:,2],length=norm(z))
        def prop(k):return np.asarray([current[t][k]for t in ticks])
        panels=[('world m',axes(p)),('velocity m/s',axes(v)),('acc m/s2',axes(speed(v))),
                ('deg/s',axes(w)),('deg/s2',axes(speed(w))),('view axis',axes(-prop('camera_world')[:,:3,2])),
                ('FOV deg',{k:np.degrees(prop('fov_'+k+'_rad'))for k in 'xy'}),
                ('FOV deg/s',{k:np.degrees(prop('fov_'+k+'_rad_s'))for k in 'xy'}),
                ('focus m',{'focus':focus})]
        plot(qa/f'descent_{label}.png','カメラの高さ・移動・視線・画角 ／ 1/8 コマ。縦線はレール切替、稜線初出、草の切替など。',ticks,panels,[35,56,214,249,250,292,306,310,340.75,341,354,372])
    t=np.arange(1,381)
    def errors(track):
        p=np.array([track[i]['position_m']for i in t])
        return p[:,2],norm(np.gradient(p,axis=0))*30
    a,b,c=[errors(r)for r in [v3,previous,current]]
    plot(qa/'fault.png','回帰検査 ／ v3、誤った静止04、修正後の静止06。前半の凍結・瞬間移動を検出。',t,[
       ('world Z',{'v3':a[0],'still04':b[0],'still06':c[0]}),
       ('m/s',{'v3':a[1],'still04':b[1],'still06':c[1]}),
       ('m/s',{'v3':a[1],'still06':c[1]})],[35,36,57,214,249,341,372])


def audit(take):
    current=frames(take)
    old=frames(OLD)
    previous=frames(OUT/'still04')
    entry=read(S1/'handoff.json')['terminal']
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    ticks=np.array(list(current))
    assert len(ticks)==(GUARD+1)*8+1 and np.all(np.diff(ticks)==.125)
    bounds=dict(xyz_m=.00001,attitude_rad=.000002,fov_x_rad=.000001,fov_y_rad=.000001)
    results={}
    for key,track in [('before',previous),('now',current)]:
        test=certificates(track,old,entry)
        stats={k:max(r[k]for r in test)for k in bounds}
        bad=[r['f']for r in test if any(r[k]>tol for k,tol in bounds.items())]
        movement=metrics(track,0,405,.25)
        results[key]=dict(maxima=stats,failed_frames=bad,quarter=movement)
        if key=='before':
            assert 214 in bad and 249 in bad and 340 in bad
            assert movement['frozen_after_60'] and movement['speed_m_s']['value']>100
        else:
            assert not bad,(stats,bad[:5])
            results[key]['checks']=test
    smoothness=metrics(current,0,405)
    assert not smoothness['frozen_after_60']
    assert smoothness['speed_m_s']['value']<16
    assert smoothness['angular_rad_s']['value']<.55
    assert max(smoothness['fov_'+k+'_rad_s']['value']for k in 'xy')<.16
    for f in ticks:
        a=current[f]
        mat=np.array(a['camera_world'])
        assert np.isfinite(mat).all() and np.linalg.norm(mat[:3,:3].T@mat[:3,:3]-np.eye(3))<.00001
        assert np.linalg.det(mat[:3,:3])>0 and max(a['projection_error_rad'])<.00001
        assert abs(a['global_time_s']-(f+359)/30)<1.e-8
        if f>=341 and f in previous:
            for k in ['camera_world','projection','fov_x_rad','fov_y_rad','lens_mm','focus_m','fstop','exposure_ev','static_ground_px']:
                assert a[k]==previous[f][k],(f,k)
        if f>=405:assert all(a[k]==v for k,v in previous[f].items()),f
    # 正規化した投影行列・FOVは各時刻のレンズに整合。補間は端点も含めて再検査。
    for f in ticks[(ticks>=0)&(ticks<=341)]:
        a=current[f]
        lo=f-f%.5
        hi=lo+.5
        u=(f-lo)/.5
        p=(1-u)*np.asarray(current[lo]['position_m'])+u*np.asarray(current[hi]['position_m'])
        q=slerp(np.asarray(current[lo]['rotation_quaternion_wxyz']),np.asarray(current[hi]['rotation_quaternion_wxyz']),u)
        assert norm(p-a['position_m'])<.00001
        assert abs(q@unit(np.asarray(a['rotation_quaternion_wxyz'])))>1-1.e-10
        target=2*np.arctan(a['sensor_mm']*np.array([1,9/16])/(2*a['lens_mm']))
        assert max(abs(target[k]-a['fov_'+name+'_rad'])for k,name in enumerate('xy'))<1.e-6
    info=dict(ticks=len(current),limits=bounds,integer_checks=results,subframe=smoothness,
              join=metrics(current,336,346),v3_sha256=digest(OLD/'camera.json'),entry_sha256=digest(S1/'handoff.json'),
              corrected_sha256=digest(take/'camera.json'),faulty_sha256=digest(OUT/'still04/camera.json'),
              identical_transform_from=341,identical_all_fields_from=405)
    full=metrics(current,0,756.25)
    assert all(535.75<=f<=545.375 for f in full['frozen_after_60'])
    info['full']=full
    save(qa/'descent.json',info)
    plot_motion(qa,current,previous,old)
    print('ORIGINAL',results['before']['maxima'],len(results['before']['failed_frames']))
    print('RESTORED',results['now']['maxima'],smoothness,info['join'])


if __name__=='__main__':audit(OUT/sys.argv[1])
