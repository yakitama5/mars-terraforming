"""走路と荷重を動かさず、頸・鼻・尾に力の伝わる時間差を与える。"""
from math import sin,cos,radians,pi
from mathutils import Vector,Quaternion
import numpy as np
from flight import curve,key

UP=Vector((0,0,1))


def accent(f,center,before,after):
    return curve(f,center-before,before)*(1-curve(f,center,after))


def movement(f):
    return curve(f,631.,16.)


def stride_angle(f):
    from column import at,FIRST_STRIKE,STRIDE
    return (at(f)-FIRST_STRIKE)*(2*pi/STRIDE)


def tail_bindings(arm,bag):
    bone=arm.pose.bones['bone_42']
    path=bone.path_from_id('rotation_quaternion')
    return [bag.find(path,index=i) for i in range(4)]


def ivory(skin,forward,left):
    # 鼻先の骨に最大31%ついていた左の牙先を上顎へ戻す。
    rest=np.empty((len(skin.data.vertices),3),'f')
    skin.data.vertices.foreach_get('co',rest.ravel())
    x,y,z=(rest@np.array([forward,left,UP]).T).T
    jaw=(abs(y-.032)>.057)&(x>.34)&(z>.29)&(z<.49)
    core=jaw&(x>.39)
    for sign in (-1,1):
        if np.count_nonzero(core&((y-.032)*sign>0))<350:
            raise ValueError('牙の左右を特定できない')
    distal=[skin.vertex_groups[k] for k in ('tripo::Head_3','tripo::Head_4','tripo::Head_5','bone_18')]
    g={v.index for v in distal}
    jaw_bone=skin.vertex_groups['tripo::Head_2']
    for j in np.flatnonzero(jaw&~core):
        transfer=sum(w.weight for w in skin.data.vertices[int(j)].groups if w.group in g)
        if transfer:
            jaw_bone.add([int(j)],transfer,'ADD')
    for group in distal:
        group.remove(np.flatnonzero(jaw).tolist())
    ids=np.flatnonzero(core).tolist()
    for k in {w.group for i in ids for w in skin.data.vertices[i].groups}:
        skin.vertex_groups[k].remove(ids)
    jaw_bone.add(ids,1.,'REPLACE')
    # 元の左右非対称な先端拡大を取り除き、両方を同じ形状規則で延長する。
    profile=skin.data.shape_keys.key_blocks['Woolly skull and shoulder']
    old=np.empty_like(rest)
    profile.data.foreach_get('co',old.ravel())
    u=np.clip((x-.355)/.068,0,1)*np.clip((abs(y-.032)-.053)/.027,0,1)
    u=u*u*(3-2*u)
    p=rest+np.maximum(0.,x[:,None]-.35)*.18*np.array(forward)
    p[:,2]+=.12*np.maximum(z-.345,0.)
    old[jaw]+=(p-old)[jaw]*u[jaw,None]
    # 旧シェイプキーの前半と後半で牙が伸びないよう、角質部の変位を静的層に移す。
    solid=skin.shape_key_add(name='Rigid ivory profile',from_mix=False)
    fixed=rest.copy()
    rigid=np.clip((x-.353)/.05,0,1)*np.clip((abs(y-.032)-.057)/.018,0,1)
    rigid[core]=1.
    fixed[jaw]+=(old-rest)[jaw]*rigid[jaw,None]
    old-=fixed-rest
    solid.data.foreach_set('co',fixed.ravel())
    solid.value=1.
    profile.data.foreach_set('co',old.ravel())
    skin.data.update()


def tail(arm,channels,write,f,forward,left):
    # bone_42は付け根、bone_43は先端房。元の角度を維持してから後方へ持ち上げる。
    phase=stride_angle(f-2.5)
    throw=accent(f,686,18,17)
    for i,name in enumerate(('bone_42','bone_43')):
        bind=arm.data.bones[name].matrix_local.to_quaternion()
        if i==0:
            old=Quaternion([fc.evaluate(f) for fc in channels]).normalized()
            angle=29+8.5*sin(phase+.55)+6*throw
            swing=17*sin(phase-.3)-8*throw
        else:
            old=Quaternion()
            angle=3+11*sin(phase-.53)-5*throw
            swing=9.5*sin(phase-1.4)
        # 負の前方へ垂れた尾を上げる回転は正の横軸回転。
        q=Quaternion(UP,radians(swing))@Quaternion(left,radians(angle))
        write(arm.pose.bones[name],'rotation_quaternion',old.slerp(bind.inverted()@q@bind,movement(f)))


