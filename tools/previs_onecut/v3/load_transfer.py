"""マンモスの支持脚。時間補間で生じる接地ずれを、荷重中の肩甲と腰で吸収する。"""
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from flight import curve
from v4.s02_mammoth_motion import gait_phase,limb_phase,_LEGS,SUPPORT,STRIDE
from v4.s02_timing import motion_frame


def bake(channels,bone,path,rows):
    for i in range(len(rows[0][1])):
        name=bone.path_from_id(path)
        channel=channels.find(name,index=i)
        if not channel:
            channel=channels.new(name,index=i)
        channel.keyframe_points.clear()
        channel.keyframe_points.add(len(rows))
        values=np.array([(f,p[i]) for f,p in rows],'f')
        channel.keyframe_points.foreach_set('co',values.ravel())
        for k in channel.keyframe_points:
            k.interpolation='LINEAR'
        channel.update()


def lock(sc,clock,begin=475,end=719):
    arm=sc.objects['Armature']
    limbs=[[arm.pose.bones[f'tripo::{side}_{name}_Limb_{i}'] for i in (0,2)] for side,name in _LEGS]
    mute=[]
    for ob in sc.objects:
        if ob.type in ('MESH','VOLUME') and not ob.hide_viewport:
            ob.hide_viewport=True
            mute.append(ob)
    active=STRIDE*SUPPORT
    records=[[] for _ in limbs]
    for tick in range(begin*4,end*4+1):
        f=tick/4
        sc.frame_set(int(f),subframe=f%1)
        phase=gait_phase(motion_frame(clock(f)))
        for i,(shoulder,ankle) in enumerate(limbs):
            progress=limb_phase(phase,i)
            if progress>(active+STRIDE)*.5:
                progress-=STRIDE
            foot=arm.matrix_world@ankle.matrix
            base=arm.matrix_world@shoulder.matrix@shoulder.matrix_basis.inverted()
            records[i].append((f,round(phase-progress,3),progress,foot.translation,foot.to_quaternion(),
                shoulder.location.copy(),base.to_3x3().inverted(),ankle.rotation_quaternion.copy()))
    for ob in mute:
        ob.hide_viewport=False
    action=arm.animation_data.action
    channels=action.layers[0].strips[0].channelbag(arm.animation_data.action_slot).fcurves
    for limb,rows in zip(limbs,records):
        shoulder,ankle=limb
        pivots={}
        for k in {r[1] for r in rows}:
            planted=[r for r in rows if r[1]==k and 0<=r[2]<=active]
            if not planted:
                continue
            center=min(planted,key=lambda r:abs(r[2]-active*.5))
            fixed=Vector(np.median(np.array([r[3] for r in planted]),axis=0))
            pivots[k]=(fixed,center[4])
        offsets=[]
        angles=[]
        for f,k,phase,position,rot,loc,inverse,q in rows:
            if k in pivots:
                fixed,orientation=pivots[k]
                # 着地直前の減速と離地後の蹴りは旧クリップから引き継ぐ。
                w=curve(phase,-1.20,1.20)*(1-curve(phase,active,1.20))
                if w:
                    loc+=inverse@((fixed-position)*w)
                    target=q@rot.inverted()@orientation
                    q=q.slerp(target,w)
            if angles:
                q.make_compatible(angles[-1][1])
            offsets.append((f,loc))
            angles.append((f,q))
        bake(channels,shoulder,'location',offsets)
        bake(channels,ankle,'rotation_quaternion',angles)
    sc.frame_set(end-1)
