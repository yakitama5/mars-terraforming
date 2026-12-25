"""柱状脚。編集用リグの矢状軸を測ってから作業コピーに水平足底と一軸関節を作る。"""
from math import asin,atan2,radians,degrees,cos,sin,tau
from collections import defaultdict
import json
import bpy
import numpy as np
from mathutils import Vector,Matrix,Quaternion
from column_math import DUTY,STEP,ease,phase_pose,solve
from flight import curve
from v4.s02_mammoth_motion import gait_phase,limb_phase,_LEGS,STRIDE,FIRST_STRIKE,_motion_at_phase
from v4.s02_timing import motion_frame,screen_frame

Z=Vector((0,0,1))
NAMES=[f'tripo::{i}_{side}_Limb_' for i,side in _LEGS]
# 各足の荷重中心と足首・肘膝・肩股関節の測定高
MEASURED=((-0.306,.057,.10148,.26222,.489),
        (.065,.116,.07879,.23470,.382),
        (-.267,-.158,.10148,.26222,.489),
        (.171,-.069,.07879,.23470,.382))
BOTTOM=.0035
START=443
END=721
SHAPES=list(MEASURED)


def frame_at(phase):
    from hunt import frame
    return frame(screen_frame(_motion_at_phase(phase)))


def at(f):
    from hunt import clock
    return gait_phase(motion_frame(clock(max(START,f))))


TRAVEL=Vector((.165,.986,0.)).normalized()
CROSS=Z.cross(TRAVEL)
SHIFTS={}


def inertia(f,index):
    def height(k):
        return SHIFTS[min(END,max(START,k))][index]
    return height(f-3)-height(f)


def axis_map(a):
    heads=[a.data.bones[name+'0'].head_local.copy() for name in NAMES]
    forward=(heads[1]+heads[3])-(heads[0]+heads[2])
    forward.z=0
    forward.normalize()
    lateral=Z.cross(forward)
    assert forward.x>.96 and lateral.dot(heads[1]-heads[3])>0
    report={}
    for name in NAMES:
        for j in range(4):
            b=a.data.bones[name+str(j)]
            local=b.matrix_local.to_quaternion().inverted()@lateral
            report[b.name]=dict(hinge=list(local),rest=list(b.head_local),length=b.length)
    return forward,lateral,report


