"""地表に横たわる茎の2支持点と49本の小穂。芒が地面に当たると穂軸まわりに逃がす。"""
import numpy as np
from settle import ground,ease,pose,GOAL,SCALE,BASE,EARTH,read


def clearance(x):
    return x[:,2]-ground(x)


def support(xyz,root,az):
    free=pose(xyz,root,az,GOAL)+root
    center=free[:288].reshape(48,6,3).mean(1)
    axis_s=xyz[:288,2].reshape(48,6).mean(1)
    axis=clearance(center)
    # 根を動かさず、茎の節、穂首と先を別々に支持。下側の茎は足裏から受けた曲率を残す。
    s=xyz[:,2]
    height=np.interp(s,[.09,.18,.22,.267,.322,.39,.46,.54,.625,.76],[.02,.010,.003,.008,.002,.016,.018,.015,.011,.008])
    low=np.interp(s,axis_s,axis)
    out=free.copy()
    out[:,2]+=(height-low)*ease((s-.105)/.105)
    # 茎の2箇所で軸外周が接地。軸そのものを地表に押し潰さない。
    for a,b in ((.197,.245),(.305,.347)):
        sel=(s[:288]>=a)&(s[:288]<=b)
        where=sel.nonzero()[0]
        k=where[clearance(out[where]).argmin()]
        w=ease(1-np.abs(s-s[k])/.045)
        out[:,2]+=w*(.00025-clearance(out[[k]])[0])
    # 小穂は付け根から左右へ回り、実や芒のどちらかが先に当たるところで止まる。
    parts=out[288:].reshape(49,183,3)
    roots=parts[:,:6].mean(1)
    d=np.array([-np.sin(np.radians(az)),-np.cos(np.radians(az)),0.])
    tangent=np.array([-d[1],d[0],0.])
    diff=parts-roots[:,None]
    y=diff@tangent
    z=diff[:,:,2]
    sign=np.where(y[:,12:18].mean(1)<0,-1.,1.)
    def roll(angle):
        q=angle[:,None]
        p=parts+((np.cos(q)-1)*y-np.sin(q)*z)[:,:,None]*tangent
        p[:,:,2]+=(np.cos(q)-1)*z+np.sin(q)*y
        return p
    def min_gap(angle):
        return clearance(roll(angle).reshape(-1,3)).reshape(49,183).min(1)
    # 既に地面を割る枝だけを押し上げる。他は重さに従って下がる。
    lo=np.zeros(49)
    hi=np.full(49,np.pi*.53)
    clipped=min_gap(lo)<.00025
    polarity=sign*np.where(clipped,1.,-1.)
    for _ in range(17):
        m=(lo+hi)*.5
        more=(min_gap(m*polarity)<.00025)==clipped
        lo=np.where(more,m,lo)
        hi=np.where(more,hi,m)
    # 地面から離れた小穂には、隣り合う籾との間の空間を残す。
    angle=np.where(clipped,hi,lo*np.linspace(.21,.82,49)[(np.arange(49)*17)%49])*polarity
    angle=np.where(clipped,angle,angle*.63)
    parts[:]=roll(angle)
    return free,out


def relax(xyz,root,az,profile,t,rest):
    p=pose(xyz,root,az,np.array(profile))
    if t<=542.125:return p
    free,out=rest
    s=xyz[:,2]
    delay=ease((s-.28)/.35)
    u=t-542.125-.145*delay
    alpha=ease(u/(.765+.07*delay))
    delta=out-free
    # 芒の縦のたわみが接触より早く始まらないよう節の回転とずらす。
    p+=delta*alpha[:,None]
    # 茎の支持点の間と、地面に接していない枝にだけ小さい戻りを与える。
    gap=clearance(out)
    phase=np.maximum(0,t-542.95-.20*delay)
    amplitude=(.002+.012*delay)*ease((gap-.00025)/.008)*ease((s-.105)/.13)
    wiggle=np.exp(-phase*1.7)*np.sin(3.8*phase)
    p[:,2]+=amplitude*wiggle
    return p


def report(p,xyz,root):
    gap=1000*clearance(p+root)
    axis=p[:288].reshape(-1,6,3).mean(1)+root
    return dict(contact_count=int((gap[288:].reshape(49,183).min(1)<.55).sum()),
                ear_mm=np.percentile(gap[288:],[0,50,95]).tolist(),
                tip_mm=float(clearance(axis[-1:])[0]*1000),length=float(np.linalg.norm(np.diff(axis,axis=0),axis=1).sum()),
                supports_mm=[float(gap[:288][(xyz[:288,2]>=a)&(xyz[:288,2]<=b)].min()) for a,b in ((.197,.245),(.305,.347))])


if __name__=='__main__':
    r=read(BASE/'branch02/root-3694-121.json')
    xyz=np.load(EARTH/'stem.npz')['xyz']*SCALE
    root=np.asarray(r['root'])
    rest=support(xyz,root,r['azimuth'])
    rows={q['frame']:q for q in r['rows']}
    for k in range(542*8,546*8+1,2):
        t=k/8
        p=relax(xyz,root,121,rows[min(t,543)]['curve'],t,rest)
        y=report(p,xyz,root)
        print(t,y['contact_count'],np.round(y['ear_mm'],2),round(y['tip_mm'],1),round(y['length'],4),np.round(y['supports_mm'],2))


