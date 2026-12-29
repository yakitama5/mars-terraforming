"""机からの支持交代と定規操作。座標はメートル、角度は度。"""
from arcs04 import *
from math import atan2
class Pick(Performer):
    case=0
    origin_xy=(.135,.657)
    az0=-31.
    pose0=(.494,.704,.816288)
    seat_turn=(-10.,37.,24.)
    rest_fingers=np.array([((12,0,4),(18,0,0),(9,0,0)),((18,0,1),(21,0,0),(13,0,0)),
         ((23,0,-3),(26,0,0),(15,0,0)),((28,0,-8),(30,0,0),(16,0,0)),((-18,0,5),(12,0,-7.33),(5,0,0))],float)
    def __init__(self,sc):
        super().__init__(sc)
        self.sit.origin.z-=.0021
        self.chin[self.case]['digits'][1][0][0]+=2.5
        self.rest_fingers=self.rest_fingers.copy()
        self.rest_fingers[:4,:,0]*=.42
        self.rest_fingers[4,0,0]=-27
        self.rest_fingers[4,0,2]=2.
        self.rest_fingers[3,0,2]=-6.
        # 本カメラで両手が重ならないよう、薬指と小指を置く位置と顎に添える母指を変更。
        # 候補探索の時はこの補正前の姿勢から始める。
        if not getattr(self,'searching',False) and (HAND/'opening.json').exists():
            shape=read(HAND/'opening.json')[1]
            self.pose0=tuple(shape['pose'])
            self.seat_turn=tuple(shape['seat'])
            self.chin[self.case]['digits'][4]=shape['thumb']
        self.nominal=self.sit.q['L_Hand'].copy()
    def grip(self,u):
        dx=clamp(u,0,1)*(len(self.poses)-1)
        i=min(len(self.poses)-2,int(dx))
        v0=dx-i
        q,a,r=self.poses[i];q1,a1,r1=self.poses[i+1]
        return turn(q,q1,v0),(1-v0)*a+v0*a1,r.lerp(r1,v0)
    def path(self,n):
        initial=Vector((*self.origin_xy,.78250+self.writer['offset']))
        keypt,axis=guide()
        writing=stroke(n)
        out=curve(n,316,69)
        away=.36*curve(n,334,47)+.64*curve(n,402,61)
        q=rotate(Z,7*writing+12*out)@self.axes[0]
        # 指腹を揃え、手元へ持ち上げ、中指を掛けてから軸尻を立てる
        transfer=curve(n,184,23)
        shift=curve(n,187,38)
        stage=initial.lerp(keypt,shift)
        stage+=Vector((.028,.012,.046))*sin(pi*shift)
        stage.z+=.014*curve(n,182,8)*(1-curve(n,220,49))+.065*curve(n,307.5,5)
        stage-=axis*(.1582*writing)
        stage=stage.lerp(Vector((.425,.56,.879)),out)
        stage+=Vector((0,.048,.047))*sin(pi*out)
        stage+=Vector((.24,0,.042))*away
        pencil=turn(tool_axes(self.writer['angle'],self.az0),q,transfer)
        local,a,offset=self.grip(transfer)
        return stage,pencil,stage+pencil@offset,pencil@local,a
    def right(self,n,t,out,away):
        tip,q,pos,hand,a=self.path(n)
        rest=Vector(self.pose0)
        r0=axes('R',*self.seat_turn)
        swing=curve(n,137,33)
        pos=rest.lerp(pos,swing)
        pos+=Vector((0.,.013,.038))*sin(pi*swing)+Z*(.019*curve(n,144,19)*(1-curve(n,164,12.6)))
        hand=turn(r0,hand,swing)
        spread=curve(n,138,24)
        a=self.rest_fingers*(1.-spread)+a*spread
        a[0,0,2]-=6.*spread*(1.-curve(n,166,10))
        a[4,0,2]+=9.*spread*(1.-curve(n,169,10))
        self.digits('R',a)
        self.ratio=.96
        pole=self.draw.loc['R_Forearm'].copy()+Vector((.12,.065,0))
        pole.x+=.24*away
        self.solve('R',pos,hand,pole,1.,t)
        drafting.key(self.marker,n,location=tip,rotation_quaternion=q)
    def left(self,n,u,t):
        if n<=130:return super().left(n,u,t)
        ref=self.chin[self.case]
        s,w,b=self.sit,self.draw,self.rest
        face=self.world['Head']@s.q['Head'].inverted()
        old=self.pos['Head']+face@(self.hold+Vector(ref['offset'])+self.drift-s.loc['Head'])
        q0=face@self.under@Quaternion(ref['turn'])
        E=Vector(ref['pole'])
        off=curve(n,131,17)*(1-curve(n,163,23))
        old+=Vector((-.039,-.049,-.019))*off
        u=curve(n,144,47)
        hand=old.lerp(w.loc['L_Hand']+Vector((.018,-.090,.0041)),u)
        hand+=Vector((-.012,-.013,.028))*sin(pi*u)
        center,turn_ruler=ruler(n)
        reference,qref=ruler(270)
        offset=Vector((.3032,.3583,.78863))
        slide=curve(n,332,49)
        wrist=rotate(Z,28.*slide)@w.q['L_Hand']@rot(-10.*slide,0.,0.)@w.q['L_Hand'].inverted()
        hand=offset+wrist@(hand-offset)+(center+(turn_ruler@qref.inverted())@(offset-reference)-offset)*u
        hand=hand.lerp(b.loc['L_Hand'],t)
        hand+=Vector((-.048,.015,.049))*sin(pi*t)
        spin=turn(turn(q0,wrist@w.q['L_Hand'],u),b.q['L_Hand'],t)
        pole=E.lerp(Vector((.743,.089,.94)),u)
        pole+=Vector((-.063,-.045,-.053))*sin(pi*u)
        pole.z+=.062*(1.-u)*curve(n,134,21)
        pole.x+=.157*slide
        pole=pole.lerp(Vector((1.17,.033,.933)),t)
        a=np.array(ref['digits'])
        us=curve(n,149,32)
        self.digits('L',a*(1.-us)+self.leftpose*us)
        self.ratio=.0
        self.solve('L',hand,spin,pole,u,t)
