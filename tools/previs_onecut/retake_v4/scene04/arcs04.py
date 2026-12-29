"""腕の二節解。手根から中指の付け根を掌長軸に取り、前腕の回内と手首の傾きとを分ける。"""
from pose04 import *
from support04 import bent
from mathutils import Matrix
def normalized(a):return a.normalized()
def clamp(a,lo,hi):return max(lo,min(hi,a))
def cap(a,b,deg):
    u=a.angle(b)
    return turn(Quaternion(),a.rotation_difference(b),clamp((u-radians(deg))/max(u,.0001),0,1))
def neutral(rig,s):
    a=rig.relative[s+'_Hand']@rig.palm[s]
    return (a@Y).rotation_difference(Y)@a
def pose_axes(q,actual):
    a=(q@Y).rotation_difference(actual)@q
    return a,angles(a.inverted()@q)
def solution(rig,s,shoulder,goal,q,pole,ratio=0):
    l,h=s+'_Forearm',s+'_Hand'
    lengths=rig.segment[l].length,rig.segment[h].length
    y=q@rig.palm[s]@Y
    best=elbow(shoulder,goal,goal-y*lengths[1],*lengths)
    inter=elbow(shoulder,goal,pole,*lengths)
    E=elbow(shoulder,goal,inter.lerp(best,ratio),*lengths)
    return E,best
class Performer(Poses):
    case=1
    drift=Vector((0.,0.,0.))
    relax=False
    def __init__(self,sc):
        super().__init__(sc)
        self.neutral={s:neutral(self,s)for s in 'LR'}
        self.chin=read(HAND/'supports.json')
        self.leftpose=np.array([[angles(self.draw.base['L_'+d+str(i)])for i in (1,2,3)]for d in DIGITS])
        self.commands={}
    def solve(self,s,goal,spin,pole,b,g):
        u,l,h=[s+'_'+k for k in ('Upperarm','Forearm','Hand')]
        start=self.pos[self.parents[u]]+self.world[self.parents[u]]@self.segment[u]
        palm=spin@self.palm[s]
        joint,best=solution(self,s,start,goal,spin,pole,self.ratio)
        A=(goal-joint).normalized()
        guide,ang=pose_axes(palm,A)
        basis=self.sit.q[u].slerp(self.draw.q[u],b).slerp(self.end.q[u],g)
        rotu=(basis@self.segment[l]).rotation_difference(joint-start)@basis
        rotl=guide@self.neutral[s].inverted()
        self.forward(u,rotu,start)
        self.forward(l,rotl,joint)
        self.forward(h,spin,goal)
        self.commands[s]=ang
        self.side[s]=dict(shoulder=start,elbow=joint,wrist=goal,q=spin,pole=pole,best=best,dir=palm@Y,
                      bend=degrees(A.angle(palm@Y)),opt=degrees((goal-best).angle(palm@Y)),angles=ang)
    def left(self,n,u,t):
        ref=self.chin[self.case]
        face=self.world['Head']@self.sit.q['Head'].inverted()
        off=Vector(ref['offset'])+self.drift
        old=self.pos['Head']+face@(self.hold+off-self.sit.loc['Head'])
        q0=face@self.under@Quaternion(ref['turn'])
        E=Vector(ref['pole'])
        self.digits('L',ref['digits'])
        self.ratio=0
        self.solve('L',old,q0,E,u,t)
    def right(self,n,t,out,away):
        self.ratio=.9
        super().right(n,t,out,away)