def meadow(sc,seed,root,c,folder,rest):
    """針状の株の根から短い葉を広げる。倒れた実が通る溝は地表に残す。"""
    rng=np.random.default_rng(23261)
    verts,faces,slots=[],[],[]
    patch=rest[1][::5,:2]
    plants=0
    for j in range(362):
        if j<320:
            x,y=rng.uniform([-.505,.128],[-.082,.93])
            center=np.array([x,y,0.])
            length=rng.uniform(.024,.067)
            if np.linalg.norm(center[:2]-[.523,.502])<.57:continue
        else:
            center=np.array(sc.objects[f'Wind oat {(j-320)%5:02}'].location)
            center[:2]+=rng.normal(0,.015,2)
            length=rng.uniform(.052,.163)
        clearance2=np.linalg.norm(patch-center[:2],axis=1).min()
        length=min(length,(clearance2-.02)/1.5)
        if length<.014:continue
        plants+=1
        center[2]=ground(center[None,:])[0]-.004
        sweep=rng.uniform(0,6.28)
        for i in range(rng.integers(5,12)):
            angle=sweep+i*2.4+rng.normal(0,.17)
            d=np.array([np.cos(angle),np.sin(angle),0])
            cross=np.array([-d[1],d[0],0])
            h=rng.uniform(.48,1.0)*length
            kink=rng.uniform(.29,.92)
            span=rng.uniform(.0011,.0035)
            start=center+d*rng.uniform(0,.004)
            slot=int(rng.choice([0,1,3,4],p=[.45,.25,.14,.16]))
            b=len(verts)
            for k,v in enumerate((0.,.34,.68,.92,1.)):
                w=span*(1-v**1.4)+.00003
                pos=start+h*v*(d*(.12+kink*v)+np.array([.14*v,0,1-.43*kink*v*v]))
                verts.extend([pos-w*cross,pos+w*cross])
                if k:
                    m=b+2*k
                    faces.append((m-2,m-1,m+1,m))
                    slots.append(slot)
    mesh=c.bpy.data.meshes.new('Short sward • seedbed')
    mesh.from_pydata(verts,[],faces)
    ob=c.bpy.data.objects.new(mesh.name,mesh)
    sc.collection.objects.link(ob)
    for group in seed.users_collection:
        if group!=sc.collection and group.name not in ('Sunlit awns','Hoof • pale light rebounding off the patch'):group.objects.link(ob)
    for mat in seed.data.materials:
        leaf=mat.copy()
        shader=next(n for n in leaf.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        shader.inputs['Base Color'].default_value=(*[(.098,.076,.023),(.185,.124,.052),(.132,.094,.019),(.213,.149,.051),(.108,.126,.034)][len(mesh.materials)],1)
        mesh.materials.append(leaf)
    mesh.polygons.foreach_set('material_index',np.asarray(slots,'i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    ob.shape_key_add(name='Root')
    verts=np.array(verts)
    for j,amp in enumerate((.0065,.004)):
        key=ob.shape_key_add(name=f'Drift {j}')
        xyz=verts.copy()
        z=np.maximum(0,verts[:,2]-ground(verts))
        xyz[:,j]+=amp*(z/.13)**1.45*(.9+.32*np.sin(17*verts[:,0]+6*verts[:,1]))
        key.data.foreach_set('co',xyz.astype('f').ravel())
        key.slider_min=-1
        for t in range(370,566,2):
            key.value=np.sin((t-455)*(.117+.017*j)+j*1.5)
            key.keyframe_insert('value',frame=t)
    return plants


def lay(sc,seed,c,folder,trial,path):
    import lens,tremor
    measured=read(BASE/'branch03/support.json')
    from pathlib import Path
    assert measured["solver"]==c.digest(Path(__file__))
    xyz=np.asarray(lens.GEOMETRY[0])*SCALE
    root=np.array(seed.location)
    rest=support(xyz,root,trial['azimuth'])
    plants=meadow(sc,seed,root,c,folder,rest)
    # 緩く地表に沿っていく間に、空からの縁光だけが遮られる。足元の反射は現場の灯りを共用。
    rim=c.bpy.data.lights['Late sun through oats']
    for t,v in ((541.,6.4),(542.,5.7),(543.25,1.65),(548.,1.48),(556.,0.)):
        rim.energy=v
        rim.keyframe_insert('energy',frame=t)
    events=list(trial['rows'])
    by_time={q['frame']:q for q in measured['rows']}
    for f in np.arange(543.125,547.01,.125):
        events.append(dict(events[-1],frame=float(f),before=0,impulse=0.,contact_increment_deg=0.))
    for e in events:
        if e['frame']>=542:
            stat=by_time[e['frame']]
            e.update(stat,ear_gap_mm=stat['ear_mm'][0])
    keys=seed.data.shape_keys
    # たわみが完了するまでは1/8コマごとに独立した形状を持つ。
    def identity(e):
        return (tuple(e['curve']),max(542.,e['frame']))
    unique=sorted({identity(r)for r in events if r['bend_deg']})
    for i,state in enumerate(unique):
        key=seed.shape_key_add(name=f'Yield {i:02}',from_mix=False)
        vertices=relax(xyz,root,trial['azimuth'],state[0],state[1],rest)
        key.data.foreach_set('co',(vertices/SCALE).astype('f').ravel())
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
