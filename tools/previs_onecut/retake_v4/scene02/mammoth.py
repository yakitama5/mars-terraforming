"""新しい走り。旧データから使うのは素体、足の基準形とウェイト、材質のみ。"""
from math import radians,sin,cos,tau,atan2,asin,acos,hypot
from collections import defaultdict
from mathutils import Matrix,Quaternion,Vector
import bpy,numpy as np
import column,column_check,resistance
from load_transfer import bake as channels
from huntqa import ground
from donor import *

D=Vector((.165,.986,0)).normalized()
U=Vector((0,0,1))
L=U.cross(D)
R=-L
STRIKE_POINT=Vector((.528,.465,-24.))
LEGS=column.NAMES
assert LEGS==[f'tripo::{i}_{s}_Limb_' for i,s in [(1,'Left'),(0,'Left'),(1,'Right'),(0,'Right')]]
FUR='Mammoth • weighted guard hairs'


def clear(sc):
    arm=sc.objects['Armature']
    fur=sc.objects[FUR]
    for o in [arm,arm.parent,fur,fur.parent,fur.data.shape_keys,fur.parent.data.shape_keys]:
        o.animation_data_clear()
    for b in arm.pose.bones:
        b.matrix_basis=Matrix.Identity(4)
        b.rotation_mode='QUATERNION'
    for o in (fur,fur.parent):
        for b in o.data.shape_keys.key_blocks[1:]:
            b.value=float(b.name in ('Woolly skull and shoulder','Shared ankle surface'))
    for o in (arm,arm.parent,fur,fur.parent):
        o.hide_render=o.hide_viewport=False
    arm.parent.rotation_euler.x=arm.parent.rotation_euler.y=0


def fresh(owner):
    owner.keyframe_insert('location',frame=FIRST)
    ad=owner.animation_data
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    for fc in list(bag):bag.remove(fc)
    return bag


def prepare(sc):
    a=sc.objects['Armature']
    root=a.parent
    body=sc.objects[FUR].parent
    forward,lateral,_=column.axis_map(a)
    column.START,column.END=FIRST,GUARD
    column.align_stance(sc,a,forward,lateral)
    column.rebuild(a,lateral)
    column.skin_columns(sc)
    resistance.ivory(body,forward,lateral)
    # 上腕骨・大腿骨の基部は肩甲帯と骨盤内を移動できるようにする。長さは変更しない。
    bpy.context.view_layer.objects.active=a
    bpy.ops.object.mode_set(mode='EDIT')
    for leg in LEGS:
        b=a.data.edit_bones[leg+'0']
        b.parent=a.data.edit_bones['tripo::Root']
        b.use_connect=False
        b.use_inherit_rotation=True
    bpy.ops.object.mode_set(mode='OBJECT')
    for leg in LEGS:
        for j,limit in enumerate([70,78,77,0]):
            c=a.pose.bones[leg+str(j)].constraints['Sagittal hinge']
            c.min_z,c.max_z=-radians(limit),radians(limit)
    root.rotation_euler.z=atan2(D.y,D.x)-atan2(forward.y,forward.x)
    bpy.context.view_layer.update()
    scale=a.matrix_world.to_scale().z
    shift=root.rotation_euler.to_quaternion()@(a.matrix_basis.translation*scale)
    origin=[]
    for x,y,wrist,knee,top in column.SHAPES:
        p=Vector((x,y,0))*scale
        origin.append([p.dot(forward),p.dot(lateral)])
    verts=body.data.shape_keys.key_blocks['Shared ankle surface'].data
    edges=[]
    for i,ids in enumerate(column_check.sole_ids(body)):
        center=Vector((*column.SHAPES[i][:2],column.BOTTOM))
        pts=[(verts[k].co-center)*scale for k in ids]
        edges.append([(p.dot(forward),p.dot(lateral)) for p in pts])
    return a,root,body,forward,lateral,scale,shift,origin,edges


