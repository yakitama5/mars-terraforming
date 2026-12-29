"""既存リグの掌寸法と巻き革を基準に末節を離し、対向する母指腹を作る。"""
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from types import SimpleNamespace
import grip, grip_skin
from runners import key


def smooth(x):
    a=np.clip(x,0.,1.)
    return a*a*(3-2*a)


def skin(_points,_tri,step,zmax,index):
    origin=np.array([-.27,-.059,-.055])
    dim=np.ceil((np.array([-.085,.078,zmax])-origin)/step).astype(int)
    x,y,z=[(np.arange(n,dtype='f')*step+o)*1000 for n,o in zip(dim,origin)]
    x=x+180
    # 旧版の指節長を踏襲。示指側から小指側へ進むにつれ柄を浅く握り、掌の線が斜めになる。
    X,Y,Z=np.ix_(x,y,z)
    field=np.maximum(32*(1-np.sqrt(((X+2)/60)**2+((Y-.14*X+3)/36)**2+((Z-44+.09*X)/37)**2)),
                     31*(1-np.sqrt(((X+1)/47)**2+((Y-15)/33)**2+((Z-78)/36)**2))).astype('f')
    def append(points):
        for a,b in zip(points,points[1:]):
            u,v,w,r=a
            i,j,k,h=np.subtract(b,a)
            mask=[np.flatnonzero((p>min(l,l+d)-max(r,r+h)-5)&(p<max(l,l+d)+max(r,r+h)+5))for p,l,d in zip((x,y,z),a,(i,j,k))]
            cut=np.ix_(*mask)
            xx,yy,zz=np.ix_(x[mask[0]]-u,y[mask[1]]-v,z[mask[2]]-w)
            t=np.clip((i*xx+j*yy+k*zz)/(i*i+j*j+k*k),0.,1.)
            f=r+h*t-np.sqrt((xx-i*t)**2+(yy-j*t)**2+(zz-k*t)**2)
            g=field[cut]
            field[cut]=np.maximum(f,g)+.125*np.maximum(0,2-abs(f-g))**2
    for j,(root,tip,size) in enumerate([(45,49,1.0),(13,16,1.02),(-17,-18,.97),(-44,-46,.945)]):
        yz=[(-14,41,18),(-25,25,15.6),(-28,11,14),(-26,-2,12.8),(-20,-16,13),(-8,-23,12.25),(5,-24,12.3),(15,-19,10.8),(19,-14,10.3),(20,-12,10.6)]
        q=[.015,.145,.208,.29][j]
        def curl(y,z):
            return (y*np.cos(q)-z*np.sin(q),z*np.cos(q)+y*np.sin(q))
        append([(root+(tip-root)*k/9+1.4*np.sin(k*.66+j),*curl(a,b),r*size) for k,(a,b,r) in enumerate(yz)])
    # 母指は示指の上を横切らずに、母指球から曲げた末節で柄の斜め反対側を押さえる。
    append([(15,26,63,25),(36,32,52,21),(50,34,39,18),(57,34,28,15.6),
            (57,32,22,14.1),(53,26,17,12.8),(47,17,14,12.35)])
    for i in range(3):
        field=.5*field+.25*(np.roll(field,1,i)+np.roll(field,-1,i))
    np.minimum(field,np.hypot(Y,Z)-12.32,out=field)
    field[:2]=field[-2:]=-5
    field[:,:2]=field[:,-2:]=-5
    field[:,:,:2]=field[:,:,-2:]=-5
    return grip_skin.surface(field,origin,step)


