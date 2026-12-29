from orbit05 import *
from mathutils.bvhtree import BVHTree
import launch_checks
def mesh(o,dg):
    e=o.evaluated_get(dg)
    m=e.to_mesh()
    xyz=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',xyz)
    e.to_mesh_clear()
    return xyz.reshape((-1,3)).astype(float)
def apply(M,x):return x@M[:3,:3].T+M[:3,3]
def shoot(M,mm,x):
    p=apply(np.linalg.inv(M),x)
    return (640.,360.)+p[...,:2]*(-1.,1.)*(1280/36*mm)/p[...,2:]
def sweep(shot,folder):
    c,sc=shot.cape,shot.sc
    link.set_time(shot,47)
    layer=shot.dawn;layer.update()
    dg=layer.depsgraph
    seat=sc.objects['Heat shield']
    shield=apply(np.linalg.inv(np.array(c.hero.matrix_world))@np.array(seat.matrix_world),mesh(seat,dg))
    plane=shield[:,2].min()
    radius=np.linalg.norm(shield[:,:2],axis=1).max()
    locked=c.verify_latched(dg)
    assert locked['tested']==38
    print('STEP LOCK',locked,flush=True)
    beacon=sc.objects['S04_LUT_Beacon']
    light=mesh(beacon,dg)
    ports=[]
    for o in c.ports:
        wall=next(v for v in o.children if v.name.startswith('Inconel wall'))
        rel=np.linalg.inv(np.array(o.matrix_world))@np.array(wall.matrix_world)
        points=apply(rel,mesh(wall,dg))
        rim=points[np.abs(points[:,2])<.001]
        r=np.linalg.norm(rim[:,:2],axis=1)
        assert abs(r.max()-2.46)<.001 and abs(r.min()-2.33)<.001
        ports.append(rim)
    np.savez(folder/'ports.npz',points=ports)
    trace=[];probes=[];portposes=[]
    release=[None]*4
    toe=np.array([3.41,0.,.32872,1])
    arms=[sc.objects[f'Swing arm {h}']for h in [88.,63.,36.]]
    times=sorted({j/8 for j in range(-128,(END+16)*8+1)}|{j/64 for j in range(149*64,153*64+1)})
    for f in times:
        if f>=0 and f%1==0:shot.build.update(shot.office,shot.dawn,636+int(f))
        view=camera_trace.sample(sc,f,END,G5)
        dg=layer.depsgraph
        evaluated=lambda o:np.asarray(o.evaluated_get(dg).matrix_world)
        pad=evaluated(c.root);inv=np.linalg.inv(pad)
        cam=inv@view['camera_world']
        s=np.linalg.norm(pad[:3,0])
        cam[:3,:3]*=s
        high=inv@evaluated(c.hero)
        v=cam[:3,3];e=np.array([cos(radians(94)),sin(radians(94)),0])
        vec=-cam[:3,2]
        lateral=np.cross(np.array([0,0,1]),e)
        ray=degrees(atan2(vec[2],-e@vec))
        if f>=134:
            target=shoot(cam,view['lens_mm'],np.array([0.,0.,25.+high[2,3]]))
            view.update(side_m=float(v@lateral),yaw_deviation=float(vec@lateral),axis_px=float(target[0]-640),
                        pitch=ray,roll=float(degrees(math.asin(cam[2,0]))),advance=float(e@v))
        view.update(pad=pad.tolist(),local=cam.tolist(),global_frame=G5+f,n=97+f,altitude=float(high[2,3]))
        trace.append(view)
        if f<0:continue
        release_pose=np.linalg.inv(evaluated(c.hero))
        jaws=[]
        for i,o in enumerate(shot.hinges):
            x,y,z,_=release_pose@evaluated(o)@toe
            rad=hypot(x,y)-radius
            gap=plane-z
            if f>=148 and release[i] is None and rad>=0:release[i]=f
            jaws.append([rad*1000,gap*1000,float(o.rotation_euler.z)])
        mast=None
        if f<=67:
            mast=shoot(cam,view['lens_mm'],apply(inv@evaluated(beacon),light)).min(axis=0)[1]
        gap=None
        if f>=30:gap=c.gaps(dg)['maximum_gap_mm']
        if 225<=f<=255:
            portposes.append([inv@evaluated(o)for o in c.ports])
        probes.append(dict(f=f,top_margin= None if mast is None else float(mast),height=high[2,3],gap=gap,
                      jaws=jaws,arms=[o.rotation_euler.z for o in arms],panels=[o.matrix_basis.translation.x for o in c.panels]))
        if not f%20:print('PROGRESS',f,v,flush=True)
    edges={}
    for center in (0,END):
        keys=[r for r in trace if abs(r['frame']-center)<=16]
        edges[str(center)]=camera_trace.measure(keys,center)
    dump(folder/'edges.json',edges)
    dump(folder/'trace.json',trace)
    np.savez(folder/'ports_matrices.npz',poses=portposes)
    margin=min((r['top_margin'],r['f']) for r in probes if r['f']<=54)
    result=dict(locked=locked,release=release,shield=radius,plane=plane,top=margin,reach=max(r['gap']or 0 for r in probes),rows=probes)
    dump(folder/'mechanics.json',result)
    print('VERIFIED CONTACT',release,margin,result['reach'],flush=True)
    clearance(shot,folder,trace)

