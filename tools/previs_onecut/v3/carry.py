"""槍の位置姿勢から手首、肘を逆算。左手、右手を混ぜず4個のグリップを拘束する。"""
import math
import bpy
import numpy as np
from mathutils import Quaternion,Matrix,Vector
from flight import key
import stride
import run_cycle

Z=Vector((0,0,1))
X=Vector((1,0,0))
ROLL={(1,'L'):4.28,(1,'R'):-.986,(2,'R'):3.46,(3,'L'):-1.09}


def setup(sc,bindings):
    people={}
    for arm,sensor,skin,wood,coords,offset in bindings:
        actor=int(arm.name[-1])
        side=sensor.parent_bone[0]
        hand=arm.pose.bones[sensor.parent_bone]
        local=sensor.matrix_world.inverted() @ arm.matrix_world @ hand.matrix
        roll=ROLL[actor,side]
        # 手の原点から柄へ戻す校正値は体格ごとに異なる。
        socket=Matrix.Translation((offset,0,0))@Matrix.Rotation(roll,4,'X')@Matrix.Translation((.18,0,0))@local
        if actor not in people:
            staff=bpy.data.objects.new(f'Staff {actor}',None)
            staff.rotation_mode='QUATERNION'
            sc.collection.objects.link(staff)
            staff['holds']={}
            staff['center_m']=sensor['center_m']
            shaft=wood
            while shaft.parent!=sensor:
                shaft=shaft.parent
            transform=sensor.matrix_world.inverted()@shaft.matrix_world
            shaft.parent=staff
            shaft.matrix_parent_inverse=Matrix.Identity(4)
            shaft.matrix_basis=transform
            people[actor]=arm,staff,{}
        arm,staff,arms=people[actor]
        staff['holds'][side]=offset
        upper,lower=hand.parent.parent,hand.parent
        targets=[next(c for c in b.constraints if c.type=='COPY_ROTATION').target for b in (upper,lower,hand)]
        for guide in targets:
            guide.animation_data_clear()
            guide.rotation_mode='QUATERNION'
        targets[2].parent=staff
        targets[2].matrix_basis=socket
        targets[2]['staff_roll']=roll
        # 回転補間だけでは支持点を経る円弧と木部の補間が一致しない。
        # 手と柄の校正済みの接触を、サンプル間にも世界位置で維持する。
        if hand.bone.use_connect:
            raise ValueError('手首の位置を独立制御できない '+hand.name)
        contact=hand.constraints.new('COPY_LOCATION')
        contact.name='Wrist at shaft'
        contact.owner_space=contact.target_space='WORLD'
        contact.target=targets[2]
        arms[side]=(socket,(upper,lower,hand),targets)
    return people


def blocking(actor,arm,t,staff):
    rhythm=run_cycle.rhythm(arm,t)
    swing=math.sin(rhythm)
    rise=-math.cos(2*rhythm-(.31,.74,.58)[actor-1])
    m=arm.matrix_world
    front=m.to_quaternion()@X
    left=Z.cross(front)
    L,R=[m@arm.pose.bones[f'{s}_Upperarm'].head for s in 'LR']
    if actor==1:
        # 両手の間で走路を横切る。中央の左手を前に、石突寄りの右手は脇腹の外へ。
        point=(L+R)*.5+front*(.482+.068*math.sin(rhythm+.45))+left*(.169+.026*swing)-Z*(.085-.027*rise)
        point+=Z*.018*max(0.,swing)**2
        az=.994-.058*math.sin(rhythm+.20)+.012*math.cos(rhythm*2)
        az+=.027*max(0.,-swing)**2
        el=.389+.097*rise+.021*math.sin(rhythm-.85)
        offset=0.
    elif actor==2:
        # 重心を握って右肩越しに担ぎ、投擲に備えて先を獲物の方向に保つ。
        point=R-front*(.125+.074*math.sin(rhythm-.81))-left*(.13+.024*swing)+Z*(.421+.041*rise)
        az=.065+.125*math.cos(rhythm-.44)
        el=.146+.093*rise+.028*math.sin(rhythm+.11)
        offset=staff['holds']['R']
    else:
        # 腰外側へ引きつけた左腕に大きい前後ストロークを与える。
        point=L+front*(-.038+.164*math.sin(rhythm+.37))+left*(.127+.023*swing)-Z*(.325-.041*rise)
        az=-.038+.071*math.cos(rhythm+.19)
        el=.014+.104*math.cos(rhythm-.46)+.046*rise
        offset=0.
    horizontal=front*math.cos(az)+left*math.sin(az)
    axis=horizontal*math.cos(el)+Z*math.sin(el)
    y=Z.cross(axis).normalized()
    q=Matrix((axis,y,axis.cross(y))).transposed().to_quaternion()
    if actor==3:
        # 柄と手を一緒に回内。掌に対する木部、握り中心と軸方向は変えない。
        q=q@Quaternion(X,math.radians(30.))
    return Matrix.LocRotScale(point-axis*offset,q,None),front,left


