"""既存キャラクターの指を柄の座標で再標本化し、手首から先の表面のみ張り直す。"""
from itertools import product
import bmesh
from mathutils import Vector
import numpy as np


def raster(points,tri,step,zmax,index):
    # 三角形を垂直方向に走査する。折り返した皮膚は符号付きの交差回数で一体化する。
    origin=np.array([-.28,-.087,-.078])
    shape=np.ceil((np.array([-.080,.087,zmax])-origin)/step).astype(int)
    field=np.zeros(shape,dtype=np.int8)
    p=(points-origin)/step
    valid=((p>=0)&(p<shape-1)).all(axis=1)
    faces=tri[valid[tri].any(axis=1)]
    triangles=p[faces]
    mins=np.maximum(0,np.ceil(triangles[:,:,:2].min(axis=1))).astype(int)
    maxs=np.minimum(shape[:2],1+np.floor(triangles[:,:,:2].max(axis=1))).astype(int)
    for a,i,j in zip(triangles,mins,maxs):
        if i[0]>=j[0] or i[1]>=j[1]:
            continue
        b,c=a[1:]-a[0]
        d=b[0]*c[1]-c[0]*b[1]
        if abs(d)<1e-10:
            continue
        x,y=np.ogrid[i[0]:j[0],i[1]:j[1]]
        xx=x-a[0,0]
        yy=y-a[0,1]
        u=(xx*c[1]-yy*c[0])/d
        v=(yy*b[0]-xx*b[1])/d
        inside=(u>=0)&(v>=0)&(u+v<=1)
        height=np.ceil(a[0,2]+u*b[2]+v*c[2]).astype(int)
        valid=inside&(height>=0)&(height<shape[2])
        ix,iy=np.where(valid)
        field[ix+i[0],iy+i[1],height[valid]]+=1 if d>0 else -1
    np.cumsum(field,axis=2,dtype=np.int8,out=field)
    solid=field!=0
    # 二重の薄い面と自己交差を消す。隣接する指の大きな隙間は残す。
    for op in (np.maximum,np.minimum):
        for k in range(2):
            for i in range(3):
                solid=op(op(solid,np.roll(solid,1,i)),np.roll(solid,-1,i))
    # 実測した第1〜第3指節の間を通る曲面で、細い指間だけを外皮の平滑化から守る。
    y=np.arange(shape[1])*step+origin[1]
    z=np.arange(shape[2])*step+origin[2]
    x=np.arange(shape[0])*step+origin[0]
    sdf=solid.astype('f')
    for j in range(5):
        for i in range(3):
            sdf=.5*sdf+.25*(np.roll(sdf,1,i)+np.roll(sdf,-1,i))
    sdf-=.50
    # 皮膚が融合した末節は、各指の実測中心線から元のボリュームを4本に分ける。
    # 元の指節の脹らみを残し、掌側から末端へ向けて断面を丸める。
    v=y[:,None]*(1 if index!=3 else -1)
    h=z[None,:]
    phalanx=np.full_like(sdf,-1.)
    stature=(1,.968,1.028)[index-1]
    root=(-.135,-.168,-.196,-.223)
    tip=([-.132,-.166,-.197,-.224],[-.131,-.164,-.198,-.224],[-.137,-.169,-.198,-.228])[index-1]
    for j,(a,b) in enumerate(zip(root,tip)):
        ys=np.array([-.016,-.025,-.030,-.028,-.021,-.009,.004,.017,.022,.022])
        zs=np.array([.044,.029,.013,.001,-.014,-.023,-.025,-.020,-.008,.003])
        ys=ys*stature
        zs=zs*stature
        if j==0:
            ys[-3:]-=.002
            zs[-3:]-=.004
        if j==1:
            zs[-3:]+=.0035
        if j==3:
            ys=ys*.92
            zs[4:]*=.91
            zs[-1]-=.003
        rad=np.array([.019,.017,.0178,.014,.016,.0139,.0146,.0125,.0127,.0106])
        rad*=stature*(1.,1.,.96,.86)[j]
        xs=np.linspace(a,b,len(ys))+.0015*np.sin(np.arange(len(ys))*.65+j)
        use=np.flatnonzero(np.abs(x-a)<.026)
        xx=x[use,None,None]
        distance=np.full((len(use),len(y),len(z)),1.,dtype='f')
        for k in range(1,len(xs)):
            dx,dy,dz=xs[k]-xs[k-1],ys[k]-ys[k-1],zs[k]-zs[k-1]
            t=np.clip(((v-ys[k-1])*dy+(h-zs[k-1])*dz)/(dy**2+dz**2),0.,1.)
            r=rad[k-1]+(rad[k]-rad[k-1])*t
            d=np.sqrt((xx-xs[k-1]-t*dx)**2+(v-ys[k-1]-t*dy)**2+(h-zs[k-1]-t*dz)**2)
            np.minimum(distance,d-r,out=distance)
        phalanx[use]=np.maximum(phalanx[use],np.clip(-distance/.007,-.64,.63))
    # せり出す母指球、対立する母指は柄の手前で示指と中指を押さえる。
    xx=x[:,None,None]
    xs=[-.161,-.145,-.132,-.127,-.132,-.142,-.155,-.164]
    ys=[ .028, .034, .037, .038, .039, .041, .041, .040]
    zs=[ .063, .050, .034, .023, .012, .004,-.002,-.004]
    rad=[.026,.022,.019,.0165,.016,.0155,.0147,.0128]
    active=np.flatnonzero((x>-.205)&(x<-.096))
    thumb=np.full((len(active),len(y),len(z)),-.65,dtype='f')
    for k in range(1,len(xs)):
        ax,ay,az=xx[active]-xs[k-1],v-ys[k-1],h-zs[k-1]
        a,b,c=xs[k]-xs[k-1],ys[k]-ys[k-1],zs[k]-zs[k-1]
        w=np.clip((a*ax+b*ay+c*az)/(a*a+b*b+c*c),0,1).astype('f')
        r=rad[k-1]+w*(rad[k]-rad[k-1])
        d=np.sqrt((ax-w*a)**2+(ay-w*b)**2+(az-w*c)**2)
        np.maximum(thumb,(r-d)/.008,out=thumb)
    phalanx[active]=np.maximum(phalanx[active],np.minimum(.63,thumb))
    # 指の根元では元の掌の外形を残し、体積の継ぎ目を滑らかに和合する。
    palm=np.minimum(sdf,(h-.043)/.022)
    pad=1.-np.sqrt(((xx+.181)/.060)**2+((v+.003)/.040)**2+((h-.042)/.034)**2)
    for contour in (np.clip(pad*5.,-.70,.60),phalanx):
        palm=np.maximum(palm,contour)+.25*np.maximum(0,.86-np.abs(contour-palm))**2
    sdf[:]=palm
    # 掌へつながる側だけをならす。柄の断面はこの後で切り出す。
    for j in range(4):
        for i in range(3):
            sdf=.5*sdf+.25*(np.roll(sdf,1,i)+np.roll(sdf,-1,i))
    shaft=(np.hypot(y[:,None],z[None,:])-.012315)/.004
    np.minimum(sdf,shaft[None,:],out=sdf)
    sdf[:2]=sdf[-2:]=-.5
    sdf[:,:2]=sdf[:,-2:]=-.5
    sdf[:,:,:2]=sdf[:,:,-2:]=-.5
    return surface(sdf,origin,step)


