"""投げ終えた後の回内。柄が手から離れきった時点から手の向きを戻す。"""
import numpy as np
from footing import get_xyz
from mathutils import Matrix
from timing import source
import reverse_hold as grip

def opened(mesh):
    shape=mesh.shape_keys.key_blocks
    basis=get_xyz(shape[0].data)
    return basis+sum(get_xyz(shape[name].data)-basis for name in ('Cast curl 18','Final pressure 27','Wrap tension'))

def install(arm,staff,body,wood):
    mesh=body.data
    start=get_xyz(mesh.vertices)
    old=opened(mesh)
    info=grip.fit(arm,staff,body,wood)
    base=get_xyz(mesh.vertices)
    full=opened(mesh)
    ids=np.flatnonzero(np.linalg.norm(full-old,axis=1)>1.e-7)
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
    inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
    m=np.array(inv.inverted())
    p=(start[ids]@m[:3,:3].T+m[:3,3]+[.18,0,0])*1000.
    def local(x):return (x[ids]-start[ids])@m[:3,:3].T*1000.
    y0,y1=local(full)+p,local(old)+p
    _,_,t=grip.orient(p)
    a=np.clip((t-45)/91.,0,1)*.704
    phase=grip.step((t-39.)/101.)
    b=(np.radians(grip.ROLL)-a)*(1-phase)
    t0=np.pi*grip.TURN*(1-grip.step((t-70.)/217.))
    def rx(q):
        c,s=np.cos(q),np.sin(q)
        o=np.zeros_like(q);j=o+1.
        return np.stack((j,o,o,o,c,-s,o,s,c),axis=1).reshape(-1,3,3)
    def rot(h):
        z=rx(h*t0)[:,[1,2,0]][:,:,[1,2,0]]
        return rx(-a-b*h)@z@rx(a)
    # 主軸上の手根中心を保つ。開いた指の長さを補間でつぶさない。
    src=np.stack([(-19.-.17*(t-134))*phase,129.26*(1-np.cos(a))+(t-136).clip(0)*np.sin(a),
                  45+129.26*np.sin(a)+(t-136).clip(0)*np.cos(a)+(t-45).clip(max=0)],axis=1)
    def turn(h):
        return np.einsum('nij,nj->ni',rot(h),y1-src)
    advance=y0-src-turn(1.)
    steps=16
    for i in range(1,steps+1):
        h=1-grip.step(i/steps)
        pose=base.copy()
        target=src+turn(h)+h*advance
        pose[ids]+=(target-y0)@np.array(inv)[:3,:3].T/1000.
        key=body.shape_key_add(name=f'Pronation {i:02}',from_mix=False)
        key.data.foreach_set('co',pose.astype('f').ravel())
        for j,value in [(i-1,0.),(i,1.),(i+1,0.)][:2+(i<steps)]:
            key.value=value
            key.keyframe_insert('value',frame=source(690.+j))
    ad=mesh.shape_keys.animation_data
    for curve in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        if 'Pronation' in curve.data_path:
            for k in curve.keyframe_points:k.interpolation='LINEAR'
    info['settle']=[690.,706.]
    return info

fit=install
