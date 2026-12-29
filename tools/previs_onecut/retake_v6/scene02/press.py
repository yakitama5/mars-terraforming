"""I03g　爪と末節を一枚の曲面に保ち、革巻きに面した腹だけを押し込む。"""
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from footing import get_xyz
from underfur import step,scalar
import grip,carpus


def polish(sc):
    info=carpus.polish(sc,rounded=True)
    arm,staff,body,wood=list(grip.actors(sc))[1]
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
    inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
    mesh=body.data
    base=get_xyz(mesh.vertices)
    m=np.array(inv.inverted())
    p=(base@m[:3,:3].T+m[:3,3]+[.18,0.,0.])*1000.
    x,y,z=p.T
    q=p.copy()
    # 示指背側から第2中手骨まで。指間の谷は残し、隆起の縁だけを局所的にならす。
    ease=step((37-abs(x-45))/18)*step((39-abs(z-48))/22)*step((19-y)/16)*step((y+65)/16)
    ed=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',ed.ravel())
    i,j=ed.T
    a,b=np.r_[i,j],np.r_[j,i]
    live=ease[a]>.001
    a,b=a[live],b[live]
    active=np.unique(a)
    count=np.maximum(np.bincount(a,minlength=len(p)),1)
    for _ in range(52):
        for k in range(3):
            mean=np.bincount(a,weights=q[b,k],minlength=len(p))/count
            q[active,k]+=.72*ease[active]*(mean[active]-q[active,k])
    bridge=step((33-abs(x-44))/20)*step((38-abs(z-46))/19)
    q[:,0]-=bridge*step((x-38)/18)*3.8
    q[:,1]+=bridge*step((-y-10)/19)*1.95
    # 示指中手骨の斜面を手背に接続。末節・柄に面する側へは及ぼさない。
    heel=step((x-29)/22)*step((z-18)/12)*step((y+52)/13)
    heel*=np.exp(-((z-44)/16)**2-((y+18)/21)**2)
    q[:,0]-=heel*4.75
    q[:,1]+=heel*2.55
    r=np.hypot(y,z)
    # 母指の爪床の側縁と末節の曲がりにのみ影を返す。
    nail=scalar(mesh,'Nail margin')
    fold=scalar(mesh,'Joint folds')
    thumb=step((22-abs(x-49))/10)*step((y-23)/7)*step((69-y)/12)*step((z-1)/5)*step((42-z)/13)
    # 自由縁には細い反射だけを残す。爪の脇と甘皮は同じ濃さで囲まない。
    plate=scalar(mesh,'nails')
    distal=np.where(z>2,15.1-z-.35*(x-61)-.32*(y-43),
                     z-np.interp(x,[-45,-17,17,48],[-5.2,-7.2,-9.1,-12.]))
    edge=step((distal-2.5)/3.7)
    side=step((1.6-distal)/4)
    tint=np.interp(x,[-45,-17,17,48],[.76,.83,.85,.79])
    plate*=np.where(z>2,.84,tint)+.15*edge
    nail*=np.where(z>2,.23,.54)*(.91-.78*edge-.29*side)
    scalar(mesh,'nails',plate)
    knot=z-29.7+.12*(x-48)+.42*np.sin(.54*x)
    fold=np.maximum(fold,thumb*(.81*np.exp(-((knot/1.43)**2))+.43*np.exp(-((knot-3.6)/1.05)**2)))
    q[:,1]-=thumb*.78*np.exp(-(knot/1.95)**2)*step((y-38)/8.)
    contact=np.zeros(len(x))
    for index,(cx,w,amount) in enumerate([(48.,10.6,1.),(16.,10.,.98),(-15.,9.,.82),(-44.,8.9,.72)]):
        u=x-cx
        tip=step((w+2-abs(u))/4.8)*step((-z+2)/5)*step((z+30)/9)
        contact=np.maximum(contact,amount*tip*step((r*-1+17.4)/3.9)*step((y+15)/7))
        # 関節の横しわは節の山の前後のみ。
        back=step((-y-15)/11)*step((66+y)/14)*step((13.5-abs(u))/6)
        for f,depth in ((-8+1.2*index,.65),(19.8-1.4*index,.82)):
            v=z-f+.02*u*u+.74*np.sin(.32*x+index)
            wrinkle=back*(np.exp(-(v/1.15)**2)+.48*np.exp(-((v-3.1)/1.06)**2))
            fold=np.maximum(fold,wrinkle*.77)
            q[:,1]+=wrinkle*depth
    # 腹の接触幅は真円近似から求めず、革巻きの三角形への距離で決める。
    wood_xyz=grip.xyz(wood,staff)
    tree=BVHTree.FromPolygons(wood_xyz.tolist(),grip.faces(wood).tolist(),all_triangles=True)
    rot=g.to_3x3()
    mark=np.flatnonzero(contact>.001)
    for i in mark:
        start=g@Vector((p[i,0]*.001-.18,0.,0.))
        axis=rot@Vector((0.,y[i],z[i])).normalized()
        hit,_,_,h=tree.ray_cast(start,axis,.015)
        if hit is None:continue
        valley=np.exp(-((x[i]-50.)/4.2)**2-((y[i]+10.5)/1.8)**2)
        target=h*1000+.275-.087*valley
        q[i,1:]+=contact[i]*min(0.,target-r[i])*p[i,1:]/r[i]
    assert np.max(np.linalg.norm(q-p,axis=1))<12.
    import wrist_line
    bones=inv.inverted()@body.matrix_world.inverted()@arm.matrix_world
    def at(part):
        v=bones@arm.data.bones['R_'+part].head_local
        return (np.asarray(v)+[.18,0.,0.])*1000
    q=wrist_line.center(q,at('Hand'),at('Forearm'))
    # 手首の補正後に現れる第2中手骨下端の稜線を、隣接方向の違う2段階の平滑化でつなぐ。
    # 早い変化は均し、広い曲面は変位の平均を引いて元の厚みを保つ。
    u,v,t=q.T
    zone=step((32-np.abs(t-51))/19)*step((u-8)/22)*step((82-u)/14)*step((15-v)/21)*step((v+53)/13)
    left,right=ed.T
    src,dst=np.r_[left,right],np.r_[right,left]
    use=zone[src]>.001
    selected,src=np.unique(src[use],return_inverse=True)
    dst=dst[use]
    count=np.bincount(src)
    def filter_field(value,steps):
        current=value.copy()
        for _ in range(steps):
            for axis in range(3):
                mean=np.bincount(src,weights=current[dst,axis])/count
                current[selected,axis]+=.78*zone[selected]*(mean-current[selected,axis])
        return current
    offset=filter_field(q,138)-q
    q+=offset-.67*filter_field(offset,104)
    delta=((q-p)@np.array(inv)[:3,:3].T*.001).astype('f')
    # 展開時、母指の動きを手根まで一律に運ぶと掌の外側が折り返す。
    # 末節の対向を変えずに、付け根から手根までの皮膚に移動を分散。
    release=np.where((z>1.1+5*step((36-x)/8))&(y>0),.455,1.)
    for key in mesh.shape_keys.key_blocks:
        displacement=get_xyz(key.data)-base
        key.data.foreach_set('co',(base+delta+displacement*release[:,None]).astype('f').ravel())
    mesh.vertices.foreach_set('co',(base+delta).astype('f').ravel())
    mesh.update()
    scalar(mesh,'Nail margin',nail)
    scalar(mesh,'Joint folds',fold)
    info.update(pressed=int((contact>.4).sum()),smoothed=len(active),max_press=float(np.max(r-np.linalg.norm(q[:,1:],axis=1))))
    roll_open(mesh.shape_keys)
    return info


def roll_open(keys):
    """重みを一様3次Bスプラインにする。区間境界で速度・加速度を保ち、負の重みを作らない。"""
    ad=keys.animation_data
    curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    shapes=list(keys.key_blocks)[1:]
    for j,key in enumerate(shapes):
        fc=curves.find(key.path_from_id('value'))
        peak=717.875+j*.125
        def basis(t):
            if j==len(shapes)-1 and t>=0:
                return (5/6,.5) if t==0 else (1.,0.)
            return {0:(2/3,0.),1:(1/6,-.5),-1:(1/6,.5)}.get(t,(0.,0.))
        fc.keyframe_points.clear()
        fc.keyframe_points.add(5)
        for point,t in zip(fc.keyframe_points,range(-2,3)):
            y,slope=basis(t)
            x=peak+t*.125
            point.co=(x,y)
            point.interpolation='BEZIER'
            point.handle_left_type=point.handle_right_type='FREE'
            point.handle_left=(x-.125/3,y-slope/3)
            point.handle_right=(x+.125/3,y+slope/3)
        fc.update()