def resculpt(sc):
    arm,staff,body,wood=list(grip.actors(sc))[1]
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
    inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
    m=np.array(inv.inverted())
    def vertices():
        co=np.empty((len(body.data.vertices),3),'f')
        body.data.vertices.foreach_get('co',co.ravel())
        return co,co@m[:3,:3].T+m[:3,3]
    co,p=vertices()
    x,y,z=p.T
    ids=np.flatnonzero((abs(x+.18)<.101)&(abs(y)<.094)&(z>-.084)&(z<.117))
    assert all(k.name.startswith(('Closed hand','Cast curl'))for k in body.data.shape_keys.key_blocks)
    body.shape_key_clear()
    old=grip_skin.raster
    grip_skin.raster=skin
    try:
        grip_skin.replace(body,ids,inv,None,None,2)
    finally:
        grip_skin.raster=old
    grip.resurface(body,SimpleNamespace(parent_bone='R_Hand'),inv)
    co,p=vertices()
    # 革巻きの実断面を内側から放射状に探す。運動中の浮動小数誤差と面の弦長を残す。
    xyz=grip.xyz(wood,staff)
    tree=BVHTree.FromPolygons(xyz.tolist(),grip.faces(wood).tolist(),all_triangles=True)
    rot=g.to_3x3()
    radius=np.linalg.norm(p[:,1:],axis=1)
    active=np.flatnonzero((abs(p[:,0]+.18)<.074)&(radius<.0136))
    prior=p.copy()
    for i in active:
        base=g@Vector((p[i,0],0,0))
        direction=rot@Vector((0,*p[i,1:])).normalized()
        hit,normal,idx,r=tree.ray_cast(base,direction,.015)
        if hit is None or not .010<r<.0124:continue
        amount=.68*smooth((.0136-radius[i])/.00115)*smooth((.009-abs(p[i,2]))/.004)
        p[i,1:]*=1+amount*((r+.000178)/radius[i]-1)
    # 革の稜線をまたぐ三角形だけ縮みを止める。面ごとに調べ、頂点が外にあるだけでは合格させない。
    faces=grip.faces(body)
    near=faces[np.isin(faces,active).any(axis=1)]
    local,remap=np.unique(near,return_inverse=True)
    for _ in range(12):
        mapped=p[local]@np.array(g)[:3,:3].T+np.array(g)[:3,3]
        mesh=BVHTree.FromPolygons(mapped.tolist(),remap.reshape(-1,3).tolist(),all_triangles=True,epsilon=.000099)
        pairs=mesh.overlap(tree)
        if not pairs:break
        blocked=np.unique(near[[i for i,j in pairs]])
        p[blocked]=.34*p[blocked]+.66*prior[blocked]
    co[active]=p[active]@np.array(inv)[:3,:3].T+np.array(inv)[:3,3]
    body.data.vertices.foreach_set('co',co.ravel())
    body.data.update()
    x,y,z=p.T
    x=x+.18
    phi=np.arctan2(y,-z)
    radius=np.hypot(y,z)
    active=smooth((.085-abs(x))/.015)*smooth((.078-radius)/.024)
    # 指先同士に空間を設けたので閉じた掌の切断面は要らない。
    finger=(y<0)|(z<(.0011+.005*smooth((.036-x)/.008)))
    blend=smooth((phi+2.2)/.87)*finger
    thumb=smooth((y-.002)/.018)*(1-finger)
    starts=np.where(finger,np.interp(x,[-.05,-.018,.016,.044],[717.85,718.36,718.78,719.14]),719.17)
    body.shape_key_add(name='Closed hand')
    for j,f in enumerate(np.arange(717.875,720.126,.125)):
        fraction=smooth((f-starts)/(720.125-starts))
        a=blend*fraction
        own=np.maximum(0,phi+1.55)
        angle=phi-.657*own*a
        r=radius+a*(.014+.019*own)
        d=np.stack((.145*x*a,r*np.sin(angle)-y,-r*np.cos(angle)-z),axis=1)
        d+=np.outer(thumb*fraction,[.015,.022,.012])
        d[:,2]+=.0018*smooth((z-.002)/.007)*smooth((f-719.875)/.25)
        k=body.shape_key_add(name=f'Cast curl {j:02}',from_mix=False)
        k.data.foreach_set('co',(co+((d*active[:,None])@np.array(inv)[:3,:3].T)).astype('f').ravel())
        key(k,f-.125,value=0)
        key(k,f,value=1)
        if f<720.12:key(k,f+.125,value=0)
    body.data.update()
