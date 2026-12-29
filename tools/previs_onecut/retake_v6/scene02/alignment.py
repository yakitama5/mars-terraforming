"""親指を内へ向ける回転を掌だけに残さず、前腕と肘の旋回へ逃す。"""
from math import radians, degrees, sqrt, sin, atan2, cos
from mathutils import Matrix,Vector,Quaternion

X=Vector((1,0,0))
Y=Vector((0,1,0))
U=Vector((0,0,1))


def smooth(t,begin,duration):
    u=max(0,min(1,(t-begin)/duration))
    return u*u*u*(10+u*(6*u-15))


def gesture(t,old,offset,R,D,grip,whip,angle=-27.,height=.082,lateral=-.075,depth=.063):
    q=old.to_quaternion()
    p=old@Vector((offset,0,0))
    load=smooth(t,565,21)*(1-smooth(t,707,10.625))
    roll=0
    if grip:
        roll=radians(angle+1.85*sin((t-588)*.117)+4.2*smooth(t,688,17))*smooth(t,565,21)*(1-smooth(t,717.65,2.35))
        carry=1-smooth(t,672,25)
        p+=load*((-.056+(.056+lateral)*carry)*R+(.037+(height-.037)*carry-.038*smooth(t,688,10)+.026*smooth(t,702,9))*U+(.015+(depth-.015)*carry)*D)
        q=q@Quaternion(X,roll)
    if whip:
        prep=smooth(t,670,8)*(1-smooth(t,688,12))
        p+=prep*(.061*D-.027*U+.009*R)
        bend=smooth(t,698,17)*(1-smooth(t,718.0,2.))
        p+=bend*(.078*D+.038*U-.018*R)
    return Matrix.LocRotScale(p-q@X*offset,q,None),roll


def carry_pose(t,s,pose,offset,R,D):
    p=pose@Vector((offset,0,0))
    delta=s-p
    gain=smooth(t,565,22)*(1-smooth(t,685,19))
    pose.translation+=gain*(R*(delta.dot(R)+.035)+U*(delta.dot(U)+.424+.006*sin((t-600)*.19))+D*(delta.dot(D)*.55))


def align(t,s,e,w,qf,pose,socket,rest,R,D,whip,spin=.72,bias=.94,end_pole=None):
    raw=pose@socket
    wrist=raw.translation
    l1,l2=(e-s).length,(w-e).length
    target=wrist-s
    n=target.normalized()
    adjust=max(0.,target.length-l1-l2+.005)
    pose.translation-=n*adjust
    wrist=(pose@socket).translation
    reach=(wrist-s).length
    along=(l1*l1-l2*l2+reach*reach)/(2*reach)
    neutral=raw.to_quaternion()@rest.inverted()
    axis=neutral@Y
    pole=e-s
    carry=smooth(t,565,20)*(1-smooth(t,706,13))
    # 掌をまっすぐにした時の前腕軸を目標にする。肘の前方への振り上げは別の時刻から。
    pole=pole.lerp((wrist-s)-axis*l2,carry*bias)
    if whip:
        load=smooth(t,703,8)
        lead=smooth(t,717.25,2.25)
        lead+=.09*smooth(t,710,7)*(1-lead)
        pole=pole.lerp((.258-.13*lead)*R+(-.18+.25*lead)*D+(.102+.09*lead)*U,load)
        pole=pole.lerp(end_pole if end_pole is not None else e-s,smooth(t,718,2))
    elbow=s+n*along+(pole-n*pole.dot(n)).normalized()*sqrt(max(0.,l1*l1-along*along))
    fore=(w-e).rotation_difference(wrist-elbow)@qf
    moving=(wrist-elbow).normalized()
    q=neutral@fore.inverted()
    if q.w<0:q.negate()
    twist=2*atan2(Vector(q[1:]).dot(moving),q.w)
    amount=spin*smooth(t,565,20)*(1-smooth(t,717.7,2.3))
    updated=Quaternion(moving,amount*twist)@fore
    delta=updated.rotation_difference(neutral)
    deviation=degrees(2*atan2(Vector(delta[1:]).length,abs(delta.w)))
    return wrist,elbow,updated,reach,adjust,deviation