def align_stance(sc,arm,forward,side):
    # 取り込み時は左前脚だけ後ろに踏み出している。前肢の軸を肩の同じ前後位置に戻す。
    # 股下をすり抜ける画角では、右後趾と前玉の間にも余裕を残す。
    scale=arm.matrix_world.to_scale().z
    left,right=map(lambda p:Vector((*p[:2],0)),(MEASURED[1],MEASURED[3]))
    shoulder=forward*((right-left).dot(forward))+side*(.205/scale)
    hip=(-.071*forward-.153*side)/scale
    offsets=(hip,shoulder,hip,Vector())
    for i,((x,y,*z),v) in enumerate(zip(MEASURED,offsets)):
        SHAPES[i]=(x+v.x,y+v.y,*z)
    fur=sc.objects['Mammoth • weighted guard hairs']
    for obj in (fur.parent,fur):
        mesh=obj.data
        step=10 if obj==fur else 1
        offsets_by_index={obj.vertex_groups[name+str(j)].index:offsets[i]
                          for i,name in enumerate(NAMES) for j in range(4)}
        shifts=np.zeros((len(mesh.vertices)//step,3),'f')
        for n in range(len(shifts)):
            v=Vector()
            for g in mesh.vertices[n*step].groups:
                if g.group in offsets_by_index:
                    v+=offsets_by_index[g.group]*g.weight
            shifts[n]=v
        shifts=np.repeat(shifts,step,axis=0)
        pts=np.empty_like(shifts)
        for key in mesh.shape_keys.key_blocks:
            key.data.foreach_get('co',pts.ravel())
            pts+=shifts
            key.data.foreach_set('co',pts.ravel())
            if key==mesh.shape_keys.reference_key:
                mesh.vertices.foreach_set('co',pts.ravel())
        mesh.update()


def rebuild(a,lateral):
    sc=bpy.context.scene
    bpy.context.view_layer.objects.active=a
    a.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for index,(name,(x,y,wrist,knee,top)) in enumerate(zip(NAMES,SHAPES)):
        z=[top,knee,wrist,BOTTOM,BOTTOM-.009]
        for i in range(4):
            b=a.data.edit_bones[name+str(i)]
            b.use_connect=False
            b.parent=a.data.edit_bones[name+str(i-1) if i else 'tripo::Spine_'+str(4*(index%2))]
            # 付け根の位置は肩帯／骨盤に固定し、ヒンジの向きだけ独立させる。
            b.use_inherit_rotation=bool(i)
            b.head=(x,y,z[i])
            b.tail=(x,y,z[i+1])
            b.align_roll(lateral)
    bpy.ops.object.mode_set(mode='OBJECT')
    report={}
    for name in NAMES:
        for j,angle in enumerate((55.,35.,15.,0.)):
            b=a.pose.bones[name+str(j)]
            b.matrix_basis=Matrix.Identity(4)
            b.rotation_mode='QUATERNION'
            b.lock_rotation=(True,True,j==3)
            b.lock_location=(True,)*3
            b.lock_scale=(True,)*3
            lock=b.constraints.new('LIMIT_ROTATION')
            lock.name='Sagittal hinge'
            lock.owner_space='LOCAL'
            lock.use_limit_x=lock.use_limit_y=lock.use_limit_z=True
            lock.min_x=lock.max_x=lock.min_y=lock.max_y=0.
            lock.min_z=-radians(angle)
            lock.max_z=radians(angle)
            axis=b.bone.matrix_local.to_quaternion().inverted()@lateral
            if (axis-Z).length>.00001:
                raise ValueError((b.name,axis))
            report[b.name]=dict(hinge=list(axis),rest=list(b.bone.head_local),length=b.bone.length)
    return report


def skin_columns(sc):
    # 足裏・爪を剛体化。足首と膝の狭い範囲にだけ軟部組織のブレンドを残す。
    # 脚の脇を通る鼻を巻き込まないよう、旧ウェイトと距離の両方を確認する。
    fur=sc.objects['Mammoth • weighted guard hairs']
    for obj in (fur.parent,fur):
        mesh=obj.data
        step=10 if obj==fur else 1
        coords=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',coords.ravel())
        roots=coords[::step]
        if obj==fur.parent:
            key=mesh.shape_keys.key_blocks['Shared ankle surface']
            key.data.foreach_get('co',coords.ravel())
        for i,(name,(x,y,z,knee,top)) in enumerate(zip(NAMES,SHAPES)):
            groups=[obj.vertex_groups[name+str(j)] for j in range(4)]
            ix={g.index for g in groups}
            side=roots[:,1]
            ids=np.flatnonzero((np.linalg.norm(roots[:,:2]-[x,y],axis=1)<.156)&(roots[:,2]<knee+.067))
            chosen=[]
            used=set()
            for n in ids:
                w=mesh.vertices[int(n*step)].groups
                if sum(p.weight for p in w if p.group in ix)>.93:
                    chosen.append(n)
                    used.update(p.group for p in w)
            ids=np.array(chosen,dtype='i')
            def flat(rows):
                return (rows[:,None]*step+np.arange(step)).ravel().tolist()
            batch=flat(ids)
            for g in used:
                obj.vertex_groups[g].remove(batch)
            h=roots[ids,2]
            def fade(center,width):
                w=np.clip((h-center)/width+.5,0.,1.)
                return np.round(64*w*w*(3-2*w)).astype(int)
            upper=fade(knee,.111)
            pad=64-fade(z+.008,.052)
            for g,weights in zip(groups,[upper,64-upper-pad,pad]):
                for value in np.unique(weights):
                    if value:
                        g.add(flat(ids[weights==value]),value/64.,'REPLACE')
            if obj==fur.parent:
                # 靴底状の段差を避け、荷重パッドから外側へ連続勾配にする。
                # 元の爪の側縁には、皮膚から浮き上がる薄い折り返しがある。
                # 足ごとに低い帯の断面を近似し、縁を整えてから角質層と皺を作る。
                delta=coords[ids,:2]-[x,y]
                r=np.linalg.norm(delta,axis=1)
                t=np.arctan2(delta[:,1],delta[:,0])
                waves=np.stack([np.ones_like(t),np.cos(t),np.sin(t),np.cos(2*t),np.sin(2*t)],axis=1)
                band=(r>.04)&(r<.10)&(h>.011)&(h<.028)
                profile=waves@np.linalg.lstsq(waves[band],r[band],rcond=None)[0]
                profile-=.004*np.maximum(0.,1-h/.014)**2
                taper=np.clip((.048-h)/.025,0,1)
                w=taper**2*(3-2*taper)*np.clip((r-.039)/.012,0,1)
                coords[ids,:2]+=delta*((profile-r)*w*.89/np.maximum(r,.001))[:,None]
                weight=np.clip((.021-h)/.012,0.,1.)
                coords[ids,2]+=weight*(BOTTOM-h)
            print('RIGID_PAD',i,obj.name,len(ids),flush=True)
        if obj==fur.parent:
            key.data.foreach_set('co',coords.ravel())
        mesh.update()


def skeleton(a,forward,lateral,sc):
    from huntqa import ground
    from column_check import sole_ids
    from functools import lru_cache
    scale=a.matrix_world.to_scale().z
    rest=[Vector((x,y,top)) for x,y,_,_,top in SHAPES]
    mid=[(rest[i]+rest[i+2])*.5 for i in (0,1)]
    x=[v.dot(forward)*scale for v in rest]
    y=[v.dot(lateral)*scale for v in rest]
    # 右前足の踵を最初の踏み跡に合わせ、ここから全身の進行を決める。
    start=Vector((.528,.465,-24))-TRAVEL*(x[3]+phase_pose(3,0)[0])-CROSS*y[3]
    body=sc.objects['Mammoth • weighted guard hairs'].parent
    vertices=body.data.shape_keys.key_blocks['Shared ankle surface'].data
    margins=[]
    for i,ids in enumerate(sole_ids(body)):
        offsets=[vertices[k].co-rest[i] for k in ids]
        margins.append([(v.dot(forward)*scale,v.dot(lateral)*scale) for v in offsets])
    @lru_cache(maxsize=1200)
    def posture(f):
        if f<START:
            return posture(START)
        phase=at(f)
        origin=start+TRAVEL*((phase-FIRST_STRIKE)*STEP/STRIDE)
        origin.z-=ground(origin)+.041
        steps=[limb_phase(phase,i)/STRIDE for i in range(4)]
        legs=[]
        for i,(x0,y0,w,k,hip) in enumerate(SHAPES):
            dx,lift,toe,bend=phase_pose(i,steps[i])
            stroke=solve((hip-k)*scale,(k-w)*scale,(w-BOTTOM)*scale,dx,bend,toe)
            legs.append((stroke,lift*(hip-BOTTOM)*scale,toe))
        pairs=[]
        for i in (0,1):
            width=y[i]-y[i+2]
            # 空中でだけ左右の支持基準を交代。接地中の足は滑らせない。
            t=steps[i]
            guard=.014*(1-DUTY[i])
            def transfer(t):
                return ease((t-DUTY[i]-guard)/(.5-DUTY[i]-2*guard))
            bias=1-2*transfer(t)+2*transfer(t-.5)
            span=0.
            for j in range(3):
                z=[]
                for n,side in ((i,1),(i+2,-1)):
                    stroke,h,toe=legs[n]
                    pt=origin+TRAVEL*(x[n]+stroke.run)+CROSS*(y[n]+span*(bias-side))
                    # 足裏の最も地面に近い頂点を支点にする。傾斜上でも水平な荷重面を保つ。
                    contact=max(-ground(pt+TRAVEL*(u*cos(toe))+CROSS*v)-u*sin(toe)
                                for u,v in margins[n])
                    z.append(stroke.drop+contact+h-.0025)
                roll=asin((z[0]-z[1])/width)
                span=.5*width*(1-cos(roll))
            center=mid[i]+lateral*(span*bias/scale)
            center.z=(z[0]+z[1])*.5/scale
            r=Quaternion(forward,roll)
            pairs.append((r,center-r@mid[i],center-mid[i]))
        return origin,legs,pairs
    return posture


def body_pose(a,f,forward,lateral,write,pose):
    scale=a.matrix_world.to_scale().z
    phase=(at(f)-FIRST_STRIKE)*tau/STRIDE
    hind,fore=pose(f)[2]
    body={}
    pitch=atan2((hind[2].z-fore[2].z)*scale,2.16)
    # 体幹中央の質量は左右の荷重を受けながら、肩と股関節の高周波の上下を緩和する。
    # 四拍ごとに胸郭が沈み、肩・腰の間をたわみが伝わる。支点には変位を加えない。
    compression=.5-.5*cos(4*phase-.25)
    for index in range(5):
        u=index/4
        name=f'tripo::Spine_{index}'
        anchor=a.data.bones[name].head_local
        q=hind[0].slerp(fore[0],u)
        offset=(hind[0]@anchor+hind[1]).lerp(fore[0]@anchor+fore[1],u)-anchor
        center=sin(u*tau/2)
        target=.5*(hind[2].z+fore[2].z)-(.018*compression)/scale
        offset.z+=center**2*(target-offset.z)
        q=q@Quaternion(lateral,center*(pitch+radians(2.45)*sin(2*phase-1.4*u)))
        body[name]=(q,offset)
    SHIFTS[f]=[body[f'tripo::Spine_{n}'][1].z*scale for n in (0,4)]
    for j in range(6):
        delay=2 if j<=1 else 2+(j-1)*.5
        rear,chest=pose(f-delay)[2]
        theta=(at(f-delay)-FIRST_STRIKE)*tau/STRIDE
        nod=.45*atan2((rear[2].z-chest[2].z)*scale,2.16)
        tilt=Quaternion().slerp(chest[0],.54)
        if j<=1:
            rot=tilt@Quaternion(lateral,nod)
            p=a.data.bones['tripo::Head_0'].head_local
            shift=chest[0]@p+chest[1]-p
            if j==1:
                dp=a.data.bones['tripo::Head_1'].head_local-p
                shift+=rot@dp-dp
        else:
            bend=radians((23.,32.,42.,55.)[j-2]+(4+1.5*j)*curve(f,511,33)*(1-curve(f,583,34)))
            rot=tilt@Quaternion(lateral,nod-bend+radians(6.)*sin(theta-.48))
            parent=a.data.bones[f'tripo::Head_{j-1}']
            r,s=body[parent.name]
            v=a.data.bones[f'tripo::Head_{j}'].head_local-parent.head_local
            shift=s+r@v-v
        body[f'tripo::Head_{j}']=(rot,shift)
    import resistance
    resistance.pose(a,f,body,forward,lateral,scale)
    if 'bone_18' not in body:
        p=a.data.bones['bone_18']
        q,s=body[p.parent.name]
        delta=p.head_local-p.parent.head_local
        body['bone_18']=(q,s+q@delta-delta)
    matrices={'tripo::Root':a.data.bones['tripo::Root'].matrix_local.copy()}
    for name,(q,offset) in body.items():
        b=a.pose.bones[name]
        rest=b.bone.matrix_local
        m=Matrix.LocRotScale(rest.translation+offset,q@rest.to_quaternion(),None)
        basis=b.bone.convert_local_to_pose(m,rest,parent_matrix=matrices[b.parent.name],
            parent_matrix_local=b.parent.bone.matrix_local,invert=True)
        matrices[name]=m
        write(b,'location',basis.translation)
        write(b,'rotation_quaternion',basis.to_quaternion())


def settle(sc,arm,bag,values,channels,from_frame=START):
    # リグ空間のFKを浮動小数点で合成した後、荷重している末端の微小な残差を
    # 肩帯ごと・骨盤ごとに吸収する。肩幅、股関節の間隔、脚全体の回転は変えない。
    # この歩容では左右同じ対の脚が同時に接地することはない。
    tracks=defaultdict(list)
    for tick in range(from_frame*8,END*8+1):
        f=tick/8
        sc.frame_set(int(f),subframe=f%1)
        phase=at(f)
        for i,leg in enumerate(NAMES):
            t=limb_phase(phase,i)/STRIDE
            if t>.5:
                t-=1
            if not -.009<=t<=DUTY[i]+.009:
                continue
            index=4*(i%2)
            belt=arm.pose.bones[f'tripo::Spine_{index}']
            absolute=arm.matrix_world@belt.matrix@belt.matrix_basis.inverted()
            pivot=arm.matrix_world@arm.pose.bones[leg+'3'].head
            tracks[i,round(phase-t*STRIDE,4)].append((
                tick-START*8,belt.name,np.array(pivot)[:2],absolute.to_3x3().inverted()))
    largest=0.
    for block in tracks.values():
        fixed=np.median([sample[2] for sample in block],axis=0)
        for at_index,name,xy,inverse in block:
            error=Vector((*(fixed-xy),0.))
            largest=max(largest,error.length)
            if error.length>.000100:
                raise ValueError('接地点の解が不連続')
            if error.length>.000003:
                position=values[name,'location'][at_index][1]
                position+=inverse@error
    for name in ('tripo::Spine_0','tripo::Spine_4'):
        channels(bag,arm.pose.bones[name],'location',values[name,'location'])
    print('SUPPORT_RESIDUAL_MM',largest*1000,flush=True)


def bake(sc):
    from huntqa import ground
    from load_transfer import bake as channels
    a=sc.objects['Armature']
    root=a.parent
    hidden=[o for o in sc.objects if o.type in ('MESH','VOLUME') and not o.hide_viewport]
    for obj in hidden:
        obj.hide_viewport=True
    forward,lateral,old=axis_map(a)
    print('BIND AXES',list(forward),list(lateral),flush=True)
    sc.frame_set(565)
    for o in (root,a):
        data=o.animation_data
        bag=data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves
        for fc in list(bag):
            if o==a and any(k in fc.data_path for k in ['_Limb_','tripo::Spine_','tripo::Head_','tripo::Root']):
                bag.remove(fc)
            if o==root and fc.data_path in ('rotation_euler','location'):
                bag.remove(fc)
    root.rotation_euler.x=root.rotation_euler.y=0
    for b in a.pose.bones:
        if b.name.startswith(('tripo::Spine_','tripo::Head_','tripo::Root')):
            b.matrix_basis=Matrix.Identity(4)
            b.rotation_mode='QUATERNION'
    align_stance(sc,a,forward,lateral)
    new=rebuild(a,lateral)
    axes=dict(forward=list(forward),lateral=list(lateral),before=old,after=new)
    a['column_axes']=json.dumps(axes)
    skin_columns(sc)
    import resistance
    resistance.ivory(sc.objects['Mammoth • weighted guard hairs'].parent,forward,lateral)
    resistance.muscles(sc,forward,lateral)
    tail=resistance.tail_bindings(a,bag)
    pose=skeleton(a,forward,lateral,sc)
    rootbag=root.animation_data.action.layers[0].strips[0].channelbag(root.animation_data.action_slot).fcurves
    root.rotation_euler.z=atan2(TRAVEL.y,TRAVEL.x)-atan2(forward.y,forward.x)
    offset=root.rotation_euler.to_quaternion()@(a.matrix_basis.translation*root.scale.z)
    position=[]
    values=defaultdict(list)
    # 角度と位置の線形補間だけでは、キー間で足裏の支点が動く。
    # 露光の中間にも実測位置を解いたキーを置く。
    for tick in range(START*8,8*END+1):
        f=tick/8
        def write(bone,name,val):
            seq=values[bone.name,name]
            if isinstance(val,Quaternion) and seq:
                val.make_compatible(seq[-1][1])
            seq.append((f,val))
        origin,legs,pairs=pose(f)
        position.append((f,origin-offset))
        body_pose(a,f,forward,lateral,write,pose)
        resistance.tail(a,tail,write,f,forward,lateral)
        for name,(stroke,_,_) in zip(NAMES,legs):
            for k,angle in enumerate((stroke.upper,stroke.bend,stroke.wrist)):
                b=a.pose.bones[name+str(k)]
                write(b,'rotation_quaternion',Quaternion(Z,-angle))
    channels(rootbag,root,'location',position)
    for (name,attr),rows in values.items():
        channels(bag,a.pose.bones[name],attr,rows)
    settle(sc,a,bag,values,channels)
    if sc.get('continue_to'):
        # 延長区間では原点から遠ざかる。キーへの書き戻し後に再評価し、
        # 支持の切り替わりに残る浮動小数点誤差も荷重帯に戻す。
        for _ in range(2):
            settle(sc,a,bag,values,channels,from_frame=724)
    for o in hidden:
        o.hide_viewport=False
    sc.frame_set(692)
