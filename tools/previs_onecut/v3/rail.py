"""Scene 2 の最終フレームを越えて動かすカメラ。絞り、位置、役者はフレーム中心で保持する。"""
import json
import math
import numpy as np


def extend(sc):
    import bpy
    from mathutils import Quaternion,Vector
    from retime import curves
    from flight import key

    camera=sc.camera
    def sample(f):
        sc.frame_set(int(f),subframe=f%1.)
        return camera.matrix_world.copy()
    initial=sample(1.)
    old=sample(717.)
    start=sample(717.25)
    last=sample(718.)
    delta=last.translation-old.translation
    q0=last.to_quaternion()
    spin=q0@old.to_quaternion().inverted()
    if spin.w<0:
        spin.negate()
    # acos(w) は1フレームあたりの微小回転で桁落ちする。
    axis=Vector(spin[1:])
    angle=2*math.atan2(axis.length,spin.w)
    if delta.length<.05 or angle<1.e-5:
        raise ValueError('終端2フレームのカメラ移動を復元できない')
    rail=bpy.data.objects.new('Tracking shot beyond the meadow',None)
    sc.collection.objects.link(rail)
    rail.rotation_mode='QUATERNION'
    key(rail,717.25,location=start.translation,rotation_quaternion=start.to_quaternion())
    for t in (-.25,0.,.25,1.,2.,3.):
        q=Quaternion(axis.normalized(),angle*t)@q0
        key(rail,718+t,location=last.translation+delta*t,rotation_quaternion=q)
    for fc in curves(rail.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation='LINEAR'
    # 旧版の最後の試写露光は717.25で終わる。それ以前の評価には触れない。
    con=camera.constraints.new('COPY_TRANSFORMS')
    con.name='Exit to twilight'
    con.target=rail
    # 隣接する2キーを挿すと同一時刻扱いで上書きされる。無効区間は最初から一定。
    for f,v in [(1.,0.),(717.251,1.)]:
        con.influence=v
        con.keyframe_insert('influence',frame=f)
    for fc in curves(camera.animation_data.action):
        if fc.data_path==con.path_from_id('influence'):
            for k in fc.keyframe_points:
                k.interpolation='CONSTANT'
    for f,base in ((1.,initial),(717.,old),(717.25,start),(718.,last)):
        m=sample(f)
        if np.max(np.abs(np.subtract(m,base)))>1.e-6:
            raise RuntimeError(('境界補正の影響範囲を逸脱',f))
    sc.frame_set(1)


def verify(folder):
    pose=json.loads((folder/'camera.json').read_text())['rows']
    frames={r['frame']:r for r in pose[-2:]+json.loads((folder/'subframes.json').read_text())[-4:]}
    result=check(frames)
    (folder/'camera_exit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    if result['errors']:
        raise ValueError(result['errors'])
    return result


def envelope(sc,folder):
    """草の内部時計、風、消散中の蹴り土について、実際の補間値を保存。"""
    import bpy
    from retime import curves
    clock=[]
    for group in bpy.data.node_groups:
        if 'field layer' not in group.name or not group.animation_data or not group.animation_data.action:
            continue
        for fc in curves(group.animation_data.action):
            path=fc.data_path
            if not path.endswith('.default_value') or not 600<fc.evaluate(718)<660:
                continue
            clock.append((group.name,path,fc))
    times=[716.,717.,717.75,718.,718.25,719.,720.,721.,724.]
    clocks=[dict(group=name,property=path,values=[fc.evaluate(f) for f in times])
            for name,path,fc in clock]
    subjects=[o for o in sc.objects if o.type=='VOLUME' and o.name.startswith(('Footstep ','Contact plume')) and not o.hide_render]
    effect=[]
    for f in (717.75,718.,718.25):
        sc.frame_set(int(f),subframe=f%1.)
        active={o.name:dict(xyz=list(o.matrix_world.translation),scale=list(o.scale),alpha=o.color[3])
                for o in subjects if not o.hide_render}
        wind={k.name:k.value for k in sc.objects['Steppe 0'].data.shape_keys.key_blocks if 'Wind' in k.name}
        effect.append(dict(frame=f,wind=wind,dust=active))
    sc.frame_set(718)
    result=dict(times=times,clocks=clocks,shutter=effect,grass_seed=206508,dust_seed=51633)
    if clocks:
        sample=np.array([item['values'] for item in clocks])
        result.update(evaluated_clock=sample[0,3],evaluated_rate=(sample[0,4]-sample[0,2])*60.,
                      max_clock_difference=float(np.max(np.ptp(sample,axis=0))))
    (folder/'field_exit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))


def check(frames):
    from boundary import step
    times=[717.,717.25,717.5,717.75,718.,718.25]
    target=step(frames[717],frames[718],1/30)
    values=[]
    errors=[]
    for a,b in zip(times,times[1:]):
        velocity=step(frames[a],frames[b],1/120)
        for name,tol in [('velocity_m_s',.003),('spin_rad_s',.00018)]:
            v=np.array(velocity[name])
            ref=np.array(target[name])
            error=np.linalg.norm(v-ref)
            if not np.isfinite(error) or (a>=717.75 and error>tol) or error>.22*np.linalg.norm(ref):
                errors.append([a,b,name,float(error)])
        values.append(dict(start=a,end=b,**velocity))
    return dict(frame=718,method='F0717からF0718までの変位と角変位を基準に、露光の前半・後半を別に検査。',
                exposure=[717.75,718.25],target=target,intervals=values,
                errors=errors,verdict='FAIL' if errors else 'PASS')
