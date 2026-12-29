"""投擲姿勢のまま握りを内へ返す。右前腕の断面を使い、逆向きの末節から肘に向かって回旋を逃がす。"""
import numpy as np
from mathutils import Matrix
from footing import get_xyz

ROLL=10.
SHIFT=5.27
GAP=.039
TURN=-1.

def step(t):
    u=np.clip(t,0.,1.)
    return u*u*(3.-2.*u)

def orient(p):
    x,y,z=p.T
    # z軸の単純反転は前腕を折る。手根から前腕長軸へ断面法線を連続に回す。
    u=np.clip((z-45.)/91.,0,1)
    for _ in range(12):
        t=45.+u*91.
        a=.704*u
        dy=y-129.26*(1.-np.cos(a))
        dz=z-45.-129.26*np.sin(a)
        h=dy*np.sin(a)+dz*np.cos(a)
        u=np.clip(u+h/91.,0.,1.)
    t=np.where(u<1e-7,z,np.where(u>1-1e-7,136.+h,t))
    roll=np.radians(ROLL)
    # 中心線と断面法線。手の甲から前腕に達する間で回旋の軸を合わせる。
    a=.704*u
    phase=step((t-39.)/101.)
    b=a+(roll-a)*(1-phase)
    src=np.stack([(-19.-.17*(t-134))*phase,129.26*(1-np.cos(a))+(t-136).clip(0)*np.sin(a),
                  45+129.26*np.sin(a)+(t-136).clip(0)*np.cos(a)+(t-45).clip(max=0)],axis=1)
    # 手根に至るまでに緩やかに握り中心の差を吸収。
    dst=src.copy()
    dst[:,0]+=SHIFT*(1-phase)
    dy=src[:,1]
    dst[:,1]+=(z*0+t*np.sin(roll)-dy)*(1-phase)
    dst[:,2]+=(t*np.cos(roll)-src[:,2])*(1-phase)
    twist=np.pi*TURN*(1-step((t-70.)/217.))
    def rx(q):
        c,s=np.cos(q),np.sin(q)
        o=np.zeros_like(q);j=o+1.
        return np.stack((j,o,o,o,c,-s,o,s,c),axis=1).reshape(-1,3,3)
    r=rx(twist)[:,[1,2,0]][:,:,[1,2,0]]
    mat=rx(-b)@r@rx(a)
    dest=dst+np.einsum('nij,nj->ni',mat,p-src)
    return dest,mat,t

def fit(arm,staff,body,wood):
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
    inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
    m=np.array(inv.inverted())
    mesh=body.data
    xyz=get_xyz(mesh.vertices)
    p=(xyz@m[:3,:3].T+m[:3,3]+[.18,0,0])*1e3
    groups={body.vertex_groups['R_'+key].index for key in ('Forearm','Hand')}
    use=np.array([any(g.group in groups and g.weight>0 for g in v.groups) for v in mesh.vertices])
    ids=np.flatnonzero(use)
    dest,rot,t=orient(p[ids])
    ids=ids[t<287.]
    dest=dest[t<287.]
    rot=rot[t<287.]
    local=p[ids]
    def update(pts):
        disp=(pts[ids]-xyz[ids])@m[:3,:3].T*1000
        q=dest+np.einsum('nij,nj->ni',rot,disp)
        r=np.linalg.norm(q[:,1:],axis=1)
        q[:,1:]*=(1+(GAP+.14*np.exp(-((local[:,0]-17.)/7.)**2))*step((20.-r)/6.)/r.clip(.1))[:,None]
        pts[ids]=xyz[ids]+(q-local)@np.array(inv)[:3,:3].T/1000.
        return pts
    for k in mesh.shape_keys.key_blocks:
        new=update(get_xyz(k.data))
        k.data.foreach_set('co',new.astype('f').ravel())
    mesh.vertices.foreach_set('co',update(xyz.copy()).astype('f').ravel())
    # 筋腹までのねじれを新しい断面に再配分。
    for i,h in zip(ids,t[t<287.]):
        if 65<h<238:
            u=min(1.,max(0.,(h-72.)/152.))
            g=u*u*(3-2*u)
            body.vertex_groups["R_Hand"].add([int(i)],1.-g,"REPLACE")
            body.vertex_groups["R_Forearm"].add([int(i)],g,"REPLACE")
    mesh.update()
    return dict(count=len(ids),roll=ROLL,shift=SHIFT,gap=GAP,turn=TURN)
