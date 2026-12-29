"""離手する瞬間は柄の接線を手に渡し、以降は二本の骨の球面上で振り抜く。"""
import numpy as np
from mathutils import Quaternion, Vector
from runners import actors
from throw import world,action
from transition import unit
from transfer import ease


def cubic(a,b,u,v,t):
    return a+(b-a)*t*t*(3-2*t)+t*(1-t)*((1-t)*u-t*v)


def spline(values,launch=False):
    # 原板の1/8コマ間隔。飛翔中は等加速度なので右側3点で初速が決まる。
    data=np.asarray(values)
    if data.shape[1]==4:
        # 旧原板ではガイドの四元数に桁違いの長さが混在する。方向だけを使う。
        data/=np.linalg.norm(data,axis=1,keepdims=True)
        for x,y in zip(data,data[1:]):
            if x@y<0:y*=-1
    slopes=np.gradient(data,axis=0)
    if launch:
        a,b,c=data[16:19]
        slopes[16]=(4*b-c-3*a)/2
    def sample(t):
        i=int(np.floor(t*8))+16
        return cubic(data[i],data[i+1],slopes[i],slopes[i+1],t*8+16-i)
    return sample


def install(sc):
    muted=[o for o in sc.objects if o.type in ('MESH','CURVE','VOLUME') and not o.hide_viewport]
    for o in muted:o.hide_viewport=True
    try:return solve(sc)
    finally:
        for o in muted:o.hide_viewport=False


def solve(sc):
    arm,staff,arms=actors(sc)[2]
    socket,_,(upper,fore,hand)=arms['R']
    channels=[(upper,'rotation_quaternion'),(fore,'rotation_quaternion'),(hand,'rotation_quaternion'),
              (hand,'location'),(staff,'rotation_quaternion'),(staff,'location')]
    def shoulder(t):
        x=720+t
        sc.frame_set(int(x),subframe=x%1)
        return np.array(world(arm,'R_Upperarm'))
    samples=[]
    for k in range(-16,29):
        s=shoulder(k/8)
        e,w=[np.array(world(arm,'R_'+j)) for j in ('Forearm','Hand')]
        samples.append([e-s,w-e]+[np.array(getattr(o,name)) for o,name in channels])
    a,b,qa,qb,qh,_,qs,p=[spline(v,i>=6) for i,v in enumerate(zip(*samples))]
    l1,l2=np.linalg.norm(a(0)),np.linalg.norm(b(0))
    def held(t,s):
        q=Quaternion(qs(t)).normalized()
        w=p(t)+np.array(q@socket.translation)-s
        d=np.linalg.norm(w)
        n=w/d
        x=(l1*l1+d*d-l2*l2)/(2*d)
        pole=unit(a(t)-n*(a(t)@n))
        # 放す直前に肘を少し内へ送り、前腕が頭上を通る弧を広げる。
        angle=.18*ease((t+.8)/.8)
        e=x*n+np.sqrt(l1*l1-x*x)*(np.cos(angle)*pole+np.sin(angle)*np.cross(n,pole))
        return e,w-e
    start=np.array(held(0,shoulder(0)))
    dt=1/64
    speed=(3*start-4*np.array(held(-dt,shoulder(-dt)))+np.array(held(-2*dt,shoulder(-2*dt))))/(2*dt)
    end=.5
    target=np.array([a(end),b(end)])
    slope=np.array([fn(end+.125)-fn(end-.125) for fn in (a,b)])*4
    def pose(t,s):
        if t<=0:return held(t,s)
        if t>=end:return a(t),b(t)
        e,f=cubic(start,target,speed*end,slope*end,t/end)
        return unit(e)*l1,unit(f)*l2
    tracks=[[] for _ in channels]
    for k in range(-48,97):
        t=k/32
        s=shoulder(t)
        e,f=pose(t,s)
        def guide(original,dest,rotation):
            return Vector(original).rotation_difference(Vector(dest))@Quaternion(rotation).normalized()
        q=Quaternion(qs(t)).normalized()
        wrist=(q@socket.to_quaternion()) if t<=0 else Quaternion(qh(t)).normalized()
        values=[guide(a(t),e,qa(t)),guide(b(t),f,qb(t)),wrist,Vector(s+e+f),q,Vector(p(t))]
        for row,val in zip(tracks,values):row.append((720+t,val))
    for (obj,name),keys in zip(channels,tracks):
        replace(obj,name,keys)
        tangents(obj,name,keys)
    return dict(start=tracks[0][0][0],end=tracks[0][-1][0],step=1/32,velocity=speed.tolist())


def replace(obj,name,keys):
    # 微小な旧四元数を make_compatible に渡すと前後のキーの大きさまで変わる。
    # 既存の成分を直接読み、隣同士の符号だけを揃える。
    ad=obj.id_data.animation_data
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    curves=[bag.fcurves.find(obj.path_from_id(name),index=i) for i in range(len(keys[0][1]))]
    tracks=[]
    for fc in curves:
        xy=np.empty((len(fc.keyframe_points),2),'f')
        fc.keyframe_points.foreach_get('co',xy.ravel())
        tracks.append(xy[:,1])
    t=xy[:,0]
    outside=(t<keys[0][0])|(t>keys[-1][0])
    rows=sorted(list(zip(t[outside],np.stack(tracks,axis=1)[outside]))+[(x,np.array(y)) for x,y in keys],key=lambda row:row[0])
    if len(curves)==4:
        for x,q in rows:
            if 716<=x<=725:q/=np.linalg.norm(q)
        for (_,a),(_,b) in zip(rows,rows[1:]):
            if np.dot(a,b)<0:b*=-1
    action(obj,name,rows)


def tangents(obj,name,keys):
    """ベジェの左右に同じ傾きを与える。時間のハンドル幅は原板の単精度に合わせて丸める。"""
    ad=obj.id_data.animation_data
    curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    first,last=keys[0][0],keys[-1][0]
    for j in range(len(keys[0][1])):
        fc=curves.find(obj.path_from_id(name),index=j)
        points=[pt for pt in fc.keyframe_points if first<=pt.co.x<=last]
        xy=np.array([pt.co for pt in points])
        for i,pt in enumerate(points):
            left=xy[max(i-1,0)]
            right=xy[min(i+1,len(xy)-1)]
            dx,dy=right-left
            x,y=xy[i]
            if x==720:
                # 右手は解放直前、槍は飛翔直後の接線を境界の両側で共用する。
                side=1 if obj.name.startswith("Staff ") else -1
                dx,dy=side*(4*xy[i+side]-3*xy[i]-xy[i+side*2])
            distance=round((keys[1][0]-first)*16384/3)/16384
            offset=dy/dx*distance
            if i<len(points)-1:pt.interpolation='BEZIER'
            pt.handle_left_type=pt.handle_right_type='FREE'
            pt.handle_left=(x-distance,y-offset)
            pt.handle_right=(x+distance,y+offset)
        fc.update()