def surface(field,origin,step):
    # 符号の変わる辺で等値点を取り、同じセルに属する点の重心で四角面を結ぶ。
    mask=field>0
    axis=np.eye(3,dtype=int)
    sizes=np.array(field.shape)
    pitch=np.array([sizes[1]*sizes[2],sizes[2],1])
    intersections=[]
    faces=[]
    for i in range(3):
        loc=np.column_stack(np.nonzero(np.diff(mask,axis=i)))
        a=field[tuple(loc.T)]
        b=field[tuple((loc+axis[i]).T)]
        intersections.append(loc+axis[i]*(a/(a-b))[:,None])
        u,v=pitch[(i+1)%3],pitch[(i+2)%3]
        q=(loc@pitch)[:,None]-np.array([0,u,u+v,v])
        q[a<0]=q[a<0,::-1]
        faces.append(q)
    ids,tri=np.unique(np.concatenate(faces),return_inverse=True)
    tri=tri.reshape(-1,4)
    # 体表から離れた体積標本を取り除く。接続する主成分以外の面は使わない。
    labels=np.arange(len(ids),dtype='i')
    for _ in range(90):
        previous=labels.copy()
        lo=labels[tri].min(axis=1)
        np.minimum.at(labels,labels[tri].ravel(),np.repeat(lo,4))
        labels=labels[labels]
        if np.array_equal(previous,labels):
            break
    main=np.bincount(labels).argmax()
    pos=np.concatenate(intersections)
    n=np.bincount(tri.ravel())
    coords=np.stack([np.bincount(tri.ravel(),weights=np.repeat(pos[:,k],4))/n for k in range(3)],axis=1)
    coords=origin+step*coords
    left,right=tri.ravel(),np.roll(tri,1,axis=1).ravel()
    for w in (.5,-.46,.51,-.44):
        for i in range(3):
            ave=np.bincount(left,weights=coords[right,i])/n
            coords[:,i]+=w*(ave-coords[:,i])
    radius=np.linalg.norm(coords[:,1:],axis=1)
    coords[:,1:]*=np.maximum(1,.01231/np.maximum(radius,1e-9))[:,None]
    tri=tri[labels[tri[:,0]]==main]
    use,remap=np.unique(tri,return_inverse=True)
    return coords[use],remap.reshape(-1,4)