def clearance(shot,folder,trace):
    # 台座座標で撮影中心と近クリップ4隅を実面に照合。動く関節はカメラを相対変換して静止側へ。
    link.set_time(shot,47)
    c=shot.cape
    dg=shot.dawn.depsgraph
    inv=np.linalg.inv(np.array(c.root.matrix_world))
    rows=[r for r in trace if 0<=r['frame']<=END]
    pos=np.array([r['local']for r in rows])
    sensor=np.array([[0,0,0],[-18,-10.125,-1],[-18,10.125,-1],[18,-10.125,-1],[18,10.125,-1.]],float)
    rays=np.tile(sensor,(len(pos),1,1))
    rays[:,:,:2]/=np.array([r['lens_mm']for r in rows])[:,None,None]
    rays*=np.array([r['clip_m'][0]/np.linalg.norm(np.array(r['pad'])[:3,0]) for r in rows])[:,None,None]
    query=pos[:,None,:3,3]+rays@np.transpose(pos[:,:3,:3],(0,2,1))
    data=[];excluded=[]
    for o in c.coast.objects:
        if o.type not in ('MESH','CURVE') or o.hide_render:continue
        M=inv@np.asarray(o.matrix_world)
        box=apply(M,np.array(o.bound_box))
        P=query
        if launch_checks.moves(o):
            joint=o
            while not joint.name.startswith(('Swing arm ','Clamp hinge')):joint=joint.parent
            if joint.name.startswith('Swing arm '):
                h=float(joint.name.split()[-1])
                pivot=np.array([13.45,-.58,h])
                idx=(88.,63.,36.).index(h)
                angle=np.array([1.32*curve(r['frame'],49+16*idx,51) for r in rows])
                if h==36.:angle+=np.array([1.32*(1-curve(r['frame'],16,29)) for r in rows])
                if h==63.:angle+=np.array([1.32*(1-curve(r['frame'],-4,29)) for r in rows])
            else:
                pivot=(inv@np.array(joint.matrix_world))[:3,3]
                idx=shot.hinges.index(joint)
                angle=np.array([2.55*curve(r['n'],242.75+.105*idx,17) for r in rows])
            P=query.copy()
            xy=(P-pivot)[:,:,:2]
            x,y=xy[:,:,0],xy[:,:,1];a=angle[:,None]
            P[:,:,0]=pivot[0]+x*np.cos(a)-y*np.sin(a)
            P[:,:,1]=pivot[1]+x*np.sin(a)+y*np.cos(a)
        delta=np.maximum(np.maximum(box.min(axis=0)-P,P-box.max(axis=0)),0.)
        best=np.linalg.norm(delta,axis=2).min(axis=1)
        limit=9 if o.name.startswith(('floodlight ','Swing arm ','Clamp'))else 3.2
        ids=np.where(best<=max(limit,best.min()+.5) if launch_checks.moves(o) or o.name.startswith('floodlight ') else best<limit)[0]
        if not len(ids):
            excluded.append([o.name,float(best.min())])
            continue
        e=o.evaluated_get(dg)
        m=e.to_mesh()
        if not m.polygons:
            e.to_mesh_clear()
            continue
        vertices=np.empty(len(m.vertices)*3,'f')
        m.vertices.foreach_get('co',vertices)
        tree=BVHTree.FromPolygons(apply(M,vertices.reshape(-1,3)),[list(p.vertices)for p in m.polygons])
        e.to_mesh_clear()
        dist,j,k=min((tree.find_nearest(Vector(P[i,k]))[-1],rows[i]['frame'],k)for i in ids for k in range(5))
        data.append([dist,o.name,j,k,len(ids)])
        del tree
    data.sort()
    dump(folder/'clearance.json',dict(distances=data,bounds=excluded))
    print('VERIFIED clearance',data[:4],flush=True)
