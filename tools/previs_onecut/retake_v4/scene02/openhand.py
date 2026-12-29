"""革巻きに密着した4本の指先を母指と分け、近位節から順に円弧を伸ばす。"""
from runners import *
import bmesh


def soft(a):
    v=np.clip(a,0,1)
    return v**2*(3-2*v)


def split(skin,inv):
    # 彫刻で癒着していた母指側の皮膚を割り、対になる切断面を同じ位置に作る。
    mesh=skin.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    matrix=inv.inverted()
    close=[v for v in bm.verts if (p:=matrix@v.co).y>.0002 and p.y<.083 and abs(p.z-.0027631)<.011 and abs(p.x)<.095]
    geo=[*close,*{e for v in close for e in v.link_edges},*{f for v in close for f in v.link_faces}]
    split=bmesh.ops.bisect_plane(bm,geom=geo,plane_co=inv@Vector((0,0,.0027631)),
                              plane_no=(inv.to_3x3()@U).normalized(),dist=.000000005)
    original=[e for e in split['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and (matrix@((e.verts[0].co+e.verts[1].co)*.5)).y>.005]
    assert original
    ends=list({v for e in original for v in e.verts})
    print("ENDPOINTS",[list(matrix@v.co)for v in ends if sum(e in original for e in v.link_edges)!=2][:10],flush=True)
    edges=bmesh.ops.split_edges(bm,edges=original)['edges']
    rim=list({*original,*edges})
    print("RIM",len(original),len(edges),len(rim),sum(not e.is_boundary for e in rim),flush=True)
    caps=bmesh.ops.holes_fill(bm,edges=rim,sides=0)['faces']
    if not caps or not all(e.is_manifold for e in rim):
        raise ValueError(('癒着の補修',len(rim),len(caps),sum(not e.is_manifold for e in rim)))
    bmesh.ops.triangulate(bm,faces=caps)
    bm.verts.index_update()
    # キャップの両側を、隣接している皮膚と同じ方向に動かす。
    assignment={}
    for e in rim:
        for v in e.verts:
            adj=[(matrix@k.co).z-.0027631 for k in (l.other_vert(v) for l in v.link_edges)]
            if max(abs(x)for x in adj)>1.e-7:
                assignment[v.index]=sum(adj)<0
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    print('PALM_SEAM',len(rim),len(assignment),flush=True)
    return assignment


def unroll(arm,staff,skin):
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R'],0,0))@Matrix.Rotation(carry.ROLL[2,'R'],4,'X')
    inv=skin.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
    assignment=split(skin,inv)
    m=np.array(inv.inverted())
    data=skin.data
    coords=np.empty((len(data.vertices),3),'f')
    data.vertices.foreach_get('co',coords.ravel())
    p=coords@m[:3,:3].T+m[:3,3]
    x,y,z=p.T
    phi=np.arctan2(y,-z)
    radius=np.hypot(y,z)
    mask=soft((.084-abs(x))/.021)*soft((.078-radius)/.024)
    finger=(y<0)|(z<.0027631)
    for i,value in assignment.items():finger[i]=value
    # 位置を変える前に皮膚面の圧縮を解き、どの指も柄を横切らない弧を通す。
    blend=soft((phi+2.2)/.87)*finger
    thumb=soft((y-.002)/.018)*(1-finger)
    starts=np.interp(x,[-.05,-.018,.016,.044],[717.75,718.,718.25,718.55])
    starts=np.where(finger,starts,717.68)
    if not data.shape_keys:skin.shape_key_add(name='Closed hand')
    for j,f in enumerate(np.arange(717.875,720.126,.125)):
        fraction=soft((f-starts)/(720.125-starts))
        a=blend*fraction
        own=np.maximum(0,phi+1.55)
        angle=phi-.657*own*a
        r=radius+a*(.014+.019*own)
        d=np.stack((.145*x*a,r*np.sin(angle)-y,-r*np.cos(angle)-z),axis=1)
        d[:,0]+=.011*thumb*fraction
        d[:,1]+=.019*thumb*fraction
        d[:,2]+=.008*thumb*fraction
        d[:,2]+=.0018*soft((z-.002)/.007)*soft((f-719.875)/.25)
        k=skin.shape_key_add(name=f'Cast curl {j:02}',from_mix=False)
        k.data.foreach_set('co',(coords+((d*mask[:,None])@np.array(inv)[:3,:3].T)).astype('f').ravel())
        key(k,f-.125,value=0)
        key(k,f,value=1)
        if f<720.12:key(k,f+.125,value=0)
    data.update()
