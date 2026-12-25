"""顎を受ける拳、定規を押さえる手、三点で持った鉛筆を机の座標系で解く。"""
import math
from math import radians, sin, pi
import bpy
from mathutils import Vector,Quaternion
from flight import curve,key
from camera_path import linear
from designer_source import GROUP,RIG

Z=Vector((0.,0.,1.))
SIDE=Vector((-.48481,-.87462,0.))
END=494


def rotate(axis,amount):
    return Quaternion(axis,radians(amount))


class Pose:
    def __init__(self,sc,arm,frame):
        sc.frame_set(frame)
        self.origin=arm.parent.location.copy()
        self.loc={}
        self.q={}
        self.base={}
        self.scale={}
        for b in arm.pose.bones:
            m=arm.matrix_world@b.matrix
            self.loc[b.name]=m.translation
            self.q[b.name]=m.to_quaternion()
            self.base[b.name]=b.rotation_quaternion.copy()
            self.scale[b.name]=b.scale.copy()


def elbow(a,b,pole,upper,lower):
    direct=b-a
    d=direct.length
    if d>=upper+lower-.0004 or d<=abs(upper-lower):
        raise ValueError(('手首が可動範囲外',tuple(a),tuple(b),d,upper+lower))
    axis=direct/d
    extension=(upper**2-lower**2+d**2)/(2*d)
    height=math.sqrt(upper**2-extension**2)
    bend=pole-a
    bend-=axis*axis.dot(bend)
    return a+axis*extension+bend.normalized()*height


