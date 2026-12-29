"""左脚で荷重を受けて骨盤の前進を遅らせる。extension 直後に呼ぶ。"""
import math
from mathutils import Quaternion,Vector
from runners import actors,R,D,U
from throw import action
import numpy as np
from stride import BONES
from transition import interpolate
from whip import tangents
from timing import source

# 腰が先に前進を緩め、体が支持点へ向かう間に膝が伸びる。
LEAN=[(684.35,0.,0.),(685.,2.8,8.),(685.85,11.8,11.65),
      (686.65,21.,10.6),(687.55,28.75,6.3),(688.65,32.25,0.),
      (689.8,29.,-5.2),(691.4,17.5,-8.),(693.,5.6,-5.85),(695.,0.,0.)]
PELVIS=.76
OPEN=9.5
SWING=.142


def arch(f,start,top,end):
    u=max(0.,min(1.,(f-start)/(top-start),(end-f)/(end-top)))
    return u*u*(3.-2.*u)


def airborne(keys,arm=False):
    # 遊脚と反対の腕の四元数の大きさが急に変わる。半球を揃え、接地中の脚を避けて短い窓でならす。
    q=np.array([k[1]for k in keys])
    # 区間の両端で旧キーの成分の長さも合わせ、隣の未編集区間の線形補間を保つ。
    lengths=np.linalg.norm(q,axis=1)
    q/=lengths[:,None]
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0:q[i]*=-1
    u=np.arange(-13,14)
    weights=np.exp(-.5*(u/5.25)**2)
    smooth=np.column_stack([np.convolve(v,weights/weights.sum(),'same')for v in q.T])
    if arm:
        blend=np.array([min(1.,20.*arch(t-32,683.,684.9,694.8))for t,_ in keys])
    else:
        blend=np.array([min(1.,4.*arch(t-32,684.35,688.6,694.8))for t,_ in keys])
    q+=(smooth-q)*blend[:,None]
    q/=np.linalg.norm(q,axis=1)[:,None]
    q*=np.geomspace(lengths[0],lengths[-1],len(q))[:,None]
    return [(t,v)for (t,_),v in zip(keys,q)]


def replace(obj,name,keys):
    # 元の接地前の四元数の長さと符号を保持し、未変更の区間に回転を持ち込まない。
    ad=obj.id_data.animation_data
    curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    values=[]
    size=len(keys[0][1])
    for j in range(size):
        fc=curves.find(obj.path_from_id(name),index=j)
        xy=np.empty((len(fc.keyframe_points),2),'f')
        fc.keyframe_points.foreach_get('co',xy.ravel())
        values.append(xy[:,1].copy())
    t=xy[:,0]
    before=t<keys[0][0]
    after=t>keys[-1][0]
    data=np.stack(values,axis=1)
    patch=np.array([q for _,q in keys])
    if size==4:
        if patch[0]@data[before][-1]<0:patch[0]*=-1
        for i in range(1,len(patch)):
            if patch[i-1]@patch[i]<0:patch[i]*=-1
        if patch[-1]@data[after][0]<0:data[after]*=-1
    rows=list(zip(t[before],data[before]))+list(zip([t for t,_ in keys],patch))+list(zip(t[after],data[after]))
    action(obj,name,rows)


def bend(bone,arm,delta,parent):
    q=(arm.matrix_world@bone.matrix).to_quaternion()
    return (bone.rotation_quaternion.normalized()@q.inverted()@parent.inverted()@delta@q).normalized()


def leg(arm,bones,shift,tilt,swing):
    thigh,calf,foot=bones
    h,k,f=(arm.matrix_world@b.head for b in bones)
    a,b=(k-h).length,(f-k).length
    origin=h+shift
    ankle=f+swing
    reach=ankle-origin
    length=reach.length
    axis=reach.normalized()
    along=(length*length+a*a-b*b)/(2*length)
    old=(f-h).normalized()
    pole=old.rotation_difference(axis)@((k-h)-old*old.dot(k-h)).normalized()
    if length>=a+b or length<=abs(a-b):
        raise ValueError(f"{thigh.name} 到達距離を外れた。距離 {length:.6f}m")
    target=origin+axis*along+pole*math.sqrt(a*a-along*along)
    u=(k-h).rotation_difference(target-origin)
    v=(f-k).rotation_difference(ankle-target)
    return (bend(thigh,arm,u,tilt),bend(calf,arm,v,u),bend(foot,arm,Quaternion(),v)),a+b-length


