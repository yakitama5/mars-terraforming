"""上腕の押し出しから離手へ、肩相対から世界速度指定の一筆の弧に移る。"""
from alignment import smooth,U,X
from mathutils import Vector, Matrix
from throw import V
from runners import R,D
from timing import source
import math


def pre(t,s,p):
    carry=smooth(t,666,17)*(1-smooth(t,688,14))
    p+=carry*(.052*D+.009*U+.013*R)
    # 上体の上下動と手の上げ下げが重なる区間を肩基準で落ち着かせ、髪に拳を重ねない。
    lift=smooth(t,665,11)*(1-smooth(t,690,11))
    crown=smooth(t,673,11)*(1-smooth(t,687,9))
    dest=s+(.109-.037*crown)*R+(p-s).dot(D)*D+(.409+.011*math.sin((t-681)*.21)+.063*crown)*U
    p=p.lerp(dest,lift)
    w=smooth(t,691,16)
    high=smooth(t,704,12)
    return p.lerp(s+(.155-.048*high)*R+(-.318+.030*high)*D+(.318+.040*high)*U,w)


class Arc:
    def __init__(self,sc,a,staff,offset):
        from throw import world
        sc.frame_set(720)
        self.end_pole=world(a,"R_Forearm")-world(a,"R_Upperarm")
        self.end=staff.matrix_world@Vector((offset,0,0))
        def sample(t):
            sc.frame_set(int(t),subframe=t%1)
            shoulder=world(a,'R_Upperarm')
            return pre(t,shoulder,staff.matrix_world@Vector((offset,0,0)))
        self.start=sample(716)
        self.tangent=(sample(716.125)-sample(715.875))*16
        diff=self.end-self.start-self.tangent
        slope=V*(4/30)-self.tangent
        self.a=(5*diff-slope)/2
        self.b=(slope-3*diff)/2

    def apply(self,t,shoulder,pose,offset):
        if t<665:return
        p=pose@Vector((offset,0,0))
        if t<=716:
            dest=pre(t,shoulder,p)
        else:
            u=(t-716)/4
            dest=self.start+self.tangent*u+self.a*u**3+self.b*u**5
        pose.translation+=dest-p


def lens(values,t):
    if not 704<t<737:return values
    v=values.copy()
    w=smooth(t,704,18)*(1-smooth(t,722,15))
    theta=math.radians(15)*w
    a,b=v[:2]
    v[0]=a*math.cos(theta)-b*math.sin(theta)
    v[1]=a*math.sin(theta)+b*math.cos(theta)
    v[3]-=12*w
    v[5]-=1.6*w
    return v
