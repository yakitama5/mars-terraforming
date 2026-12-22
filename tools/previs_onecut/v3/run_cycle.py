"""左右の着地の間を基準に腰と胸の反動を解き、同じ足跡を保つ。"""
import bisect
from math import pi,cos,sin,sqrt,radians,atan2
from mathutils import Vector,Quaternion
import stride
from load_transfer import bake

UP=Vector((0,0,1))
X=Vector((1,0,0))


def rhythm(arm,f):
    contacts=arm['plant_contacts']
    i=min(len(contacts)-2,max(0,bisect.bisect_right(contacts,f)-1))
    dt=contacts[i+1]-contacts[i]
    u=(f-contacts[i])/dt
    # 足音を時刻基準にしつつ、接地の前後で角速度が段差にならない補間。
    before=2*dt/(contacts[i+1]-contacts[i-1]) if i else 1.
    after=2*dt/(contacts[i+2]-contacts[i]) if i+2<len(contacts) else 1.
    phase=i+u*u*(3-2*u)+u*(1-u)*((1-u)*before-u*after)
    return (phase+int(arm['first_right']))*pi


def signed_yaw(bones,joint,front,left):
    across=bones['L_'+joint].head-bones['R_'+joint].head
    return atan2(-across.dot(front),across.dot(left))


def phase_rotation(bone,m,q):
    pose=(m@bone.matrix).to_quaternion()
    return bone.rotation_quaternion@pose.inverted()@q@pose


def shoulder_turn(axis,across,desired):
    # 肩の線を脊柱の周りに回して目標方位に垂直にする。頸の位置は変えない。
    turn=0.
    for _ in range(6):
        v=Quaternion(axis,turn)@across
        d=axis.cross(v).dot(desired)
        if abs(d)<.001:
            raise ValueError('胸郭を解けない')
        turn-=min(.35,max(-.35,v.dot(desired)/d))
    return turn


def posture(arm,index,f):
    from huntqa import ground
    m=arm.matrix_world
    rot=m.to_quaternion()
    front=rot@X
    front.z=0
    front.normalize()
    left=UP.cross(front)
    b=arm.pose.bones
    p=m@b['Pelvis'].head
    hip=m@b['Waist'].head
    head=m@b['Head'].head
    phase=rhythm(arm,f)
    local=phase*2
    # 着地で膝を抜き、踵を離した後の飛翔で最大高。胸は腰より少し遅れて復帰。
    bounce=-(.046,.045,.045)[index]*cos(local-(.25,.32,.21)[index])
    nod=-(.049,.048,.052)[index]*cos(local-(.96,1.02,1.04)[index])
    lift=(.876,.850,.898)[index]+bounce-ground(p)
    h=(.460,.468,.419)[index]+nod-bounce-(hip.z-p.z)
    direction=head-hip
    n=direction.length
    if h>=n:
        raise ValueError('上体の長さを超える上下動')
    sway=(.044,.064,.058)[index]*sin(phase-.22)
    target=(front*cos(sway)+left*sin(sway))*sqrt(n*n-h*h)+UP*h
    swing=direction.rotation_difference(target)
    pelvis=signed_yaw(b,'Thigh',rot.inverted()@front,rot.inverted()@left)
    # 右脚と左肩、左脚と右肩を連動。槍は腕を伸ばし切らずに保持する。
    shoulder=radians((-28.,-1.,2.)[index])-(.66,1.05,1.12)[index]*(pelvis-radians(3.))
    shoulder+=radians((2.1,3.7,4.4)[index])*cos(phase-.25)
    across=m.to_3x3()@(b['L_Upperarm'].head-b['R_Upperarm'].head)
    axis=target.normalized()
    turn=shoulder_turn(axis,swing@across,front*cos(shoulder)+left*sin(shoulder))
    upper=Quaternion(axis,turn)@swing
    # 胸郭を捻っても視線が獲物を大きく外れないようにする。
    keys={'Waist':phase_rotation(b['Waist'],m,upper),
          'Head':phase_rotation(b['Head'],m,upper.inverted().slerp(Quaternion(),.18))}
    if index:
        free='L' if index==1 else 'R'
        upperarm=b[free+'_Upperarm']
        v=m.to_3x3()@(b[free+'_Hand'].head-upperarm.head)
        extra=-radians(13. if index==1 else 9.)*min(1.,max(-1.,v.dot(front)*4.))
        keys[upperarm.name]=phase_rotation(upperarm,m,Quaternion(left,extra))
    # 旧腕と槍のソケットの校正を済ませた後に腰を動かす。靴先は移動させない。
    for side in stride.SIDES:
        bones=[b[side+'_'+k] for k in stride.BONES]
        chain=[(m@bone.head,(m@bone.matrix).to_quaternion(),bone.rotation_quaternion.copy())
               for bone in bones]
        for bone,q in zip(bones,stride.pose(chain,-UP*lift)):
            keys[bone.name]=q
    return arm.parent.delta_location.z+lift,keys


def retarget(sc,people):
    times=range(2392,(sc.frame_end+4)*4+1)
    shifts=[[] for i in range(3)]
    poses=[{} for i in range(3)]
    for k in times:
        f=k/4
        sc.frame_set(int(f),subframe=f%1.)
        for actor,(arm,staff,arms) in people.items():
            shift,bones=posture(arm,actor-1,f)
            shifts[actor-1].append((f,shift))
            for name,q in bones.items():
                seq=poses[actor-1].setdefault(name,[])
                if seq:
                    q.make_compatible(seq[-1][1])
                seq.append((f,q))
    for actor,(arm,staff,arms) in people.items():
        ad=arm.animation_data
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        for name,values in poses[actor-1].items():
            bake(bag,arm.pose.bones[name],'rotation_quaternion',values)
        owner=arm.parent
        for f,h in shifts[actor-1]:
            owner.delta_location.z=h
            owner.keyframe_insert('delta_location',index=2,frame=f)
