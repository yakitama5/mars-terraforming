"""I01g。各小穂を三角形ごとではなく、付け根を共有する一つの剛体として回す。"""
import numpy as np
import bedding
from bedding import clearance


def fit(src,target):
    # 49本の小穂の付け根から、軸の屈曲・慣性を追う回転を直交制約つきで解く。
    cross=src.swapaxes(1,2)@target
    u,d,v=np.linalg.svd(cross)
    u[:,:,2]*=np.sign(np.linalg.det(u@v))[:,None]
    return u@v


def roll_to_support(rotated,base,root,az,t):
    # 接地する方向に応じ、小穂の付け根を通る横軸の周りで回す。先端から地面へ当たる。
    a=np.deg2rad(az)
    d=np.array([-np.sin(a),-np.cos(a),0.])
    forward=rotated@d
    z=rotated[:,:,2]
    def turn(theta):
        s,c=np.sin(theta)[:,None],np.cos(theta)[:,None]
        p=base[:,None]+rotated+((c-1)*forward-s*z)[:,:,None]*d
        p[:,:,2]+=(c-1)*z+s*forward
        return p
    def gap(theta):
        return clearance(turn(theta).reshape(-1,3)+root).reshape(49,-1).min(1)
    g=gap(np.zeros(49))
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'design'))
    from support_plane import rotate_until_contact
    sys.path.pop(0)
    # 一度だけ浮き上がり、その後も重さで垂れる。接地の候補角を水平面で解き、傾斜分を再探索する。
    w=bedding.ease((t-542.28)/.89)
    desired=-w*(.12+.264*(np.arange(49)*17%49)/48)
    vertex=rotated+base[:,None]
    zero=bedding.ground(root+base)+.00035-root[2]
    zero=np.minimum(zero,vertex[:,:,2].min(1)-.0000001)
    pivot=base.copy()
    pivot[:,2]-=zero
    axis=np.tile((d[1],-d[0],0.),(49,1))
    _,bracket=rotate_until_contact(rotated+pivot[:,None],pivot,axis,desired)
    lo=np.where(g<.00035,0.,desired)
    hi=np.where(g<.00035,.93,0.)
    seed=np.clip(bracket,lo,hi)
    ok=gap(seed)>.00035
    lo,hi=np.where(ok,lo,seed),np.where(ok,seed,hi)
    for _ in range(20):
        mid=(lo+hi)*.5
        ok=gap(mid)>.00035
        hi=np.where(ok,mid,hi)
        lo=np.where(ok,lo,mid)
    return turn(hi)


def relax(xyz,root,az,profile,t,rest):
    # 倒れた後の戻りを長くし、実が一番上がる時刻をF544の露光中に保つ。
    q=t if t<543 else 543+.45*(t-543)
    p=bedding.relax(xyz,root,az,profile,q,rest)
    if t<=538:return p
    # 2点支持より先の軸がF544を頂点に反発。籾の頂点を個々に引き上げない。
    phase=max(0,t-543.12)
    rebound=.018*np.exp(-phase*1.01)*np.sin(1.19*phase)
    p[:,2]+=rebound*bedding.ease((xyz[:,2]-.347)/.268)
    from flex import bent
    src=xyz[288:].reshape(49,183,3)
    src=src-src[:,:6].mean(1,keepdims=True)
    target=p[288:].reshape(49,183,3)
    base=target[:,:6].mean(1)
    def orientation(raw):
        parts=raw[288:].reshape(49,183,3)
        return fit(src,parts-parts[:,:6].mean(1,keepdims=True))
    live=orientation(bent(xyz,az,profile))
    # 軸の屈曲と独立に小穂の荷重を受ける。回転群の最短側で漸増、大角度の反転を防ぐ。
    if t>541:
        settled=orientation(rest[1])
        dry=orientation(bent(xyz,az,bedding.GOAL))
        d=dry.swapaxes(1,2)@settled
        theta=np.arccos(np.clip((d.trace(axis1=1,axis2=2)-1)*.5,-1.,1.))
        cross=(d-d.swapaxes(1,2))/(2*np.maximum(np.sin(theta),1e-9)[:,None,None])
        u=bedding.ease((t-541.0)/1.93)*theta[:,None,None]
        live=live@(np.eye(3)+np.sin(u)*cross+(1-np.cos(u))*(cross@cross))
    v=src@live
    target[:]=roll_to_support(v,base,root,az,t) if t>542 else base[:,None]+v
    return p


def lay(sc,seed,c,folder,trial,path):
    import lens,tremor
    from pathlib import Path
    measured=bedding.read(bedding.BASE/'branch04/support.json')
    assert measured['solver']==c.digest(Path(__file__))
    assert measured['plane']==c.digest(Path(__file__).resolve().parents[1]/'design/support_plane.py')
    xyz=np.asarray(lens.GEOMETRY[0])*bedding.SCALE
    root=np.array(seed.location)
    rest=bedding.support(xyz,root,trial['azimuth'])
    plants=bedding.meadow(sc,seed,root,c,folder,rest)
    rim=c.bpy.data.lights['Late sun through oats']
    for t,v in ((541.,6.4),(542.,5.7),(543.25,1.65),(548.,1.48),(556.,0.)):
        rim.energy=v
        rim.keyframe_insert('energy',frame=t)
    events=list(trial['rows'])
    by_time={q['frame']:q for q in measured['rows']}
    for f in np.arange(543.125,547.01,.125):
        events.append(dict(events[-1],frame=float(f),before=0,impulse=0.,contact_increment_deg=0.))
    for e in events:
        if e['frame'] in by_time:
            stat=by_time[e['frame']]
            e.update(stat,ear_gap_mm=stat['ear_mm'][0])
    keys=seed.data.shape_keys
    def identity(e):
        return (tuple(e['curve']),max(541.,e['frame']))
    unique=sorted({identity(r)for r in events if r['bend_deg']})
    for i,state in enumerate(unique):
        key=seed.shape_key_add(name=f'Panicle {i:02}',from_mix=False)
        vertices=relax(xyz,root,trial['azimuth'],state[0],state[1],rest)
        key.data.foreach_set('co',(vertices/bedding.SCALE).astype('f').ravel())
        for row in events:
            key.value=float(identity(row)==state)
            key.keyframe_insert('value',frame=row['frame'])
    ad=keys.animation_data
    for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        for k in fc.keyframe_points:
            if 'Wind' in fc.data_path:k.co.y*=1-tremor.ease(k.co.x-541)
            k.interpolation='CONSTANT' if 'Wind' not in fc.data_path and k.co.x==trial['onset']-.125 else 'LINEAR'
        fc.update()
    c.write(folder/'reed.json',events)
    c.write(folder/'support.json',measured)
    return dict(file=str(path),sha256=c.digest(path),azimuth=trial['azimuth'],triangle=trial['triangle'],
                shutter_px=trial['shutter_px'],key=trial['key'],patch_roots=plants)
