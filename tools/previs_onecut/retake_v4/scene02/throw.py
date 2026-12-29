"""走行から投擲へ。手首と槍は放出まで同じ接触局所座標を使う。"""
from runners import *
import wrist_seam

F0=720.
X=Vector((1,0,0))
V=17.5*D+5.52*U+.32*R


def retract(f):
    return curve(f,673,29)*(1-curve(f,716,6))


def toss(f,k):
    return -25*curve(f,677,25)+51*curve(f,710+k,9)-26*curve(f,724,14)


def orient(v):
    x=v.normalized()
    y=U.cross(x).normalized()
    return Matrix((x,y,x.cross(y))).transposed().to_quaternion()


def cubic(p,q,d,e,t,length):
    return p.lerp(q,ease(t))+length*t*(1-t)*((1-t)*d-t*e)


def action(obj,name,samples):
    if not obj.id_data.animation_data or not obj.id_data.animation_data.action:
        obj.keyframe_insert(name,frame=samples[0][0])
    ad=obj.id_data.animation_data
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    channels(bag,obj,name,samples)


def accelerate(sc,arm):
    # 各部位の捻りのピークを腰から上へ時間差で送る。脚は接地点を保つ。
    for name,weight,delay in [('Waist',.33,0),('Spine02',.67,2),('Head',-.86,2),('R_Clavicle',.32,3)]:
        hunt.edit_bone(arm,name,lambda f:(5*curve(f,717,9)*(1-curve(f,728,10))*weight,weight*toss(f,delay)))
    b=arm.pose.bones
    keys=[]
    for k in range(560*8,GUARD*8+1):
        f=k/8
        sc.frame_set(int(f),subframe=f%1.)
        m=arm.matrix_world
        upper=b['L_Upperarm']
        v=m.to_3x3()@(b['L_Hand'].head-upper.head)
        w=curve(f,682,19)*(1-curve(f,724,11))
        aim=D+L*.32+U*.08
        aim=aim.lerp(-U-D*.28+L*.19,curve(f,711,10))
        swing=Quaternion().slerp(v.rotation_difference(aim),w)
        q=run_cycle.phase_rotation(upper,m,swing)
        if keys:q.make_compatible(keys[-1][1])
        keys.append((f,q))
    action(upper,'rotation_quaternion',keys)


from openhand import unroll

def world(arm,name):
    return arm.matrix_world@arm.pose.bones[name].head


def release_basis(sc,arm):
    sc.frame_set(720)
    p=world(arm,'R_Upperarm')
    return p+.068*D+.159*R+.497*U


def shot(t,origin,velocity):
    dt=(t-F0)/30
    return origin+velocity*dt-U*(4.905*dt*dt),orient(velocity-U*(9.81*dt))


def block(sc,arm,staff,t,target,flight):
    pose,front,left=carry.blocking(2,arm,t,staff)
    offset=staff['holds']['R']
    shoulder=world(arm,'R_Upperarm')
    q=pose.to_quaternion()
    p=pose@Vector((offset,0,0))-U*.263+R*.072+D*.104
    w=curve(t,675,28)
    p=p.lerp(shoulder-D*.344+R*.181+U*(.338+.037*sin(t*.45)),w)
    q=q.slerp(orient(D+.315*U),w)
    q=q.slerp(orient(V),curve(t,711,8))
    if t>717.5:
        # 最後の加速はワールド空間の接線を指定。放した後に掌を柄の下へ振り抜く。
        u=min(1,(t-717.5)/2.5)
        p=p.lerp(target,ease(u))-u*u*(1-u)*2.5*V/30
    if t>F0:
        dt=t-F0
        u=min(1,dt/1.6)
        p=target.lerp(shoulder+D*.449+R*.086+U*.197,ease(u))+1.6*u*(1-u)**2*V/30
        p=p.lerp(shoulder+D*.355+L*.30-U*.24,curve(t,721.75,6))
        p=p.lerp(shoulder+D*(.132+.211*sin(run_cycle.rhythm(arm,t)))+R*.116-U*.296,curve(t,727,9))
        q=q.slerp(orient(D-U*.91+L*.27),curve(t,F0,6))
    return Matrix.LocRotScale(p-q@X*offset,q,None),front,left


def stabilize(a,chain,pose,history,t):
    socket,(upper,lower,palm),guides=chain
    shoulder=world(a,upper.name)
    wrist=(pose@socket).translation
    n=(wrist-shoulder).normalized()
    pole=R*1.9-U*.55-D*.37+(D*1.5+U)*curve(t,717,3)*(1-curve(t,721,7))
    up=a.matrix_world.to_3x3()@(lower.bone.head_local-upper.bone.head_local)
    fore=a.matrix_world.to_3x3()@(palm.bone.head_local-lower.bone.head_local)
    d=(wrist-shoulder).length
    u=(up.length**2-fore.length**2+d*d)/(2*d)
    elbow=shoulder+n*u+(pole-n*pole.dot(n)).normalized()*math.sqrt(max(0,up.length**2-u**2))
    # 平行移動したスイング軸を基準として、腕の回内角だけを連続量で分配。
    def swing(b,src,dst):
        if b not in history:
            q=src.rotation_difference(dst)@(a.matrix_world@b.bone.matrix_local).to_quaternion()
        else:
            old,prior=history[b]
            q=old.rotation_difference(dst)@prior
        history[b]=dst,q
        return q
    q=swing(upper,up,elbow-shoulder)
    r=swing(lower,fore,wrist-elbow)
    rel=lower.bone.matrix_local.to_quaternion().inverted()@palm.bone.matrix_local.to_quaternion()
    axis=(wrist-elbow).normalized()
    diff=(pose@socket).to_quaternion()@(r@rel).inverted()
    angle=2*atan2(Vector(diff[1:]).dot(axis),diff.w)
    angle+=tau*round((history.get('last',0)-angle)/tau)
    history['last']=angle
    return q,Quaternion(axis,.47*angle)@r,up.length+fore.length-d,angle