def pose(arm,f,body,forward,left,scale):
    weight=movement(f)
    if not weight:
        return
    # 末端の肩・腰は柱状脚と共有。中央の脊椎だけに揺れを伝える。
    for i in range(1,4):
        phase=stride_angle(f-(4-i)*.53)
        k=sin(pi*i/4)*weight
        name=f'tripo::Spine_{i}'
        rot,offset=body[name]
        dip=-cos(2*phase-.5)
        extra=Quaternion(left,radians(3.65)*k*(-dip))@Quaternion(forward,radians(4.2)*k*sin(phase-.61))
        body[name]=(extra@rot,offset+UP*(.035*k*dip/scale))

    # 追手側へ振ってから反対側へ振り払う。実接地は予定位相の約0.2f前から始まる。
    yaw=20*accent(f,678,22,15)-19*accent(f,700,18,21)
    toss=accent(f,682,21,21)
    beat=stride_angle(f-2.53)
    pitch=15.5*toss-4.1*accent(f,659,12,11)-5.4*cos(2*beat)
    bank=.39*yaw+2.7*sin(beat-.9)
    skull=Quaternion(UP,radians(yaw))@Quaternion(left,-radians(pitch))@Quaternion(forward,radians(bank))
    name='tripo::Head_0'
    orig,offset=body[name]
    body[name]=(orig.slerp(skull,weight),offset)
    # Head_2のウェイトには左右の牙も入っている。頭蓋との相対角を固定する。
    # 可動部はHead_3,4,5とbone_18の4節。先端まで3コマずつ遅らせる。
    extra=0.
    side=0.
    for j in range(1,7):
        name=f'tripo::Head_{j}' if j<6 else 'bone_18'
        parent=arm.data.bones[name].parent
        prev,at=body[parent.name]
        diff=arm.data.bones[name].head_local-parent.head_local
        if j==1:
            dest=skull
        elif j==2:
            dest=skull@Quaternion(left,-radians(23.))
        else:
            i=j-3
            t=f-3*i
            ph=stride_angle(t-2.8)
            wave=accent(t,680.,19,19)
            extra+=(25.,34.,37.,43.)[i]*wave+(4.2,3.9,3.2,3.1)[i]*sin(ph-.4)
            side+=(4.,4.5,3.,2.)[i]*sin(ph+.7)+6*(accent(t,677,13,12)-accent(t,693,13,12))
            bend=(32.,42.,55.,55.)[i]+extra
            dest=skull@Quaternion(UP,radians(side))@Quaternion(left,-radians(bend))
        if j==6:
            orig=body[parent.name][0]
        else:
            orig=body[name][0]
        body[name]=(orig.slerp(dest,weight),at+prev@diff-diff)


def shoulder(obj,rest,step,forward,left,scale):
    # 旧モデルで後方に出ていた左前脚を肩の下に戻す際、旧ウェイトの急変で
    # 胸の輪郭に折れが出る。付け根の軟部だけ、上腕の高さで変位を受け渡す。
    from column import MEASURED
    xyz=rest[::step]
    x,y,z=(xyz@np.array([forward,left,UP]).T).T
    def ramp(x):
        t=np.clip(x,0.,1.)
        return t*t*(3-2*t)
    region=ramp((x-.14)/.054)*ramp((.278-x)/.048)*ramp((y-.052)/.057)
    region*=ramp((z-.265)/.042)*ramp((.462-z)/.07)
    ids=np.flatnonzero(region>.0001)
    group=obj.vertex_groups['tripo::0_Left_Limb_0'].index
    v=obj.data.vertices
    weight=np.array([sum(g.weight for g in v[int(i*step)].groups if g.group==group) for i in ids])
    target=1.-ramp((z[ids]-.248)/.273)
    amount=(target-weight)*ramp((weight-.14)/.35)*region[ids]
    delta=np.array(MEASURED[3][:2])-np.array(MEASURED[1][:2])
    direction=np.array(forward)*(delta@np.array(forward)[:2])+np.array(left)*(.205/scale)
    adjusted=rest.copy()
    adjusted.reshape(-1,step,3)[ids]+=amount[:,None,None]*direction
    layer=obj.shape_key_add(name='Scapular transition',from_mix=False)
    layer.data.foreach_set('co',adjusted.ravel())
    layer.value=1.
    print('SCAPULA',obj.name,len(ids),min(amount),max(amount),flush=True)


def muscles(sc,forward,left):
    # 肩甲と骨盤の上でだけ皮下の量感を変える。脛と足底の座標には寄与させない。
    from column import END
    fur=sc.objects['Mammoth • weighted guard hairs']
    scale=fur.parent.matrix_world.to_scale().z
    for obj in (fur.parent,fur):
        rest=np.empty((len(obj.data.vertices),3),'f')
        obj.data.vertices.foreach_get('co',rest.ravel())
        step=10 if obj==fur else 1
        shoulder(obj,rest,step,forward,left,scale)
        xyz=rest[::step]
        loc=xyz@np.array(forward)
        lateral=xyz@np.array(left)
        envelope=np.clip((xyz[:,2]-.35)/.26,0,1)
        envelope=envelope**2*(3-2*envelope)
        for index,(x,width,label) in enumerate(((.079,.115,'Withers pulse'),(-.23,.128,'Loin pulse'))):
            rate=np.exp(-((loc-x)/width)**2)*envelope/scale
            rate*=np.clip((.376-loc)/.082,0.,1.)
            for rocking in (False,True):
                name=label+(' roll' if rocking else '')
                delta=rate*(.41*lateral if rocking else (.094,.084)[index])
                block=obj.shape_key_add(name=name,from_mix=False)
                p=rest.copy()
                p[:,2]+=np.repeat(delta,step)
                block.data.foreach_set('co',p.ravel())
                block.slider_min=-1.
                for tick in range(1260,2*END+1):
                    f=tick*.5
                    phase=stride_angle(f-1.35)
                    if rocking:
                        amount=cos(phase-index*1.73)
                    else:
                        amount=-cos(2*phase) if not index else cos(2*phase-.16)
                    key(block,f,value=amount*movement(f))
