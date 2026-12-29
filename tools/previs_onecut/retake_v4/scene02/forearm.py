"""接触校正後の投げ手の手首を手掌側から再構成。v3/wrist_seam.py の左手の処理を右手用に変更。"""
from wrist_seam import *
def repair(arm,staff,skin,roll):
    # 変形後の握りを基準にする。元の槍位置、指先、爪、既存のUVは保持。
    def pose(bone):
        b=arm.pose.bones['R_'+bone]
        return arm.matrix_world@b.matrix@b.bone.matrix_local.inverted()@arm.matrix_world.inverted()@skin.matrix_world
    palm,lower=pose('Hand'),pose('Forearm')
    to_staff=Matrix.Translation((-.18-staff['holds']['R'],0.,0.))@Matrix.Rotation(-roll,4,'X')@staff.matrix_world.inverted()@palm
    to_local=skin.matrix_world.inverted()@arm.matrix_world
    pivot=to_local@arm.data.bones['R_Hand'].head_local
    axis=(to_local@arm.data.bones['R_Forearm'].head_local-pivot).normalized()
    scale=np.median(skin.matrix_world.to_scale())
    bm=bmesh.new()
    bm.from_mesh(skin.data)
    weight=bm.verts.layers.deform.verify()
    grip=skin.vertex_groups['R_Hand'].index
    elbow=skin.vertex_groups['R_Forearm'].index
    fade=bm.verts.layers.float['finger_pad']
    pore=bm.verts.layers.float_vector['knuckle_coordinates']
    palm_d=.0824
    arm_d=.103
    def dist(v):
        return (v.co-pivot).dot(axis)*scale
    def hand(v):
        return (to_staff@v.co).z
    near=[v for v in bm.verts if (v.co-pivot).length*scale<.219 and
          v[weight].get(grip,0.)+v[weight].get(elbow,0.)>.35 and hand(v)>.062]
    bmesh.ops.remove_doubles(bm,verts=near,dist=.000002)
    def section(point,normal,lo,hi):
        chosen={v for v in bm.verts if (v.co-pivot).length*scale<.218
                and v[weight].get(grip,0.)+v[weight].get(elbow,0.)>.33
                and lo<dist(v)<hi and hand(v)>.058}
        fs={f for v in chosen for f in v.link_faces if all(x in chosen for x in f.verts)}
        es={e for f in fs for e in f.edges}
        split=bmesh.ops.bisect_plane(bm,geom=[*fs,*es,*chosen],dist=1e-7,
                                  plane_co=point,plane_no=normal.normalized())
        return [e for e in split['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
    a=section(to_staff.inverted()@Vector((0,0,palm_d)),to_staff.to_3x3().transposed()@Vector((0,0,1)),-.14,.036)
    b=section(pivot+axis*(arm_d/scale),axis,-.043,.18)
    keep={v for e in a+b for v in e.verts}
    drop=[v for v in near if v.is_valid and v not in keep and hand(v)>palm_d and dist(v)<arm_d]
    bmesh.ops.delete(bm,geom=drop,context='VERTS')
    print('WRIST_RESECTION',len(a),len(b),len(drop),flush=True)
    if not all(e.is_valid and e.is_boundary for e in a+b):
        raise ValueError('手首の境界が閉じない')
    def assign(v,t):
        deform=v[weight]
        deform.clear()
        if t<1.:
            deform[grip]=1.-t
        if t>0.:
            deform[elbow]=t
        v[pore]=to_staff@v.co
        v[fade]=1.
    for v in near:
        if v.is_valid and dist(v)>=arm_d and dist(v)<arm_d+.037:
            u=(dist(v)-arm_d)/.037
            v[pore]=to_staff@v.co
            v[fade]=1.-u*u*(3-2*u)
    ends=[]
    for edges,mat,k in ((a,palm,0.),(b,lower,1.)):
        positions={}
        for v in {v for e in edges for v in e.verts}:
            assign(v,k)
            positions[v]=np.array(mat@v.co)
        ends.append(positions)
    c0,c1=[np.mean(list(d.values()),axis=0) for d in ends]
    z=c1-c0
    z/=np.linalg.norm(z)
    x=np.array(staff.matrix_world.col[0][:3])
    x-=z*(z@x)
    x/=np.linalg.norm(x)
    frame=np.stack((x,np.cross(z,x)))
    first=loop(a,ends[0],frame)
    last=loop(b,ends[1],frame)
    arclen=np.linspace(0.,1.,73)
    def sample(r):
        return np.stack([np.interp(arclen[:-1],r[1],v) for v in r[2].T],axis=1)
    base,top=sample(first),sample(last)
    c0,c1=base.mean(0),top.mean(0)
    faces=[]
    prior=first
    # 在来の2つの断面から皮膚を再構成。静止時の補間を施す前に逆スキニングし、
    # 参照姿勢での内側の食い込みをなくす。動作時の回旋は幅を持って分配する。
    for t in (.025,.065,.13,.21,.29,.37,.45,.53,.61,.69,.77,.85,.93):
        blend=np.clip((t-.062)/.84,0.,1.)
        beta=float(blend**2*(3-2*blend))
        matrix=(np.asarray(palm)*(1-beta)+np.asarray(lower)*beta)
        inv=np.linalg.inv(matrix)
        segment=c0*(1-t)+c1*t
        width=1.-.106*math.sin(math.pi*t)**2
        pts=segment+width*((base-c0)*(1-t)+(top-c1)*t)
        # スキャンの局所的な折り目を輪と平行に均し、手首の外縁を保つ。
        for _ in range(4):
            pts+=.213*math.sin(math.pi*t)**.45*(np.roll(pts,1,axis=0)+np.roll(pts,-1,axis=0)-2*pts)
        verts=[]
        for q in pts@inv[:3,:3].T+inv[:3,3]:
            v=bm.verts.new(q)
            assign(v,beta)
            verts.append(v)
        current=verts,arclen,None
        faces.extend(connect(bm,prior,current))
        prior=current
    faces.extend(connect(bm,prior,last))
    if not all(e.is_manifold for f in faces for e in f.edges):
        raise ValueError('手首に開放縁が残った')
    for edge in (a[0],b[0]):
        if not edge.is_contiguous:
            raise ValueError('手首の法線反転')
    bm.normal_update()
    bm.to_mesh(skin.data)
    bm.free()
    skin.data.update()
    print('WRIST_JOIN',len(faces),flush=True)