def install(sc):
    muted=[o for o in sc.objects if o.type in ('MESH','CURVE','VOLUME')and not o.hide_viewport]
    for o in muted:o.hide_viewport=True
    try:return solve(sc)
    finally:
        for o in muted:o.hide_viewport=False


def solve(sc):
    arm=actors(sc)[2][0]
    hip,pelvis,waist,spine,chest=[arm.pose.bones[n]for n in ('Hip','Pelvis','Waist','Spine01','Spine02')]
    legs=[[arm.pose.bones[side+'_'+n]for n in BONES]for side in ('L','R')]
    left_arm=arm.pose.bones["L_Upperarm"]
    channels=[(hip,'location')]+[(bone,'rotation_quaternion')for bone in (hip,pelvis,waist,spine,chest,left_arm,*legs[0],*legs[1])]
    tracks=[[]for _ in channels]
    margin=[1.,1.]
    # 左腕のひとつ前の振りで、すでに跳ねが生じている。左足は接地まで手を入れない。
    lead=[]
    for k in range(715*32,716*32+8):
        t=k/32
        sc.frame_set(int(t),subframe=t%1)
        lead.append((t,left_arm.rotation_quaternion.copy()))
    # t は原板、f は作品の時刻。ブロック開始前と追走復帰後には元の姿勢へ接続。
    for k in range(716*32+8,727*32+1):
        t=k/32
        f=t-32
        for _ in range(3):f+=t-source(f)
        sc.frame_set(int(t),subframe=t%1)
        angle=-math.radians(interpolate(f,LEAN))
        if not angle:
            values=[getattr(obj,name).copy()for obj,name in channels]
        else:
            # 胸から腰へ逆にたどって各骨長を維持。鎖骨・肩・胸・首の世界姿勢は保つ。
            bones=(hip,waist,spine,chest)
            points=[arm.matrix_world@bone.head for bone in bones]
            q,w,r=[Quaternion(R,coef*angle)for coef in (.98,1.24,.81)]
            shift=sum((v-(rot@v)for rot,v in zip((q,w,r),[b-a for a,b in zip(points,points[1:])])),Vector())
            offset=hip.rotation_quaternion.normalized()@((arm.matrix_world@hip.matrix).to_3x3().inverted()@shift)
            identity=Quaternion()
            tilt=Quaternion(R,angle*PELVIS)
            # 左手を腿から逃がし、空中の右足は低く後ろへ残す。
            open_arm=Quaternion(D,math.radians(OPEN*arch(f,684.55,687.32,695.)))
            swing=(-.84*D-.51*U)*(SWING*arch(f,684.5,688.4,693.8))
            values=[hip.location+offset,bend(hip,arm,q,identity),bend(pelvis,arm,tilt,q),
                    bend(waist,arm,w,q),bend(spine,arm,r,w),bend(chest,arm,identity,r),bend(left_arm,arm,open_arm,identity)]
            pivot=arm.matrix_world.to_3x3()@(pelvis.head-hip.head)
            shift+=q@pivot-pivot
            for i,chain in enumerate(legs):
                offset=arm.matrix_world.to_3x3()@(chain[0].head-pelvis.head)
                controls,gap=leg(arm,chain,shift+tilt@offset-offset,tilt,swing if i else Vector())
                values.extend(controls)
                margin[i]=min(margin[i],gap)
        for row,v in zip(tracks,values):row.append((t,v))
    for (obj,name),keys in zip(channels,tracks):
        if obj in legs[1]:keys=airborne(keys)
        if obj==left_arm:keys=airborne(lead+keys,arm=True)
        replace(obj,name,keys)
        tangents(obj,name,keys)
    return dict(lean=LEAN,pelvis=PELVIS,open_deg=OPEN,swing=SWING,margin_mm=[m*1000 for m in margin])
