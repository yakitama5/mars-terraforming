"""I04f　踏み込み中の肘を外へ逃がし、沈む肩に遅れて槍先を降ろす。transfer.install の直後。"""
import math
import numpy as np
from transition import interpolate,into_space,twist,unit


def pitch(f):
    # 胸がF672で持ち上がり、F677台で沈んでから戻る。穂先で見える上下の遅れを握り中心の回転に換算。
    return interpolate(f,[(669,0,0),(671.7,.28,.36),(673.6,1.18,0),
                          (676.5,-.34,-.83),(679.1,-1.95,0),(681.7,.21,.98),
                          (683.45,1.22,0),(686.625,0,0)])


def swivel(f):
    return interpolate(f,[(665,0,0),(669,26.,9.),(672,49.,4.5),(676.8,55.,0),
                          (679,48.,-6.),(682,21.,-10.),(685.35,0,0)])


def install(sc):
    from mathutils import Quaternion,Vector
    from runners import R,D,U,actors
    from throw import world
    from follow import replace
    from timing import source
    arm,staff,arms=actors(sc)[2]
    socket,_,(upper,fore,hand)=arms['R']
    def components(v):return np.array([v.dot(axis) for axis in (R,D,U)])
    def vector(v):return R*float(v[0])+D*float(v[1])+U*float(v[2])
    knots=np.arange(664.,687.125,.125)
    times=np.array([source(float(f))for f in knots])
    offset=Vector((staff['holds']['R'],0,0))
    hidden=[obj for obj in sc.objects if obj.type in ('MESH','CURVE','VOLUME') and not obj.hide_viewport]
    for obj in hidden:obj.hide_viewport=True
    channels=[(upper,'rotation_quaternion'),(fore,'rotation_quaternion'),(hand,'rotation_quaternion'),
              (hand,'location'),(staff,'rotation_quaternion'),(staff,'location')]
    tracks=[[]for _ in channels]
    try:
        for k in range(math.ceil(times[0]*8),math.floor(times[-1]*8)+1):
            t=k/8
            f=float(np.interp(t,times,knots))
            sc.frame_set(int(t),subframe=t%1)
            shoulder,elbow,wrist=[world(arm,'R_'+name) for name in ('Upperarm','Forearm','Hand')]
            pose=staff.matrix_world.copy()
            pivot=pose@offset
            axis=pose.to_quaternion()@Vector((1,0,0))
            delta=Quaternion(axis.cross(U).normalized(),math.radians(pitch(f)))
            pose=delta.to_matrix().to_4x4()@pose
            pose.translation+=pivot-pose@offset
            tip=pose@socket
            # 上腕と前腕の長さを維持したまま、肩から手首へ向く直線の周りに肘だけを回す。
            e,w,b=[components(v-shoulder) for v in (elbow,wrist,tip.translation)]
            theta=math.radians(twist(e,w)+swivel(f))
            l1,l2,d=np.linalg.norm(e),np.linalg.norm(w-e),np.linalg.norm(b)
            along=(l1*l1-l2*l2+d*d)/(2*d)
            gap=math.sqrt(l1*l1-along*along)
            a=vector(into_space(b).T@[-gap*math.cos(theta),gap*math.sin(theta),along])
            top=(elbow-shoulder).rotation_difference(a)@upper.rotation_quaternion
            lower=(wrist-elbow).rotation_difference(tip.translation-shoulder-a)@fore.rotation_quaternion
            for channel,value in zip(tracks,(top,lower,tip.to_quaternion(),tip.translation,pose.to_quaternion(),pose.translation)):
                channel.append((t,value.copy()))
        for (obj,path),keys in zip(channels,tracks):replace(obj,path,keys)
    finally:
        for obj in hidden:obj.hide_viewport=False
    return dict(count=len(tracks[0]),start=tracks[0][0][0],end=tracks[0][-1][0])
