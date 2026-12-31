"""人物ローカルで足裏・支持手の位置と視線を指定し、各骨に一コマずつ解を焼き込む。"""
from math import sqrt,radians
from mathutils import Vector,Quaternion,Matrix
import bpy
import stage as s
from clock9 import smooth,check
from people.binding import bind, SIDE, DIGITS

X,Y,Z=Vector((1.,0.,0.)),Vector((0.,1.,0.)),Vector((0.,0.,1.))
T=Matrix.Translation


def rot(q):
    if q is None:return Quaternion()
    if hasattr(q,'to_quaternion'):return q.to_quaternion()
    return Quaternion(q).normalized()


def swing(pivot,q,at=None,scale=1.):
    ref=pivot if at is None else at
    return T(ref)@q.to_matrix().to_4x4()@Matrix.Scale(scale,4)@T(-pivot)


def axes(x,y):
    y=y.normalized()
    z=x.cross(y).normalized()
    return Matrix((y.cross(z),y,z)).transposed().to_quaternion()


def solve(a,b,c,start,goal,pole):
    """肘・膝の曲がる面を指定した二節逆運動学。届かない長さは撮影票にも残す。"""
    u,v=b-a,c-b
    L,M=u.length,v.length
    target=goal-start
    dist=max(target.length,1.e-7)
    scale=max(1.,dist/(L+M-.00017))
    first,second=scale*L,scale*M
    reach=max(dist,abs(first-second)+.0001)
    fd=target.normalized()
    perp=pole-start
    side=(perp-fd*perp.dot(fd)).normalized()
    check(side.length>.95,"肘または膝の向きが不定")
    slide=(reach*reach+first*first-second*second)/(2.*reach)
    bend=start+slide*fd+sqrt(max(0.,first*first-slide*slide))*side
    opening=bend-start
    closing=goal-bend
    rest_axis=u.cross(v).normalized()
    active_axis=opening.cross(closing).normalized()
    # 膝頭・肘の皺を曲がる側に維持する。
    r1=axes(active_axis,opening)@axes(rest_axis,u).inverted()
    r2=axes(active_axis,closing)@axes(rest_axis,v).inverted()
    return swing(a,r1,start,scale),swing(b,r2,bend,scale),bend,scale


