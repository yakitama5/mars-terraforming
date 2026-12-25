"""追走の足運び。ワールド空間で支持点を固定し、膝を二関節で解く。"""
import math
import numpy as np
import bpy
from mathutils import Vector,Quaternion
from flight import curve


SIDES=('L','R')
BONES=('Thigh','Calf','Foot')
ANCHOR=665


def motion_clock(arm,f):
    # 同じ側の着地間隔0.43〜0.48秒。原画の端でも同じ位相で補間する。
    ph,period=arm['run_clock']
    from hunt import clock
    stride,offset=((27.12,0.),(27.941,3.333),(26.38,1.692))[int(arm.name[-1])-1]
    return clock(ANCHOR)+(f-ANCHOR+offset)*period/stride


def marker(arm,side):
    ankle=arm.pose.bones[side+'_Foot']
    toe=arm.pose.bones[side+'_ToeBase']
    return arm.matrix_world@ankle.head.lerp(toe.head,.93)


def positions(sc,arms,times):
    motion={arm.name:[] for arm in arms}
    stored=[]
    for o in sc.objects:
        if o.type in ('VOLUME','MESH') and not o.hide_viewport:
            o.hide_viewport=True
            stored.append(o)
    for f in times:
        sc.frame_set(int(f),subframe=f%1.)
        for arm in arms:
            limbs=[]
            for side in SIDES:
                bones=[arm.pose.bones[side+'_'+k] for k in BONES]
                limbs.append(dict(toe=marker(arm,side),bones=[
                    (arm.matrix_world @ b.head,(arm.matrix_world@b.matrix).to_quaternion(),
                     b.rotation_quaternion.copy()) for b in bones]))
            motion[arm.name].append(limbs)
    for o in stored:
        o.hide_viewport=False
    return motion


def supports(limbs,times):
    # 走行中の荷重が乗る瞬間を左右別々に求める。
    out=[]
    for side in range(2):
        positions=np.array([r[side]['toe'] for r in limbs])
        other=np.array([r[1-side]['toe'] for r in limbs])
        separation=other[:,2]-positions[:,2]
        # 反対側の足が後ろから前へ振り抜く中点。
        for k in range(1,len(times)-1):
            if separation[k]>.11 and separation[k-1]<separation[k]>=separation[k+1]:
                if out and out[-1][1]==side and k-out[-1][0]<32:
                    continue
                out.append((k,side))
    return sorted(out)


def pose(chain,delta):
    (hip,q0,r0),(knee,q1,r1),(ankle,q2,r2)=chain
    a=(hip-knee).length
    b=(knee-ankle).length
    reach=ankle+delta-hip
    if reach.length>a+b-.001 and reach.z<0 and reach.xy.length<a+b-.001:
        reach.z=-math.sqrt((a+b-.001)**2-reach.xy.length_squared)
    d=min(a+b-.001,max(abs(a-b)+.001,reach.length))
    axis=reach.normalized()
    lateral=(knee-hip)-axis.dot(knee-hip)*axis
    x=(a*a-b*b+d*d)/(2*d)
    mid=hip+x*axis+math.sqrt(max(0,a*a-x*x))*lateral.normalized()
    dest=hip+d*axis
    u=(knee-hip).rotation_difference(mid-hip)
    v=(ankle-knee).rotation_difference(dest-mid)
    return (r0@q0.inverted()@u@q0,
            r1@q1.inverted()@u.inverted()@v@q1,
            r2@q2.inverted()@v.inverted()@q2)


def bake(arm,path,data):
    channels=arm.animation_data.action.layers[0].strips[0].channelbag(arm.animation_data.action_slot).fcurves
    keys=[channels.find(path,index=i) for i in range(4)]
    if not all(keys):
        raise KeyError(path)
    for i,fc in enumerate(keys):
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(data))
        pts=np.array([(f,q[i]) for f,q in data],dtype='f')
        fc.keyframe_points.foreach_set('co',pts.ravel())
        for k in fc.keyframe_points:
            k.interpolation='LINEAR'
        fc.update()


def plant(sc):
    arms=[sc.objects['Armature.%03d'%i] for i in range(1,4)]
    times=[i*.25 for i in range(2352,(sc.frame_end+14)*4+1)]
    anchors={}
    if sc.get('continue_to'):
        # 前カットの露光中に踏み出す足は、短い元のアクションで確定した
        # 地表の同一点へ着地させる。延長後のルートで接地点を選び直さない。
        import running_bank
        anchors=positions(sc,arms,[f for f in times if f<=721])
        running_bank.advance(sc)
    src=positions(sc,arms,times)
    for arm in arms:
        limbs=src[arm.name]
        hits=supports(limbs,times)
        if len(hits)<16:
            raise ValueError((arm.name,hits))
        controls=[]
        for side in range(2):
            keys=[[] for _ in BONES]
            sites=[i for i,s in hits if s==side]
            for i,f in enumerate(times):
                j=min(sites,key=lambda t:abs(i-t))
                dt=abs(times[j]-f)
                old=anchors.get(arm.name,())
                aim=old[j] if j<len(old) else limbs[j]
                shift=aim[side]['toe']-limbs[i][side]['toe']
                shift.z=0
                shift*=1-curve(dt,1.25,1.55)
                for dst,q in zip(keys,pose(limbs[i][side]['bones'],shift)):
                    if dst:
                        q.make_compatible(dst[-1][1])
                    dst.append((f,q))
            for name,data in zip(BONES,keys):
                bake(arm,arm.pose.bones[SIDES[side]+'_'+name].path_from_id('rotation_quaternion'),data)
            controls.extend([times[j] for j in sites])
        arm['plant_contacts']=sorted(controls)
        arm['first_right']=hits[0][1]
        print('STEP',arm.name,[(times[i],SIDES[s]) for i,s in hits],flush=True)


def level(sc):
    """支持中は足底を地面へ、左右を切り替える間は腰を弾道で持ち上げる。"""
    import grip
    from huntqa import ground
    actors=list(grip.actors(sc))
    keep={p[2] for p in actors}
    original=[]
    for o in sc.objects:
        if o.type in ('VOLUME','MESH') and o not in keep and not o.hide_viewport:
            original.append(o)
            o.hide_viewport=True
    graph=bpy.context.evaluated_depsgraph_get()
    correction={arm.name:[] for arm,_,_,_ in actors}
    for tick in range(2392,(sc.frame_end+4)*4+1):
        f=tick*.25
        sc.frame_set(int(f),subframe=f%1.)
        for arm,_,skin,_ in actors:
            evaluated=skin.evaluated_get(graph)
            m=np.array(evaluated.matrix_world)
            v=np.empty((len(evaluated.data.vertices),3),'f')
            evaluated.data.vertices.foreach_get('co',v.ravel())
            z=v@m[2,:3]+m[2,3]
            idx=np.argmin(z)
            offset=ground(m[:3,:3]@v[idx]+m[:3,3])
            hits=np.asarray(arm['plant_contacts'])
            age=float(np.min(abs(hits-f)))
            flight=math.sin(min(1,max(0,(age-.96)/2.44))*math.pi*.5)**2
            delta=.0025+.025*flight-offset
            correction[arm.name].append((f,arm.parent.delta_location.z+delta))
    for o in original:
        o.hide_viewport=False
    for arm,_,_,_ in actors:
        for f,v in correction[arm.name]:
            arm.parent.delta_location.z=v
            arm.parent.keyframe_insert('delta_location',index=2,frame=f)
