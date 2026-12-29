"""v3/stride.py・run_cycle.py の足場と体幹の解法。見切れ前まで助走を延ばす。"""
from stride import *
from run_cycle import posture
from load_transfer import bake as bone_channels
def plant(sc):
    arms=[sc.objects['Armature.%03d'%i] for i in range(1,4)]
    times=[i*.25 for i in range(2152,(sc.frame_end+14)*4+1)]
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
    for tick in range(2224,(sc.frame_end+4)*4+1):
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
def retarget(sc,people):
    times=range(2224,(sc.frame_end+4)*4+1)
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
            bone_channels(bag,arm.pose.bones[name],'rotation_quaternion',values)
        owner=arm.parent
        for f,h in shifts[actor-1]:
            owner.delta_location.z=h
            owner.keyframe_insert('delta_location',index=2,frame=f)
