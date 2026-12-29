"""I04e 接地時と胸の先行回旋を分け、手の引きと肘の反転をずらす。"""
import numpy as np
import math
from transition import interpolate,into_space,twist,unit,trace


def ease(t):
    u=np.clip(t,0.,1.)
    return u*u*u*(10+u*(6*u-15))


def arc(t,e,w):
    if t<=664 or t>=690:return e,w
    l1=np.linalg.norm(e)
    l2=np.linalg.norm(w-e)
    previous=twist(e,w)
    pull=ease((t-664)/11)* (1-ease((t-684.25)/3.625))
    # 助走中の胸の折り返しはF671とF679.75。F677で肩が沈む間、
    # 槍の重心は遅れて降り、F681以降のブロックで初めて引き切る。
    h=interpolate
    hand=.001*np.array([
        h(t,[(664,146,0),(672,121,-2.7),(677,107,-1.8),(680,99.5,-.7),(682,100.,1.4),(684.65,104.,0)]),
        h(t,[(664,-285,0),(672,-315,-3.9),(677,-332,-2.6),(680,-338,-2.65),(682.9,-351,-4.1),(684.6,-355.,0)]),
        h(t,[(664,222,0),(672,224,.7),(676.7,249,1.1),(678,249,-1.9),(681.6,234,-1.7),(684.85,244,0)])])
    # 肩と手の前後差を稼ぎ、柄と右手の局所姿勢を保つ。
    w=w+(hand-w)*pull
    # 上腕の伸びと踏み込み、振り抜きの旋回を別の時間で始める。
    k=t-688
    angle=interpolate(k,[(-16.,113,0),(-11.,117,1.),(-8.5,123,2.9),(-6.,128,.3),(-4.,125,-2.),(-3.5,122,-12),(-2.3,68,-51),(-1.3,32,-9.),(-.74,23.,-20.),(-.25,9.,-17.),(-.125,8.,3.),(0.,10.,21.)])
    theta=math.radians(previous+(angle-previous)*ease((t-673)/7))
    m=into_space(w)
    length=np.linalg.norm(w)
    along=(l1*l1-l2*l2+length*length)/(2*length)
    gap=math.sqrt(max(0,l1*l1-along*along))
    candidate=m.T@np.array([-gap*math.cos(theta),gap*math.sin(theta),along])
    if k<=0:return candidate,w
    # 離手後、上腕は肩を中心とする球面上をほぼ鉛直の面に沿って進む。
    d=interpolate(k,[(0,.1531,.023),(.45,.171,.054),(.92,.202,.069),(1.65,.229,.014),(2.,.230,0)])
    u=interpolate(k,[(0,.1731,-.026),(.4,.157,-.077),(.9,.109,-.109),(1.65,.047,-.047),(2.,.031,-.058)])
    direction=np.array([math.sqrt(max(0,l1*l1-d*d-u*u)),d,u])
    v=ease((k-.8)/1.)
    dest=unit((1-v)*direction+v*e)*l1
    return dest,dest+l2*unit(w-dest)


def inspect():
    from board import DEST,read
    seq=read(DEST/'cast03/grip.json')
    for r in seq:
        t=r['frame']
        if t<666 or t<684 and t%.5:continue
        e,w=np.array([r[k]for k in ('elbow_local','hand_local')])
        a,b=arc(t,e,w)
        print('%7.3f'%t,*np.round(np.r_[a,b, np.linalg.norm(b-w),r['shoulder'][2]+a[2]]*1000).astype(int),round(trace(a,b),1),round(twist(a,b),1))


if __name__=='__main__':inspect()


def install(sc):
    from mathutils import Vector
    from throw import world
    from runners import R,D,U,actors
    from timing import source
    from follow import replace
    arm,staff,arms=actors(sc)[2]
    upper,fore,hand=arms['R'][2]
    def components(v):
        return np.array([v.dot(axis)for axis in (R,D,U)])
    def vector(v):return R*float(v[0])+D*float(v[1])+U*float(v[2])
    top,lower,location,carrier=[],[],[],[]
    active=[o for o in sc.objects if o.type in ('MESH','CURVE','VOLUME') and not o.hide_viewport]
    for o in active:o.hide_viewport=True
    knots=np.arange(663,691.125,.125)
    keys=np.array([source(float(n))for n in knots])
    try:
        for k in range(int(keys[0])*8,math.ceil(keys[-1])*8+1):
            t=k/8
            f=float(np.interp(t,keys,knots))
            sc.frame_set(int(t),subframe=t%1)
            s,e,w=[world(arm,'R_'+j)for j in ('Upperarm','Forearm','Hand')]
            a,b=arc(f,components(e-s),components(w-s))
            a,b=vector(a),vector(b)
            top.append((t,(e-s).rotation_difference(a)@upper.rotation_quaternion))
            lower.append((t,(w-e).rotation_difference(b-a)@fore.rotation_quaternion))
            delta=s+b-w
            location.append((t,hand.location+delta))
            carrier.append((t,staff.location+delta if t<719.875 else staff.location.copy()))
        replace(upper,'rotation_quaternion',top)
        replace(fore,'rotation_quaternion',lower)
        replace(hand,'location',location)
        replace(staff,'location',carrier)
    finally:
        for o in active:o.hide_viewport=False
    return dict(count=len(top),start=top[0][0],end=top[-1][0])


def profile(sc,c,folder):
    # 原画に見えない肩と肘を同じ位置から追う。草と前を横切る他の走者を外した検査用側面。
    import time,bpy,grip
    from mathutils import Vector
    from runners import R
    from timing import source
    from throw import world
    arm,staff,body,wood=list(grip.actors(sc))[1]
    primary=sc.camera
    cam=bpy.data.cameras.new('Stride gauge')
    eye=bpy.data.objects.new(cam.name,cam)
    sc.collection.objects.link(eye)
    sc.camera=eye
    cam.lens=47.
    cam.clip_start=.01
    cam.dof.use_dof=False
    out=folder/'profile'
    out.mkdir(exist_ok=True)
    hidden=[]
    try:
        for o in sc.objects:
            if o.type not in ('MESH','VOLUME','CURVE') or o in (body,wood) or o.name.startswith('Hunter B'):continue
            hidden.append((o,o.hide_render,o.visible_camera))
            o.visible_camera=False
        t=source(686)
        sc.frame_set(int(t),subframe=t%1)
        waist=world(arm,'Waist')
        offset=6.57*R
        eye.location=Vector((waist.x,waist.y,-22.98))+offset
        eye.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
        for n in [675,678,680,682,684,685,687,688,689,690,691]:
            f=source(n)
            sc.frame_set(int(f),subframe=f%1)
            p=out/f'{n:04}.png'
            if p.with_suffix('.json').exists():
                assert c.digest(p)==c.read(p.with_suffix('.json'))['sha256']
                continue
            sc.render.filepath=str(p)
            start=time.monotonic()
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            dt=time.monotonic()-start
            c.write(p.with_suffix('.json'),dict(frame=n,source=f,sha256=c.digest(p),seconds=dt,
                    tracking='fixed at pelvis F686',view_offset=list(offset),camera=[list(v)for v in eye.matrix_world],
                    samples=sc.cycles.samples,lens=cam.lens,mb=sc.render.motion_blur_shutter))
            print('SHOT',p.name,dt,flush=True)
    finally:
        sc.camera=primary
        for o,mask,vis in hidden:o.visible_camera=vis