class Motion:
    def __init__(self,sc,folder):
        (self.a,self.root,self.body,self.forward,self.left,self.scale,self.offset,
         self.anchors,self.edges)=prepare(sc)
        self.src=Donor()
        self.src.audit(folder)
        self.folder=folder
        self.origin=STRIKE_POINT-D*(self.anchors[3][0]+self.src.limb(3,STRIKE)[2])-L*self.anchors[3][1]
        self.basis=Matrix((self.left,U,self.forward)).transposed()
        self.motion=defaultdict(list)
        self.rest={b.name:b.bone.matrix_local.to_quaternion() for b in self.a.pose.bones}
        self.parent=self.a.pose.bones['tripo::Root']
        self.tracks=[]
        self.force={}
        self.secondary={}

    def location(self,f):
        p=self.origin+D*((f-STRIKE)*SPEED/FPS)
        p.z-=ground(p)
        return p

    def put(self,name,attr,f,value):
        entries=self.motion[name,attr]
        if isinstance(value,Quaternion) and entries:
            value.make_compatible(entries[-1][1])
        entries.append((f,value))

    def limb(self,i,f,base):
        src=self.src
        u,t,reach,lift,toe,raw=src.limb(i,f)
        a,b=self.anchors[i]
        _,_,wrist,knee,top=column.SHAPES[i]
        A,B,C=[k*self.scale for k in (top-knee,knee-wrist,wrist-column.BOTTOM)]
        # 四肢の筋と肩甲骨の滑走。入力の肩、股の位置と肘膝角を別に標本化。
        anchor=('humerus' if i%2 else 'femur')+'.'+ORDER[i][-1]
        glide=src.offset(anchor,t)[2]*(.57 if i%2 else .26)
        x=reach-glide
        pos=base+D*(a+reach)+L*b
        pos.z+=max(-ground(pos+D*(dx*cos(toe))+L*dy)-dx*sin(toe) for dx,dy in self.edges[i])+lift
        cap=A+B+C
        load=sin(np.pi*min(1,u/DUTY[i]))**2
        desired=cap-(.201 if i%2 else .163)+(.070 if i%2 else -.087)*load-lift
        ext=x-C*sin(toe)
        c=(ext**2+(desired-C*cos(toe))**2-A*A-B*B)/(2*A*B)
        minimum=radians(8)
        bend=acos(min(c,cos(minimum)))
        beta=(1 if i%2 else -1)*(.78*bend+.22*abs(raw))
        assert abs(beta)<radians(78)
        along=A*cos(beta)+B
        across=A*sin(beta)
        lower=asin(ext/hypot(along,across))+atan2(across,along)
        angles=[lower-beta,beta,toe-lower]
        if max(abs(p) for p in angles)>radians(76):
            raise ValueError((f,i,angles))
        drop=A*cos(angles[0])+B*cos(lower)+C*cos(toe)
        delta=pos.z-base.z+drop-top*self.scale
        name=LEGS[i]
        local=self.rest[name+'0'].inverted()@((self.forward*glide+U*delta)/self.scale)
        self.put(name+'0','location',f,local)
        for j,v in enumerate(angles):
            self.put(name+str(j),'rotation_quaternion',f,Quaternion(U,-v))
        return dict(phase=u,source_k=t,source_bend=raw,angles=angles,support=bool(u<=DUTY[i]),
                    position=list(pos),lift=lift,glide=glide,offset=delta,load=load)

    def rotation(self,names,k,gain):
        q=Quaternion()
        for n in names:
            local=Matrix(sample(self.src.delta[n],k).tolist()).to_quaternion()
            local=self.basis.to_quaternion()@local@self.basis.to_quaternion().inverted()
            if local.w<0:local.negate()
            q=q@local
        return Quaternion(q.to_exponential_map()*gain)

    def secondary_motion(self):
        # 進入前から4周期以上を計算して初期過渡を消す。駆動は実際の骨盤位置の2階差分。
        times=np.arange(FIRST-110,GUARD+2,.125)
        z=np.array([self.src.offset('pelvis',phase(f))[1] for f in times])
        force=np.gradient(np.gradient(z))*240**2
        for name,stiff,friction,angle in [('ear',295.,21.,.10),('tail',132.,13.,.21),('hair',188.,17.,.14)]:
            x=v=0.
            samples={}
            for f,acc in zip(times,force):
                v+=(-stiff*x-friction*v-2.1*acc+4*sin(f*.21))/240
                x+=v/240
                samples[f]=float(angle*np.tanh(x/angle))
            self.secondary[name]=samples

    def torso(self,f,legs):
        k=phase(f)
        s=self.scale
        p=self.src.offset('pelvis',k)
        h=self.src.offset('scapula.L',k)
        # 支持帯の圧縮を肩、腰に伝え、体幹へ分配する。
        hip=-.158+1.68*p[1]-.042*(legs[0]['load']+legs[2]['load'])
        chest=-.210+.65*h[1]+.058*(legs[1]['load']+legs[3]['load'])
        roll=(legs[0]['load']-legs[2]['load'])*.026
        side=1.1*p[0]+.027*sin(tau*k/26)
        shifts=[hip,chest]
        column.SHIFTS[f]=shifts
        angles={}
        for j,name in enumerate(['pelvis','spine_01','spine_02','spine_03','spine_04']):
            u=j/4
            q=self.rotation([name],k,1)
            angles['tripo::Spine_'+str(j)]=q
            if j==0:
                self.put('tripo::Spine_0','location',f,self.rest['tripo::Spine_0'].inverted()@((self.left*side+U*hip)/s))
                angles['tripo::Spine_0']=Quaternion(self.forward,roll)@Quaternion(self.left,(hip-chest)/2.15)@q
        angles['tripo::Head_0']=self.rotation(['neck_01','neck_02'],phase(f-1.1),.82)
        angles['tripo::Head_1']=self.rotation(['head'],phase(f-1.8),1.16)
        # 牙の固定先 Head_2 は頭と剛結。鼻16節を残る4節の累積弧長で対応させる。
        for j,name in enumerate(['tripo::Head_3','tripo::Head_4','tripo::Head_5','bone_18']):
            raw=self.rotation([f'trunk_{n:02}' for n in range(1+4*j,5+4*j)],phase(f-1.2-.38*j),.49)
            angles[name]=Quaternion(self.left,radians([-24,-15,-19,-14][j]))@raw
        for j,name in enumerate(['bone_42','bone_43']):
            raw=self.rotation([f'tail_{n:02}' for n in range(1+4*j,5+4*j)],phase(f-j),.58)
            angles[name]=Quaternion(U,self.secondary['tail'][f])@raw
        for name,side_name,sign in [('bone_10','L',1),('bone_19','R',-1)]:
            angles[name]=Quaternion(U,sign*self.secondary['ear'][f])@self.rotation(['ear_root.'+side_name],k,1.)
        for name,q in angles.items():
            basis=self.rest[name]
            self.put(name,'rotation_quaternion',f,basis.inverted()@q@basis)
        return dict(hip=hip,chest=chest,side=side,roll=roll,ear=self.secondary['ear'][f],
                    tail=self.secondary['tail'][f],hair=self.secondary['hair'][f])

    def bake(self):
        self.secondary_motion()
        positions=[]
        for tick in range(FIRST*8,GUARD*8+1):
            f=tick/8
            base=self.location(f)
            legs=[self.limb(i,f,base) for i in range(4)]
            torso=self.torso(f,legs)
            self.tracks.append(dict(frame=f,position=list(base),limbs=legs,body=torso))
            positions.append((f,base-self.offset))
        # 初期キーを挿入する前に空のアクションを割り当て、旧クリップを一切参照しない。
        channels(fresh(self.root),self.root,'location',positions)
        bag=fresh(self.a)
        for (name,attr),rows in self.motion.items():
            channels(bag,self.a.pose.bones[name],attr,rows)
        save(self.folder/'target.json',self.tracks)
        print('MOTION',len(positions),list(self.origin),self.anchors,flush=True)
