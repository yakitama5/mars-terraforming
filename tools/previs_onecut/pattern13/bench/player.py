"""検品から研磨までの着座。注視先、両手首、肘の置き場を別々に動かす。"""
from math import sin, cos

from mathutils import Quaternion, Vector
from clock9 import smooth, ease
from people.actor import Actor,X,Y,Z
from bench.action import holding, polishing, wrists, TUBE_MOUTH
from bench.candle import LIGHT
from bench.instruments import REST
from bench.glass import RADIUS
from people.elder import Elder
from bench.linen import Cotton,tailor
from bench.fitting import armhole
from bench.scratches import location

BASE = Vector((.067,.526,.0))


def squint(g):
    def close(a,b,c):
        return smooth(a,b,g)-smooth(b,c,g)
    shut=close(1786.,1789.,1794.)+.897*close(1855.,1858.,1863.)+close(1933.,1936.,1941.)
    strain=.174*(ease(1800.,1814.,g)-ease(1836.,1851.,g))
    return dict(R=shut+(.021+.045*(ease(1799.,1812.,g)-ease(1817.,1826.,g)))*(1.-shut),L=shut+strain*(1.-shut))


def sightline(eye,point,normal):
    """瞳から芯の光へ向かう光線がレンズの主平面を通る位置。"""
    ray=LIGHT-eye
    d=ray.dot(normal)
    if abs(d)<.00001:
        return None
    t=(point-eye).dot(normal)/d
    lateral=(eye+ray*t-point).length
    return dict(fraction=round(t,4),radius_mm=round(lateral*1000,2),
                through=0.<t<1. and lateral<RADIUS)


class Scholar:
    def __init__(self,room,draft,measure=False):
        self.actor=Actor("astronomer",height=1.73,parent=room.root,trim=("L","R"),detail=True)
        self.actor.root.location=BASE
        tailor(self.actor)
        self.elder=Elder(self.actor)
        if not draft and not measure:
            from random import Random
            from people.features import sculpture
            from people.elder import locks
            surface=sculpture(self.actor.body)
            pigments=list(self.elder.hair.data.materials)
            for seed in (1273,9512):
                locks(self.actor,surface,Random(seed),pigments)
        armhole(self.actor)
        self.cards={}
        self.cuffs=Cotton(self.actor)

    def pose(self,g):
        actor=self.actor
        a = 1.-ease(1754.,1821.,g)
        h = ease(1849.,1895.,g)
        dip = ease(1842.,1887.,g)
        beat = sin(.087*g+.94)
        s = sin((g-1902.)*.311)
        carry = ease(1953.,1987.,g)
        body_yaw = -.241-.36*a+.191*h-.517*carry
        # 手前を通すときは肩甲骨ごと前へ送る。腕を突っ張らず、肘に遊びを残す。
        forward=ease(1710.,1721.,g)-ease(1727.,1746.,g)
        spine = .074+.246*a+.281*h+.007*h*s+.077*carry+.026*forward
        pelvis = Quaternion(Z,body_yaw*.27) @ Quaternion(X,.047)
        chest = Quaternion(Z,body_yaw*.73) @ Quaternion(X,spine)
        # 皿に寄せ過ぎると視線が真下に落ちるため、僅かに腰を戻して顎を起こす。
        work=ease(1873.,1896.,g)-ease(1944.,1977.,g)
        tip = .041-.123*a+.412*dip-.154*ease(1944.,1980.,g)-.181*work
        glance = -.293+.269*a+.285*dip+.036*beat+.156*ease(1945.,1971.,g)+.433*carry
        head = Quaternion(Z,glance) @ Quaternion(X,tip) @ Quaternion(Y,.043-.082*dip+.017*beat)
        left,right=wrists(g)
        lens,r = holding(g)
        pad,_ = polishing(g)
        target = lens.lerp(REST,ease(1847.,1876.,g)).lerp(pad,ease(1894.,1906.,g))
        # 反射の端を探して一周し、目が先に皿へ降りる。
        target += Vector((.009*cos(.132*g),.0,.0064*sin(.201*g)))*(1.-dip)
        target=target.lerp(TUBE_MOUTH,ease(1942.,1960.,g))
        target=target.lerp(lens,ease(1972.,1993.,g))
        score=lens+r.to_matrix()@location()
        target=target.lerp(score,ease(1807.,1815.,g)-ease(1826.,1835.,g))
        # 瑕を確かめた目は、手前の面からその向こうの炎の方へ先に移す。
        target=target.lerp(LIGHT,ease(1814.,1824.,g)-ease(1846.,1855.,g))
        eye_target=target-BASE
        shift=(.014*a+.005*beat, -.013-.059*a-.009*h-.039*carry+.029*work-.007*forward,.014+.0026*beat)
        fold=ease(1789.,1811.,g)-ease(1850.,1871.,g)
        # 炎から引き寄せるとき、肘の下の長衣が研磨皿を越えるまで持ち上げる。
        over=.151*(ease(1785.,1797.,g)-ease(1799.,1810.,g))
        over+=.043*(ease(1850.,1864.,g)-ease(1868.,1880.,g))
        elbow_l=(.364+.153*h-.237*fold,-.28+.106*h+.064*fold,.777+.186*h+.103*a-.178*fold+over)
        elbow_r=(-.452-.063*h,-.194+.092*h,.922+.021*h+.096*carry)
        blink=squint(g)
        feet={}
        for side,name,sign in (("L","Left",1.),("R","Right",-1.)):
            ankle=actor.initial[name+"Foot"]
            sole=(ankle.x-.027*sign,ankle.y-.522,.00524)
            feet[side]=(sole,Quaternion(),(sign*.177,-.755,.43))
        strain=.143+.321*(ease(1784.,1809.,g)-ease(1821.,1843.,g))+.203*dip
        wonder=.604*(ease(1804.,1821.,g)-ease(1827.,1854.,g))+.158*(1.-dip)+.443*work
        state=actor.pose(g,shift=shift,pelvis=pelvis,chest=chest,head=head,seated=True,feet=feet,
                         right=(right-BASE,None,elbow_r),left=(left-BASE,None,elbow_l),
                         gaze=eye_target,blink=blink,breathe=beat,wonder=wonder)
        self.elder.play(g,strain,wonder)
        self.cuffs.pose(g)
        sites={k:actor.landmark(k)+BASE for k in ("eye.R","eye.L","wrist.L","wrist.R",
                                                 "elbow.R","elbow.L","shoulder.L","shoulder.R","head")}
        normal = r.to_matrix() @ Y
        self.cards[g]=dict(state=state,eyes={side:sightline(sites["eye."+side],lens,normal) for side in "RL"},
                           goal=list(target),blink=blink,wonder=wonder,strain=strain,points={k:list(v) for k,v in sites.items()})

    def notes(self,g):
        return self.cards[g]