class Rig:
    def __init__(self,sc):
        arm=self.arm=sc.objects[RIG]
        room=sc.objects[GROUP]
        self.sit,self.draw,self.end,self.rest=[Pose(sc,arm,n) for n in (85,172,256,316)]
        self.tips=[Vector(room[k+'_tip']) for k in ('p15','p16')]
        self.axes=[Quaternion(room[k+'_orientation']) for k in ('p15','p16')]
        arm.animation_data_clear()
        arm.parent.animation_data_clear()
        sc.frame_set(1)
        self.basis={}
        self.relative={}
        self.segment={}
        self.parents={}
        self.fingers=[]
        self.central=[]
        for b in arm.pose.bones:
            k=b.name
            p=b.parent
            self.parents[k]=p.name if p else ''
            b.rotation_mode='QUATERNION'
            rel=b.bone.matrix_local.copy()
            if p:
                rel=p.bone.matrix_local.inverted()@rel
            self.relative[k]=rel.to_quaternion()
            self.segment[k]=rel.translation*arm.matrix_world.to_scale().x
            if k.startswith(('L_','R_')) and k[2:].startswith(('Thumb','Pinky','Mid','Ring','Index')):
                self.fingers.append(k)
            elif not k.endswith(('Upperarm','Forearm','Hand')):
                self.central.append(k)
        self.origin=arm.parent.location.copy()
        self.root=arm.matrix_world.copy()
        self.marker=bpy.data.objects.new('Pencil socket',None)
        sc.collection.objects.link(self.marker)
        self.marker.parent=room
        self.marker.rotation_mode='QUATERNION'
        s=self.sit
        pivot=s.loc['L_Forearm']
        self.hold=pivot+rotate(SIDE,17.58)@(s.loc['L_Hand']-pivot)
        self.under=rotate((0,1,0),1.69)@rotate(SIDE,9.58)@s.q['L_Hand']
        # 人差し指の第2関節を顎へ。親指は握った手の外側で示指に沿わせる。
        for k,angles in [('Index',(70,87,70)),('Mid',(79,93,63)),('Ring',(82,96,66)),('Pinky',(86,94,68))]:
            for j,angle in enumerate(angles,1):
                s.base['L_'+k+str(j)]=rotate((1,0,0),-angle)
        previous=Quaternion()
        support=self.under@s.q['L_Hand'].inverted()
        for j,vector in enumerate(((19,-35,1),(-13,-5,36),(-11,16,15)),1):
            name='L_Thumb'+str(j)
            ref=previous@support@s.q[name]
            spin=(ref@Vector((0,1.,0))).rotation_difference(Vector(vector))
            s.base[name]=s.base[name]@ref.inverted()@spin@ref
            previous=spin@previous
        # v40 の手首から顎を支える示指の皮膚までの軸。握り全体を回内して
        # 親指を折った指の外へ重ね、指先を接触させた輪に見えるのを防ぐ。
        axis=Vector((.027,-.002,.143))
        self.under=rotate((0,1,0),-.295)@rotate(axis,-24.5)@self.under
        self.corrections={}

    def forward(self,k,spin=None,location=None,scale=None):
        p=self.parents[k]
        a=self.world[p]@self.relative[k]
        if spin is None:
            spin=a@self.basis[k]
        self.world[k]=spin
        self.pos[k]=self.pos[p]+self.world[p]@self.segment[k] if location is None else location
        self.basis[k]=a.inverted()@spin
        if scale is not None:
            self.size[k]=scale

    def solve(self,side,goal,turn,pole,blend,going):
        u,l,h=[side+'_'+s for s in ('Upperarm','Forearm','Hand')]
        start=self.pos[self.parents[u]]+self.world[self.parents[u]]@self.segment[u]
        joint=elbow(start,goal,pole,self.segment[l].length,self.segment[h].length)
        # 肘の許容円のうち手の長軸へ近い方に回内。握りと紙上の点は動かさない。
        direction=turn@Vector((0,1.,0))
        if side=='R':
            hint=elbow(start,goal,goal-direction*self.segment[h].length,
                       self.segment[l].length,self.segment[h].length)
            follow=.80-.62*curve(self.n,204,24)*(1.-curve(self.n,274,29))
            joint=elbow(start,goal,joint.lerp(hint,follow),self.segment[l].length,self.segment[h].length)
        elif self.n>387:
            delta=direction.rotation_difference(goal-joint)
            turn=Quaternion().slerp(delta,.74*curve(self.n,387,19))@turn
        for k,next_b,point,tip in ((u,l,start,joint),(l,h,joint,goal)):
            original=self.sit.q[k].slerp(self.draw.q[k],blend)
            spin=original.slerp(self.end.q[k],going)
            rot=(spin@self.segment[next_b]).rotation_difference(tip-point)@spin
            self.forward(k,rot,point)
        self.forward(h,turn,goal)

    def finger(self,k,join,last):
        self.basis[k]=self.sit.base[k].slerp(self.draw.base[k],join).slerp(self.end.base[k],last)
        self.size[k]=self.sit.scale[k].lerp(self.draw.scale[k],join).lerp(self.end.scale[k],last)

    def frame(self,n):
        self.n=n
        s,w,e,b=self.sit,self.draw,self.end,self.rest
        inhale=sin(.058*n+.6)
        rise=curve(n,141,47)
        pressure=curve(n,246,64)*(1-curve(n,324,64))
        reach=curve(n,144,47)
        writing=curve(n,195,42)*(1-curve(n,324,62))
        opening=curve(n,142,62)*(1-curve(n,356,70))
        exit_left=curve(n,382,56)
        exit_right=curve(n,316,69)
        settle=curve(n,363,78)
        away=.36*curve(n,334,47)+.64*curve(n,402,61)
        walk=curve(n,248,63)
        # 手より先に視線を送り、離したときに一度肩を起こす。
        loc=s.origin.lerp(w.origin,rise)
        loc.x+=.24*away
        loc.z+=.012*sin(pi*rise)
        loc.z+=(.00306+.00053*inhale)*(1.-rise)+.009*curve(n,130,11)*(1.-curve(n,146,12))
        loc.z+=.037*curve(n,140,21)*(1.-curve(n,164,23))
        key(self.arm.parent,n,location=loc)
        self.world={'':self.root.to_quaternion()}
        self.pos={'':self.root.translation+loc-self.origin}
        self.size={}
        for k in self.central:
            move=curve(n,144,45) if k in ('Neck','Head') else rise
            self.basis[k]=s.base[k].slerp(w.base[k],move).slerp(e.base[k],walk).slerp(b.base[k],settle)
            spin=self.world[self.parents[k]]@self.relative[k]@self.basis[k]
            if k=='Spine01':
                spin=rotate((0,-1,0),11.5*pressure+inhale*(.09+.46*rise))@spin
            if k=='Spine02':
                spin=rotate(Z,4.*opening+14.*writing)@spin
            if k=='R_Clavicle':
                spin=rotate(Z,7.*writing)@spin
            if k=='Head':
                look=(1.-settle)*rise
                spin=rotate(Z,look*(-11.*writing+2.*sin(.077*n))+.32*inhale)@spin
                spin=rotate((0,-1,0),look*(-7.*pressure+1.8*sin(.121*n)))@spin
            self.forward(k,spin)
        for k in self.fingers:
            if k.startswith('R_'):
                self.finger(k,1.,0.)
                if k in self.corrections:
                    self.basis[k]=self.basis[k]@self.corrections[k]
            else:
                self.finger(k,curve(n,149,32),0.)
        # 拳を真下へ落とさず、顔から手前に弧を描いて開く。
        self.left(n,reach,exit_left)
        self.right(n,walk,exit_right,away)
        for k,q in self.basis.items():
            bone=self.arm.pose.bones[k]
            key(bone,n,rotation_quaternion=q)
            if k in self.size:
                key(bone,n,scale=self.size[k])

    def left(self,n,u,t):
        s,w,b=self.sit,self.draw,self.rest
        face=self.world['Head']@s.q['Head'].inverted()
        hold=self.pos['Head']+face@(self.hold-s.loc['Head'])
        off=curve(n,133,21)*(1-curve(n,163,23))
        hold+=Vector((-.058,-.053,-.020))*off
        hand=hold.lerp(w.loc['L_Hand']+Vector((.018,-.090,.0041)),u)
        hand+=Vector((-.012,-.013,.028))*sin(pi*u)
        center,turn_ruler=ruler(n)
        reference,q0=ruler(270)
        offset=Vector((.3032,.3583,.78863))
        slide=curve(n,332,49)
        wrist=rotate(Z,16.*slide)
        hand=offset+wrist@(hand-offset)+(center+(turn_ruler@q0.inverted())@(offset-reference)-offset)*u
        hand=hand.lerp(b.loc['L_Hand'],t)
        hand+=Vector((-.048,.015,.049))*sin(pi*t)
        turn=(face@self.under).slerp(wrist@w.q['L_Hand'],u).slerp(b.q['L_Hand'],t)
        turn=rotate((0,-1,0),14.*sin(pi*u))@turn
        front=s.loc['L_Forearm'].copy()
        front.z+=.006
        pole=front.lerp(Vector((.743,.089,.94)),u)
        pole+=Vector((-.063,-.045,-.053))*sin(pi*u)
        pole.z+=.062*(1.-u)*curve(n,134,21)
        pole.x+=.157*slide
        pole=pole.lerp(Vector((1.17,.033,.933)),t)
        self.solve('L',hand,turn,pole,u,t)

    def right(self,n,t,out,away):
        s,w,e=self.sit,self.draw,self.end
        u=curve(n,160,61)
        progress=stroke(n)
        start,axis=guide()
        rest=Vector((.133,.601,.787+sin(.087*n)*.0016))
        tip=rest.lerp(start,u)
        tip+=Vector((.036,.008,.074))*sin(pi*u)
        tip+=Z*(.013*u*(1.-curve(n,219,50))+.065*curve(n,307.5,5))
        tip-=axis*(.1582*progress)
        tip=tip.lerp(Vector((.425,.56,.879)),out)
        tip+=Vector((0,.048,.047))*sin(pi*out)
        tip+=Vector((.24,0,.042))*away
        delta=rotate(Z,7.*progress+12.*out+9.*(1.-u))
        delta=delta@rotate((0,1,0),-6.*(1.-u))
        orient=delta@self.axes[0]
        goal=tip+delta@(w.loc['R_Hand']-self.tips[0])+orient@Vector((-.0055,.005,.017))
        turn=delta@w.q['R_Hand']
        pole=s.loc['R_Forearm'].lerp(w.loc['R_Forearm'],u)
        pole+=Vector((.06,.035,-.068))*t
        pole=pole.lerp(Vector((.59,.823,.977)),out)
        pole.x+=.24*away
        self.solve('R',goal,turn,pole,1.,progress)
        key(self.marker,n,location=tip,rotation_quaternion=orient)


def stroke(n):
    x=min(37.5,max(0.,n-270.))
    return x*x/325. if x<5. else (x-2.5)/32.5 if x<=32.5 else 1.-(37.5-x)**2/325.


def guide():
    return Vector((.205,.397,.7826)),Vector((1.,-.286,0.)).normalized()


def ruler(n):
    tip,axis=guide()
    ref=tip+Vector((axis.y,-axis.x,0.))*.02816
    parked=Vector((.46,.337,.7801))
    t=curve(n,332,49)
    center=ref.lerp(parked,t)
    center.z=ref.z-.0025*curve(n,375,6)
    center+=Vector((.044,-.0125,0))*(1-curve(n,191,28))
    return center,Quaternion(Z,math.atan2(axis.x,-axis.y)*(1.-t))


def bake(sc):
    from desk_check import refine
    rig=Rig(sc)
    rig.skin=refine(sc,rig)
    for n in sorted([*range(-1,END+1),307.5,312.5]):
        try:
            rig.frame(n)
        except Exception:
            print('原画',n)
            raise
    for thing in (rig.arm,rig.arm.parent,rig.marker):
        linear(thing)
    return rig