def solve(arm,actor,side,pose,front,left,chain):
    socket,(upper,lower,hand),targets=chain
    wrist=(pose@socket).translation
    m=arm.matrix_world
    shoulder=m@upper.head
    top=m.to_3x3()@(lower.bone.head_local-upper.bone.head_local)
    base=m.to_3x3()@(hand.bone.head_local-lower.bone.head_local)
    a,b=top.length,base.length
    direction=wrist-shoulder
    d=direction.length
    margin=a+b-d
    direction.normalize()
    outward=left*(1 if side=='L' else -1)
    pole=-Z*1.24+outward*.79-front*.47
    if actor==1 and side=='R':
        # 柄を基準に背後・手元の外へ引く。前腕が反対側を横切る極を避ける。
        pole=pose.to_quaternion()@Vector((-.97,.89,-.31))
    elif actor==1:
        # 肘を外へ開き、後ろ手の握りに左前腕が重ならない位置で振る。
        pole=outward*1.18+Z*.29-front*.31
    elif actor==2:
        pole=outward*.92-Z*.61-front*.85
    elif actor==3:
        # 手首を起点に掌から遠ざかる肘の向きを求め、後方に引く。
        palm=wrist-pose.translation
        pole=Quaternion(direction,math.radians(-27.))@(palm-direction*palm.dot(direction))
        if pole.length<.005:
            raise ValueError('肘の方向が不定')
    normal=(pole-direction*direction.dot(pole)).normalized()
    mid=(a*a-b*b+d*d)/(2*d)
    elbow=shoulder+mid*direction+normal*math.sqrt(max(0.,a*a-mid*mid))
    rot=m.to_quaternion()
    up=top.rotation_difference(elbow-shoulder)@rot@upper.bone.matrix_local.to_quaternion()
    fore=base.rotation_difference(wrist-elbow)@rot@lower.bone.matrix_local.to_quaternion()
    # 前腕は骨軸を保って手首側に半分捻る。
    rel=lower.bone.matrix_local.to_quaternion().inverted()@hand.bone.matrix_local.to_quaternion()
    delta=(pose@socket).to_quaternion()@(fore@rel).inverted()
    axis=(wrist-elbow).normalized()
    twist=2*math.atan2(Vector(delta[1:]).dot(axis),delta.w)
    twist=(twist+math.pi)%math.tau-math.pi
    if actor==2 and twist>0:
        twist-=math.tau
    fore=Quaternion(axis,.47*twist)@fore
    return up,fore,margin,twist


def bake(sc,bindings):
    people=setup(sc,bindings)
    hidden=[ob for ob in sc.objects if ob.type in ('MESH','VOLUME') and not ob.hide_viewport]
    for ob in hidden:
        ob.hide_viewport=True
    trajectories={}
    run_cycle.retarget(sc,people)
    for k in range(4720,(sc.frame_end+4)*8+1):
        t=k/8
        sc.frame_set(int(t),subframe=t%1.)
        for actor,(arm,staff,arms) in people.items():
            pose,front,left=blocking(actor,arm,t,staff)
            key(staff,t,location=pose.translation,rotation_quaternion=pose.to_quaternion())
            for side,chain in arms.items():
                up,fore,margin,twist=solve(arm,actor,side,pose,front,left,chain)
                for guide,q in zip(chain[2],(up,fore)):
                    key(guide,t,rotation_quaternion=q)
                trajectories.setdefault((actor,side),[]).append((t,margin,twist))
    for side,rows in trajectories.items():
        worst=min(rows,key=lambda p:p[1])
        step=np.abs(np.diff(np.asarray(rows)[:,2]))
        print('IK',side,worst,round(float(step.max()),5),flush=True)
    for ob in hidden:
        ob.hide_viewport=False
    sc.frame_set(692)
    if any(min(t[1] for t in rows)<.001 for rows in trajectories.values()):
        raise ValueError('手首が腕の到達範囲外')
    import wrist_seam
    arm,staff,_=people[3]
    skin=next(s for a,g,s,*_ in bindings if a==arm)
    wrist_seam.repair(arm,staff,skin,ROLL[3,'L'])
    bpy.context.view_layer.update()