def cut(bm,region,frame,z,outer):
    edges={e for f in region for e in f.edges}
    verts={v for e in edges for v in e.verts}
    hit=bmesh.ops.bisect_plane(bm,geom=[*region,*edges,*verts],dist=1e-7,
        plane_co=frame@Vector((0,0,z)),plane_no=(frame.to_3x3()@Vector((0,0,1))).normalized(),
        clear_inner=not outer,clear_outer=outer)
    return [e for e in hit['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]


def replace(skin,ids,inv,pts,tri,index):
    mesh=skin.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    weight=bm.verts.layers.deform.verify()
    group=skin.vertex_groups[('L' if index==3 else 'R')+'_Hand'].index
    picked={bm.verts[int(i)] for i in ids}
    bmesh.ops.remove_doubles(bm,verts=list(picked),dist=.000004)
    picked={v for v in picked if v.is_valid}
    region={face for v in picked for face in v.link_faces if all(p in picked for p in face.verts)}
    wrist=(.085,.088,.099)[index-1]
    old=cut(bm,region,inv,wrist,False)
    if not old:
        raise ValueError('wrist disconnected')
    coords,faces=raster(pts,tri,.00108,wrist+.018,index)
    # 連結している手だけを残す。別の物体や背後の腕を巻き込まない。
    coords=coords@np.array(inv.to_3x3()).T+np.array(inv.translation)
    verts=[bm.verts.new(p) for p in coords]
    for p in verts:
        p[weight][group]=1.
    fresh=[bm.faces.new([verts[i] for i in t]) for t in faces]
    new=cut(bm,fresh,inv,wrist-.007,True)
    print('WRIST_SHAPE',index,len(old),len(new),len(faces),flush=True)
    if not new:
        raise ValueError('hand disconnected')
    # 主連結成分の手と、元メッシュの手首を橋渡しする。
    for edges in (old,new):
        if len(edges)>500:
            raise ValueError('too many wrist edges')
    bridge=bmesh.ops.bridge_loops(bm,edges=old+new)
    if not bridge['faces']:
        raise ValueError('open wrist')
    rim={v for e in old+new for v in e.verts}
    for i in range(3):
        bmesh.ops.smooth_vert(bm,verts=list(rim),factor=.36,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    for f in fresh+bridge['faces']:
        if f.is_valid:
            f.smooth=True
    keep=[f for f in fresh+bridge['faces'] if f.is_valid]
    # 時刻で対角線が入れ替わらないよう固定する。
    bmesh.ops.triangulate(bm,faces=keep,quad_method='SHORT_EDGE')
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
