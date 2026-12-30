"""模型から実機への周回。水平線と機体を撮影面で指定し、視点を三次元で解く。"""
import math

import numpy as np

END = 36
STEPS = 8
HEIGHT = 110.54
SENSOR = 36.


def gauge(camera,foot,scale):
    """姿勢と実寸から、水平線・ロケット下端・投影長・焦点と中心の差を得る。"""
    pose = np.array(camera['camera_world'])
    lens = camera['lens_mm']*1280./SENSOR
    yaw = math.atan2(pose[0,2],-pose[1,2])
    roll = math.atan2(pose[2,0],pose[2,1])
    horizon = 360.-lens*pose[2,2]/pose[2,1]
    x,y,d = pose[:3,:3].T@(foot-pose[:3,3])/scale
    bottom = 360.+lens*y/d
    top = 360.+lens*(y+pose[2,1]*HEIGHT)/(d+pose[2,2]*HEIGHT)
    offset = camera['focus_m']/scale + d + .5*HEIGHT*pose[2,2]
    return np.array([horizon,lens,roll,640.-lens*x/d,bottom,bottom-top,offset,yaw])


def trajectory(ends,spline):
    """両端の画角と速度を維持し、途中で空の移動と機体の拡大が逆戻りしない配分にする。"""
    first,last = ends[1],ends[END]
    v,w = [(ends[t+.25]-ends[t-.25])*2 for t in (1,END)]
    # 光学軸の水平線、焦点距離、ロール、機体下端X/Y、端から端の長さ、焦点の補正。
    rows = [[1,*first[:7]],
            [7,196.,1264.,.0008,636.,633.,519.,0.],
            [13,285.,1231.,.0003,638.,641.,534.,0.],
            [20,392.,1088.,0.,640.,651.,550.,0.],
            [25,457.,934.,0.,640.,656.,564.,0.],
            [29,482.,834.,0.,640.,651.,593.,-.35],
            [32,481.,789.,0.,640.,631.,637.,-.7],
            [END,*last[:7]]]
    sample = spline(rows,v[:7],w[:7])
    frames = np.arange(STEPS,END*STEPS+1)/STEPS
    values = np.array([sample(t) for t in frames])
    y,focal = values[:,:2].T
    dy = np.diff(y)*STEPS
    lens = (focal[1:]+focal[:-1])*.5
    # 水平線の上下と中央におけるパンの合成速度。最後の値は既存軌道への接線。
    a = np.hypot(v[0],first[1]*v[7])
    b = np.hypot(w[0],last[1]*w[7])
    s = (frames[1:]+frames[:-1]-2.)/(2.*(END-1))
    t = np.minimum(1.,s*1.51)
    def angles(rise):
        speed = a+rise*t*t*(3.-2.*t)+(b-a-rise)*s**16
        assert np.all(speed>np.abs(dy))
        return np.sqrt(speed**2-dy**2)/lens/STEPS
    low,high = 0.,b-a
    span = first[7]-last[7]
    assert angles(low).sum()<span<angles(high).sum()
    for _ in range(46):
        rise = (low+high)*.5
        if angles(rise).sum()<span:
            low = rise
        else:
            high = rise
    phi = first[7]-np.hstack([0.,np.cumsum(angles(rise))])
    assert abs(phi[-1]-last[7])<1.e-8
    return {t:np.append(row,angle) for t,row,angle in zip(frames,values,phi,strict=True)}


def mount(row,foot,scale):
    horizon,lens,roll,x,y,height,offset,yaw = row
    pitch = math.atan((horizon-360.)*math.cos(roll)/lens)
    c,s = np.cos([yaw,math.pi*.5+pitch,roll]),np.sin([yaw,math.pi*.5+pitch,roll])
    def rz(i):
        return np.array([[c[i],-s[i],0.],[s[i],c[i],0.],[0.,0.,1.]])
    R = rz(0)@np.array([[1.,0.,0.],[0.,c[1],-s[1]],[0.,s[1],c[1]]])@rz(2)
    # 画面内の下端を通る光線上に発射台があり、実機の先端も投影長を満たす位置。
    ray = np.array([(x-640.)/lens,(360.-y)/lens,-1.])
    depth = HEIGHT*(R[2,1]*lens+R[2,2]*(360.-y+height))/height
    position = foot-scale*depth*(R@ray)
    focus = scale*(depth-.5*HEIGHT*R[2,2]+offset)
    assert depth>0. and focus>0.
    return position,R,lens*SENSOR/1280.,focus

def controls(shot, rig, clock, keys):
    from mathutils import Matrix, Quaternion
    import orbit05

    def camera(t):
        return rig.camera_trace.sample(shot.sc,clock(t),rig.sim.END,rig.sim.OFFSET)

    pr = orbit05.pr
    foot = np.asarray(pr.FOOT)
    guards = {t:gauge(camera(t),foot,pr.scale(636+clock(t)))
              for f in (1,END) for t in (f-.25,f,f+.25)}
    plans = trajectory(guards,orbit05.spline)
    channels = orbit05.c1.controls(shot.cam)
    lookup = {c.as_pointer():name for name,c in channels.items()}
    # カメラ以外は機体・散水に合わせた元の時計。支点の拡大率も同じ時刻を使う。
    poses = {}
    samples = []
    for key,f in keys:
        if not 1.<f<END:
            continue
        q = clock(f)
        goal = plans[f]
        position,R,mm,focus = mount(goal,foot,pr.scale(636+q))
        reference = Quaternion([channels[f'rotation_quaternion[{i}]'].evaluate(q) for i in range(4)])
        turn = Matrix(R.tolist()).to_quaternion()
        if turn.dot(reference)<0:
            turn.negate()
        assert turn.dot(reference)>.995
        pose = {}
        for path,data in [('location',position),('rotation_quaternion',turn),
                          ('lens',[mm]),('dof.focus_distance',[focus])]:
            for i,value in enumerate(data):
                name = f'{path}[{i}]'
                assert name in channels
                pose[name] = float(value)
        poses[key] = pose
        if key.is_integer():
            # 露光の前に解いた座標を、Blender の評価後に再度計るために保持する。
            m = np.eye(4)
            m[:3,:3] = R
            m[:3,3] = position
            shot.reference05[int(key)].update(camera_world=m.tolist(),position_m=position.tolist(),
                                              focus_m=float(focus),lens_mm=float(mm))
        samples.append(dict(F=f,q=q,targets=goal.tolist()))
    def apply(fc,x,value):
        name = lookup.get(fc.as_pointer())
        return poses.get(x,{}).get(name,value)
    return apply,dict(foot=foot.tolist(),guards={str(f):v.tolist() for f,v in guards.items()},samples=samples)