def bake(sc,folder):
    transport={}
    people=actors(sc)
    mute=[o for o in sc.objects if o.type in ('MESH','VOLUME') and not o.hide_viewport]
    for o in mute:o.hide_viewport=True
    arm,staff,arms=people[2]
    hand=arms['R'][2][2]
    hand.parent=None
    hand.matrix_parent_inverse=Matrix.Identity(4)
    hand.scale=arms['R'][0].to_scale()
    accelerate(sc,arm)
    target=release_basis(sc,arm)
    samples=defaultdict(list)
    stats=defaultdict(list)
    record=[]
    history=[]
    velocity=None
    def add(o,t,q,p=None):
        seq=samples[o,'rotation_quaternion']
        if seq:q.make_compatible(seq[-1][1])
        seq.append((t,q))
        if p!=None:samples[o,'location'].append((t,p))
    for k in range(560*8,GUARD*8+1):
        t=k/8
        sc.frame_set(int(t),subframe=t%1.)
        for i,(a,s,arms) in people.items():
            pose,front,left=carry.blocking(i,a,t,s) if i!=2 else block(sc,a,s,t,target,velocity)
            for side,chain in arms.items():
                socket,(upper,lower,palm),guides=chain
                # 必要時に限り肩からの到達半径内へ戻す。
                reach=(a.matrix_world.to_3x3()@(lower.bone.head_local-upper.bone.head_local)).length+(a.matrix_world.to_3x3()@(palm.bone.head_local-lower.bone.head_local)).length
                wrist=(pose@socket).translation
                shoulder=a.matrix_world@upper.head
                v=wrist-shoulder
                move=max(0,v.length-reach+.011)
                if i==2:pose.translation-=move*v.normalized()
                up,fore,margin,twist=stabilize(a,chain,pose,transport,t) if i==2 else carry.solve(a,i,side,pose,front,left,chain)
                stats[i,side].append([t,margin,twist,move])
                for g,q in zip(guides,(up,fore)):add(g,t,q)
                if i==2:
                    contact=pose@socket
                    hand_q=contact.to_quaternion()
                    if t>720.25:
                        # 石突が掌を通過したら手首を前腕の延長へ戻し、掌だけを裏返さない。
                        rest=lower.bone.matrix_local.to_quaternion().inverted()@palm.bone.matrix_local.to_quaternion()
                        neutral=fore@rest
                        hand_q=hand_q.slerp(neutral,curve(t,720.25,1.75))
                    add(hand,t,hand_q,contact.translation)
                    hold=s['holds'][side]
                    p=pose@Vector((hold,0,0))
                    history.append(p)
                    if t==F0:
                        origin=p
                        velocity=(3*p-4*history[-2]+history[-3])*120
                        print('CAST',list(origin),list(velocity),ground(origin),flush=True)
                    if t>F0:
                        p,q=shot(t,origin,velocity)
                        q=orient(V).slerp(q,curve(t,F0,2.2))
                        pose=Matrix.LocRotScale(p-q@X*hold,q,None)
                    record.append(dict(f=t,shoulder=list(shoulder),wrist=list(contact.translation),origin=list(pose.translation),grip=list(history[-1]),
                                       center=list(p),tip=list(pose@Vector((s['extent'][1],0,0))),butt=list(pose@Vector((s['extent'][0],0,0))),
                                       direction=list(pose.to_3x3()@X)))
            add(s,t,pose.to_quaternion(),pose.translation)
    for key,rows in stats.items():
        a=np.array(rows)
        j=abs(np.diff(a[:,2])).argmax()
        print('IK',key,'margin',min(rows,key=lambda r:r[1]),'twist',a[j,0],a[j+1,2]-a[j,2],'correction',max(rows,key=lambda r:r[3]),flush=True)
    for (o,name),seq in samples.items():
        action(o,name,seq)
        if name=='rotation_quaternion':
            angles=[abs(p.rotation_difference(q).angle) for (_,p),(_,q) in zip(seq,seq[1:])]
            print('STEP_RAD',o.name,max(angles),seq[int(np.argmax(angles))][0],flush=True)
    save(folder/'cast.json',dict(initial=list(origin),v=list(velocity),rows=record,solver={str(k):r for k,r in stats.items()}))
    for o in mute:o.hide_viewport=False
    sc.frame_set(692)
    import forearm
    sc.frame_set(694)
    forearm.repair(arm,staff,list(grip.actors(sc))[1][2],carry.ROLL[2,"R"])
    bpy.context.view_layer.update()
    unroll(arm,staff,list(grip.actors(sc))[1][2])
    a,s,_=people[3]
    wrist_seam.repair(a,s,sc.objects[s['skin']],carry.ROLL[3,'L'])
    bpy.context.view_layer.update()
    if any(min(r[1] for r in rows)<0 for rows in stats.values()):
        raise ValueError('手首の到達半径を超過')