class Actor:
    def __init__(self,person,height=1.76,parent=None,trim=(),*,detail=True):
        self.root=s.obj(person.title()+" • stance",parent=parent)
        self.person=person
        self.height=height
        self.trim=trim
        self.body,self.rig,self.rest,self.record=bind(person,height,self.root,trim)
        self.inv={name:mat.inverted() for name,mat in self.rest.items()}
        self.hand={}
        self.parents={}
        self.initial={name:mat.translation for name,mat in self.rest.items()}
        self.frame={}
        self.last={}
        self.face=None
        for bone in self.rig.pose.bones:
            self.parents[bone.name]=bone.parent.name if bone.parent else None
            self.frame[bone.name]=Matrix.Identity(4)
        for side,name in SIDE.items():
            sgn=-1. if side=='R' else 1.
            hand=name+'Hand'
            def digit(part):
                return self.initial.get(hand+part+"1")
            if digit('Index') is not None and digit('Pinky') is not None:
                self.hand[name]=axes((digit("Pinky")-digit("Index"))*sgn,
                                      self.initial[hand]-digit("Middle"))
            else:
                self.hand[name]=axes(Vector((0.,sgn,0.)),self.initial[name+'ForeArm']-self.initial[hand])
        self.sides={side:Vector((q*.0318,-.1132,1.614))*height/1.76
                    for side,q in [('R',-1.),('L',1.)]}
        if person=='astronomer':
            self.sides={'R':Vector((-.035,-.127,1.5825))*height/1.73,
                        'L':Vector((.034,-.127,1.5825))*height/1.73}
        self.stats={}
        if detail:
            from people.expression import Expression
            self.face=Expression(self)

    def landmark(self,label):
        parts=label.split('.')
        if parts[0]=='eye':
            return self.frame['Head']@self.sides[parts[1]]
        if len(parts)>1:
            side=SIDE[parts[1]]
            if parts[0] in DIGITS:
                name=side+'Hand'+DIGITS[parts[0]]+parts[2]
            else:
                name=side+dict(wrist="Hand",elbow="ForeArm",shoulder="Arm",hip="UpLeg",
                               knee="Leg",ankle="Foot",toe="ToeBase")[parts[0]]
        else:
            name=dict(head="Head",neck="Neck",chest="Spine2",pelvis="Hips").get(label,label)
        return self.frame[name]@self.initial[name]

    def hand_pose(self,name,side,target,fingers):
        hand=name+'Hand'
        parent=self.frame[name+'ForeArm']
        q=self.hand[name]
        if target:
            goal,turn,_=target
            wrist=Vector(goal)
            turn=parent.to_quaternion()@q if turn is None else rot(turn)
            self.frame[hand]=swing(self.initial[hand],turn@q.inverted(),wrist)
        else:
            self.frame[hand]=parent
        for label,angles in fingers.get(side,{}).items():
            for j,angle in enumerate(angles,1):
                bone=hand+DIGITS[label]+str(j)
                if bone not in self.rest:continue
                direction=X if label!='thumb' else Vector((.35,.924 if side=='L' else -.924,.14))
                rotate=q@Quaternion(direction,float(angle))@q.inverted()
                self.frame[bone]=self.frame[self.parents[bone]]@swing(self.initial[bone],rotate)

    def pose(self,g,*,shift=(0.,0.,0.),pelvis=None,chest=None,head=None,right=None,left=None,
             fingers=None,gaze=None,seated=False,feet=None,blink=0.,wonder=0.,breathe=0.):
        """位置は足元原点のm。腰、胸、頭は親からの差分。手は指先−Y・手の甲+Z基準。"""
        shift=Vector(shift)
        if seated:
            shift.z-=.343*self.height/1.73
        pelvis,chest,head=map(rot,(pelvis,chest,head))
        chest=chest@Quaternion(X,float(breathe)*.007)
        fingers={} if fingers is None else fingers
        feet={} if feet is None else feet
        self.stats=dict(G=g)
        self.frame={}
        r=self.initial
        base=self.frame['Hips']=T(shift)@swing(r['Hips'],pelvis)
        for bone,angle in [('Spine',.24),('Spine1',.43),('Spine2',.33)]:
            base=base@swing(r[bone],Quaternion().slerp(chest,angle))
            self.frame[bone]=base
        self.frame['Neck']=base@swing(r['Neck'],Quaternion().slerp(head,.46))
        self.frame['Head']=self.frame['Neck']@swing(r['Head'],Quaternion().slerp(head,.54))
        for side,name in SIDE.items():
            target=right if side=='R' else left
            sign=-1. if side=='R' else 1.
            shoulder,upper,arm,hand=(name+part for part in ('Shoulder','Arm','ForeArm','Hand'))
            clav=base
            if target:
                a,b,c=(r[k] for k in (upper,arm,hand))
                goal,_,pole=target
                goal,pole=Vector(goal),Vector(pole)
                # 肩甲骨の移動を、腕を伸ばし切るより前から始める。
                grab=goal-base@a
                length=(b-a).length+(c-b).length
                high=smooth(-.20,.17,grab.z)
                move=smooth(.56,.98,grab.length/length)
                offset=grab.normalized()*(.018*move+.007*high)
                offset+=Z*.021*high+Vector((.009*sign,-.032,.0))*move
                pivot=base@r[shoulder]
                orig=base@a-pivot
                dest=orig+offset
                clav=swing(pivot,orig.rotation_difference(dest),scale=dest.length/orig.length)@base
                self.frame[upper],self.frame[arm],joint,ratio=solve(a,b,c,clav@a,goal,pole)
                self.stats[hand]=dict(elbow=list(joint),scale=round(ratio,5),wrist=list(goal))
            else:
                self.frame[upper]=self.frame[arm]=base
            self.frame[shoulder]=clav
            self.hand_pose(name,side,target,fingers)
            thigh,shin,shoe=[name+part for part in ('UpLeg','Leg','Foot')]
            a,b,c=r[thigh],r[shin],r[shoe]
            old=Vector((c.x,c.y,0.))
            centre=old+Vector((-.027*sign,-.522,0.)) if seated else old
            sole,turn,front=feet.get(side,(centre,Quaternion(),(sign*.177,-.755,.43)))
            ankle=Vector(sole)+rot(turn)@(c-old)
            self.frame[thigh],self.frame[shin],knee,scale=solve(a,b,c,self.frame['Hips']@a,
                                                                 ankle,Vector(front))
            self.frame[shoe]=swing(c,rot(turn),ankle)
            self.stats[shoe]=dict(knee=list(knee),scale=round(scale,5),sole=list(sole))

        for bone in self.rig.pose.bones:
            name=bone.name
            parent=self.parents[name]
            before=self.frame[parent] if parent else Matrix.Identity(4)
            if name not in self.frame:
                self.frame[name]=before
                if name not in self.last:continue
            local=self.inv[name]@before.inverted()@self.frame[name]@self.rest[name]
            trans,q,scale=local.decompose()
            if name in self.last and q.dot(self.last[name])<0.:q.negate()
            self.last[name]=q.copy()
            bone.location=trans
            bone.rotation_quaternion=q
            bone.scale=scale
            if g is not None:s.key(bone,g,'rotation_quaternion','location','scale')
        if self.face:
            self.face.play(g,self.frame["Head"],gaze,blink,wonder)
        return self.stats
