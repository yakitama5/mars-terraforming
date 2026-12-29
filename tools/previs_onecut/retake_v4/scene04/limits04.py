"""中指側を基準とする非変形の手首と、左右の変形指骨それぞれに角度制約を付ける。"""
from reach04 import *
def names(s):return s+'_PalmControl',s+'_CarpalFrame'
def control(rig):
    obj=rig.arm
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones=obj.data.edit_bones
    for side in 'LR':
        wrist,frame=names(side)
        parent=bones[side+'_Forearm']
        pivot=bones[side+'_Hand'].head.copy()
        basis=parent.matrix.to_quaternion()@rig.neutral[side]
        for k,orient in ((wrist,basis),(frame,basis@rig.palm[side].inverted())):
            b=bones.new(k)
            b.parent=parent
            b.use_connect=False
            b.use_deform=False
            b.head=pivot
            b.tail=b.head+orient@Y*.047
            b.align_roll(orient@Z)
            parent=b
    bpy.ops.object.mode_set(mode='POSE')
    for s in 'LR':
        wrist,frame=names(s)
        b=obj.pose.bones[s+'_Hand']
        c=b.constraints.new('COPY_ROTATION')
        c.target=obj;c.subtarget=frame
        c.target_space=c.owner_space='POSE'
        c.mix_mode='REPLACE'
        c.name='Carpal frame in armature space'
        obj.pose.bones[wrist].rotation_mode='QUATERNION'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()

def restrict(b,lo,hi):
    c=b.constraints.new('LIMIT_ROTATION')
    c.name='Physical arc / '+b.name
    c.owner_space='LOCAL'
    c.euler_order='XYZ'
    c.use_transform_limit=True
    for i,axis in enumerate('xyz'):
        setattr(c,'use_limit_'+axis,True)
        setattr(c,'min_'+axis,radians(lo[i]))
        setattr(c,'max_'+axis,radians(hi[i]))
    return c

def bounds(r):
    b=r.arm.pose.bones
    arcs={}
    # 右中指の手根のねじれと母指の対立は、元の筆記時の姿勢を一部残す
    for s in 'LR':
        wrist,_=names(s)
        arcs[wrist]=([-22,-12,-15],[24,12,15])if s=='L'else([-24,-12,-15],[22,12,15])
        for d in DIGITS:
            for j in range(1,4):
                k=s+'_'+d+str(j)
                y=2. if s=='R'and k.endswith('Mid1')else 0.
                x0,x1=((-8,78),(0,90),(0,60))[j-1]
                z=12. if j==1 else 4.
                if d=='Thumb':
                    if j==1:
                        ref=np.array([-12.,0.,12.])if s=='R'else np.array([10.,0.,2.])
                        u=np.array([30.,25.,25.])
                        arcs[k]=((ref-u).tolist(),(ref+u).tolist());continue
                    x0,x1=-5,55 if j==2 else 60
                    shift0= -7.33 if s=='R'and j==2 else 3 if s=='L'and j==3 else 0.
                else:shift0=0.
                if s=='L':x0,x1=-x1,-x0
                arcs[k]=([x0,y-4,shift0-z],[x1,y+4,shift0+z])
    for k,(a,z) in arcs.items():restrict(b[k],a,z)
    return arcs
class Strict(Curves):
    def __init__(self,sc):
        super().__init__(sc)
        control(self)
        self.limits=bounds(self)
    def frame(self,n):
        super().frame(n)
        for s in 'LR':
            wrist,_=names(s)
            ctrl=self.arm.pose.bones[wrist]
            drafting.key(ctrl,n,rotation_quaternion=rot(*self.commands[s]))
    def actual(self):
        result={}
        arm=self.arm
        for k,(lo,hi) in self.limits.items():
            bone=arm.pose.bones[k]
            # 非一様な母指縮尺も外して親姿勢から実値を再構成する
            basis=bone.bone.convert_local_to_pose(bone.matrix,bone.bone.matrix_local,parent_matrix=bone.parent.matrix,
                                       parent_matrix_local=bone.parent.bone.matrix_local,invert=True)
            q=basis.to_quaternion()
            a=angles(q)
            result[k]=a
        return result
